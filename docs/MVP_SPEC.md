# MVP specification — Payout Reconciliation Exception Digest

**Status:** proposed experiment, not approved for production build.
**Decision gate:** build only a small CSV proof-of-value after buyer interviews and access to sanitized sample exports.

## 1. Target customer

Initial narrow segment: small Shopify or multi-channel sellers/bookkeepers who already export payout, order, refund and fee reports but still investigate unexplained payout differences manually. Avoid enterprise sellers with mature finance teams and avoid claiming universal marketplace support.

## 2. Job to be done

“When a platform payout does not match the transactions I expect, show me exactly which rows likely explain the difference and what evidence supports each flag, so I can resolve the discrepancy faster without changing my accounting records.”

## 3. MVP input contract

One supported channel/export schema at a time. Initial pilot should choose the exact schema based on the first design partner, not assume all sellers have identical columns.

Required logical fields after mapping:
- Payout: payout ID/date/currency/net amount.
- Transactions: transaction/order ID, date, type, gross amount, fee, tax/refund where present.
- Refunds/adjustments: source transaction ID, amount, currency, date and type.
- Optional bank deposit CSV: date, memo/reference, amount, currency.

Input is CSV only for v0. No direct Shopify API, bank login, accounting write-back, email inbox ingestion, or PDF OCR.

## 4. Output

A downloadable exception digest (CSV + HTML/Markdown summary) with:
- exception type: unmatched transaction, duplicate candidate, missing refund/fee, payout amount delta, currency/date mismatch;
- source file and row number for every contributing row;
- expected vs observed amount and delta;
- matching rule and confidence/reason;
- review status: open, confirmed, dismissed, resolved;
- summary totals by payout and exception category.

Every result must be traceable to original input rows. Never silently modify source files or post journal entries.

## 5. Matching logic

1. Normalize headers through an explicit per-export mapping.
2. Normalize currency and decimal values using Decimal, never binary float for money.
3. Match exact stable IDs first.
4. Match fallback candidates by amount, currency, date window and transaction type; report ambiguity rather than choosing silently.
5. Reconcile payout total = included transactions + adjustments - fees/refunds according to the selected platform's documented export semantics.
6. If source semantics are unknown or columns are missing, stop and request mapping; do not invent accounting assumptions.

## 6. Non-functional requirements

- Local-first processing for initial pilots.
- No bank credentials, payment credentials, or account passwords.
- Minimize retention: keep only the derived report unless customer explicitly requests otherwise.
- Redact email, address, customer name and payment identifiers from logs.
- Store file hashes and schema version for reproducibility.
- Clear disclaimer: diagnostic aid, not accounting/tax advice and not a substitute for ledger reconciliation.
- Human review required for all exceptions.

## 7. Out of scope

- Universal integrations or “all marketplaces.”
- Automatic accounting adjustments or payment initiation.
- Tax calculation, COGS, inventory accounting.
- AI-generated conclusions without deterministic evidence.
- Persistent storage of raw financial exports by default.
- Public launch, paid ads or automated customer outreach.

## 8. Pricing experiment (not a committed price)

Test a one-off diagnostic at US$19–49 per sanitized export set, then a US$29–79/month recurring digest only if users repeat the workflow. These are test prices, not market-validated willingness to pay. Ask buyers to choose and pay rather than asking whether the price “sounds fair.”

## 9. Acceptance criteria for a concierge pilot

- At least 3 qualified design partners provide sanitized exports with permission.
- Each report lists all source rows behind every flag.
- On a manually labelled test set, >=95% precision for high-severity flags; ambiguous matches are marked ambiguous, not forced.
- No silent data loss; totals and row counts are checked.
- A human operator can explain each finding in under 2 minutes.
- At least 2 of 3 pilot users say they would pay again; at least 1 actually pays for a second run.

## 10. Stop / pivot criteria

Stop or pivot if:
- fewer than 3 of 10 qualified interviewees have recurring payout exceptions;
- target users already get the same exception-level output from existing software;
- each export requires more than 2 hours of custom mapping/support;
- accuracy cannot meet acceptance criteria on representative samples;
- users will not provide even sanitized sample exports;
- platform terms or privacy requirements make the workflow impractical.

## 11. First build slice (maximum 8 focused hours)

1. Define one sample CSV schema from a real design partner.
2. Implement schema mapping and deterministic row normalization.
3. Implement exact-ID and amount/date matching with explicit ambiguous outcomes.
4. Generate traceable exception CSV/HTML.
5. Add golden test fixtures with synthetic data.
6. Run manual review with the design partner before expanding scope.

## 12. Success metrics

- Time to resolve one payout discrepancy before vs after.
- Precision of high-severity flags.
- Percentage of input rows traceable to a report result.
- Setup/mapping time per customer.
- Paid pilot conversion and repeat paid use.
