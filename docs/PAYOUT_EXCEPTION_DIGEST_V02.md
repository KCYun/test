# Payout Exception Digest v0.2 — Shopify Payments

## Product scope

v0.2 adds the first platform-specific adapter: Shopify Payments CSV. The existing generic two-file CSV analyzer remains available as `self-funding analyze-payouts`.

The Shopify adapter is deliberately CSV-first and read-only. It does not connect to Shopify, change payouts, create accounting entries, or send customer data anywhere.

## Inputs

### Required: Shopify Payments transaction export

Export from Shopify Admin → Finance → Payouts → View transactions → Export, or export transactions for an individual payout. The adapter requires these columns:

- `Transaction Date`
- `Type`
- `Order`
- `Payout Date`
- `Payout ID`
- `Amount`
- `Fee`
- `Net`
- `Currency`

Additional Shopify columns are ignored. The adapter accepts UTF-8/UTF-8-BOM CSV. Column definitions are based on the [Shopify Help Center export documentation](https://help.shopify.com/en/manual/payments/shopify-payments/payouts/view-details).

### Optional: Shopify payouts summary export

Export the payout list from Finance → Payouts. The adapter uses:

- `Payout Date`
- `Total`
- `Currency`

The summary export does not include the Payout ID present in transaction rows. Therefore, the adapter matches a payout summary to a transaction payout group by Payout Date + Currency only when exactly one summary row and exactly one transaction payout group share that key. If the key is ambiguous, it emits `ambiguous_payout_summary_match` rather than guessing.

## Checks performed

1. **Transaction-level calculation:** `Net = Amount - Fee`, within the configured tolerance.
2. **Payout grouping:** group transaction rows by Payout ID and Currency; do not combine currencies.
3. **Payout summary comparison:** compare summary `Total` to the sum of transaction `Net` when the date/currency match is unique.
4. **Pending rows:** blank Payout ID is labelled `transaction_without_payout`. This may be normal for pending transactions, not necessarily an error.
5. **Possible duplicates:** identical transaction signatures are warnings. Shopify's export does not provide a universal transaction ID in this schema, so the adapter never deletes or deduplicates rows.
6. **Traceability:** every finding includes source filename and CSV row references.

Refund and adjustment signs are preserved exactly as exported. The adapter does not infer or normalize signs based on transaction type.

## Run

Transaction export only:

```bash
self-funding analyze-shopify-payouts \
  --transactions examples/shopify_transactions_sample.csv \
  --out-dir data/shopify-digest
```

Transaction export plus payout summary:

```bash
self-funding analyze-shopify-payouts \
  --transactions examples/shopify_transactions_sample.csv \
  --payouts examples/shopify_payouts_sample.csv \
  --out-dir data/shopify-digest
```

Optional tolerance defaults to 0.01 in the export currency's major unit:

```bash
--tolerance 0.01
```

## Outputs

- `exceptions.csv` — machine-readable findings and source row evidence.\n- `transaction_matches.csv` — one row per source transaction, showing Payout ID assignment, Amount, Fee, Net, calculated Net, delta, status and source row.
- `summary.md` — concise method and finding summary.
- `report.html` — standalone customer-facing report. It uses HTML escaping for all imported values and works without external assets or network access.

The report is a diagnostic aid, not accounting, tax, or legal advice. It is not a substitute for the Shopify admin payout details or bank statement.

## Sample acceptance

The repository's synthetic sample has four transaction rows, two payout IDs and two payout summary rows. It intentionally contains one pending transaction with a blank Payout ID. Expected findings: one `transaction_without_payout` review item and no payout mismatch.

## Paid-pilot validation\n\nSee [PAID_PILOT_PLAN.md](PAID_PILOT_PLAN.md) for the target buyer, pilot scope, experimental price, interview prompts, outreach draft and stop-loss rules.

Do not build Shopify API access, scheduled ingestion, multi-store tenancy, or automated customer email before validating paid demand.

Offer a manually assisted pilot:
- Customer supplies a redacted Shopify Payments transaction export and optional payouts summary export.
- Deliver the HTML digest plus a short exception explanation within one business day.
- Charge a small fixed pilot fee; do not offer unlimited free analysis.
- Ask the buyer to confirm whether the findings are actionable and compare time spent with their current workflow.

Validation gate:
- Contact 10 qualified Shopify merchants/bookkeepers through permitted, personalized channels.
- Complete at least 5 problem interviews.
- Seek 3 paid pilot commitments (or paid deposits) before expanding integrations.
- Record actual collected cash separately from interest, proposals and unpaid invoices.
- Stop or reposition if fewer than 3 of 10 qualified prospects confirm recurring reconciliation pain, or if exports cannot support reliable matching.

## Privacy and operating constraints

- Start with synthetic or redacted CSVs.
- Never upload real customer exports to the public Git repository.
- Do not collect payment credentials, bank logins, full card data, or unnecessary personal information.
- Customer files and reports belong in the private pCloud project folder, not GitHub.
- Obtain explicit permission before processing a customer's financial export.
- Human approval remains required for customer messages, public launches, pricing changes and payment collection.
