#!/usr/bin/env python3
"""Serve the round 2 blind correction-effort sheet on loopback."""

import argparse
import csv
import re
from dataclasses import dataclass
from functools import partial
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_urlsafe
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "results" / "aob-pilot-r2"
NO_TRAJECTORY = "No trajectory was recorded: the run did not complete."
SCORES = ("0", "1", "2", "3")


def block_pattern(name):
    return rf"(?P<{name}_fence>`{{3,}})\n(?P<{name}>.*?)\n(?P={name}_fence)(?=\n|$)"


ITEM_START = re.compile(
    r"#[^\n]*\n\n## Question\n\n" + block_pattern("question")
    + r"\n\n## Ground truth\n\n" + block_pattern("truth") + r"\n\n## Tool calls\n\n",
    re.S,
)
TOOL = re.compile(
    r"### \d+\. `(?P<name>[^`\n]+)`\n\nArguments:\n\n" + block_pattern("args")
    + r"\n\nOutput:\n\n" + block_pattern("output") + r"\n+",
    re.S,
)
FINAL = re.compile(r"## Final answer\n\n" + block_pattern("answer") + r"\n*", re.S)


@dataclass
class ToolCall:
    name: str
    args: str
    output: str

    @property
    def has_error(self):
        return "error" in self.output.lower()

    def render(self):
        preview = " ".join(self.args.split())
        if len(preview) > 85:
            preview = preview[:82] + "…"
        badge = ' <span class="error">Error</span>' if self.has_error else ""
        return (
            f"<details><summary><strong>{escape(self.name)}</strong> "
            f"<code>{escape(preview)}</code>{badge}</summary>"
            f"<pre>\n{escape(self.output)}</pre></details>"
        )


@dataclass
class Item:
    question: str
    truth: str
    answer: str
    calls: list[ToolCall]
    missing: bool


def read_item(path):
    text = path.read_text(encoding="utf-8")
    start = ITEM_START.match(text)
    if start is None:
        raise ValueError(f"Invalid blind item {path.name}")
    pos = start.end()
    missing = text.startswith(NO_TRAJECTORY, pos)
    if missing:
        pos += len(NO_TRAJECTORY)
    elif text.startswith("No tool calls.", pos):
        pos += len("No tool calls.")
    calls = []
    while text.startswith("\n", pos):
        pos += 1
    while call := TOOL.match(text, pos):
        calls.append(ToolCall(call["name"], call["args"], call["output"]))
        pos = call.end()
    final = FINAL.fullmatch(text, pos)
    if final is None:
        raise ValueError(f"Invalid tool calls or final answer in {path.name}")
    return Item(start["question"], start["truth"], final["answer"], calls, missing)


def read_ratings(path):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        if reader.fieldnames is None or {"item", "effort", "note"} - set(reader.fieldnames):
            raise ValueError("Invalid blind sheet header")
        return reader.fieldnames, rows


def save_rating(path, item, score, note):
    if score not in SCORES:
        raise ValueError("Invalid score")
    header, rows = read_ratings(path)
    for row in rows:
        if row["item"] == item:
            row.update(effort=score, note=note)
            break
    else:
        raise ValueError("Unknown item")
    # Replace atomically so a failed save cannot leave a partial CSV.
    temporary = NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", newline="", delete=False)
    pending = Path(temporary.name)
    try:
        with temporary as file:
            writer = csv.DictWriter(file, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def read_scale(path):
    text = path.read_text(encoding="utf-8")
    matches = re.findall(r"^   - ([0-3]): (.+(?:\n     \S[^\n]*)*)$", text, re.M)
    if tuple(score for score, _ in matches) != SCORES:
        raise ValueError("Invalid correction-effort scale in protocol")
    return " ".join(
        f'<li value="{score}">{escape(" ".join(line.split()))}</li>' for score, line in matches
    )


STYLE = """
* { box-sizing: border-box; }
body { margin: 0; background: #f5f7fa; color: #172439; font: 16px/1.5 system-ui, sans-serif; }
main { width: min(94%, 76rem); margin: 2rem auto; }
h1, h2 { margin: 0 0 .65rem; line-height: 1.2; }
h2 { font-size: 1.1rem; }
section { margin-block: 1.25rem; }
.comparison { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .75rem; }
.card, details, form { background: white; border: 1px solid #d5deea; border-radius: .55rem; padding: .8rem 1rem; }
pre { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; font: .9rem/1.5 ui-monospace, monospace; }
.badge, .error { display: inline-block; padding: .1rem .5rem; border-radius: .35rem; font-size: .88rem; }
.badge { background: #e6edf6; }
.error { background: #fbe4e6; color: #8d1d2c; }
.banner { padding: .65rem 1rem; background: #fff1d5; border-radius: .4rem; }
details { margin-block: .35rem; padding-block: .45rem; }
summary { cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
summary code { margin-inline: .35rem; color: #42536b; }
details pre { margin-top: .55rem; padding: .6rem; background: #f5f7fa; }
ol { padding-left: 1.6rem; }
label { display: block; margin-bottom: .3rem; }
textarea { display: block; width: 100%; padding: .45rem; font: inherit; border: 1px solid #9aabc0; border-radius: .3rem; }
button, nav a { display: inline-block; font: inherit; color: #193958; background: #fff; padding: .35rem .85rem;
  border: 1px solid #8da1b9; border-radius: .35rem; text-decoration: none; cursor: pointer; }
button[aria-pressed=true] { color: white; background: #264f77; }
button:disabled, nav [aria-disabled] { opacity: .55; cursor: default; }
nav { display: flex; align-items: center; justify-content: space-between; gap: .6rem; margin-top: .8rem; }
#status { margin-inline-start: .55rem; }
@media (max-width: 700px) { .comparison { grid-template-columns: 1fr; } }
"""

SCRIPT = """
const form = document.querySelector('form');
const status = document.querySelector('#status');
const buttons = [...form.querySelectorAll('button')];
let saving = false;
form.addEventListener('submit', async event => {
  event.preventDefault();
  if (saving || !event.submitter) return;
  const button = event.submitter;
  const data = new URLSearchParams(new FormData(form, button));
  saving = true;
  status.textContent = 'Saving…';
  try {
    const response = await fetch(form.action, {method: 'POST', body: data, headers: {Accept: 'text/plain'}});
    if (!response.ok) throw new Error();
    buttons.forEach(choice => choice.setAttribute('aria-pressed', String(choice === button)));
    document.querySelector('#progress').textContent = await response.text();
    status.textContent = 'Saved';
  } catch {
    status.textContent = 'Could not save. Select the score again to retry.';
  } finally {
    saving = false;
  }
});
document.querySelector('nav').addEventListener('click', event => {
  if (saving) event.preventDefault();
});
document.addEventListener('keydown', event => {
  if (event.repeat || event.isComposing || event.altKey || event.ctrlKey || event.metaKey ||
      event.shiftKey || event.target.closest('input, textarea, select, [contenteditable]')) return;
  const button = buttons.find(choice => choice.value === event.key);
  if (button) {
    event.preventDefault();
    form.requestSubmit(button);
  }
});
"""


def progress(index, rows):
    return f"Item {index + 1} of {len(rows)} · {sum(row['effort'] in SCORES for row in rows)} rated"


def render(item, rows, index, scale, token):
    row = rows[index]
    exact = "Yes" if item.answer.strip() == item.truth.strip() else "No"
    errors = sum(call.has_error for call in item.calls)
    comparison = "".join(
        f'<div class="card"><h2>{label}</h2><pre>\n{escape(value)}</pre></div>'
        for label, value in (("Question", item.question), ("Ground truth", item.truth),
                             ("Final answer", item.answer or "(none)"))
    )
    banner = '<p class="banner">No output: protocol rule scores this 3</p>' if item.missing else ""
    tools = "".join(call.render() for call in item.calls) or "<p>No tool calls.</p>"
    buttons = " ".join(
        f'<button type="submit" name="score" value="{score}" '
        f'aria-pressed="{str(row["effort"] == score).lower()}">{score}</button>'
        for score in SCORES
    )
    back = f'<a href="/?item={index}">Back</a>' if index else '<span aria-disabled="true">Back</span>'
    next_ = (f'<a href="/?item={index + 2}">Next</a>' if index + 1 < len(rows)
             else '<span aria-disabled="true">Next</span>')
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blind rating</title><style>{STYLE}</style>
<main>
<h1>Blind rating</h1>
<section class="comparison" aria-label="Answer comparison">{comparison}</section>
<div><span class="badge">Exact match: {exact}</span>
<span class="badge">Tool outputs containing “error”: {errors}</span></div>
{banner}
<section aria-labelledby="tools-heading"><h2 id="tools-heading">Tool calls</h2>{tools}</section>
<form method="post" action="/?item={index + 1}">
<h2>Correction effort</h2><ol start="0">{scale}</ol>
<input type="hidden" name="token" value="{token}">
<label for="note">Note (optional)</label><textarea id="note" name="note" rows="2">
{escape(row['note'])}</textarea>
<p>{buttons} <span id="status" role="status"></span></p>
</form>
<nav aria-label="Rating items">{back}<span id="progress">{progress(index, rows)}</span>{next_}</nav>
</main><script>{SCRIPT}</script></html>"""


class RatingHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, sheet, items, scale, token, lock, **kwargs):
        self.sheet, self.items, self.scale, self.token, self.lock = sheet, items, scale, token, lock
        super().__init__(*args, **kwargs)

    def send_content(self, content, content_type, status=200):
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def current_item(self):
        path = urlsplit(self.path)
        if path.path != "/" or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            raise ValueError("Unknown route")
        _, rows = read_ratings(self.sheet)
        raw_index = parse_qs(path.query).get("item")
        index = (next((i for i, row in enumerate(rows) if not row["effort"]), 0)
                 if raw_index is None else int(raw_index[0]) - 1)
        if not 0 <= index < len(rows):
            raise ValueError("Unknown item")
        return rows, index

    def do_GET(self):
        try:
            rows, index = self.current_item()
        except ValueError:
            self.send_error(404)
            return
        self.send_content(
            render(self.items[rows[index]["item"]], rows, index, self.scale, self.token), "text/html"
        )

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                raise ValueError("Invalid form")
            fields = parse_qs(self.rfile.read(length).decode(), keep_blank_values=True, max_num_fields=3)
            if fields.get("token") != [self.token]:
                self.send_error(403)
                return
            score, = fields.get("score", [])
            note, = fields.get("note", [])
            with self.lock:
                rows, index = self.current_item()
                save_rating(self.sheet, rows[index]["item"], score, note)
                rows[index]["effort"] = score
        except ValueError:
            self.send_error(400)
            return
        except OSError:
            self.send_error(500, "Could not save rating")
            return
        if self.headers.get("Accept") == "text/plain":
            self.send_content(progress(index, rows), "text/plain")
        else:
            self.send_response(303)
            self.send_header("Location", f"/?item={index + 1}")
            self.end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    options = parser.parse_args()
    sheet = PILOT / "ratings_blind.csv"
    _, rows = read_ratings(sheet)
    items = {row["item"]: read_item(PILOT / "rating_items" / f'{row["item"]}.md') for row in rows}
    scale = read_scale(ROOT / "aob" / "PROTOCOL.md")
    handler = partial(RatingHandler, sheet=sheet, items=items, scale=scale,
                      token=token_urlsafe(24), lock=Lock())
    with ThreadingHTTPServer(("127.0.0.1", options.port), handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
