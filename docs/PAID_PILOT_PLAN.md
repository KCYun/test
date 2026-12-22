# Paid Pilot Plan — Payout Exception Digest

## Decision

Launch a manual, CSV-first Shopify Payments reconciliation pilot. Do not build a Shopify app, API integration, scheduled jobs, multi-tenant portal, or automated email until paid demand is demonstrated.

## Target buyer

Primary:
- Shopify merchant with regular Shopify Payments payouts.
- Owner, finance operator, bookkeeper, or small ecommerce agency responsible for reconciling deposits.
- Uses spreadsheets or manual exports and has experienced payout discrepancies, unexplained fees, refunds, adjustments, or delayed investigation.

Disqualify or defer:
- No Shopify Payments usage.
- Too few payouts to create recurring work.
- Wants tax/accounting certification or guaranteed fraud detection.
- Requires direct bank credentials, full card data, or immediate API integration.
- Cannot provide a redacted export or confirm permission to process it.

## Pilot offer (pricing hypothesis, not validated)

**One-off pilot: NT$1,500 (or US$49) for one payout period / one export set.**

Includes:
- One Shopify Payments transaction CSV and optional payout summary CSV.
- Local analysis with the Shopify adapter.
- One HTML digest, exceptions CSV and a short human-written interpretation.
- One 30-minute review call or written handoff.
- Delivery target: one business day after receiving complete, usable files.

Excludes:
- Bookkeeping or accounting entries.
- Tax, legal, audit or compliance opinions.
- Bank account access.
- Shopify app/API installation.
- Unlimited revisions or recurring monitoring.

The pilot price is an experiment. Test willingness to pay; do not describe it as an established market rate. If prospects consistently reject it, test scope and value before discounting.

## Landing-page copy

### Headline
Find out why your Shopify Payments payout does not reconcile.

### Subheadline
A private, CSV-based review that checks transaction net amounts, groups activity by payout ID, and highlights payout totals that need investigation — without connecting to your store or bank.

### What you receive
- Transaction-level checks: Shopify Net compared with Amount minus Fee.
- Payout grouping and optional payout-summary comparison.
- Traceable exception list with source CSV row references.
- A standalone HTML report plus CSV evidence.
- Human review of ambiguous cases; no guessed matches.

### How it works
1. Export Shopify Payments transactions and, if available, the payouts summary.
2. Remove customer-identifying details that are not needed.
3. Share the files through an agreed private channel after approving the processing terms.
4. Receive the digest and review the findings.

### Important limits
This is an operational diagnostic, not accounting, tax, legal, audit, or fraud certification. A blank Payout ID may be a normal pending transaction. Payout summary matching is only performed when date and currency identify one unambiguous payout group.

### Call to action
Request a paid one-period pilot. No Shopify login or bank login is required.

## Outreach draft (manual approval required)

Subject: Quick question about Shopify Payments payout reconciliation

Hi — I’m testing a small CSV-based service for Shopify merchants/bookkeepers. It checks Shopify Payments transaction exports (Net vs Amount minus Fee), groups transactions by payout, and produces a traceable exception digest.

I’m looking for a few operators who currently reconcile payouts manually. Would you be open to a 15-minute conversation about the last payout that took extra time to explain? This is research only; I won't ask for account access or customer data.

If the workflow is relevant, I can offer a fixed-price one-period pilot after we agree on the data handling and scope.

## Validation workflow

1. Build a list of 20 qualified prospects from permitted public business directories, communities that allow research participation, existing opt-in contacts, or referrals. Do not scrape or mass-message.
2. Send personalized, individually reviewed invitations. Human approval is required before every message.
3. Complete 5 problem interviews before changing product scope.
4. Ask about the most recent real reconciliation incident, not hypothetical interest.
5. Offer the fixed-price pilot only when the workflow and buyer authority are clear.
6. Record proposal, accepted commitment, invoice, and collected cash as separate states.

## Interview prompts

- Walk me through the last Shopify Payments payout you reconciled.
- What did not match, or what took the longest to explain?
- How did you find the cause? Which exports and tools did you use?
- How often does this happen, and how much time does one case take?
- What happens if the issue is not resolved before bookkeeping close?
- Who owns the workflow and who can approve a paid pilot?
- What would make an exception report trustworthy enough to use?
- What information would you refuse to share with an outside service?

Do not lead with the product demo. Let the buyer describe their existing workflow first.

## Funnel and stop-loss rules

Track these independently:
- Prospects identified.
- Personalized invitations sent.
- Replies.
- Qualified interviews completed.
- Prospects confirming a recent, recurring pain.
- Pilot offers sent.
- Paid commitments.
- Payments actually collected.
- Pilot completed and accepted.

Proceed to v0.3 only when:
- At least 5 qualified interviews are complete.
- At least 3 buyers commit to a paid pilot or pay a deposit.
- At least 2 pilots can be processed against source records and reviewed by the buyer.
- High-severity exception precision is at least 95% on manually verified pilot rows, with ambiguous cases explicitly separated.

Stop or reposition when fewer than 3 of 10 qualified prospects confirm recurring costly pain, or no qualified buyer will pay after 10 well-targeted conversations. Do not count compliments, waitlist signups, verbal interest, unpaid invoices, or projected revenue as sales.

## Privacy and approvals

- Obtain explicit written permission and agree on retention/deletion before receiving financial exports.
- Prefer redacted exports and collect only columns required by the adapter.
- Transfer only through a private approved channel; pCloud EU project folder is private storage, not a substitute for customer consent or a data-processing agreement.
- Never place customer exports or reports in the public GitHub repository.
- Define deletion date and access scope with each pilot customer.
- Human approval is required for outreach, price offers, public launch, invoices, and payment collection.
- Record revenue in the local cash ledger only after funds are actually received.

## Pilot tracker fields

Use a local-only sheet or CRM with: prospect_code, channel, qualification, interview_date, recurring_pain, time_per_case, current_workaround, buyer_authority, data_permission, offer_price, offer_date, commitment_status, cash_collected, pilot_status, verified_precision, customer_feedback, next_action.

Do not put customer names, emails, exports, or other personal data in public Git.
