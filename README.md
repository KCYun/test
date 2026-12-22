# AI Self-Funding

A local-first opportunity research and validation engine. It helps turn market observations into scored experiments, tracks validation evidence, and records actual revenue and operating costs.

**Current stage:** research/validation tooling. This repository does not autonomously browse the web, publish products, contact prospects, open accounts, or move money. Those capabilities require separately configured services, credentials, runtime scheduling, and explicit approvals.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
self-funding init
self-funding import-csv examples/initial_candidates.csv
self-funding list
self-funding report
```

On Windows, activate with `.venv\\Scripts\\activate`.

## Scoring model

Each dimension is scored 1–5. Higher is better except **risk**, where 5 means high risk and is inverted in the score.

| Dimension | Weight |
|---|---:|
| Evidence of paid demand | 25% |
| Competitive gap | 15% |
| Low build cost / effort | 15% |
| Delivery automation potential | 15% |
| Recurring revenue potential | 10% |
| Market reach / size | 15% |
| Low legal / operational risk | 5% |

Scores are prioritization aids, not proof of demand. The current imported candidates score 75.0 (AP Invoice Intake Normalizer), 73.0 (Payout Reconciliation Exception Digest), 73.0 (SaaS Renewal / Vendor Drift Monitor), 71.0 (Invoice Exception Desk), and 61.0 (Marketplace Listing Change Monitor). See `docs/INITIAL_MARKET_SCAN_2026-12-21.md`.

## Commands

- `self-funding init` — create the local SQLite database.
- `self-funding add ...` — add an opportunity and its initial evidence note.
- `self-funding list` — list opportunities by score.
- `self-funding show ID` — show one opportunity and its evidence.
- `self-funding note ID "text"` — append validation evidence.
- `self-funding revenue ID AMOUNT --currency USD --note "..."` — record collected revenue.
- `self-funding cost ID AMOUNT --currency USD --note "..."` — record an operating cost.
- `self-funding report` — show revenue, costs, net cash, and experiment status.
- `self-funding staging init` — create the local eight-folder staging tree.
- `self-funding staging put FILE --target RELATIVE/PATH` — copy an artifact into staging and enqueue it for pCloud sync.
- `self-funding staging queue --status pending` — inspect pending/synced/failed artifacts.
- `self-funding import-csv FILE.csv` — import opportunities from a CSV using the headers in `examples/opportunities.csv`.
- `self-funding pcloud oauth-mock` — run a local-only OAuth protocol mock; no network or credentials required.
- `self-funding pcloud auth` / `logout` — authorize through a loopback callback and store/remove the token in OS Keyring.
- `self-funding pcloud check|init-folders|list|upload|sync` — pCloud account operations; sync verifies remote SHA-256 before marking queue items synced.
- `self-funding analyze-payouts --payouts FILE --transactions FILE --out-dir DIR` — analyze the generic normalized CSV format.
- `self-funding analyze-shopify-payouts --transactions FILE [--payouts FILE] --out-dir DIR` — analyze Shopify Payments exports and generate exceptions.csv, summary.md and a standalone customer HTML report.

The database is stored at `data/self_funding.sqlite3` by default. Set `SELF_FUNDING_DB` to use another path. The database is local and excluded from Git.

## Operating rules

1. Separate hypotheses, evidence, and verified outcomes.
2. Count revenue only when payment is actually collected; unpaid invoices and projected sales are not revenue.
3. Track refunds and fees as costs (or add a negative revenue entry with a clear note).
4. Never commit API keys, payment credentials, customer financial data, or personal information.
5. Do not scrape sites or send outreach without checking each service's terms and applicable law.
6. Do not automate account creation, contracts, payments, or financial transfers.
7. Keep human approval for public launches, paid ads, customer messaging, and any money movement.

## Roadmap

- [x] Local opportunity scoring and SQLite ledger
- [x] Evidence notes and cash revenue/cost tracking
- [x] CSV import and summary report
- [x] pCloud EU/US API adapter (EU default; real EU account verified)
- [x] Local staging backend, SQLite sync outbox, and verified remote upload worker
- [x] Initial global candidate shortlist and validation stop-loss plan
- [x] Static product preview with browser-only Shopify CSV analysis (not yet publicly deployed)
- [x] Self-service SaaS architecture and launch gates documented
- [ ] Customer interview / landing-page experiment tracker
- [ ] Pluggable public-source research ingestion
- [x] pCloud OAuth authorization-code callback and secure token handling (real EU account verified)
- [x] Deterministic generic payout/transaction CSV exception engine v0.1
- [x] Shopify Payments CSV adapter, transaction-level Net checks, payout matching and standalone HTML digest v0.2
- [x] Idempotent pCloud sync worker with remote SHA-256 verification
- [ ] Scheduled runner with explicit source/API configuration
- [ ] Public static preview publication (requires owner approval and privacy/support pages)
- [ ] Account, usage entitlement, private upload, worker queue, and report delivery backend
- [ ] Payment provider selection and signed billing webhooks (after Taiwan eligibility checks)
- [ ] Automated acquisition analytics and content funnel
- [ ] Deployment and payment integrations (only after compliance and payout checks)

See `docs/OPERATING_PLAN.md`, `docs/COMPETITOR_GAP_ANALYSIS.md`, and `docs/MVP_SPEC.md`.

## Private pCloud storage

This account uses the **EU** data region (`https://eapi.pcloud.com`, `locationid=2`). EU is the default; set `PCLOUD_REGION=us` only for a US-region account. The integration can use `PCLOUD_ACCESS_TOKEN` for local development or retrieve the token from the OS Keyring after `self-funding pcloud auth`. Real EU authorization, macOS Keychain storage, folder initialization, upload, and remote listing have been verified end to end by the user. See `docs/PCLOUD_OAUTH_RUNBOOK.md`.

```bash
export PCLOUD_REGION=eu
self-funding pcloud auth
self-funding pcloud check
self-funding pcloud init-folders
self-funding pcloud list --folder-id 0
self-funding pcloud sync
```

## Market experiment

See `docs/INITIAL_MARKET_SCAN_2026-12-21.md` for recalculated candidate scores and the validation sprint. Import the starter sheet with `self-funding import-csv examples/initial_candidates.csv`. Scores are hypotheses, not proof of demand.

See `docs/PAYOUT_CSV_MVP.md` and `docs/PAYOUT_CSV_MVP_RUNBOOK.md` for the generic CSV analyzer. See `docs/PAYOUT_EXCEPTION_DIGEST_V02.md` and `docs/PAYOUT_EXCEPTION_DIGEST_V02_RUNBOOK.md` for the Shopify Payments adapter and customer HTML digest. See `docs/PAID_PILOT_PLAN.md` for the paid pilot offer and validation gate. See `docs/STAGING_AND_SYNC_QUEUE.md` for local-first staging. The `self-funding pcloud sync` worker now uploads queued files, checks EU SHA-256 with pCloud `checksumfile`, and marks an item synced only after verification.
