"""Fixed-case comparisons for a completed industrial schedule, including failures."""
from collections import Counter
from itertools import product
from math import isfinite

ARMS = ("direct", "raw", "repaired")
UNKNOWN = ("timeout", "infrastructure", "interrupted")
STATUSES = ("finished", "invalid", "limit", *UNKNOWN)


def _index(rows):
    """Check balance internally. Caller also checks membership against its frozen plan."""
    grid = {}
    families = {}
    models = set()
    repeats = set()
    for r in rows:
        model, arm, case, family = (r[k] for k in ("model", "arm", "case", "family"))
        repeat, status, elapsed = r["repeat"], r["status"], r["elapsed_s"]
        strict, verified = r["strict"], r["verified"]
        if not all(isinstance(s, str) and s.strip() for s in (model, case, family)):
            raise ValueError("model, case and family must be nonempty strings")
        if type(repeat) is not int or repeat < 1 or arm not in ARMS or status not in STATUSES:
            raise ValueError("invalid repeat, arm or status")
        if elapsed is not None and (type(elapsed) not in (int, float)
                                    or not isfinite(elapsed) or elapsed < 0):
            raise ValueError("invalid elapsed time")
        if type(strict) is not bool or (strict and status != "finished"):
            raise ValueError("strict success requires a finished answer")
        if arm == "direct":
            if verified is not None:
                raise ValueError("direct has no evidence endpoint")
        elif type(verified) is not bool or (verified and not strict):
            raise ValueError("verified success requires strict success")
        key = model, arm, case, repeat
        if key in grid or families.setdefault(case, family) != family:
            raise ValueError("duplicate attempt or inconsistent case family")
        grid[key] = r
        models.add(model)
        repeats.add(repeat)
    if (not grid or max(repeats) != len(repeats)
            or len(grid) != len(models) * len(ARMS) * len(families) * len(repeats)):
        raise ValueError("incomplete schedule")
    return grid, families, sorted(models), sorted(repeats)


def _located(records):
    """Whether every attempt has the asset-and-sensor outcome, so it can be compared."""
    return all(type(r.get("target")) is bool for r in records)


def _arm(records, tool):
    counts = Counter(r["status"] for r in records)
    strict = sum(r["strict"] for r in records)
    observed = [r["elapsed_s"] for r in records if r["elapsed_s"] is not None]
    result = {
        "scheduled": len(records),
        "status": {k: counts[k] for k in STATUSES},
        "strict": strict,
        "strict_per_scheduled": strict / len(records),
        "strict_per_finished": strict / counts["finished"] if counts["finished"] else None,
        "unknown_for_sensitivity": sum(counts[k] for k in UNKNOWN),
        "observed_seconds": sum(observed) if observed else None,
        "durations_recorded": len(observed),
    }
    if _located(records):
        result["target"] = sum(r["target"] for r in records)
    if tool:
        verified = sum(r["verified"] for r in records)
        result.update(verified=verified, verified_per_scheduled=verified / len(records),
                      strict_without_evidence=strict - verified)
    return result


def _paired(raw, repaired, metric):
    """Each arm maps (case, repeat) to the same fixed set of scheduled attempts."""
    by_case = Counter()
    wins = losses = both = neither = comparable = complete_delta = 0
    unknown = Counter()
    for case, rep in raw:
        a, b = raw[case, rep], repaired[case, rep]
        delta = b[metric] - a[metric]
        by_case[case] += delta
        wins += delta > 0
        losses += delta < 0
        both += a[metric] and b[metric]
        neither += not (a[metric] or b[metric])
        for r in (a, b):
            unknown[r["arm"]] += r["status"] in UNKNOWN
        if a["status"] not in UNKNOWN and b["status"] not in UNKNOWN:
            comparable += 1
            complete_delta += delta
    n = len(raw)
    repeats = n // len(by_case)
    total = wins - losses
    omit = [(total - d) / (n - repeats) for d in by_case.values()] if len(by_case) > 1 else []
    return {
        "pairs": n, "both": both, "neither": neither, "repaired_only": wins, "raw_only": losses,
        "delta": total / n,
        "case_deltas": {k: v / repeats for k, v in by_case.items()},
        "leave_one_case_out_range": [min(omit), max(omit)] if omit else None,
        "missingness_bounds": [(total - unknown["raw"]) / n, (total + unknown["repaired"]) / n],
        "complete_pairs": comparable,
        "complete_pair_delta": complete_delta / comparable if comparable else None,
    }


def summarize(rows):
    """Return descriptive repaired-minus-raw fractions for each model and family."""
    grid, families, models, repeats = _index(rows)

    def group(model, cases):
        arms = {arm: {(c, r): grid[model, arm, c, r] for c, r in product(sorted(cases), repeats)}
                for arm in ARMS}
        return {
            "cases": len(cases),
            "arms": {a: _arm(list(values.values()), a != "direct") for a, values in arms.items()},
            "repaired_minus_raw": {metric: _paired(arms["raw"], arms["repaired"], metric)
                                   for metric in ("strict", "verified",
                                                  *(("target",) if _located([*arms["raw"].values(),
                                                                             *arms["repaired"].values()]) else ()))},
        }

    return {
        "repeats": len(repeats),
        "models": {m: {"all": group(m, families),
                       "families": {f: group(m, [c for c in families if families[c] == f])
                                    for f in sorted(set(families.values()))}}
                   for m in models},
    }
