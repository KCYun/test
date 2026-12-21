from __future__ import annotations

import argparse
import csv
import sys

from . import __version__
from .ledger import (
    add_cash_entry, add_note, add_opportunity, cash_summary, evidence_for,
    get_opportunity, import_rows, init_db, list_opportunities,
)

SCORE_ARGS = ("demand", "gap", "build_cost", "automation", "recurring", "market", "risk")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="self-funding", description="AI Self-Funding opportunity ledger")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="initialize the local database")

    add = sub.add_parser("add", help="add an opportunity")
    for name in ("title", "customer", "problem", "solution"):
        add.add_argument(f"--{name}", required=True)
    add.add_argument("--evidence", default="")
    for name in SCORE_ARGS:
        add.add_argument(f"--{name}", type=int, required=True, choices=range(1, 6))

    sub.add_parser("list", help="list opportunities")
    show = sub.add_parser("show", help="show an opportunity and evidence")
    show.add_argument("id", type=int)

    note = sub.add_parser("note", help="append validation evidence")
    note.add_argument("id", type=int)
    note.add_argument("text")

    for kind in ("revenue", "cost"):
        entry = sub.add_parser(kind, help=f"record collected {kind}" if kind == "revenue" else "record operating cost")
        entry.add_argument("id", type=int)
        entry.add_argument("amount", type=float)
        entry.add_argument("--currency", default="USD")
        entry.add_argument("--note", default="")

    imp = sub.add_parser("import-csv", help="import opportunities from CSV")
    imp.add_argument("file")
    sub.add_parser("report", help="show cash summary and opportunity pipeline")
    return p


def main() -> None:
    args = parser().parse_args()
    try:
        if args.command == "init":
            init_db()
            print("Initialized local SQLite ledger.")
        elif args.command == "add":
            init_db()
            data = {k: getattr(args, k) for k in ("title", "customer", "problem", "solution", *SCORE_ARGS)}
            oid = add_opportunity(data, args.evidence)
            print(f"Added opportunity #{oid}.")
        elif args.command == "list":
            init_db()
            rows = list_opportunities()
            if not rows:
                print("No opportunities yet.")
            for row in rows:
                print(f"#{row['id']:>3}  {row['score']:>5.1f}/100  {row['status']:<12} {row['title']}")
        elif args.command == "show":
            init_db()
            row = get_opportunity(args.id)
            if not row:
                raise ValueError(f"Opportunity {args.id} does not exist")
            for key in row.keys():
                print(f"{key}: {row[key]}")
            print("Evidence:")
            for item in evidence_for(args.id):
                print(f"  - [{item['created_at']}] {item['note']}")
        elif args.command == "note":
            init_db()
            add_note(args.id, args.text)
            print("Evidence note added.")
        elif args.command in {"revenue", "cost"}:
            init_db()
            add_cash_entry(args.id, args.command, args.amount, args.currency, args.note)
            print(f"Recorded {args.command}: {args.amount:.2f} {args.currency.upper()}")
        elif args.command == "import-csv":
            init_db()
            with open(args.file, newline="", encoding="utf-8-sig") as f:
                ids = import_rows(list(csv.DictReader(f)))
            print(f"Imported {len(ids)} opportunities: {', '.join(map(str, ids))}")
        elif args.command == "report":
            init_db()
            rows = list_opportunities()
            print(f"Opportunity count: {len(rows)}")
            print("Cash ledger (only manually recorded collected revenue and costs):")
            summaries = cash_summary()
            if not summaries:
                print("  No cash entries recorded.")
            for row in summaries:
                print(f"  {row['currency']}: revenue {row['revenue']:.2f} | costs {row['costs']:.2f} | net {row['net']:.2f}")
            print("Top opportunities:")
            for row in rows[:10]:
                print(f"  #{row['id']} {row['score']:.1f}/100 — {row['title']} [{row['status']}]")
    except (ValueError, OSError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2)
