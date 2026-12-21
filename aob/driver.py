#!/usr/bin/env python3
"""AssetOpsBench pilot driver. Runs on the Mac only (see aob/PROTOCOL.md).

Stages:
  setup     clone AOB at the pinned commit, uv sync, start CouchDB, create the
            pinned MLX venv, fetch and sha-gate the two checkpoints
  smoke     per model: server help, tool-call probe, one unscored scenario-1 run
  sessions  the pre-registered schedule (resumable: finished runs are skipped);
            --server-per-run starts a fresh mlx_lm.server for every run (round 3,
            issue #44) and needs --out, so earlier rounds are never written to
  score     AOB static_json evaluation per session, then aob/analyze.py
  plan      print the pre-registered schedule

Every stage writes JSON under results/aob-pilot/ and logs under
results/aob-pilot/logs/. Nothing here edits AOB or the registry.
"""

import argparse
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CONFIG = json.loads((ROOT / "aob" / "pilot.json").read_text())
OUT = ROOT / CONFIG["out"]
LOGS = OUT / "logs"
VENV_PY = ROOT / ".venv-mlxlm" / "bin" / "python"
AOB = Path(os.path.expanduser(CONFIG["aob_dir"]))
PORT = CONFIG["port"]
BASE = f"http://127.0.0.1:{PORT}"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def say(msg):
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / "driver.txt", "a") as fh:
        fh.write(line + "\n")


def write_json(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, sort_keys=True, default=str) + "\n")


def run(cmd, cwd=None, env=None, log=None, timeout=None, check=True):
    say("$ " + " ".join(str(c) for c in cmd)[:300])
    stream = open(log, "a") if log else None
    # Own process group (start_new_session), so a timeout or Ctrl-C kills the whole
    # tree: `uv run` starts the agent as a child, and killing only `uv` could leave
    # the agent sending requests to the next run's server (round 3, issue #44).
    proc = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env=env, start_new_session=True,
                            stdout=stream or subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        out, _ = proc.communicate(timeout=timeout)
        res = subprocess.CompletedProcess(proc.args, proc.returncode, out, None)
    except BaseException:  # TimeoutExpired, KeyboardInterrupt, anything: no orphans
        kill_group(proc)
        raise
    finally:
        if stream:
            stream.close()
    if check and res.returncode != 0:
        tail = "" if log else "\n" + (res.stdout or "")[-3000:]
        raise SystemExit(f"command failed ({res.returncode}): {cmd[0]} ... see {log or 'output'}{tail}")
    return res


def kill_group(proc, grace=5):
    """SIGTERM the process group, then SIGKILL what is left after `grace` seconds; reap."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            break
        try:
            proc.wait(timeout=grace)
            if sig == signal.SIGTERM:
                # leader is gone; children may linger in the group, so kill the rest too
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
            break
        except subprocess.TimeoutExpired:
            continue
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        pass


def out_of(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60,
                              check=False).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def snapshot():
    try:
        import sysinfo
        snap = sysinfo.snapshot()
        return {"at": now(), "snap": snap, "warnings": sysinfo.warnings(snap)}
    except Exception as exc:  # recorded, never fatal
        return {"at": now(), "error": f"{type(exc).__name__}: {exc}"}


def aob_env(traj_dir=None):
    env = os.environ.copy()
    env.update({
        "COUCHDB_URL": "http://localhost:5984",
        "COUCHDB_USERNAME": "admin",
        "COUCHDB_PASSWORD": "password",
        "TOKENROUTER_BASE_URL": f"{BASE}/v1",
        "TOKENROUTER_API_KEY": "local-mlx",
    })
    if traj_dir:
        env["AGENT_TRAJECTORY_DIR"] = str(traj_dir)
    return env


def model_entry(model_id, ckpt_tag):
    import registry
    m = registry.get_model(model_id)
    return m, m.checkpoints[ckpt_tag]


def http_get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read().decode()[:2000]
    except (urllib.error.URLError, OSError):
        return None


def wait_http(url, seconds, what):
    t0 = time.time()
    while time.time() - t0 < seconds:
        if http_get(url) is not None:
            return
        time.sleep(2)
    raise SystemExit(f"{what} did not answer at {url} within {seconds}s")


# ---------------------------------------------------------------- setup

def stage_setup(args):
    if platform.system() != "Darwin":
        raise SystemExit("run this on the Mac (see aob/PROTOCOL.md)")
    log = LOGS / "setup.txt"
    for tool in ("git", "uv", "docker"):
        if not shutil.which(tool):
            raise SystemExit(f"missing {tool}: install it first (brew install uv; Docker comes with OrbStack)")
    if not AOB.exists():
        run(["git", "clone", CONFIG["aob_repo"], AOB], log=log)
    run(["git", "-C", AOB, "fetch", "origin"], log=log)
    run(["git", "-C", AOB, "checkout", "--detach", CONFIG["aob_commit"]], log=log)
    # AOB pins litellm 1.94.0, which builds from source here and needs a Rust
    # toolchain. Select stable for this process only; the global rustup default is untouched.
    run(["uv", "sync"], cwd=AOB, env={**os.environ, "RUSTUP_TOOLCHAIN": "stable"}, log=log)
    run(["docker", "compose", "-f", "src/couchdb/docker-compose.yaml", "up", "-d"], cwd=AOB, log=log)
    wait_http("http://localhost:5984/", 300, "CouchDB")
    if not VENV_PY.exists():
        run(["uv", "venv", ".venv-mlxlm", "--python", "3.12"], cwd=ROOT, log=log)
    run(["uv", "pip", "install", "--python", VENV_PY, "mlx-lm==0.32.2", "mlx==0.32.4",
         "huggingface_hub", "matplotlib"], cwd=ROOT, log=log)
    for m in CONFIG["models"]:
        run([VENV_PY, "run_bench.py", "--model", m["id"], "--phase", "fetch", "--tiers", "4bit"],
            cwd=ROOT, log=log)
    write_json(OUT / "setup.json", {
        "at": now(),
        "aob_head": out_of(["git", "-C", str(AOB), "rev-parse", "HEAD"]),
        "repo_head": out_of(["git", "-C", str(ROOT), "rev-parse", "HEAD"]),
        "macos": out_of(["sw_vers", "-productVersion"]),
        "chip": out_of(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "ram_bytes": out_of(["sysctl", "-n", "hw.memsize"]),
        "uv": out_of(["uv", "--version"]),
        "aob_build_note": "litellm built from source with RUSTUP_TOOLCHAIN=stable",
        "docker": out_of(["docker", "version", "--format", "{{.Server.Version}}"]),
        "mlx_versions": out_of([str(VENV_PY), "-c",
                                "import mlx.core as m, mlx_lm; print(m.__version__, mlx_lm.__version__)"]),
        "couchdb": http_get("http://localhost:5984/"),
    })
    say("setup done")


# ---------------------------------------------------------------- server

class Server:
    def __init__(self, model_id, ckpt_tag, log):
        self.model, self.ckpt = model_entry(model_id, ckpt_tag)
        self.path = str(self.ckpt.local_path)
        self.log = log
        self.proc = None
        self.fh = None
        self.flags = {}

    @staticmethod
    def help_text():
        return out_of([str(VENV_PY), "-m", "mlx_lm.server", "--help"]) or ""

    def start(self):
        if not self.ckpt.available:
            raise SystemExit(f"{self.model.id}: weights missing at {self.path}; run setup")
        helptext = self.help_text()
        cmd = [str(VENV_PY), "-m", "mlx_lm.server", "--model", self.path,
               "--host", "127.0.0.1", "--port", str(PORT),
               # round 2: one cached sequence; uncapped, MiniCPM5 hit Metal OOM in round 1
               "--prompt-cache-size", "1"]
        self.flags["prompt_cache_size"] = 1
        kwargs = dict(self.model.template_kwargs or {})
        if kwargs and "--chat-template-args" in helptext:
            cmd += ["--chat-template-args", json.dumps(kwargs)]
            self.flags["chat_template_args"] = kwargs
        else:
            self.flags["chat_template_args"] = None if not kwargs else "unsupported by server"
        if "--max-tokens" in helptext:
            cmd += ["--max-tokens", str(CONFIG["server_max_tokens"])]
            self.flags["max_tokens"] = CONFIG["server_max_tokens"]
        else:
            self.flags["max_tokens"] = "server default"
        self.flags["cmd"] = cmd
        # A leftover server on the port would pass the readiness check below in place
        # of this one (and the new one would then fail to bind), so refuse to start.
        if http_get(f"{BASE}/v1/models") is not None:
            raise SystemExit(f"port {PORT} already answers; stop the leftover server first")
        say(f"starting server: {self.model.id} {self.ckpt.tag}")
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.log, "a")
        self.proc = subprocess.Popen(cmd, stdout=self.fh, stderr=subprocess.STDOUT, cwd=str(ROOT))
        t0 = time.time()
        while time.time() - t0 < 300:
            if self.proc.poll() is not None:
                raise SystemExit(f"server exited early ({self.proc.returncode}); see {self.log}")
            if http_get(f"{BASE}/v1/models") is not None:
                self.flags["ready_s"] = round(time.time() - t0, 1)
                return self
            time.sleep(2)
        self.stop()
        raise SystemExit(f"server not ready in 300s; see {self.log}")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self.fh:
            self.fh.close()
            self.fh = None
        time.sleep(3)


def tool_probe(model_path):
    body = {
        "model": model_path,
        "messages": [{"role": "user", "content": "What time is it? Use the get_time tool."}],
        "tools": [{"type": "function", "function": {
            "name": "get_time", "description": "Return the current time.",
            "parameters": {"type": "object", "properties": {}, "required": []}}}],
        "temperature": 0, "max_tokens": 1024,
    }
    req = urllib.request.Request(f"{BASE}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            resp = json.loads(r.read().decode())
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    msg = (resp.get("choices") or [{}])[0].get("message") or {}
    calls = msg.get("tool_calls") or []
    return {"ok": bool(calls), "tool_calls": calls, "content": (msg.get("content") or "")[:1500]}


# ---------------------------------------------------------------- one run

def question(sid):
    return (AOB / "src/couchdb/scenarios_data" / f"scenario_{sid}" / "question.txt").read_text().strip()


def load_scenario(sid, log):
    env = aob_env()
    run(["uv", "run", "python", "src/couchdb/init_data.py", "--reset-only"], cwd=AOB, env=env, log=log)
    run(["uv", "run", "python", "src/couchdb/init_data.py", sid], cwd=AOB, env=env, log=log)


def recorded(folder, run_id):
    rec_path = folder / "runs" / f"{run_id}.json"
    return rec_path.exists() and json.loads(rec_path.read_text()).get("status") in ("done", "timeout", "error")


def one_run(folder, agent, sid, server):
    run_id = f"{agent}_{sid}"
    rec_path = folder / "runs" / f"{run_id}.json"
    if recorded(folder, run_id):
        say(f"skip {folder.parent.name}/{folder.name}/{run_id} (recorded)")
        return
    traj_dir = folder / "trajectories"
    log = LOGS / f"{folder.parent.name}-{folder.name}-{run_id}.txt"
    load_scenario(sid, log)
    model_arg = f"tokenrouter/{server.path}"
    if agent == "stirrup_no_code":
        cmd = ["uv", "run", "stirrup-agent", "--no-code", "--model-id", model_arg,
               "--temperature", str(CONFIG["temperature"])]
    elif agent == "direct_llm":
        cmd = ["uv", "run", "direct-llm-agent", "--model-id", model_arg]
    else:
        raise ValueError(agent)
    cmd += ["--scenario-id", sid, "--run-id", run_id, question(sid)]
    rec = {"run_id": run_id, "agent": agent, "scenario": sid, "model": server.model.id,
           "checkpoint": server.ckpt.tag, "session": folder.name, "cmd": cmd[:-1] + ["<question>"],
           "server": server.flags, "before": snapshot(), "started": now()}
    t0 = time.time()
    try:
        res = run(cmd, cwd=AOB, env=aob_env(traj_dir), log=log,
                  timeout=CONFIG["run_timeout_s"], check=False)
        rec["exit"] = res.returncode
        rec["status"] = "done" if res.returncode == 0 else "error"
    except subprocess.TimeoutExpired:
        rec["status"] = "timeout"
    rec["wall_s"] = round(time.time() - t0, 1)
    rec["after"] = snapshot()
    rec["ended"] = now()
    traj = traj_dir / f"{run_id}.json"
    rec["trajectory"] = str(traj.relative_to(ROOT)) if traj.exists() else None
    write_json(rec_path, rec)
    say(f"{folder.parent.name}/{folder.name}/{run_id}: {rec['status']} in {rec['wall_s']}s")


# ---------------------------------------------------------------- stages

def schedule():
    """Pre-registered order: models alternate, scenarios rotate, agents alternate."""
    models = [m["id"] for m in CONFIG["models"]]
    plan = []
    for s in range(CONFIG["sessions"]):
        m_order = models if s % 2 == 0 else list(reversed(models))
        k = s % len(CONFIG["scenarios"])
        sc = CONFIG["scenarios"][k:] + CONFIG["scenarios"][:k]
        ag = CONFIG["agents"] if s % 2 == 0 else list(reversed(CONFIG["agents"]))
        plan.append({"session": f"s{s + 1}", "models": m_order, "scenarios": sc, "agents": ag})
    return plan


def ckpt_of(model_id):
    for m in CONFIG["models"]:
        if m["id"] == model_id:
            return m["checkpoint"]
    raise KeyError(model_id)


def stage_smoke(args):
    wait_http("http://localhost:5984/", 60, "CouchDB")
    ids = [args.model] if args.model else [m["id"] for m in CONFIG["models"]]
    results = {}
    for mid in ids:
        srv = Server(mid, ckpt_of(mid), LOGS / f"smoke-server-{mid}.txt")
        results[mid] = {"server_help": Server.help_text()[:4000]}
        try:
            srv.start()
            results[mid]["server"] = srv.flags
            results[mid]["tool_probe"] = tool_probe(srv.path)
            one_run(OUT / "smoke" / mid, "stirrup_no_code", "1", srv)
        except SystemExit as exc:
            results[mid]["error"] = str(exc)
        finally:
            srv.stop()
        write_json(OUT / "smoke.json", {"at": now(), "results": results})
    say("smoke done; read results/aob-pilot/smoke.json")


def iot_gate():
    """Load scenario 3 and call iot asset_detail through the agent's MCP launch path;
    save the result and abort the round if it fails (see aob/PROTOCOL.md, round 2)."""
    log = LOGS / "iot-gate.txt"
    load_scenario("3", log)
    res = run(["uv", "run", "python", ROOT / "aob" / "iot_gate.py"], cwd=AOB, env=aob_env(),
              timeout=300, check=False)
    lines = (res.stdout or "").strip().splitlines()
    try:
        doc = json.loads(lines[-1])
    except (IndexError, ValueError):
        doc = {"ok": False, "raw": (res.stdout or "")[-3000:]}
    doc.update({"at": now(), "exit": res.returncode})
    path = OUT / "iot_gate.json"
    if path.exists():
        path = OUT / f"iot_gate-{time.time_ns()}.json"
    write_json(path, doc)
    if res.returncode != 0 or not doc.get("ok"):
        raise SystemExit(f"iot gate failed; see {path}")
    say("iot gate passed")


def check_resume(plan, per_run):
    """Validate the entire round before touching the database or starting a server."""
    path = OUT / "schedule.json"
    if path.exists() and json.loads(path.read_text()) != plan:
        raise SystemExit(f"schedule changed since {path}")
    for block in plan:
        for mid in block["models"]:
            folder = OUT / mid / block["session"]
            for sid, agent in run_order(block):
                run_id = f"{agent}_{sid}"
                record = folder / "runs" / f"{run_id}.json"
                if recorded(folder, run_id):
                    server = json.loads(record.read_text())["server"]
                    if server.get("server_per_run", False) != per_run:
                        raise SystemExit(f"server mode differs from {record}")
                    continue
                log = LOGS / f"{mid}-{folder.name}-{run_id}.txt"
                server_log = LOGS / f"{mid}-{folder.name}-{run_id}-server.txt"
                trajectory = folder / "trajectories" / record.name
                if any(p.exists() for p in (record, log, server_log, trajectory)):
                    raise SystemExit(f"inspect interrupted run before continuing: {folder}/{run_id}")


def stage_sessions(args):
    plan = schedule()
    per_run = getattr(args, "server_per_run", False)
    check_resume(plan, per_run)
    wait_http("http://localhost:5984/", 60, "CouchDB")
    iot_gate()
    if not (OUT / "schedule.json").exists():
        write_json(OUT / "schedule.json", plan)
    for block in plan:
        if args.session and block["session"] != args.session:
            continue
        for mid in block["models"]:
            if getattr(args, "model", None) and mid != args.model:
                continue
            folder = OUT / mid / block["session"]
            if per_run:
                for sid, agent in run_order(block):
                    run_id = f"{agent}_{sid}"
                    if recorded(folder, run_id):
                        say(f"skip {mid}/{block['session']}/{run_id} (recorded)")
                        continue
                    srv = Server(mid, ckpt_of(mid), LOGS / f"{mid}-{block['session']}-{run_id}-server.txt")
                    srv.flags["server_per_run"] = True
                    try:
                        srv.start()
                        one_run(folder, agent, sid, srv)
                    finally:
                        srv.stop()
                continue
            srv = Server(mid, ckpt_of(mid), LOGS / f"{mid}-{block['session']}-server.txt")
            try:
                srv.start()
                for sid, agent in run_order(block):
                    one_run(folder, agent, sid, srv)
            finally:
                srv.stop()
    say("sessions done")


def run_order(block):
    """(scenario, agent) pairs in the pre-registered order of one session block."""
    return [(sid, agent) for sid in block["scenarios"] for agent in block["agents"]]


def stage_score(args):
    scen = AOB / "src/couchdb/scenarios_data"
    for traj in sorted(OUT.glob("*/s*/trajectories")):
        reports = traj.parent / "reports"
        run(["uv", "run", "evaluate", "--trajectories", traj, "--scenarios", scen,
             "--scorer-default", "static_json", "--reports-dir", reports],
            cwd=AOB, env=aob_env(), log=LOGS / "score.txt")
    run([sys.executable, ROOT / "aob" / "analyze.py", OUT], cwd=ROOT, log=LOGS / "score.txt")
    say(f"score done; read {OUT / 'summary.md'}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("setup", "smoke", "sessions", "score", "plan"))
    ap.add_argument("--model", help="smoke or sessions: one model id only")
    ap.add_argument("--session", help="sessions: one session only, e.g. s1")
    ap.add_argument("--out", help=f"output directory (default {CONFIG['out']})")
    ap.add_argument("--server-per-run", action="store_true",
                    help="sessions: fresh mlx_lm.server per run (round 3); requires --out")
    args = ap.parse_args(argv)
    if args.model and args.model not in [m["id"] for m in CONFIG["models"]]:
        ap.error(f"unknown --model {args.model}; one of {[m['id'] for m in CONFIG['models']]}")
    if args.server_per_run and (args.stage != "sessions" or not args.out):
        ap.error("--server-per-run is for the sessions stage and needs --out (a new round folder)")
    if args.out and args.stage == "sessions" and args.server_per_run and \
            (ROOT / args.out).resolve().name in ("aob-pilot", "aob-pilot-r2"):
        ap.error(f"{args.out} is an earlier round; use a new folder such as results/aob-pilot-r3")
    if args.out:
        global OUT, LOGS
        OUT = ROOT / args.out
        LOGS = OUT / "logs"
    if args.stage == "plan":
        print(json.dumps(schedule(), indent=2))
        return
    {"setup": stage_setup, "smoke": stage_smoke, "sessions": stage_sessions,
     "score": stage_score}[args.stage](args)


if __name__ == "__main__":
    main()
