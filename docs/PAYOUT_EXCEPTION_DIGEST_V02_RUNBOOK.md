# Payout Exception Digest v0.2 — acceptance runbook

## 1. Update and test

```bash
cd /path/to/test
source .venv/bin/activate
git pull origin main
pip install -e ".[dev,auth]"
pytest -v
```

## 2. Run Shopify synthetic sample

```bash
self-funding analyze-shopify-payouts \
  --transactions examples/shopify_transactions_sample.csv \
  --payouts examples/shopify_payouts_sample.csv \
  --out-dir data/shopify-digest
```

Expected:
- Transaction rows: 4
- Payout IDs: 2
- Payout summary rows: 2
- Exceptions and review warnings: 1
- The only finding is `transaction_without_payout` for the synthetic pending transaction.

## 3. Inspect all deliverables

```bash
cat data/shopify-digest/summary.md
cat data/shopify-digest/exceptions.csv
cat data/shopify-digest/transaction_matches.csv
open data/shopify-digest/report.html
```

On macOS, `open` launches the standalone HTML report in the default browser.

## 4. Test the original generic adapter too

```bash
self-funding analyze-payouts \
  --payouts examples/payouts_sample.csv \
  --transactions examples/transactions_sample.csv \
  --out-dir data/payout-report
```

Expected: 3 payout rows, 4 transaction rows and 3 findings.

## 5. Real customer data acceptance

Do not use raw customer exports in Git or public issue trackers. Obtain explicit customer permission, minimize columns, redact direct identifiers where possible, process locally, and store approved deliverables only in private pCloud.

For a first real sample, compare the report with the merchant's Shopify payout detail and bank deposit record. Manually verify at least 20 sampled rows (or all rows if fewer), including charges, refunds, adjustments, fees, pending transactions and multi-currency cases. Record false positives and unresolved/ambiguous rows separately.

Do not claim accounting-grade accuracy until a design partner has reconciled the report against authoritative source records.
