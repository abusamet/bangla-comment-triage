# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Command-line interface: triage one comment, or a CSV batch."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .core import summarize, to_csv, triage_batch, triage_comment


def _product(path: str | None) -> dict:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bangla-comment-triage",
        description="Triage Bangla/Banglish/English commerce comments into a reply queue.")
    sub = parser.add_subparsers(dest="command", required=True)

    one = sub.add_parser("triage", help="triage a single comment")
    one.add_argument("text")
    one.add_argument("--product", help="JSON file with name/price_bdt/delivery_charge_bdt")

    batch = sub.add_parser("batch", help="triage a CSV (comment,author,created_at)")
    batch.add_argument("csv_file")
    batch.add_argument("--product")
    batch.add_argument("--sla-hours", type=float, default=4.0)
    batch.add_argument("--out", help="write queue CSV here instead of stdout")
    batch.add_argument("--json", action="store_true", help="print JSON + summary")

    args = parser.parse_args(argv)
    try:
        product = _product(getattr(args, "product", None))
        if args.command == "triage":
            print(json.dumps(triage_comment(args.text, product).to_dict(),
                             ensure_ascii=False, indent=2))
            return 0
        with open(args.csv_file, newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        items = triage_batch(rows, product, sla_hours=args.sla_hours)
        if args.json:
            print(json.dumps({"summary": summarize(items), "queue": items},
                             ensure_ascii=False, indent=2))
        elif args.out:
            Path(args.out).write_text(to_csv(items), encoding="utf-8")
            print(json.dumps(summarize(items), ensure_ascii=False, indent=2))
        else:
            sys.stdout.write(to_csv(items))
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
