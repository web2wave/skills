---
name: paywall-compliance
description: Audit and fix subscription paywalls and web2app funnels for compliance before launch or store submission. Checks auto-renewal and free-trial disclosures, recurring price and billing period clarity, purchase button wording, Terms / Privacy / Refund / Support links, cancellation clarity, dark patterns (fake countdown timers, fake scarcity, confirmshaming, pre-checked upsells), and mobile affordances (close/dismiss, Restore Purchases). Covers Apple App Store Review Guidelines 3.1.1 / 3.1.2 / 3.1.2(c), Google Play subscriptions, Visa/Mastercard subscription rules, Stripe / Paddle / FastSpring / Adyen requirements, FTC / ROSCA, California ARL, EU Consumer Rights Directive and UK DMCC Act. Works on HTML, URLs, Web2Wave funnel/paywall JSON, Markdown, JSX/TSX, Swift, Kotlin and Dart, with a zero-dependency Python checker and Web2Wave MCP audit and auto-fix. Use when asked if a paywall or funnel is compliant, why a store or PSP rejected it, or to fix it.
license: MIT
---

# Paywall compliance

Check whether a subscription paywall or web2app funnel meets store, card-network, PSP/MoR and
consumer-law expectations, explain every finding with evidence, and propose (or, with approval,
apply) fixes.

**Never certify compliance.** A clean result is a pre-screen, not legal advice and not a guarantee
of App Store / Google Play approval or PSP acceptance. Every report says so.

## When to use

- Before launching or scaling a web2app funnel or paywall.
- Before App Store / Google Play submission, or after a rejection under 3.1.1 / 3.1.2.
- Before PSP / Merchant-of-Record onboarding or review (Stripe, Paddle, FastSpring, Adyen).
- When reviewing a competitor-inspired funnel for dark patterns.
- When the user asks to fix compliance issues in a paywall.

## Inputs

| Input | How |
|---|---|
| Local file (HTML, JSON incl. Web2Wave exports, Markdown/text, JSX/TSX/JS/TS, Swift, Kotlin, Dart) | pass the path to the checker |
| Live URL | checker with the URL option, or a browser screenshot for visual review |
| Pasted copy | pipe to the checker via stdin |
| Web2Wave quiz/paywall in a project | Web2Wave MCP (see below) |

Pick the surface: web2app for web funnels and checkouts, ios or android for native
paywalls, all (default) when unsure.

## Workflow

1. **Identify the surface and markets.** Web2app, iOS or Android; where it sells (US, EU, UK,
   other) and who bills (store, PSP, MoR). Ask only if it changes the findings.
2. **Collect the screen as the user sees it.** Prefer rendered HTML or a screenshot over source when
   prices are injected at runtime. For Web2Wave, fetch the paywall/quiz screens JSON and the preview.
3. **Run the deterministic checker** (from this skill's directory):

   ```bash
   python3 scripts/check_compliance.py path/to/paywall.html --surface web2app
   python3 scripts/check_compliance.py funnel.json --surface web2app --format json
   python3 scripts/check_compliance.py PaywallView.swift --surface ios
   python3 scripts/check_compliance.py --url https://example.com/paywall --format json
   cat paywall.md | python3 scripts/check_compliance.py --stdin --stdin-name paywall.md
   ```

   Exit code 0 = no critical issues, 1 = at least one critical issue, 2 = input error.
4. **Review manually** what static text cannot prove, using the references:
   - [references/web2app-psp-rules.md](references/web2app-psp-rules.md): card networks, PSPs/MoRs,
     pre-payment disclosures, cancellation, descriptor and support visibility.
   - [references/consumer-law.md](references/consumer-law.md): ROSCA, California ARL, EU CRD /
     Omnibus / withdrawal waiver, UK DMCC, dark-pattern bans.
   - [references/app-stores.md](references/app-stores.md): Apple 3.1.1 / 3.1.2 / 3.1.2(c) / 3.1.3,
     regional external-purchase links, Google Play subscriptions, action-not-label checks.
   - [references/auto-fix-patterns.md](references/auto-fix-patterns.md): compliant copy and snippets.
   Check visual prominence (tiny or low-contrast disclosure), runtime behaviour of close / restore /
   links, real vs fake timers, truthful badges and reviews, and backend duties (confirmation emails,
   trial reminders, online cancellation).
5. **Write the report** in the 5-layer format below.
6. **Propose fixes** from auto-fix-patterns.md. Apply them only with the user's approval, then
   **re-run the checker** and show before/after.

## Report format (5 layers)

```markdown
# Paywall compliance report: {screen}

## 1. Verdict & Score
- Verdict: PASS | PASS WITH WARNINGS | FAIL
- Score: {0-100}
- Surface, markets, billing: ...

## 2. Critical Blockers
| Rule | Finding | Evidence | Source |
|---|---|---|---|

## 3. Warnings
| Rule | Severity | Finding | Evidence | Source |
|---|---|---|---|---|

## 4. Passed Checks
- RULE-ID: description
- Could not verify: ... (and how the user can check)

## 5. Actionable Auto-Fix Plan
1. RULE-ID: exact replacement copy / snippet (before -> after)

_Automated pre-screen, not legal advice and not a guarantee of store approval._
```

The checker's Markdown output already follows these five layers; add manual findings into the
same sections.

## Checker rules

| Rule | Checks | Default severity |
|---|---|---|
| AR-001 | Auto-renewal disclosure on subscription offers | critical |
| TR-001 | Trial / intro offer states price and period after it ends | critical |
| PR-001 | Recurring price and billing period stated | critical (high if no price found) |
| PR-002 | Per-day/per-week price without a billed total | medium |
| PR-003 | Struck-through price that is the future renewal price | high |
| CTA-001 | "Continue" / "Get my plan" / "Buy now" on a subscription | medium / high |
| CTA-002 | EU order button indicates obligation to pay (web2app) | low |
| LK-001 | Terms of Use link | critical |
| LK-002 | Privacy Policy link | critical |
| LK-003 | Refund / cancellation policy | high (web2app) / medium |
| LK-004 | Support / contact | medium |
| CX-001 | How to cancel explained (web2app) | medium |
| DP-001 | Countdown / urgency timer | medium (verify it is real) |
| DP-002 | Scarcity / pressure claims | medium |
| DP-003 | Confirmshaming | medium |
| UP-001 | Pre-checked add-ons, upsells, consent boxes, default-on toggles | critical / high |
| UI-001 | Close / dismiss exists and dismisses (mobile / modal) | high |
| UI-002 | Restore Purchases (mobile IAP) | critical (iOS) / medium |
| UI-003 | Subscription title / duration (App Store 3.1.2) | medium |
| UI-004 | Hidden or delayed close control | high |

Score = 100 − 25·critical − 12·high − 6·medium − 2·low (min 0). Any critical issue → FAIL; other
issues → PASS WITH WARNINGS.

Limits: static text heuristics can miss disclosures rendered as images, text injected by JavaScript,
or localized copy in other languages. Review screenshots for those.

## Using the Web2Wave MCP

If the **web2wave-mcp** server is connected, agents can audit and fix Web2Wave funnels directly.

**If the server exposes dedicated compliance tools**, prefer them:

- an audit tool (e.g. web2wave_audit_paywall_compliance) that takes a quiz/paywall id or
  screens JSON and returns the same verdict, score, issues and passed rules as the checker's JSON;
- an auto-fix tool (e.g. web2wave_fix_paywall_compliance) that proposes or applies compliant
  copy and missing legal elements.

Check the tool list first; tool names may differ. Use dry-run / propose mode when available, show
the proposed changes to the user, and apply only after approval.

**Otherwise, compose the audit from existing Web2Wave MCP tools:**

1. Find the funnel: list quizzes / paywalls in the project.
2. Read the screens JSON (quiz screens or paywall screens).
3. Save the JSON to a file and run
   python3 scripts/check_compliance.py screens.json --surface web2app --format json.
4. Get the preview URL and render the paywall screen to PNG to review visual prominence, hidden
   close controls and timers as the user sees them.
5. Build the 5-layer report.

**Fixing through the MCP:**

1. Draft the fixed screens JSON using auto-fix-patterns.md: add the renewal disclosure next to the
   purchase button, rename vague CTAs, append footer links (Terms, Privacy, Refund, Support), uncheck
   pre-checked boxes, remove fake timers.
2. Validate the JSON with the MCP's screens JSON validation tool.
3. Show the diff and get the user's approval.
4. Update the screens (quiz or paywall). Keep a note of the previous version; Web2Wave keeps version
   history that can be used to roll back.
5. Re-fetch the screens, re-run the checker, and re-render the preview to confirm.

Never publish or overwrite live funnel screens without explicit user approval, and never change
prices or products as part of a compliance fix without asking.

## Boundaries

- Not legal advice; recommend counsel for market-specific questions.
- Not conversion optimization.
- Does not send emails, submit apps or change live funnels on its own.
