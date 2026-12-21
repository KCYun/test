# Initial global market scan — 2026-12-21

## Decision status

This is a desk-research shortlist, not validated demand and not a product commitment. No customer interviews, waitlist signups, or payments have been collected. Scores are recalculated from the repository's `ledger.py` scoring formula using the actual imported candidate inputs. They remain prioritization hypotheses, not measured market facts.

## Market signals

- A 2026 U.S. SMB survey of 1,014 financial decision-makers reported transaction fees (30%), delayed customer payments (29%), manual data entry (24%), and disconnected software (22%) as common cash-flow/invoicing/payment pain points. Directional only: sponsored and U.S.-specific.
- A 2025 AR automation survey reported difficulty reconciling payments (60%) and lack of visibility into payment status/errors (55%) among surveyed organizations. Population and methodology should be checked before generalizing.
- Ecommerce reconciliation is complex across orders, refunds, disputes, platform fees, payout timing, and bank deposits. But established tools already automate much of this workflow.
- Invoice capture is mature: Dext and Hubdoc extract invoice fields, support review/duplicate detection, and connect into accounting workflows. A generic OCR-to-CSV tool is not a defensible gap.
- SaaS renewal tracking also has free and low-cost alternatives, including spreadsheets and lightweight SaaS management tools. A simple reminder calendar is commoditized.

## Recalculated candidate shortlist

Formula from `src/self_funding/ledger.py`: demand 25%, gap 15%, build-cost ease 15%, automation 15%, recurring 10%, market 15%, and low-risk 5%. Each dimension is 1–5; risk=5 is highest risk and is inverted.

| Rank | Candidate | Demand | Gap | Build | Auto | Recurring | Market | Risk | Actual score / 100 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | AP Invoice Intake Normalizer | 4 | 3 | 3 | 5 | 4 | 4 | 4 | **75.0** |
| 2 | Payout Reconciliation Exception Digest | 4 | 3 | 3 | 4 | 4 | 4 | 3 | **73.0** |
| 2 | SaaS Renewal / Vendor Drift Monitor | 3 | 3 | 4 | 5 | 3 | 4 | 2 | **73.0** |
| 4 | Invoice Exception Desk | 3 | 3 | 4 | 4 | 4 | 4 | 3 | **71.0** |
| 5 | Marketplace Listing Change Monitor | 3 | 2 | 3 | 4 | 3 | 4 | 5 | **61.0** |

The score ordering is not a product decision. The AP invoice candidate scores highest numerically, but competitor saturation and sensitive-document handling materially weaken its differentiation. Payout reconciliation has clearer measurable exceptions but strong incumbents. SaaS renewal monitoring is easy to prototype but competes with free tools. All three need buyer interviews and paid-pilot evidence.

## Competitive implications

1. **Payout Reconciliation Exception Digest:** Synder already syncs sales, fees, taxes, refunds, and payouts into accounting platforms, offers transaction reconciliation, and starts at a material monthly price point. A new product cannot win by claiming “reconciliation automation.” Possible narrow gap to test: independent, read-only exception QA across exported payout/order/refund CSVs, with transparent evidence rows and no accounting write-back. Do not claim this gap is proven.
2. **AP Invoice Intake Normalizer:** Dext and Hubdoc already capture invoices, extract fields, detect duplicates/review failures, and publish into accounting tools. Do not build another generic OCR pipeline. Only test a narrow exception layer for messy supplier formats, cross-document validation, or customer-specific approval-ready exports where current tools demonstrably fail.
3. **SaaS Renewal / Vendor Drift Monitor:** Enterprise platforms offer renewal calendars, spend and usage signals; smaller users can use free trackers or inexpensive spreadsheet templates. A viable niche would need a frictionless CSV/email-export workflow and verified price/renewal change evidence, not reminders alone.
4. **Invoice Exception Desk:** Basic AR reminders are widely available. Test only the workflow around short-pays, partial payments, unidentified deposits, disputes, and promised-payment dates across multiple sources.

## Next validation sprint

- Recruit 8–10 qualified operators for each of the top three candidates (not generic survey respondents).
- Ask about the last concrete incident, files/tools used, time spent, financial impact, frequency, current workaround, and who can approve a purchase.
- Request a sanitized sample export or redacted document only after explaining data handling; do not collect bank credentials or unnecessary personal data.
- Offer a manually prepared paid diagnostic report before building integrations.
- Choose one product only after at least 3 qualified buyers commit to a paid pilot/deposit and at least 5 independently describe the same recurring costly workflow. Treat verbal interest as weaker than payment.

## Stop-loss rules

- Maximum pre-validation build effort: 8 focused hours per candidate.
- Maximum pre-validation cash spend: US$25 total; no paid ads.
- Stop/reposition if fewer than 3 of 10 qualified interviews confirm frequent, costly pain.
- No full integration until at least 3 target customers commit to a paid pilot or equivalent documented purchase intent.
- Stop if platform terms, privacy requirements, or data sensitivity make the MVP uneconomic.

## Payment platform note

Do not open a Lemon Squeezy account: its official migration documentation says new sign-ups stopped on 2026-11-16 and transaction processing is scheduled to end on 2027-03-31. Evaluate payment providers only after selecting a product and checking Taiwan seller eligibility and individual KYC.

## Sources

- Datos Insights / Fiserv, *Too Many Tools, Not Enough Bank*, 2026 SMB survey: https://www.fiserv.com/content/dam/fiserv-ent/final-files/marketing-collateral/white-papers/datos-smb-case-study-0726.pdf
- BillingPlatform, *AR Automation Survey Report 2025*: https://get.billingplatform.com/hubfs/White-Papers/AR%20Automation%20Survey%20Report%202025.pdf
- Synder Shopify App Store listing and pricing: https://apps.shopify.com/synder
- Dext invoice capture and pricing: https://dext.com/en/business/product/capture-receipts-and-invoices
- Xero Central, Hubdoc workflow and extraction limitations: https://central.xero.com/0/article/About-data-extraction-in-Hubdoc?userregion=true
- Teisko SaaS subscription tracker: https://teisko.com/saas-subscription-tracker/
- Costloop subscription tracking: https://appsumo.com/products/costloop/
- Lemon Squeezy migration notice: https://docs.lemonsqueezy.com/migration

*Research date: 2026-12-21. Competitor feature/pricing pages can change; re-check before launch. This scan is not a substitute for customer validation.*
