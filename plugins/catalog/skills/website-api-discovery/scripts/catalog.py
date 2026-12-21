"""Run a fixed catalog selection. No browser, credentials or model at refresh time."""
import argparse
import csv
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

from sources import (MAX_ROWS, FORMATS, Stop, bounded_read, check, load_pages,
                     parse_json, validate_host, validate_path)


def label(value):
    check(isinstance(value, str) and 1 <= len(value) <= 120
          and value == value.strip() and value[0] not in "=+-@"
          and not any(unicodedata.category(c).startswith("C") for c in value)
          and not re.search(r"[@\\/?#=&]|(?:bearer\s|https?:|password|authorization|"
                            r"cookie|sessionid|secret|api[_-]?key|token)", value, re.I),
          "unsafe_label")
    return value


def identity(value):
    check(type(value) in (int, str), "bad_id")
    return label(str(value))


def amount(value):
    check(type(value) in (int, str) and re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,4})?", str(value)),
          "invalid_price")
    n = Decimal(value)
    check(n > 0, "nonpositive_price")
    return format(n.normalize(), "f")


def validate(spec):
    base = {"host", "paths", "format", "id", "price", "ids", "currency", "unit"}
    check(type(spec) is dict and spec.get("format") in FORMATS, "bad_format")
    extra = {"json": {"rows"}, "xlsx": {"sheet", "header_row", "headers"}, "csv": set()}
    check(set(spec) == base | extra[spec["format"]], "unexpected_recipe_keys")
    validate_host(spec["host"])
    paths = spec["paths"]
    check(type(paths) is list and 1 <= len(paths) <= 10, "bad_pages")
    for path in paths:
        validate_path(path)
    check(len(set(paths)) == len(paths), "duplicate_path")
    check(label(spec["id"]) != label(spec["price"]), "column_collision")
    label(spec["unit"])
    check(re.fullmatch("[A-Z]{3}", spec["currency"]), "bad_currency")
    ids = spec["ids"]
    check(type(ids) is list and 1 <= len(ids) <= 1000, "selection_size")
    check(all(isinstance(i, str) and identity(i) == i for i in ids)
          and len(ids) == len(set(ids)), "duplicate_or_invalid_selection")
    if spec["format"] == "xlsx":
        check(type(spec["sheet"]) is int and 1 <= spec["sheet"] <= 99
              and type(spec["header_row"]) is int and 1 <= spec["header_row"] <= 100,
              "bad_sheet")
        headers = spec["headers"]
        check(type(headers) is dict and set(headers) == {spec["id"], spec["price"]}
              and all(re.fullmatch("[A-Z]{1,3}", k) and label(v) for k, v in headers.items())
              and len(set(headers.values())) == 2, "bad_headers")
    if spec["format"] == "json":
        check(type(spec["rows"]) is list and len(spec["rows"]) <= 6
              and all(label(i) for i in spec["rows"]), "bad_json_path")


def reference(rows, ids):
    check(type(rows) is list, "bad_screen")
    result = {}
    for row in rows:
        check(type(row) is dict and set(row) == {"id", "price"}, "screen_columns")
        key = identity(row["id"])
        check(key not in result, "duplicate_screen_id")
        result[key] = amount(row["price"])
    check(set(result) == set(ids), "screen_selection_mismatch")
    return result


def compare(spec, inputs=None, host=None, screen=None, previous=None, display_decimals=None):
    validate(spec)
    check(display_decimals is None or (screen is not None and
          type(display_decimals) is int and 0 <= display_decimals <= 4), "display_needs_screen")
    watch = set(spec["ids"])
    control = reference(screen, watch) if screen is not None else None
    fingerprint = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    old = None
    if previous is not None:
        check(previous.get("recipe_sha256") == fingerprint and
              previous.get("status") in {"matched", "display_match"}, "incompatible_baseline")
        old = reference(previous["items"], watch)

    found, pages, count = {}, [], 0
    for checksum, rows in load_pages(spec, inputs, host):
        start = count
        for row in rows:
            count += 1
            check(count <= MAX_ROWS, "row_limit")
            check(type(row) is dict and spec["id"] in row and spec["price"] in row,
                  "columns_changed")
            item = row[spec["id"]]
            check(type(item) in (str, int), "invalid_identifier")
            key = str(item)
            if key in watch:
                check(key not in found, "duplicate_selected_id")
                found[key] = amount(row[spec["price"]])
        check(count > start, "empty_page")
        pages.append({"sha256": checksum, "rows": count - start})
    missing = watch.difference(found)
    if missing:
        raise Stop("missing_ids:" + str(len(missing)))
    rounded = []
    if control is not None:
        mismatches = []
        for i, key in enumerate(spec["ids"], 1):
            if control[key] == found[key]:
                continue
            if display_decimals is not None:
                displayed = Decimal(found[key]).quantize(
                    Decimal(1).scaleb(-display_decimals), rounding=ROUND_HALF_UP)
                if displayed == Decimal(control[key]):
                    rounded.append({"id": key, "feed": found[key], "screen": control[key]})
                    continue
            mismatches.append(i)
        if mismatches:
            raise Stop("price_mismatch_at_positions:" + ",".join(map(str, mismatches)))
    return {
        "status": "display_match" if rounded else ("matched" if control is not None else "candidate"),
        "display_decimals_half_up": display_decimals,
        "rounded": rounded,
        "read_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input": "local" if inputs else "https",
        "host": spec["host"], "recipe_sha256": fingerprint, "pages": pages,
        "currency": spec["currency"], "unit": spec["unit"],
        "items": [{"id": key, "price": found[key]} for key in spec["ids"]],
        "changes": None if old is None else [
            {"id": k, "before": old[k], "after": found[k]}
            for k in spec["ids"] if old[k] != found[k]],
    }


def save_new(folder, result):
    # Exclusive create, without replacing any older file. report.json is the completion marker.
    folder.mkdir(mode=0o700, exist_ok=False)
    try:
        with (folder / "items.csv").open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "price", "currency", "unit", "status"])
            for item in result["items"]:
                writer.writerow([item["id"], item["price"], result["currency"],
                                 result["unit"], result["status"]])
        with (folder / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    except OSError:
        raise Stop("write_failed_discard_new_folder") from None


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("recipe", type=Path)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path, action="append", help="local file per path, in order")
    group.add_argument("--allow-host", help="confirm the exact public feed hostname for HTTPS")
    cli.add_argument("--screen", type=Path, help="independent visible ID and price pairs")
    cli.add_argument("--display-decimals", type=int, choices=range(5),
                     help="explicit half-up screen comparison, retains exact feed values")
    cli.add_argument("--previous", type=Path, help="prior matched report for this recipe")
    cli.add_argument("--out", type=Path, help="new folder only, parent must exist")
    args = cli.parse_args(argv)
    try:
        if args.out:
            check(args.out.parent.is_dir() and not args.out.exists() and not args.out.is_symlink(),
                  "choose_new_output_directory")
        spec = parse_json(bounded_read(args.recipe, 256_000))
        screen = parse_json(bounded_read(args.screen, 512_000)) if args.screen else None
        old = parse_json(bounded_read(args.previous, 1_000_000)) if args.previous else None
        check(not args.screen or type(screen) is list, "bad_screen")
        check(not args.previous or type(old) is dict, "incompatible_baseline")
        result = compare(spec, args.input, args.allow_host, screen, old, args.display_decimals)
        if args.out:
            save_new(args.out, result)
        json.dump(result, sys.stdout, ensure_ascii=True)
        print()
        return 0
    except Stop as reason:
        message = str(reason)
    except Exception as error:
        # Never print raw cells, response bodies, request URLs or exception strings.
        message = "input_or_transport_error:" + type(error).__name__
    print(json.dumps({"status": "stopped", "reason": message}), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
