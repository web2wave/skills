# Web2App checkout: card networks, PSPs and Merchants of Record

Rules that apply when a subscription is sold on the **web** (a web2app funnel, a web checkout,
a payment link) and billed through a card network and a PSP or Merchant of Record (MoR) such as
Stripe, Paddle, FastSpring, Adyen, Primer or Solidgate. Store in-app purchase rules are in
[app-stores.md](app-stores.md); consumer statutes are in [consumer-law.md](consumer-law.md).

This is a working summary of public rules, not legal advice. Card-network and PSP rules are
contractual: breaking them can lead to monitoring programs, fines, frozen payouts or account
closure even when no regulator has acted. Always check the current text of each provider's terms.

## 1. Why web2app funnels get extra scrutiny

- The buyer pays by card or wallet on a web page, often after an ad click, before installing the app.
- Trials, intro prices and "personal plan" framing are common, and so are disputes.
- Chargebacks and fraud-monitoring thresholds (e.g. Visa's dispute monitoring programs, Mastercard's
  excessive chargeback programs) are driven largely by "I didn't know I was subscribed" and
  "I couldn't cancel" complaints. Clear disclosures are also dispute prevention.

## 2. Card-network rules for recurring / negative-option billing

### Visa (Visa Core Rules, "negative option" / trial and subscription transactions)

Visa requires merchants that offer trials, introductory or promotional periods that convert into
paid subscriptions to:

- **Disclose** the terms of the trial/promotion and how to cancel **before** the cardholder agrees,
  clearly and conspicuously.
- Get **express consent** to the recurring charges (agreement to the terms).
- Send a **confirmation** (email or SMS) after sign-up with the terms, the cancellation method and
  a receipt; and send a **reminder** before the trial ends / before the first charge for trials of a
  certain length (Visa's rules set specific windows, e.g. for trials longer than 7 days), and before
  renewal for longer billing cycles.
- Provide an **online cancellation** method that is easy to find and use.
- Use correct transaction indicators for recurring/credential-on-file transactions.

### Mastercard (standards for subscription / negative-option billing)

Mastercard similarly requires:

- Clear disclosure of the subscription terms (amount, frequency, trial length, cancellation) at
  enrolment.
- Cardholder consent to recurring billing.
- A confirmation with the terms and how to cancel.
- Advance notice before a trial converts or a subscription renews in defined cases.
- An easy way to cancel, including online.

**Paywall implication:** the screen must show, before payment details are entered, that it is a
subscription, the amount and frequency, the trial length and post-trial price, and how to cancel.
Email/SMS confirmations and reminders are backend obligations: list them in the report as
"verify outside the paywall".

## 3. PSP and Merchant-of-Record requirements

| Provider | Role | What they check on subscription checkouts (summary) |
|---|---|---|
| **Stripe** | PSP (you are merchant of record) | Stripe's restricted-business rules prohibit unfair, deceptive or abusive practices. Checkout/Payment Links can show terms, and Stripe recommends clear recurring terms and easy cancellation (Customer Portal). Radar/dispute rates affect the account. You own consumer-law compliance. |
| **Paddle** | MoR | Paddle's acceptable-use and seller policies require transparent pricing and subscription terms, clear trial terms, refund policy, and prohibit deceptive marketing. Paddle reviews the website/checkout before and during onboarding; missing terms, privacy, refund policy or contact details are common blockers. |
| **FastSpring** | MoR | Requires accurate product descriptions and pricing, visible terms, privacy and refund policies, and contact information; reviews store setup for compliance. |
| **Adyen** | PSP / platform | Prohibited and restricted list bars illegal or deceptive business models; scheme rules for recurring payments apply; risk team monitors disputes and complaints. |
| **Primer / orchestration** | Orchestration layer | Routes to PSPs; the underlying PSP and network rules still apply. |

Common MoR onboarding checklist (Paddle, FastSpring): working site, product description, pricing
visible, **Terms**, **Privacy Policy**, **Refund Policy**, **contact/support** details, business
identity, and no misleading claims.

## 4. Mandatory pre-payment disclosures (checklist)

Place these **before** the buyer enters card details or taps a wallet button, close to the purchase
button, in readable type (not tiny, low-contrast, or hidden behind "more"):

1. That the purchase is a **subscription** that **renews automatically**.
2. The **amount charged today** and the **recurring amount**.
3. The **billing frequency** (every month, every 3 months, yearly).
4. For trials/intro offers: **trial length**, **when the first charge happens**, the **price after**.
5. **How to cancel** (self-serve account page, support email) and any deadline to avoid the charge.
6. **Refund / money-back** terms, if a guarantee is advertised, matching the refund policy.
7. Links to **Terms**, **Privacy Policy**, **Refund Policy** and **support** contact.
8. Who charges: the legal entity / statement descriptor the buyer will see.

## 5. Cancellation, refunds and support visibility

- Cancellation must be possible online and as easy as signing up (see ROSCA / California ARL in
  consumer-law.md). Say where: "Cancel anytime in account settings".
- Refund policy must be reachable from the paywall/checkout and consistent with advertised guarantees.
- Show a support email or contact link on the paywall footer, checkout and receipts; buyers who
  cannot reach support file chargebacks.

## 6. Descriptor and receipt clarity

- Statement descriptor should match the brand the buyer saw in the funnel/app.
- Receipt/confirmation email repeats plan, price, period, renewal, cancellation link and support.
- Trial reminders reduce "forgot to cancel" disputes.

## 7. Mapping to checker rules

| Checker rule | Network / PSP expectation |
|---|---|
| AR-001 | Disclose auto-renewal before consent |
| TR-001 | Disclose trial length and post-trial price |
| PR-001 / PR-002 | Clear recurring price and period; billed total prominent |
| CTA-001 / CTA-002 | Express consent through a button that signals the commitment |
| LK-001..LK-004 | Terms, privacy, refund policy, support reachable (MoR onboarding) |
| CX-001 | Cancellation method disclosed |
| UP-001 | No paid extras added without consent |
| DP-001 / DP-002 | No deceptive urgency (unfair/deceptive practices) |
