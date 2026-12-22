"""Checked IoT file handoff for a single site, asset and measurement.

The synthetic upper-limit rule and the upstream TSFM recipe are separate paths.
Paths here are chosen by the trusted runner, never by model arguments.
"""
import argparse
import asyncio
import csv
import hashlib
import importlib.metadata
import io
import json
import math
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _number(value):
    _check(type(value) in (int, float) and math.isfinite(value), "invalid measurement")
    return float(value)


def history_adapter(records, *, site, asset, sensor, page_size=1000):
    """Fixture version of iot.history. Project after paging, retaining missing rows."""
    _check(type(page_size) is int and 1 <= page_size <= 1000, "invalid page size")
    rows = sorted((r for r in records if r.get("site", site) == site and r["asset_id"] == asset),
                  key=lambda r: datetime.fromisoformat(r["timestamp"]))

    def history(*, site_name, asset_id, sensors, cursor=None):
        _check((site_name, asset_id, sensors) == (site, asset, [sensor]), "wrong query")
        offset = 0 if cursor is None else int(cursor)
        _check(offset >= 0 and offset % page_size == 0 and offset < len(rows), "unknown page")
        page = [{k: r[k] for k in ("asset_id", "timestamp", sensor) if k in r}
                for r in rows[offset:offset + page_size]]
        end = offset + len(page)
        return dict(site_name=site, asset_id=asset, observations=page, returned=len(page),
                    has_more=end < len(rows), next_cursor=str(end) if end < len(rows) else None)
    return history


def _encode(site, asset, sensor, pairs):
    _check(sensor not in {"site", "asset_id", "timestamp"}, "reserved measurement name")
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["site", "asset_id", "timestamp", sensor])
    writer.writerows((site, asset, t, _number(x)) for t, x in pairs)
    return stream.getvalue().encode()


def source_digest(records, *, site, asset, sensor):
    """Trusted fixture projection independent of the page reader, for complete-data checks."""
    pairs = sorted(((r["timestamp"], r[sensor]) for r in records
                    if r.get("site", site) == site and r["asset_id"] == asset and r.get(sensor) is not None),
                   key=lambda pair: datetime.fromisoformat(pair[0]))
    return hashlib.sha256(_encode(site, asset, sensor, pairs)).hexdigest()


def materialize(history, *, site, asset, sensor, directory, expected_digest):
    """Traverse all cursors, fail closed on partial evidence, write a fresh CSV."""
    query = dict(site_name=site, asset_id=asset, sensors=[sensor])
    seen = set()
    pairs = []
    previous = None
    while True:
        page = history(**query)
        _check(isinstance(page, dict) and not page.get("error")
               and (page.get("site_name"), page.get("asset_id")) == (site, asset),
               "failed or mismatched history query")
        rows = page.get("observations")
        _check(isinstance(rows, list) and 0 < len(rows) <= 1000
               and type(page.get("returned")) is int and page["returned"] == len(rows),
               "invalid history page size")
        for r in rows:
            _check(r.get("asset_id") == asset and r.keys() <= {"timestamp", "asset_id", sensor},
                   "mismatched history row")
            stamp = datetime.fromisoformat(r["timestamp"])
            _check(previous is None or stamp > previous, "duplicate or out-of-order timestamp")
            previous = stamp
            if r.get(sensor) is not None:
                pairs.append((r["timestamp"], r[sensor]))
        cursor = page.get("next_cursor")
        if page.get("has_more") is False:
            _check(cursor is None, "unexpected continuation")
            break
        _check(page.get("has_more") is True and isinstance(cursor, str)
               and cursor and cursor not in seen, "missing or repeated cursor")
        seen.add(cursor)
        query["cursor"] = cursor
    _check(pairs, "no numeric observations")
    data = _encode(site, asset, sensor, pairs)
    digest = hashlib.sha256(data).hexdigest()
    _check(digest == expected_digest, "history differs from source projection")
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "series.csv"
    with path.open("xb") as stream:
        stream.write(data)
    return dict(site=site, asset=asset, sensor=sensor, dataset_path=str(path), sha256=digest,
                pages=len(seen) + 1, observations=len(pairs), start=pairs[0][0], end=pairs[-1][0])


def _read(series):
    data = Path(series["dataset_path"]).read_bytes()
    _check(hashlib.sha256(data).hexdigest() == series["sha256"], "series digest mismatch")
    reader = csv.reader(io.StringIO(data.decode()))
    _check(next(reader) == ["site", "asset_id", "timestamp", series["sensor"]], "wrong sensor")
    rows = list(reader)
    _check(all(r[:2] == [series["site"], series["asset"]] for r in rows)
           and len(rows) == series["observations"] and rows[0][2] == series["start"]
           and rows[-1][2] == series["end"], "wrong series metadata")
    return [float(r[3]) for r in rows]


def _summary(labels, n):
    _check(isinstance(labels, list) and len(labels) == n
           and all(type(v) is int and v in (0, 1) for v in labels), "invalid dense labels")
    return dict(n_observations=n, n_anomalies=sum(labels), anomalies_found=any(labels),
                labels_sha256=hashlib.sha256(bytes(labels)).hexdigest())


def detect(series, *, threshold):
    """Synthetic engineering rule. One flag per value strictly above the limit."""
    limit = _number(threshold)
    labels = [int(x > limit) for x in _read(series)]
    return dict(_summary(labels, series["observations"]), detector="upper_limit", threshold=limit)


CURRENT = "bcf7bbd951dcf45ceb93e49696c0d69561932ed0"
HISTORICAL = "7f1c092f533c23bab6dc60cfefc2681ae70534cd"
TARGET = dict(site="MAIN", asset="Chiller 6", sensor="Chiller 6 Condenser Water Flow")
# The inline anomaly example in bcf7bbd recipe_template. No downloaded model weights.
RECIPE = {"task": "tsfm_anomaly_detection",
          "estimator": {"sktime_class": "sktime.detection.lof.SubLOF",
                        "params": {"window_size": 24, "n_neighbors": 5, "novelty": True}}}


def _call(server, name, **kwargs):
    """Invoke the upstream FastMCP tool surface using its in-process test convention."""
    content, _ = asyncio.run(server.call_tool(name, kwargs))
    data = json.loads(content[0].text)
    if set(data) == {"result"}:
        data = data["result"]
    _check(not data.get("error"), f"{name} failed: {data.get('error')}")
    return data


def _tsfm(series, server):
    result = _call(server, "run_recipe", dataset_path=series["dataset_path"],
                   timestamp_column="timestamp", target_columns=[series["sensor"]],
                   recipe=RECIPE, asset_id=series["asset"])
    details = result["results"]
    _check(result["status"] == "success" and details["task"] == RECIPE["task"]
           and result["run_id"] == details["run_id"], "wrong TSFM response")
    summary = _summary(details["labels"], series["observations"])
    for key in ("n_anomalies", "n_observations"):
        _check(result[key] == details[key] == summary[key], f"inconsistent {key}")
    output = Path(result["results_file"].removeprefix("file://")).resolve()
    _check(output.parent == Path(series["dataset_path"]).parent, "unexpected labels path")
    saved = json.loads(output.read_text())
    _check(_summary(saved["anomaly_label"], series["observations"]) == summary
           and saved["n_anomalies"] == summary["n_anomalies"], "inconsistent labels file")
    return dict(summary, detector="TSFM", recipe=RECIPE, run_id=result["run_id"],
                results_file=output.name)


class _FixtureDB:
    """Only the CouchDB queries used by bcf7bbd asset_detail and history."""
    def __init__(self, rows):
        self.rows = rows

    def check(self):
        return True

    def find(self, selector, *, fields=None, limit, bookmark="0", sort=None):
        rows = self.rows
        for key, value in selector.items():
            if isinstance(value, dict):
                _check(value in ({"$exists": True}, {"$exists": True, "$ne": None}),
                       "unsupported fixture selector")
                rows = [r for r in rows if r.get(key) is not None]
            else:
                rows = [r for r in rows if r.get(key) == value]
        if sort:
            _check(sort == [{"asset_id": "asc"}, {"timestamp": "asc"}], "unexpected sort")
            rows = sorted(rows, key=lambda x: (x["asset_id"], x["timestamp"]))
        end = int(bookmark) + limit
        page = rows[int(bookmark):end]
        if fields:
            page = [{k: r[k] for k in fields if k in r} for r in page]
        return dict(docs=page, bookmark=str(end))


def preflight(checkout, directory, mode):
    """Run in a fresh process. Reader and live modes import the given checkout."""
    checkout = Path(checkout).resolve()
    directory = Path(directory).resolve()
    git = ["git", "-C", str(checkout)]
    rev = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    _check(rev in (CURRENT, HISTORICAL) and not subprocess.check_output(
        git + ["status", "--porcelain", "--", "src"]), "expected a clean pinned checkout")
    _check(mode in ("fixture", "reader") or (mode in ("recipe", "live") and rev == CURRENT),
           "live mode requires bcf7bbd")
    root = checkout / "src/couchdb/scenarios_data"
    manifest = json.loads((root / "scenario_3/manifest.json").read_text())
    assets = json.loads((root / manifest["asset"]).read_text())
    matches = [a for a in assets if a["assetnum"] == TARGET["asset"]]
    _check(len(matches) == 1 and matches[0]["siteid"] == TARGET["site"]
           and TARGET["sensor"] in matches[0]["sensors"], "ambiguous or missing registry entry")
    records = [r for f in manifest["iot"] for r in json.loads((root / f).read_text())]
    digest = source_digest(records, **TARGET)
    history = history_adapter(records, **TARGET)
    directory.mkdir(parents=True, exist_ok=False)
    if mode != "fixture":
        sys.path.insert(0, str(checkout / "src"))
        os.environ.update(TSFM_WORKDIR=str(directory), TSFM_DATA_ROOTS=str(directory),
                          TSFM_STORE="memory")
        from servers.tsfm.io import refs

        _check(Path(refs.__file__).resolve().is_relative_to(checkout), "unexpected TSFM import")
    if mode in ("recipe", "live"):
        if mode == "live":
            from dotenv import load_dotenv

            load_dotenv(checkout / ".env")
            from servers.iot.main import mcp as iot
        else:
            from unittest.mock import patch

            # Patch only the database boundary during the upstream module import.
            with patch("couchdb3.Database", side_effect=[_FixtureDB(records), _FixtureDB(assets)]):
                from servers.iot.main import mcp as iot

        asset = _call(iot, "asset_detail", site_name=TARGET["site"], asset_id=TARGET["asset"])
        _check((asset["asset_id"], asset["site_name"]) == (TARGET["asset"], TARGET["site"]),
               "wrong materialized asset")

        def history(**kwargs):
            return _call(iot, "history", **kwargs)

    series = materialize(history, **TARGET, directory=directory, expected_digest=digest)
    if mode != "fixture":
        loaded = refs.load_series(series["dataset_path"], time_col="timestamp",
                                  channels=[series["sensor"]])
        _check(len(loaded) == series["observations"] and all(
            math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-12)
            for x, y in zip(loaded, _read(series), strict=True)), "TSFM reader mismatch")
    if mode in ("recipe", "live"):
        from servers.tsfm.main import mcp as tsfm

        result = _tsfm(series, tsfm)
    else:
        result = detect(series, threshold=6200)
    series.pop("dataset_path")
    report = dict(revision=rev, mode=mode, series=series, result=result)
    if mode in ("recipe", "live"):
        report["versions"] = {k: importlib.metadata.version(k) for k in (
            "mcp", "scikit-learn", "sktime", "pandas", "numpy", "couchdb3", "scipy", "scikit-base")}
        report["versions"]["python"] = sys.version.split()[0]
    (directory / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mode", choices=["fixture", "reader", "recipe", "live"], default="fixture")
    print(json.dumps(preflight(**vars(parser.parse_args())), indent=2))
