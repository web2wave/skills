# Auto-fix patterns

Concrete, compliant copy and snippets for each checker rule. Replace {placeholders} with the real
plan data. Never invent prices, trial lengths, guarantees or legal entity names: take them from the
price objects, the product settings or the user.

Auto-fix rules for agents:

1. Fix **copy and missing elements**; do not change prices, products or funnel logic without asking.
2. Keep the existing design; add disclosures near the purchase button in readable body text.
3. Re-run the checker after fixing and show before/after.
4. On Web2Wave, apply changes only with the user's approval (see SKILL.md, MCP section).

## AR-001 Auto-renewal disclosure

> Your subscription renews automatically at {price} every {period} until you cancel. You can cancel
> anytime in your account settings or by contacting {support_email}.

Short form for mobile:

> {price}/{period}. Renews automatically until cancelled.

## TR-001 Trial / intro offer terms

> {trial_days}-day free trial, then {price}/{period}. Cancel at least 24 hours before the trial ends
> to avoid being charged.

> Intro offer: {intro_price} for the first {intro_period}, then {price}/{period}. Renews automatically.

## PR-001 / PR-002 Price and period

Before: "$39.99" or "$0.44 per day"
After:

> **$39.99 every 3 months**
> about $0.44/day

## PR-003 Struck-through price

Before: ~~$59.99~~ then $59.99/year
After: "First year $29.99, then $59.99/year"

## CTA-001 / CTA-002 Button wording

| Before | After |
|---|---|
| Continue | Start 7-day free trial |
| Get my plan | Subscribe for $39.99 / 3 months |
| Buy now (recurring) | Subscribe and pay $9.99/month |
| Unlock now | Start my subscription |

## LK-001..LK-004 Footer links

HTML:

```html
<footer class="paywall-legal">
  <a href="{terms_url}">Terms of Use</a> ·
  <a href="{privacy_url}">Privacy Policy</a> ·
  <a href="{refund_url}">Refund Policy</a> ·
  <a href="mailto:{support_email}">Contact support</a>
</footer>
```

Web2Wave screens JSON (append to the paywall screen's content array):

```json
{
  "type": "paragraph",
  "content": "<a href=\"{terms_url}\">Terms of Use</a> · <a href=\"{privacy_url}\">Privacy Policy</a> · <a href=\"{refund_url}\">Refund Policy</a> · <a href=\"mailto:{support_email}\">Support</a>"
}
```

Mobile (SwiftUI):

```swift
HStack {
    Link("Terms of Use", destination: termsURL)
    Link("Privacy Policy", destination: privacyURL)
    Button("Restore Purchases") { Task { try? await AppStore.sync() } }
}
```

## CX-001 How to cancel

> Cancel anytime: open Account, then Subscription, then Cancel, or email {support_email}. You keep
> access until the end of the paid period.

## DP-001 Countdown timer

- If the deadline is not real: remove the timer block.
- If it is real: tie it to the deadline, end the discount at zero, and do not restart on reload.
  Say what happens: "Launch price ends {date}."

## DP-002 Scarcity

Before: "Only 3 spots left!"
After: remove, or use a real limit: "Offer valid until {date}".

## DP-003 Confirmshaming

Before: "No thanks, I don't want to lose weight"
After: "Not now"

## UP-001 Pre-checked add-ons / consent

HTML before: an input with type="checkbox" and the checked attribute, labelled "Add personal coach for $9.99".
After: the same input without checked, labelled "Add personal coach for $9.99 (optional)".

Web2Wave JSON: set "checked": false (or remove "default_checked": true).

EU digital-content withdrawal waiver (unchecked):

```html
<label><input type="checkbox" name="withdrawal_waiver" required>
I request immediate access to the digital content and acknowledge that I lose my 14-day right of
withdrawal once access begins.</label>
```

## UI-001 / UI-004 Close and dismiss

```html
<button class="close" aria-label="Close" onclick="closePaywall()">×</button>
```

```swift
Button(action: { dismiss() }) { Image(systemName: "xmark") }
    .accessibilityLabel("Close")
```

Show it immediately; the first tap must dismiss.

## UI-002 Restore Purchases

> Restore Purchases

Must call StoreKit AppStore.sync() / restoreCompletedTransactions or Play Billing
queryPurchasesAsync and show the result.

## Full disclosure block (web2app checkout)

```html
<p class="billing-disclosure">
  {trial_days}-day free trial, then {price} every {period}. Your subscription renews automatically
  until you cancel. Cancel anytime in your account settings or at {support_email}.
  By subscribing you agree to our <a href="{terms_url}">Terms of Use</a> and
  <a href="{privacy_url}">Privacy Policy</a>. See our <a href="{refund_url}">Refund Policy</a>.
</p>
```
