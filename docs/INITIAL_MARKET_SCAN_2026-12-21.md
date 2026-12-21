# Initial global market scan — 2026-12-21

## Decision status

This is a desk-research shortlist, not validated demand and not a product commitment. No customer interviews, waitlist signups, or payments have been collected. Scores are provisional hypotheses using the repository's 1–5 model (risk 5 = highest risk, and is inverted).

## Market signals

- A 2026 U.S. SMB survey of 1,014 financial decision-makers reported high transaction fees (30%), delayed customer payments (29%), manual data entry (24%), and disconnected software (22%) as common cash-flow/invoicing/payment pain points. This is useful directional evidence, but the report is sponsored and U.S.-specific.
- A 2025 AR automation survey reported difficulty reconciling payments (60%) and lack of visibility into payment status/errors (55%) among surveyed organizations. The population and methodology must be checked before generalizing.
- Ecommerce reconciliation can be unusually messy: refunds, disputes, payout timing, marketplace settlements, and COGS data may appear in different reports. That suggests a focused exception-reporting opportunity, but established accounting products and platform APIs are a substantial competitive barrier.
- Basic accounts-receivable reminders are already common in accounting products. A new product should focus on exceptions (partial payments, short-pays, disputed invoices, unidentified deposits, promised-payment dates), not generic reminders.

## Candidate shortlist

Scores are provisional and must not be presented as measured market facts.

| Candidate | Customer / narrow job | Demand | Gap | Build | Auto | Recurring | Market | Risk | Score / 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Payout Reconciliation Exception Digest | Small Shopify / multi-channel sellers: identify payout-to-order/refund/fee mismatches from CSV exports | 4 | 3 | 3 | 4 | 4 | 4 | 3 | 73 |
| Invoice Exception Desk | Small B2B service firms: track partial payments, short-pays, disputes and promised dates from CSV | 3 | 3 | 4 | 4 | 4 | 4 | 3 | 71 |
| AP Invoice Intake Normalizer | Small agencies: convert supplier invoice PDFs/CSVs into a consistent approval-ready CSV with exception flags | 4 | 3 | 3 | 5 | 4 | 4 | 4 | 73 |
| SaaS Renewal / Vendor Drift Monitor | Small agencies: alert on renewal dates, price changes and duplicate subscriptions from exported billing data | 3 | 3 | 4 | 5 | 3 | 4 | 2 | 73 |
| Marketplace Listing Change Monitor | Small brands: monitor competitor listing/price/availability changes and send digest alerts | 3 | 2 | 3 | 4 | 3 | 4 | 5 | 57 |

## Initial ranking and caveats

1. **Payout Reconciliation Exception Digest** — strongest problem signal and clear measurable output. Main risk: API/CSV format fragmentation and incumbents. Start CSV-only; do not promise accounting-grade reconciliation.
2. **AP Invoice Intake Normalizer** — repeated manual handling is costly and automation-friendly. Main risk: OCR accuracy, sensitive invoice data, and integrations. Start with user-supplied sample files and local processing.
3. **SaaS Renewal / Vendor Drift Monitor** — easy to prototype with CSV exports and recurring alerts. Main risk: weak urgency for very small firms and data freshness.
4. **Invoice Exception Desk** — real pain, but generic reminders are commoditized. Only proceed if interviews confirm meaningful exception workflows not solved by existing accounting software.
5. **Marketplace Listing Change Monitor** — easy to describe but crowded and exposed to website terms, anti-bot controls, and data reliability. Do not build a scraper-first product.

The three top candidates are close; scores alone do not select a winner. We should run a low-cost demand test for the top three before writing production software.

## 7-day validation sprint

- Day 1: prepare one-page problem/solution pages for the top three. Clearly label them as early access / prototype, not finished software.
- Day 2–3: recruit 10 qualified operators per candidate from public communities, founder groups, and targeted business directories. Respect platform rules; no bulk unsolicited messaging.
- Day 3–5: conduct problem interviews. Ask about the last real incident, current workaround, time/cost, existing software, and who approves payment.
- Day 5–6: offer a manually delivered paid pilot (e.g. a one-off sample report or 2-week concierge trial) before building integrations.
- Day 7: choose one only if there are at least 3 qualified buyers willing to pay or place a refundable deposit, and at least 5 interviewees independently describe the same painful workflow. Email interest alone is not payment validation.

## Stop-loss rules

- Maximum pre-validation build effort: 8 focused hours per candidate.
- Maximum pre-validation cash spend: US$25 total across all candidates; no paid ads.
- Stop or reposition a candidate if, after 10 qualified conversations, fewer than 3 people confirm the problem is frequent and costly.
- Do not build a full integration until at least 3 target customers commit to a paid pilot or equivalent documented purchase intent.
- Stop immediately if the required data access violates platform terms or requires collecting more sensitive customer data than the MVP needs.

## Payment platform note

Do not open a Lemon Squeezy account: its official documentation says new sign-ups stopped on 2026-11-16 and transaction processing is scheduled to end on 2027-03-31. Evaluate Paddle after selecting the product and checking seller eligibility/KYC. Country support is not a guarantee of individual approval.

## Sources

- Datos Insights / Fiserv, *Too Many Tools, Not Enough Bank: The SMB Need for Functional Consolidation*, 2026 survey of 1,014 U.S. SMB decision-makers: https://www.fiserv.com/content/dam/fiserv-ent/final-files/marketing-collateral/white-papers/datos-smb-case-study-0726.pdf
- BillingPlatform, *AR Automation Survey Report 2025*: https://get.billingplatform.com/hubfs/White-Papers/AR%20Automation%20Survey%20Report%202025.pdf
- Lemon Squeezy migration notice: https://docs.lemonsqueezy.com/migration
- Paddle supported supplier countries: https://www.paddle.com/help/start/intro-to-paddle/which-countries-are-supported-by-paddle
- Fit Small Business, accounts receivable automation overview (useful competitor/feature context, not primary demand research): https://fitsmallbusiness.com/accounting/accounts-receivable-automation/
