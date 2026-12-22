# SaaS Automation Blueprint — Payout Exception Digest

## Product direction

Build a self-service web product, not a permanently manual consulting workflow. A customer should be able to discover the product, understand it through a free demo, register, upload exports, pay, receive a report, and return without requiring a founder to personally find or process every customer.

## Current deliverable

- docs/index.html is a static product-site and browser-only CSV preview.
- The demo uses synthetic sample data.
- A visitor can select transaction and optional payout-summary CSV files. The browser reads and analyzes those files locally; no upload endpoint exists in this prototype.
- A downloadable HTML report is generated in the browser.
- This is not yet an account-based service, payment product, cloud processing system, or public launch.

## Target customer journey

1. Search/content/referral traffic lands on the product page.
2. Visitor runs a synthetic demo without registering.
3. Visitor tries a limited local analysis with their own CSV.
4. Visitor creates an account when cloud history or higher limits are needed.
5. Payment provider confirms checkout via a signed webhook.
6. Backend grants a plan entitlement and queues analysis.
7. Worker validates and processes files in private object storage.
8. Customer receives a report link and can delete source files/reports.
9. Billing lifecycle events update entitlements and the cash ledger.

## Architecture boundaries

### Public web
- Static marketing and documentation pages.
- SEO metadata, privacy notice, terms, pricing, support and status pages.
- Demo remains usable without an account.

### Identity and entitlements
- Managed authentication provider; email verification and account deletion.
- Server-side plan/usage entitlements. Never trust a price or plan supplied by browser JavaScript.
- Rate limits, abuse controls, file-size and row-count caps.

### Upload and processing
- Short-lived signed upload URLs, private storage buckets, malware/content-type checks.
- Isolated worker queue; idempotent job IDs and bounded retries.
- Strict CSV schema validation and safe HTML output.
- No public object URLs. Customer-scoped authorization on every download.
- Configurable retention and customer-requested deletion.

### Billing
- Merchant-of-Record / payment provider selected only after Taiwan seller eligibility, payout currency, fees, refund handling, tax responsibility and terms are confirmed.
- Checkout created server-side.
- Signed webhook verifies payment state; browser redirect alone never grants paid access.
- Handle payment success, failure, refund, dispute, cancellation, renewal and grace period.
- Store provider event IDs to make webhook processing idempotent.
- Never store card numbers or security codes.

### Operations and finance
- Monitor uptime, queue latency, failed jobs, storage, model/API spend and payment fees.
- Revenue states: lead, trial, checkout initiated, paid/collected, refunded, disputed. Only collected funds count as revenue.
- Track gross collected, fees, refunds, chargebacks, hosting, storage, AI/API and net cash separately.
- Alert on unusual usage, repeated failures, spending caps and negative unit economics.

## Initial packaging hypothesis

Do not publish prices as established market rates. Test with a small cohort:
- Demo: unlimited synthetic example, no account.
- Free: one small local report, no cloud history.
- Single report: one-time checkout for a bounded report.
- Pro: monthly recurring plan only after repeat usage is observed.

The previous NT$1,500 / US$49 offer was a manually assisted pilot hypothesis. It is not automatically the correct self-serve SaaS price.

## Acquisition loop

- Search-intent pages for payout reconciliation, Shopify payout mismatch, transaction fee checks and CSV reconciliation.
- Free sample report and a browser-only preview as the conversion asset.
- Product directories and partner/referral distribution where terms permit.
- Educational articles showing anonymized synthetic examples.
- Consent-based email updates only; no scraping or unsolicited bulk messages.
- Instrument landing visits, demo runs, CSV attempts, signup, checkout, paid conversion, repeat use and refunds.

## Release gates

### Gate 1 — prototype review
- [ ] Owner reviews the site and sample report.
- [ ] Test normal, malformed, duplicate, refund, multi-currency and ambiguous payout samples.
- [ ] Confirm the browser preview never transmits file content.
- [ ] Correct the product limitations and language.

### Gate 2 — public static preview
- [ ] Approve public wording and product identity.
- [ ] Publish privacy notice, terms, support contact and data-handling statement.
- [ ] Obtain owner approval to publish.
- [ ] Enable static hosting and verify the exact public URL.
- [ ] No real-money checkout or customer cloud upload yet.

### Gate 3 — paid cloud MVP
- [ ] Confirm seller and payout eligibility with the selected payment provider.
- [ ] Deploy backend, database, private object storage and worker.
- [ ] Add identity, entitlements, checkout and signed webhook.
- [ ] Implement retention/deletion, access controls, audit logs and incident response.
- [ ] Complete end-to-end test with sandbox payments and synthetic data.

### Gate 4 — commercial launch
- [ ] Explicit human approval for production payment collection and public launch.
- [ ] Run first paid customer transaction with consent and documented scope.
- [ ] Verify collected cash, fees, refunds and net contribution.
- [ ] Scale acquisition only after support load and unit economics are acceptable.

## Non-negotiable controls

- No customer CSVs in public GitHub or public demo assets.
- No Shopify/bank passwords or card data.
- No payment entitlement based only on a client-side success page.
- No claims of accounting, tax, audit or fraud certification.
- No public launch, customer messaging, paid ads, contracts or money movement without required human approval.
- Do not describe the service as autonomous or production-ready until deployment, monitoring and real end-to-end acceptance are complete.
