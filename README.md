# skills

Open-source [Agent Skills](https://agentskills.io) from [Web2Wave](https://web2wave.com) for building
and auditing web2app funnels, quizzes and paywalls.

## Available skills

| Skill | Description |
|---|---|
| [web2wave-funnel](web2wave-funnel/SKILL.md) | Build a complete Web2Wave marketing funnel from scratch — audiences, competitor research, ad creatives, quiz funnel and paywall — all through the Web2Wave MCP. |
| [paywall-compliance](paywall-compliance/SKILL.md) | Audit and fix subscription paywalls and web2app funnels for store, card-network, PSP/MoR and consumer-law compliance, including dark-pattern checks. |

## paywall-compliance

Checks:

- auto-renewal disclosure and trial-to-paid conversion terms
- recurring price and billing period clarity, per-day price framing, struck-through renewal prices
- purchase button wording vs a hidden subscription commitment
- Terms, Privacy, Refund and Support links; how to cancel
- dark patterns: countdown timers, fake scarcity, confirmshaming, pre-checked add-ons/upsells
- mobile affordances: close/dismiss (including hidden or delayed close), Restore Purchases

Inputs: HTML, URLs, Web2Wave funnel/paywall JSON, Markdown/text, JSX/TSX, Swift, Kotlin, Dart, stdin.

```
paywall-compliance/
├── SKILL.md
├── references/
│   ├── web2app-psp-rules.md
│   ├── consumer-law.md
│   ├── app-stores.md
│   └── auto-fix-patterns.md
├── scripts/check_compliance.py
└── tests/
```

### Install

Clone the repo, then copy the skill folder into your agent's skills directory:

```bash
git clone https://github.com/web2wave/skills.git
```

- **Cursor**: copy paywall-compliance to .cursor/skills/paywall-compliance in your project
  (or ~/.cursor/skills/paywall-compliance for all projects).
- **Claude Code**: copy it to .claude/skills/paywall-compliance (or ~/.claude/skills/paywall-compliance).
- **Codex**: copy it to .agents/skills/paywall-compliance (or ~/.codex/skills/paywall-compliance).

Then ask your agent, for example: "Check paywall.html for compliance" or "Audit my Web2Wave paywall
and propose fixes".

### CLI

The checker uses only the Python 3 standard library (3.8+).

```bash
python3 paywall-compliance/scripts/check_compliance.py paywall.html --surface web2app
python3 paywall-compliance/scripts/check_compliance.py funnel.json --format json
python3 paywall-compliance/scripts/check_compliance.py PaywallView.swift --surface ios
python3 paywall-compliance/scripts/check_compliance.py --url https://example.com/paywall
cat paywall.md | python3 paywall-compliance/scripts/check_compliance.py --stdin --stdin-name paywall.md
```

Options: --surface web2app|ios|android|all (default all), --format markdown|json
(default markdown). Exit code 0 = no critical issues, 1 = at least one critical issue, 2 = input error.

### Tests

```bash
python3 -m unittest discover -s paywall-compliance/tests -v
```

### Disclaimer

Automated pre-screen, not legal advice and not a guarantee of App Store / Google Play approval or
payment-provider acceptance.

## License

[MIT](LICENSE)
