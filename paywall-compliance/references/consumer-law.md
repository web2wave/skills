# Consumer law for subscriptions and paywalls

What regulators act on when a subscription is sold through a web2app funnel or a mobile paywall.
Summaries of public law, not legal advice: whether a rule applies depends on where you sell, who
bills, and facts a screen cannot show. Write findings as "regulators have acted on this" or
"this conflicts with X", never "this is illegal". Every report should say it is not legal advice.

## 1. United States

### ROSCA (Restore Online Shoppers' Confidence Act, 15 U.S.C. 8401-8405)

For online sales with a negative option (the seller interprets silence or lack of action as
acceptance, e.g. auto-renewing subscriptions and trials that convert):

1. **Clearly and conspicuously disclose all material terms** before obtaining billing information.
2. Obtain the consumer's **express informed consent** before charging.
3. Provide **simple mechanisms to stop recurring charges**.

FTC Act Section 5 (deceptive or unfair practices) is used alongside ROSCA.

### FTC Negative Option / "Click-to-Cancel" rule

The FTC amended its Negative Option Rule in 2024 to cover misrepresentations, consent and
click-to-cancel. In **July 2025 the Eighth Circuit vacated the amended rule** on procedural grounds.
ROSCA, FTC Act Section 5 and state laws still apply, and the FTC continues to enforce them. Do not
cite the vacated rule as binding; treat its substance (clear disclosure, consent, easy cancel) as
good practice aligned with ROSCA.

### California Automatic Renewal Law (Bus. & Prof. Code 17600 et seq.)

- Present automatic-renewal terms **clearly and conspicuously** before the purchase: that it renews
  until cancelled, the recurrence, the amount, how to cancel, and how to contact.
- Obtain **affirmative consent** to the automatic renewal terms.
- Send an **acknowledgement** with the terms and cancellation policy.
- Provide **online cancellation** for online sign-ups, easy to use.
- For free trials / promotional pricing, disclose how to cancel before paying and send notices in
  specified cases.
- Amended several times (including 2024 changes on reminders, consent records and cancellation).

Many other states have similar auto-renewal laws (e.g. New York, Vermont, Illinois, Colorado).

### FTC actions on dark patterns

The FTC's 2022 staff report "Bringing Dark Patterns to Light" lists fake urgency/scarcity,
confirmshaming, disguised ads, and difficult cancellation. Enforcement has targeted hidden
subscription terms and hard-to-cancel flows.

## 2. European Union

### Consumer Rights Directive (2011/83/EU)

- **Art. 6**: pre-contract information, including total price, duration, minimum duration and
  termination conditions.
- **Art. 8(2)**: if placing an order entails an obligation to pay, the button (or equivalent) must be
  labelled in an easily legible manner with words such as **"order with obligation to pay"** (or
  unambiguous equivalent such as "Subscribe and pay", "Buy now"). Otherwise the consumer is not bound.
- **Art. 9**: 14-day right of withdrawal for distance contracts.
- **Art. 16(m)**: the withdrawal right for **digital content** not supplied on a tangible medium is
  lost only if performance began with the consumer's **prior express consent** and acknowledgement
  that they lose the right. For **services**, Art. 14(3) requires payment proportionate to what was
  provided if the consumer asked for performance to start during the withdrawal period.
  A compliant checkout uses an **unchecked** checkbox: "I want immediate access and acknowledge that
  I lose my 14-day right of withdrawal once access starts." Never pre-tick it.
- **Art. 22**: extra payments require the consumer's express consent; **pre-ticked boxes** for extras
  are not allowed.
- **Art. 11a** (added by Directive (EU) 2023/2673, applicable from **19 June 2026**): traders
  concluding distance contracts through an online interface must provide a **withdrawal function**
  (e.g. a clearly labelled "withdraw from contract here" button) for the withdrawal period.

### Omnibus Directive (EU) 2019/2161 and price reduction rules

- Price-reduction announcements must show the prior price as the lowest price in the previous 30 days.
- Consumer reviews: say whether and how you ensure reviews are from real customers.
- Personalised pricing disclosure.

### Unfair Commercial Practices Directive (2005/29/EC)

- Misleading actions/omissions (Arts. 6-7): hiding the recurring nature or total price.
- Aggressive practices (Arts. 8-9): pressure, obstacles to leaving.
- Annex I blacklist includes: **falsely stating that a product is available only for a very limited
  time** (point 7), describing a product as free when it is not (point 20), fake prizes.

### Digital Services Act (dark patterns, Art. 25)

Online platform interfaces must not be designed to deceive, manipulate or materially distort users'
decisions. Commission guidance on dark patterns also informs enforcement.

## 3. United Kingdom

### DMCC Act 2024 (Digital Markets, Competition and Consumers Act)

- Part 4 Chapter 2 creates a dedicated **subscription contracts** regime: pre-contract information,
  reminder notices, cooling-off periods, and easy exit ("straightforward" cancellation).
  Commencement has been phased; check which subscription duties are in force when you audit.
- Part 4 Chapter 1 replaces the Consumer Protection from Unfair Trading Regulations: misleading
  actions/omissions, aggressive practices, and a blacklist in **Schedule 20** (including false limited
  availability and fake urgency, fake reviews).
- The CMA enforces consumer law directly with fines under the DMCC Act.

### Consumer Contracts Regulations 2013

UK equivalent of the CRD: pre-contract information, 14-day cancellation, digital-content waiver.

## 4. Dark-pattern bans and how to judge them

| Pattern | What to look for | Compliant alternative |
|---|---|---|
| **Fake countdown timer** | Timer that resets on reload, restarts for the same visitor, or does not end the discount | Remove it, or bind it to a real deadline that ends the offer for good |
| **Fake scarcity** | "Only 3 spots left", "12 people viewing" without basis | Remove, or show only real, verifiable limits |
| **Fake / inflated discount** | Struck-through price never charged; striking through the future renewal price | Strike through only a genuine former price; show the renewal price plainly |
| **Pre-checked upsells / add-ons** | Checked boxes or default-on toggles adding paid extras or marketing consent | Unchecked, explicit opt-in |
| **Confirmshaming** | "No, I don't want to be healthy" | Neutral "Not now" / "No thanks" |
| **Hidden close / forced continuity** | Close button hidden, delayed, tiny, or opening another offer | Visible close from the start that dismisses |
| **Disguised subscription** | "Continue"/"Get my plan"/"Buy now" on a recurring charge; per-day price louder than billed total | Button and copy that state the subscription; billed total most prominent |
| **Obstructed cancellation** | Cancel only by phone/email/chat, many retention screens | Online self-serve cancellation |

## 5. Mapping to checker rules

| Checker rule | Main legal basis |
|---|---|
| AR-001 | ROSCA s.8403(1); California ARL; CRD Art. 6; DMCC misleading omissions |
| TR-001 | ROSCA; California ARL; CRD Art. 6 |
| PR-001, PR-002, PR-003 | ROSCA; UCPD Arts. 6-7; Omnibus price rules |
| CTA-001, CTA-002 | ROSCA s.8403(2); CRD Art. 8(2) |
| UP-001 | CRD Art. 22; UK CCRs reg. 40 |
| DP-001, DP-002 | UCPD Annex I point 7; DMCC Sch. 20; FTC Act s.5 |
| DP-003, UI-001, UI-004 | UCPD Arts. 8-9; FTC Act s.5 |
| CX-001 | ROSCA s.8403(3); California ARL; CRD Art. 11a |
