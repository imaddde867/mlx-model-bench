"""One isolated MLX server per scheduled attempt. No imports of MLX on offline hosts."""
import hashlib
import json
import platform
import secrets
import signal
import subprocess
import sys
import time
import urllib.request
from importlib.metadata import version

import gates
import registry
from aob import driver
from bench import RssSampler
from . import agent
from .study import MODELS, ROOT, body as request_body, digest, read, score


def qualification():
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise ValueError("live runs require Apple Silicon macOS")
    if sys.prefix != str(driver.VENV_PY.parent.parent) or sys.version_info[:2] != (3, 12):
        raise ValueError("use .venv-mlxlm/bin/python (3.12)")
    versions = {k: version(k) for k in ("mlx", "mlx-lm", "transformers")}
    if versions["mlx"] != "0.32.4" or versions["mlx-lm"] != "0.32.2":
        raise ValueError(f"engine drift: {versions}")
    if "--chat-template-args" not in driver.Server.help_text():
        raise ValueError("server cannot set template controls")
    checkpoints = {}
    for model, tag in MODELS.items():
        cfg = registry.get_model(model)
        ckpt = cfg.checkpoint(tag)
        bad = gates.problems(cfg, ckpt, ROOT / "results")
        if bad or not ckpt.available:
            raise ValueError(f"{model} unavailable: {bad}")
        prov = read(ROOT / "results" / model / "p0" / f"{tag}-provenance.json")
        hashes = {f["file"]: f["expected_sha256"] for f in prov["files"]}
        if set(hashes) != {p.name for p in ckpt.local_path.glob("*.safetensors")}:
            raise ValueError("unexpected weight files")
        for name, expected in hashes.items():
            with (ckpt.local_path / name).open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"{model}: changed weights")
        config = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in ckpt.local_path.iterdir() if p.suffix in (".json", ".jinja", ".py")}
        checkpoints[model] = dict(tag=tag, hf_repo=ckpt.hf_repo, revision=prov["revision"],
                                  publisher=ckpt.publisher, bpw=ckpt.bits_per_weight,
                                  template=cfg.template_kwargs, config=config, weights=hashes)
    def command(*args):
        return subprocess.check_output(args, cwd=ROOT, text=True).strip()
    if command("git", "status", "--porcelain"):
        raise ValueError("use a clean committed study checkout")
    chip = command("sysctl", "-n", "machdep.cpu.brand_string")
    memory = int(command("sysctl", "-n", "hw.memsize"))
    if chip != "Apple M4" or memory != 16 * 1024**3:
        raise ValueError(f"unexpected host: {chip}, {memory} bytes")
    return dict(checkpoints=checkpoints, versions=versions, python=platform.python_version(),
                os=platform.mac_ver()[0], chip=chip, memory=memory, commit=command("git", "rev-parse", "HEAD"))


def completion(messages, template, tokens, tools=None):
    nonce = secrets.token_hex(6)
    body = request_body(messages, template, tokens, nonce, tools)
    request = urllib.request.Request(driver.BASE + "/v1/chat/completions",
                                     data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=agent.SECONDS) as response:
        payload = json.load(response)
    choice = payload["choices"][0]
    usage = payload["usage"]
    if any(type(usage[k]) is not int or usage[k] < 0 for k in ("prompt_tokens", "completion_tokens")):
        raise ValueError("missing token accounting")
    content = choice["message"]["content"]
    reasoning = choice["message"].get("reasoning")
    if any(v is not None and not isinstance(v, str) for v in (content, reasoning)):
        raise ValueError("unexpected message")
    return dict(text=content or "", reasoning=reasoning or "", nonce=nonce, request_sha256=digest(body),
                tool_calls=choice["message"].get("tool_calls") or [],
                finish_reason=choice.get("finish_reason"), usage=usage, seconds=time.monotonic() - start)


class Deadline(Exception):
    pass


def expired(*_):
    raise Deadline("agent deadline")


def attempt(spec, case, manifest, directory):
    model = spec["model"]
    checkpoint = manifest["checkpoints"][model]
    row = dict(**spec, manifest=digest(manifest), checkpoint=checkpoint, versions=manifest["versions"],
               started=driver.now(), before=driver.snapshot(), events=[], elapsed_s=None,
               status="infrastructure")
    driver.LOGS = directory
    server = driver.Server(model, checkpoint["tag"], directory / "server.log")
    template = checkpoint["template"]
    old_handler = signal.signal(signal.SIGALRM, expired)
    sampler = None
    try:
        server.start()
        if server.flags["chat_template_args"] != template:
            raise ValueError("template flags unavailable")
        row["ready_s"] = server.flags["ready_s"]
        row["warmup"] = completion([{"role": "user", "content": "Reply with 1."}], template, 16)
        sampler = RssSampler(server.proc.pid)
        sampler.start()
        start = time.monotonic()
        try:
            signal.setitimer(signal.ITIMER_REAL, agent.SECONDS)
            row["status"] = agent.run(case, spec["arm"],
                                      lambda msgs: completion(msgs, template, agent.MAX_TOKENS,
                                                              agent.tools(case, spec["arm"])),
                                      directory, row["events"])
        except Deadline as e:
            row.update(status="timeout", error=str(e))
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            row["elapsed_s"] = time.monotonic() - start
            if row["elapsed_s"] >= agent.SECONDS:
                row.update(status="timeout", error="agent deadline")
    except KeyboardInterrupt:
        row.update(status="interrupted", error="operator interrupt")
    except (Exception, SystemExit) as exc:
        if row["status"] != "timeout":
            row.update(status="infrastructure", error=f"{type(exc).__name__}: {exc}")
    finally:
        signal.signal(signal.SIGALRM, old_handler)
        try:
            try:
                if sampler:
                    row["peak_server_rss_gb"] = sampler.stop()
            finally:
                server.stop()
        except Exception as exc:
            row.update(status="infrastructure", error=f"teardown: {exc}")
        row["after"] = driver.snapshot()
    row.update(score(case, spec["arm"], row["status"], row["events"]))
    return row
