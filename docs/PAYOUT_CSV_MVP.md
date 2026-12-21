# Payout CSV exception engine — v0.1

## Scope

The first deterministic MVP compares two CSV exports:
- Payout summary: `payout_id,payout_date,currency,net_amount`
- Transaction detail: `payout_id,transaction_id,transaction_date,currency,gross_amount,fee_amount,refund_amount`

It emits `exceptions.csv` and `summary.md`. Each exception includes source filename and CSV row number. It never modifies source files, posts accounting entries, or contacts a payment platform.

## Calculation

For each payout ID:

`expected payout = sum(gross_amount) - sum(fee_amount) - sum(refund_amount)`

`delta = observed payout net_amount - expected payout`

Money uses Python Decimal. Default tolerance is 0.01. The formula is only valid if the selected platform's export semantics match these signed/positive amount conventions. Confirm semantics before using real data.

## Exception types

- `payout_amount_mismatch`
- `unmatched_transaction`
- `duplicate_transaction_id`
- `duplicate_payout_id`
- `payout_without_transactions`
- `currency_mismatch`
- `invalid_payout_row` / `invalid_transaction_row`

A duplicate ID is flagged; the engine does not silently deduplicate. Ambiguous or malformed monetary values stop analysis with a file/row error rather than being guessed.

## Example

```bash
self-funding analyze-payouts \
  --payouts examples/payouts_sample.csv \
  --transactions examples/transactions_sample.csv \
  --out-dir data/payout-report
```

Expected sample outcome: four transaction rows, two payout rows, and three findings (PO-1002 amount mismatch, TX-004 unmatched transaction, plus the relevant mismatch count based on the supplied data). The sample deliberately contains an unmatched transaction and a mismatch for smoke testing.

## Safety and privacy

- Use synthetic or redacted samples for first tests.
- Do not provide bank logins, payment credentials, full card numbers, or unnecessary customer PII.
- Local-first processing; reports may contain sensitive business data and must not be committed to public Git.
- The report is a diagnostic aid, not accounting/tax advice.

## Acceptance gate

Before expanding to a platform-specific adapter:
1. Agree on exact export schema and sign conventions with one design partner.
2. Validate against a manually reconciled sample.
3. Achieve >=95% precision on high-severity flags, with ambiguous cases explicitly labelled.
4. Compare resolution time before/after.
5. Obtain at least one paid pilot before adding API integrations.
