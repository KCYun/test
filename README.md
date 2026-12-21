# AI Self-Funding

A local-first opportunity research and validation engine. It helps turn market observations into scored experiments, tracks validation evidence, and records actual revenue and operating costs.

**Current stage:** research/validation tooling. This repository does not autonomously browse the web, publish products, contact prospects, open accounts, or move money. Those capabilities require separately configured services, credentials, runtime scheduling, and explicit approvals.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
self-funding init
self-funding add --title "Invoice Exception Desk" --customer "Small B2B service firms" --problem "Late and disputed invoices require manual follow-up" --solution "A focused exception queue for AR follow-up" --evidence "Initial hypothesis; validate with interviews" --demand 3 --gap 3 --build-cost 4 --automation 4 --recurring 4 --risk 3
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

Scores are prioritization aids, not proof of demand. A high score never replaces customer validation.

## Commands

- `self-funding init` — create the local SQLite database.
- `self-funding add ...` — add an opportunity and its initial evidence note.
- `self-funding list` — list opportunities by score.
- `self-funding show ID` — show one opportunity and its evidence.
- `self-funding note ID "text"` — append validation evidence.
- `self-funding revenue ID AMOUNT --currency USD --note "..."` — record collected revenue.
- `self-funding cost ID AMOUNT --currency USD --note "..."` — record an operating cost.
- `self-funding report` — show revenue, costs, net cash, and experiment status.\n- `self-funding staging init` — create the local eight-folder staging tree.\n- `self-funding staging put FILE --target RELATIVE/PATH` — copy an artifact into staging and enqueue it for future pCloud sync.\n- `self-funding staging queue --status pending` — inspect pending/synced/failed artifacts.
- `self-funding import-csv FILE.csv` — import opportunities from a CSV using the headers in `examples/opportunities.csv`.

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
- [x] pCloud US-region API adapter (OAuth bearer token, check/list/create/upload; no delete)
- [x] Local staging backend and SQLite sync outbox (upload worker pending)\n- [x] Initial global candidate shortlist and validation stop-loss plan\n- [ ] Pluggable public-source research ingestion
- [ ] Customer interview / landing-page experiment tracker
- [ ] Scheduled runner with explicit source/API configuration
- [ ] Deployment and payment integrations (only after compliance and payout checks)

See `docs/OPERATING_PLAN.md` for the initial execution gates.

## Private pCloud storage

This account uses the **US** data region (`https://api.pcloud.com`). The
integration uses an OAuth bearer token supplied through `PCLOUD_ACCESS_TOKEN`;
it never stores credentials in this repository. See
[`docs/PCLOUD_INTEGRATION.md`](docs/PCLOUD_INTEGRATION.md) for OAuth setup,
folder initialization, upload commands, and data-handling boundaries.

```bash
export PCLOUD_REGION=us
# Inject PCLOUD_ACCESS_TOKEN securely in your local shell.
self-funding pcloud check
self-funding pcloud init-folders
self-funding pcloud list --folder-id 0
```
\n## Current market experiment\n\nSee [`docs/INITIAL_MARKET_SCAN_2026-12-21.md`](docs/INITIAL_MARKET_SCAN_2026-12-21.md) for five provisional product candidates, source notes, scores, and a 7-day validation sprint. Import the starter sheet with `self-funding import-csv examples/initial_candidates.csv`. Scores are hypotheses, not proof of demand.\n\nSee [`docs/STAGING_AND_SYNC_QUEUE.md`](docs/STAGING_AND_SYNC_QUEUE.md) for local-first staging. The current queue does not claim remote upload; pCloud sync is a later step after OAuth approval.\n