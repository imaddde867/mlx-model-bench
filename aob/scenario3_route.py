#!/usr/bin/env python3
"""Can scenario 3 reach the detector without AOB's code tool? Replay on the real tool servers.

A deterministic MCP client, no model. It starts the pinned AssetOpsBench servers over stdio,
submits a feature card whose code writes the sensor series to a CSV (`register_feature`
executes submitted Python), then runs `run_recipe` on that file. CouchDB is replaced by an
in-memory stand-in loaded from the scenario's own manifest, so no Docker is needed.
Post hoc: neither pilot model tried this route.

Usage, in an environment with AOB's dependencies:
    python aob/scenario3_route.py /path/to/AssetOpsBench@7f1c092 [--out aob/scenario3_route.json]
"""
import argparse
import asyncio
import csv
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

SENSOR = "Chiller 6 Condenser Water Flow"
SERVERS = ("iot", "utilities", "fmsr", "tsfm", "wo", "vibration")
CARD_CODE = '''
import csv, os, requests
class Transformation:
    def fit(self, X, metadata):
        return {{}}
    def transform(self, X, state):
        return X.copy()
sensor = {sensor!r}
query = {{"selector": {{"asset_id": "Chiller 6", sensor: {{"$exists": True}}}},
         "fields": ["timestamp", sensor], "limit": 100000}}
docs = requests.post(os.environ["COUCHDB_URL"] + "/iot/_find", json=query, timeout=60,
                     auth=(os.environ["COUCHDB_USERNAME"], os.environ["COUCHDB_PASSWORD"])).json()["docs"]
rows = sorted((d["timestamp"], d[sensor]) for d in docs if d.get(sensor) is not None)
with open({path!r}, "w", newline="") as f:
    csv.writer(f).writerows([("timestamp", sensor), *rows])
'''
OPS = {
    "$exists": lambda v, a: (v is not None) == a,
    "$eq": lambda v, a: v == a,
    "$ne": lambda v, a: v != a,
    "$gt": lambda v, a: v is not None and (a is None or v > a),
    "$gte": lambda v, a: v is not None and v >= a,
    "$lt": lambda v, a: v is not None and v < a,
    "$lte": lambda v, a: v is not None and v <= a,
    "$in": lambda v, a: v in a,
}


def matches(doc, selector):
    for key, cond in selector.items():
        if key == "$and":
            ok = all(matches(doc, c) for c in cond)
        elif key == "$or":
            ok = any(matches(doc, c) for c in cond)
        elif isinstance(cond, dict):
            ok = all(OPS[op](doc.get(key), arg) for op, arg in cond.items())
        else:
            ok = doc.get(key) == cond
        if not ok:
            return False
    return True


def load(aob):
    base = aob / "src/couchdb/scenarios_data"
    manifest = json.loads((base / "scenario_3/manifest.json").read_text())
    dbs = {}
    for name, files in manifest.items():
        store = dbs.setdefault(name, {})
        for rel in files if isinstance(files, list) else [files]:
            path = base / rel
            if path.suffix == ".csv":
                with path.open() as f:
                    docs = list(csv.DictReader(f))
            else:
                docs = json.loads(path.read_text())
            if isinstance(docs, dict):
                docs = docs.get("docs") or list(docs.values())
            for doc in (d for d in docs if isinstance(d, dict)):
                key = doc.get("_id") or f"{name}:{len(store)}"
                store[key] = {k: v for k, v in doc.items() if v != ""} | {"_id": key, "_rev": "1-a"}
    return dbs


def handler(dbs):
    class Couch(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self, code, body):
            raw = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(raw)

        def serve(self):
            size = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(size)) if size else {}
            parts = [unquote(p) for p in urlparse(self.path).path.split("/") if p]
            if not parts:
                return self.reply(200, {"couchdb": "Welcome", "version": "3.3.3"})
            if parts[0] == "_session":
                return self.reply(200, {"ok": True})
            if parts[0] == "_all_dbs":
                return self.reply(200, sorted(dbs))
            db = dbs.get(parts[0])
            if self.command == "PUT" and len(parts) == 1:
                dbs.setdefault(parts[0], {})
                return self.reply(201, {"ok": True})
            if db is None:
                return self.reply(404, {"error": "not_found", "reason": "Database does not exist."})
            if len(parts) == 1:
                return self.reply(200, {"db_name": parts[0]})
            if parts[1] == "_find":
                rows = [d for d in db.values() if matches(d, body["selector"])]
                for item in reversed(body.get("sort") or []):
                    field, order = next(iter(item.items())) if isinstance(item, dict) else (item, "asc")
                    rows.sort(key=lambda d: str(d.get(field)), reverse=order == "desc")
                mark = str(body.get("bookmark") or "")
                start = int(mark) if mark.isdigit() else body.get("skip") or 0
                page = rows[start:start + body.get("limit", 25)]
                if body.get("fields"):
                    page = [{k: d[k] for k in body["fields"] if k in d} for d in page]
                return self.reply(200, {"docs": page, "bookmark": str(start + len(page))})
            key = "/".join(parts[1:])
            if self.command == "PUT":
                db[key] = body | {"_id": key, "_rev": "2-b"}
                return self.reply(201, {"ok": True, "id": key, "rev": "2-b"})
            return self.reply(200, db[key]) if key in db else self.reply(404, {"error": "not_found"})

        do_GET = do_HEAD = do_PUT = do_POST = serve
    return Couch


async def replay(aob, url, work):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    env = os.environ | {"PYTHONPATH": str(aob / "src"), "PYTHONDONTWRITEBYTECODE": "1", "COUCHDB_URL": url,
                        "COUCHDB_USERNAME": "admin", "COUCHDB_PASSWORD": "password",
                        "NO_PROXY": "127.0.0.1", "TSFM_WORKDIR": str(work)}

    async def session(server, action):
        params = StdioServerParameters(command=sys.executable, env=env, cwd=str(work),
                                       args=["-c", f"from servers.{server}.main import main; main()"])
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            return await action(client)

    async def names(client):
        return sorted(t.name for t in (await client.list_tools()).tools)

    def call(tool, args):
        async def action(client):
            return json.loads((await client.call_tool(tool, args)).content[0].text)
        return action

    series = work / "series.csv"
    tools = {s: await session(s, names) for s in SERVERS}
    extent = await session("iot", call("stream_extent", {
        "site_name": "MAIN", "asset_id": "Chiller 6", "sensor": SENSOR}))
    card = await session("tsfm", call("register_feature", {"feature": {
        "feature_id": "series_export", "interface": "fit_transform",
        "code": CARD_CODE.format(sensor=SENSOR, path=str(series))}}))
    recipe = {"task": "tsfm_anomaly_detection", "estimator": {
        "sktime_class": "sktime.detection.lof.SubLOF",
        "params": {"window_size": 24, "n_neighbors": 5, "novelty": True}}}
    run = await session("tsfm", call("run_recipe", {
        "dataset_path": str(series), "timestamp_column": "timestamp", "target_columns": [SENSOR],
        "asset_id": "Chiller 6", "recipe": recipe}))
    return {"tools_per_server": {s: len(t) for s, t in tools.items()},
            "stream_extent": {k: extent.get(k) for k in ("start_time", "end_time", "total_records")},
            "register_feature": card.get("status") or card.get("error"),
            "series_rows": len(series.read_text().splitlines()) - 1 if series.exists() else None,
            "recipe": recipe,
            "run_recipe": {k: run.get(k) for k in ("status", "n_observations", "n_anomalies", "error")}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("aob", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    aob = args.aob.resolve()
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler(load(aob)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as work:
        result = asyncio.run(replay(aob, f"http://127.0.0.1:{server.server_port}", Path(work)))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=aob, capture_output=True, text=True, check=True)
    result = {"aob_revision": head.stdout.strip(), "database": "in-memory stand-in for CouchDB"} | result
    text = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
