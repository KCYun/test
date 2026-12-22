from __future__ import annotations

import argparse
import csv
import sys

from . import __version__
from .pcloud import PCloudError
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

    payout = sub.add_parser("analyze-payouts", help="analyze payout and transaction CSV exports")
    payout.add_argument("--payouts", required=True)
    payout.add_argument("--transactions", required=True)
    payout.add_argument("--out-dir", required=True)
    payout.add_argument("--tolerance", default="0.01")

    shopify = sub.add_parser("analyze-shopify-payouts", help="analyze Shopify Payments CSV exports and build an HTML digest")
    shopify.add_argument("--transactions", required=True, help="Shopify Payments transaction CSV export")
    shopify.add_argument("--payouts", help="optional Shopify payouts summary CSV export")
    shopify.add_argument("--out-dir", required=True)
    shopify.add_argument("--tolerance", default="0.01")

    imp = sub.add_parser("import-csv", help="import opportunities from CSV")
    imp.add_argument("file")
    sub.add_parser("report", help="show cash summary and opportunity pipeline")

    staging = sub.add_parser("staging", help="local-first artifact staging and sync outbox")
    staging_sub = staging.add_subparsers(dest="staging_command", required=True)
    staging_sub.add_parser("init", help="create the standard local staging folders")
    staging_put = staging_sub.add_parser("put", help="stage a file and enqueue it for pCloud sync")
    staging_put.add_argument("file")
    staging_put.add_argument("--target", required=True, help="relative path under the standard project folders")
    staging_queue = staging_sub.add_parser("queue", help="show queued artifacts")
    staging_queue.add_argument("--status", choices=("pending", "synced", "failed", "all"), default="pending")

    cloud = sub.add_parser("pcloud", help="private pCloud storage integration")
    cloud_sub = cloud.add_subparsers(dest="pcloud_command", required=True)
    cloud_sub.add_parser("auth", help="authorize pCloud and store token in OS Keyring")
    cloud_sub.add_parser("logout", help="remove locally stored pCloud token")
    cloud_sub.add_parser("check", help="verify pCloud OAuth access")
    cloud_sub.add_parser("init-folders", help="create the standard project folder structure")
    cloud_list = cloud_sub.add_parser("list", help="list a pCloud folder")
    cloud_list.add_argument("--folder-id", type=int, default=0)
    cloud_sub.add_parser("oauth-mock", help="run a local-only pCloud OAuth protocol mock (no network)")
    cloud_upload = cloud_sub.add_parser("upload", help="upload a local file")
    cloud_upload.add_argument("file")
    cloud_upload.add_argument("--folder", default="AI-Self-Funding/07_Reports")
    cloud_sync = cloud_sub.add_parser("sync", help="upload queued artifacts and verify remote SHA-256")
    cloud_sync.add_argument("--limit", type=int, default=0, help="maximum queue items; 0 means all")
    cloud_sync.add_argument("--include-failed", action="store_true", help="retry failed queue items")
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
        elif args.command == "analyze-payouts":
            from .payouts import analyze_payouts
            result = analyze_payouts(args.payouts, args.transactions, args.out_dir, args.tolerance)
            print("Payout rows: " + str(result["payout_rows"]))
            print("Transaction rows: " + str(result["transaction_rows"]))
            print("Exceptions: " + str(result["exceptions"]))
            print("Exceptions CSV: " + str(result["exceptions_csv"]))
            print("Summary Markdown: " + str(result["summary_md"]))
        elif args.command == "analyze-shopify-payouts":
            from .shopify import analyze_shopify_payouts
            result = analyze_shopify_payouts(
                args.transactions, args.out_dir, args.payouts, args.tolerance
            )
            print("Transaction rows: " + str(result["transaction_rows"]))
            print("Payout IDs: " + str(result["payout_ids"]))
            print("Payout summary rows: " + str(result["payout_summary_rows"]))
            print("Exceptions and review warnings: " + str(result["exceptions"]))
            print("Exceptions CSV: " + str(result["exceptions_csv"]))
            print("Summary Markdown: " + str(result["summary_md"]))
            print("Transaction matches CSV: " + str(result["transaction_matches_csv"]))
            print("Customer HTML report: " + str(result["report_html"]))
        elif args.command == "import-csv":
            init_db()
            with open(args.file, newline="", encoding="utf-8-sig") as f:
                ids = import_rows(list(csv.DictReader(f)))
            print(f"Imported {len(ids)} opportunities: {', '.join(map(str, ids))}")
        elif args.command == "staging":
            from pathlib import Path
            from .storage import LocalStagingBackend
            from .sync_queue import queue_items, stage_file
            if args.staging_command == "init":
                folders = LocalStagingBackend().initialize()
                print(f"Initialized {len(folders)} local staging folders.")
                for folder in folders:
                    print(f"  {folder}")
            elif args.staging_command == "put":
                item_id = stage_file(Path(args.file), args.target)
                print(f"Staged artifact and queued sync item #{item_id}.")
            elif args.staging_command == "queue":
                rows = queue_items(args.status)
                if not rows:
                    print("No matching sync queue items.")
                for row in rows:
                    print(f"#{row['id']} [{row['status']}] {row['target_path']} sha256={row['sha256'][:12]}")

        elif args.command == "pcloud":
            if args.pcloud_command == "auth":
                import os
                from .pcloud_oauth import authorize_local
                client_id = os.environ.get("PCLOUD_CLIENT_ID", "").strip()
                client_secret = os.environ.get("PCLOUD_CLIENT_SECRET", "")
                if not client_id or not client_secret:
                    raise ValueError("Set PCLOUD_CLIENT_ID and PCLOUD_CLIENT_SECRET locally before authorization.")
                region = os.environ.get("PCLOUD_REGION", "eu").lower()
                result = authorize_local(client_id, client_secret,
                    os.environ.get("PCLOUD_REDIRECT_URI", "http://127.0.0.1:8765/oauth/callback"), region)
                print("pCloud authorization completed for " + region.upper() + " region.")
                print("Account user ID: " + str(result.get("uid", "available")))
                print("Access token saved to OS Keyring (value not displayed).")
            elif args.pcloud_command == "logout":
                from .pcloud_oauth import delete_token
                delete_token()
                print("Locally stored pCloud token removed from OS Keyring.")
            elif args.pcloud_command == "oauth-mock":
                from urllib.parse import urlparse, parse_qs
                from .pcloud_oauth import (
                    build_authorize_url, exchange_code_with_mock, new_state, parse_callback,
                )
                state = new_state()
                redirect_uri = "http://127.0.0.1:8765/callback"
                authorize_url = build_authorize_url("MOCK_CLIENT_ID", redirect_uri, state)
                callback = parse_callback(
                    f"code=MOCK_AUTH_CODE&state={state}&locationid=2&hostname=eapi.pcloud.com",
                    state,
                )
                mock_result = exchange_code_with_mock(callback)
                print("OAuth protocol mock passed (no network request was made).")
                print(f"Authorize endpoint: {urlparse(authorize_url).scheme}://{urlparse(authorize_url).netloc}{urlparse(authorize_url).path}")
                print(f"Response type: {parse_qs(urlparse(authorize_url).query)['response_type'][0]}")
                print(f"Callback region: EU ({mock_result['hostname']})")
                print(f"Token type: {mock_result['token_type']} (mock only; token value suppressed)")
            else:
                from .pcloud import PCloudClient, normalize_user_info
                client = PCloudClient()
                if args.pcloud_command == "check":
                    info = normalize_user_info(client.user_info())
                    print(f"Connected to pCloud ({client.region.upper()} region).")
                    print(f"Account user ID: {info.get('userid', 'available')}")
                    print(f"Premium: {info.get('premium', 'unknown')}")
                elif args.pcloud_command == "init-folders":
                    folders = client.initialize_project_folders()
                    print("pCloud project folders ready:")
                    for name, folder_id in folders.items():
                        print(f"  {name}: folder ID {folder_id}")
                elif args.pcloud_command == "list":
                    metadata = client.list_folder(args.folder_id)
                    print(f"{metadata.get('path', metadata.get('name', 'folder'))}")
                    for item in metadata.get("contents", []):
                        kind = "DIR " if item.get("isfolder") else "FILE"
                        print(f"  {kind}  {item.get('name', '')}  {item.get('size', '')}")
                elif args.pcloud_command == "upload":
                    folder_id = client.ensure_folder_path(args.folder)
                    result = client.upload_file(args.file, folder_id)
                    print(f"Uploaded {args.file} to {args.folder}.")
                    for item in result.get("metadata", []):
                        print(f"  {item.get('path', item.get('name', 'file'))} ({item.get('size', '?')} bytes)")
                elif args.pcloud_command == "sync":
                    from .sync_worker import sync_queue
                    result = sync_queue(client, limit=args.limit, include_failed=args.include_failed)
                    print("pCloud sync complete.")
                    print(f"Selected: {result['selected']}")
                    print(f"Synced and SHA-256 verified: {result['synced']}")
                    print(f"Failed: {result['failed']}")
                    print(f"Skipped: {result['skipped']}")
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
    except (ValueError, OSError, RuntimeError, TimeoutError, csv.Error, PCloudError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2)
