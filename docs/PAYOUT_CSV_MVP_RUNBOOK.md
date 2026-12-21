# Payout CSV MVP — local acceptance runbook

## Install and test

```bash
cd /path/to/test
source .venv/bin/activate
git pull origin main
pip install -e ".[dev]"
pytest -v
```

## Run the synthetic sample

```bash
self-funding analyze-payouts \
  --payouts examples/payouts_sample.csv \
  --transactions examples/transactions_sample.csv \
  --out-dir data/payout-report
```

Expected summary:
- Payout rows: 2
- Transaction rows: 4
- Exceptions: 3
- Output files: `data/payout-report/exceptions.csv` and `data/payout-report/summary.md`

The sample contains one amount mismatch, one unmatched transaction, and one payout with no transaction rows.

## Inspect outputs

```bash
cat data/payout-report/summary.md
cat data/payout-report/exceptions.csv
```

## Privacy

Only synthetic samples are in Git. Do not commit actual payout/order/customer exports or generated reports. If sharing a real sample for debugging, redact customer names, email addresses, addresses, order references and any payment identifiers first.
