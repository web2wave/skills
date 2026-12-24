# App Store and Google Play rules for paywalls

For paywalls inside iOS and Android apps that sell through in-app purchase / Play Billing, and for
apps that link out to a web checkout. Summaries of public guidelines; store review is done by people
and changes without notice. Say "Apple has rejected apps for this", not "Apple will reject".

## 1. Apple App Store Review Guidelines

### 3.1.1 In-App Purchase

- Unlocking features, subscriptions or content inside the app must use **in-app purchase**, except
  where the guidelines allow otherwise (reader apps, external purchase links in some regions, etc.).
- Apps may not use their own mechanisms (licence keys, QR codes) to unlock digital content.

### 3.1.2 Subscriptions

- Auto-renewable subscriptions must provide **ongoing value** and last at least 7 days.
- Subscriptions must work across the user's devices.
- Do not mislead users: no bait-and-switch pricing, no scams.

### 3.1.2(c) Subscription information

Before asking a customer to subscribe, clearly describe **what the user will get for the price**, and
meet the requirements of the relevant schedules and agreements (Schedule 2 of the Apple Developer
Program License Agreement). In practice, reviewers look for, on the paywall or purchase flow:

- **Title of the subscription** and **length of the subscription** (duration / billing period).
- **Price of the subscription**, and price per unit if appropriate.
- For free trials / intro offers: the trial length and what is charged afterwards.
- Functional links to the **Terms of Use (EULA)** and **Privacy Policy**.

Schedule 2 also covers that the subscription **renews automatically** unless cancelled, and how to
manage or cancel it.

### 3.1.3 Other purchase methods

Covers reader apps, multiplatform services, enterprise services, person-to-person services, goods
and services outside the app, and free stand-alone apps. Digital content consumed in the app
generally still needs IAP unless an exception or a regional link entitlement applies.

### Restore purchases

Apps selling non-consumable purchases or subscriptions must let users **restore purchases** (after a
reinstall or on a new device). A missing Restore Purchases button is a frequent rejection.

### 5.1.1 Privacy and 2.3 Accurate metadata

- A privacy policy link is required in App Store Connect and within the app.
- Screenshots and metadata must reflect the app; misleading "free" claims cause rejections.
- Design rules (section 4): apps that trick users into actions can be rejected.

## 2. External purchase links and web checkout (regional)

Rules change often and differ by storefront. Verify the current Apple/Google pages before relying on
them.

- **United States**: after rulings in Epic v. Apple (2021 injunction; contempt ruling in 2025), apps
  on the US storefront may include buttons or links directing users to external purchase options.
- **European Union**: under the **Digital Markets Act**, Apple offers alternative terms for external
  purchase links and alternative payment options, with entitlements, disclosure sheets and fees;
  the terms were revised after European Commission scrutiny.
- **Japan**: under the Mobile Software Competition Act (in force December 2025), Apple and Google
  opened alternative payment and link options under specific conditions.
- **Google Play**: alternative billing / external offers programs exist in several regions (EEA, US,
  others) with enrolment requirements.

**Web2app angle:** when an app links to a Web2Wave web checkout, the web checkout is governed by
consumer law and card-network/PSP rules ([web2app-psp-rules.md](web2app-psp-rules.md),
[consumer-law.md](consumer-law.md)), and the in-app link must follow the storefront's link rules.
The app still needs Restore for any IAP products.

## 3. Google Play

### Payments policy

- Apps selling digital goods or subscriptions in the app must use **Google Play Billing**, unless an
  eligible program or region allows alternatives.

### Subscriptions policy

- Clearly and accurately communicate the **terms of the offer**: cost, billing frequency, whether a
  subscription is required to use the app, and any free-trial or introductory pricing terms (how
  long, what it costs afterwards, how to cancel before being charged).
- The subscription cost and terms must not be hidden or ambiguous.
- Users must be able to **cancel** easily (Play subscriptions centre); apps should link to
  subscription management.

### Deceptive behaviour

- No misleading claims or UI that tricks users into purchases.

## 4. Action, not label: verify controls actually work

A label is not compliance. For each control, check the **action**:

| Control | Label check | Action check |
|---|---|---|
| Close / dismiss (X, "Not now", "Skip") | Present and visible on load | First tap dismisses the paywall or returns to the previous screen; does not open another offer, start a purchase, or need several taps |
| Restore Purchases | Present and legible | Calls the store restore API (StoreKit / Play Billing), shows success or "nothing to restore" |
| Terms / Privacy | Present | Opens the correct, reachable document |
| Purchase CTA | States the commitment | Starts the store purchase sheet with the price shown |
| Manage / cancel subscription | Present where the app manages billing | Opens store subscription management or account cancellation |

The checker can detect hidden close controls (display:none, the hidden attribute, delayed-close
identifiers) and close links that point to an upsell or offer, but runtime behaviour must be verified
by opening the screen (preview URL, simulator or device).

## 5. Mapping to checker rules

| Checker rule | Store basis |
|---|---|
| LK-001, LK-002 | Apple 3.1.2(c) + Schedule 2; privacy 5.1.1 |
| UI-002 | Restore purchases (Apple) |
| UI-003 | Apple 3.1.2(c) title and duration |
| UI-001, UI-004 | Rejections for hard-to-dismiss paywalls; deceptive UI |
| TR-001, PR-001, AR-001 | Apple 3.1.2(c); Google Play Subscriptions policy |
| CTA-001 | Google Play Subscriptions: no ambiguous terms |
