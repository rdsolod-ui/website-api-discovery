"""Compare two local, scoped observation files. Never overwrite an input."""
import argparse
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re

from catalog import amount, identity, label
from sources import Stop, bounded_read, check, parse_json


def delta(before, after):
    a, b = Decimal(amount(before)), Decimal(amount(after))
    diff = b - a
    pct = (diff * 100 / a).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(diff, "f"), format(pct, "f")


def stats(old, current):
    if old is None:
        return [], [], []
    changes = []
    missing = sorted(old.keys() - current.keys())
    added = sorted(current.keys() - old.keys())
    for key in sorted(old.keys() & current.keys()):
        if amount(old[key]) != amount(current[key]):
            diff, pct = delta(old[key], current[key])
            changes.append(dict(item=key, old=old[key], new=current[key], diff=diff, pct=pct))
    return changes, missing, added


def observation(obj):
    fields = {"at", "source", "currency", "unit", "basis", "evidence", "items"}
    check(type(obj) is dict and set(obj) == fields, "fields")
    for field in ("at", "source", "unit", "basis", "currency", "evidence"):
        label(obj[field])
    stamp = datetime.fromisoformat(obj["at"])
    check(stamp.tzinfo is not None, "timezone")
    check(re.fullmatch("[A-Z]{3}", obj["currency"]), "currency")
    check(obj["evidence"] in ("screen", "matched", "display_match"), "evidence")
    items = obj["items"]
    check(isinstance(items, list) and 1 <= len(items) <= 1000, "selection")
    amounts = {}
    for pair in items:
        check(isinstance(pair, dict) and set(pair) == {"id", "price"}, "row")
        key = identity(pair["id"])
        check(key not in amounts, "duplicate_id")
        amounts[key] = amount(pair["price"])
    return stamp, amounts


def compare(before, after):
    start, old = observation(before)
    end, new = observation(after)
    check(start < end, "chronology")
    for field in ("source", "unit", "currency", "basis"):
        check(before[field] == after[field], "different_" + field)
    changes, missing, added = stats(old, new)
    screen = "screen" in (before["evidence"], after["evidence"])
    return dict(source=after["source"], start=before["at"], end=after["at"],
                unit=after["unit"], currency=after["currency"], basis=after["basis"],
                evidence=[before["evidence"], after["evidence"]],
                status="review" if missing or added else "preliminary" if screen else "compared",
                missing=missing, added=added, changes=[] if missing or added else changes,
                compared=0 if missing or added else len(new))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = compare(*(parse_json(bounded_read(p)) for p in (args.previous, args.current)))
        with args.out.open("x", encoding="utf-8") as out:
            json.dump(result, out, ensure_ascii=False, indent=2)
            out.write("\n")
        print(result["status"])
        return 2 if result["status"] == "review" else 0
    except (OSError, ValueError, TypeError, Stop) as exc:
        print("Stopped:", str(exc) if isinstance(exc, Stop) else type(exc).__name__)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
