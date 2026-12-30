"""Keep the newest complete turns without splitting atomic tool blocks."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "TurnSlicePlanner"
TAGLINE = "Keep the newest complete turns without splitting atomic tool blocks."


def _closed_suffixes(turns, earliest):
    """A cut is valid if every retained dependency is on its retained side."""
    required = len(turns)
    cuts = [required]
    for index in range(len(turns) - 1, -1, -1):
        required = min(required, earliest[index])
        if required >= index:
            cuts.append(index)
    return cuts


def analyze(data, base_dir):
    budget = integer(data["budget"], 0, 10**9)
    ids = set()

    def total(rr):
        n = 0
        if not rr:
            raise ValueError("empty required block")
        for r in rr:
            k = r["id"]
            if not isinstance(k, str) or not k or k in ids:
                raise ValueError("duplicate or invalid message ID")
            ids.add(k)
            n += integer(r["tokens"], 0, 10**9)
        return n

    prefix = rows(data, "prefix")
    fixed = total(prefix) if prefix else 0
    turns = []
    turn_ids = {}
    earliest = []
    dependencies = False
    for r in rows(data, "turns"):
        k = r["id"]
        p = r.get("pinned", False)
        if not isinstance(k, str) or not k or k in turn_ids or not isinstance(p, bool):
            raise ValueError("invalid turn")
        depends = r.get("depends_on", [])
        if (
            not isinstance(depends, list)
            or any(not isinstance(d, str) or d not in turn_ids for d in depends)
            or len(set(depends)) != len(depends)
        ):
            raise ValueError(f"{k}: depends_on must name distinct earlier turns")
        dependencies |= "depends_on" in r
        earliest.append(min((turn_ids[d] for d in depends), default=len(turns)))
        turn_ids[k] = len(turns)
        turns.append((k, total(rows(r, "messages")), p))
    available = budget - fixed
    used = fixed
    cut = len(turns)
    if available >= 0:
        for i in range(len(turns) - 1, -1, -1):
            n = turns[i][1]
            if used + n > budget:
                break
            used += n
            cut = i
    naive_cut = cut
    cuts = _closed_suffixes(turns, earliest)
    cut = min(index for index in cuts if index >= naive_cut)
    used -= sum(n for _, n, _ in turns[naive_cut:cut])
    lost = [k for k, _, p in turns[:cut] if p]
    # A pinned turn must be retained with the entire newer suffix. Calculate
    # the minimum budget that makes the existing policy feasible, not just
    # the size of the discarded pinned message itself.
    earliest_pinned = next((i for i, (_, _, p) in enumerate(turns) if p), len(turns))
    required_cut = max(index for index in cuts if index <= earliest_pinned)
    minimum_budget = fixed + sum(n for _, n, _ in turns[required_cut:])
    ok = fixed <= budget and not lost
    result = report(
        ok,
        {
            "budget": budget,
            "prefix_tokens": fixed,
            "used_tokens": used,
            "retained_turns": len(turns) - cut,
            "dropped_turns": cut,
        },
        {
            "retained": [k for k, _, _ in turns[cut:]],
            "dropped": [k for k, _, _ in turns[:cut]],
            "retained_message_ids": [r["id"] for r in prefix]
            + [m["id"] for turn in data["turns"][cut:] for m in turn["messages"]],
            "lost_pinned": lost,
            "prefix_overflow": max(0, fixed - budget),
            "minimum_feasible_budget": minimum_budget,
            "additional_tokens_needed": max(0, minimum_budget - budget),
            "feasible": ok,
        },
    )
    if dependencies:
        lost_dependents = [key for key, _, _ in turns[naive_cut:cut]]
        result["summary"]["dependency_drops"] = len(lost_dependents)
        result["details"]["dependency_drops"] = lost_dependents
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
