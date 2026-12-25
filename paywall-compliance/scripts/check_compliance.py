#!/usr/bin/env python3
"""Deterministic paywall / web2app funnel compliance checker.

Zero dependencies (Python 3.8+ standard library only).

    python3 check_compliance.py paywall.html
    python3 check_compliance.py funnel.json --surface web2app --format json
    python3 check_compliance.py PaywallView.swift --surface ios
    python3 check_compliance.py --url https://example.com/paywall
    cat paywall.md | python3 check_compliance.py --stdin

Exit codes: 0 = no critical issues, 1 = at least one critical issue,
2 = usage or input error.

Static text/structure heuristics: a pre-screen, not legal advice and not a
guarantee of App Store / Google Play approval.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser

VERSION = "1.0.0"

SEVERITY_WEIGHT = {"critical": 25, "high": 12, "medium": 6, "low": 2}
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

RULES = {
    "AR-001": ("disclosure", "Auto-renewal is disclosed before purchase"),
    "TR-001": ("disclosure", "Trial / intro offer states what happens when it ends"),
    "PR-001": ("pricing", "Recurring price and billing period are stated"),
    "PR-002": ("pricing", "Billed amount is shown alongside any per-day/per-week price"),
    "PR-003": ("pricing", "Struck-through price is not the future renewal price"),
    "CTA-001": ("consent", "Purchase button does not hide the subscription commitment"),
    "CTA-002": ("consent", "Order button makes the obligation to pay explicit (EU CRD Art. 8(2))"),
    "LK-001": ("legal_links", "Terms of Use / Terms of Service link is present"),
    "LK-002": ("legal_links", "Privacy Policy link is present"),
    "LK-003": ("legal_links", "Refund / cancellation policy is reachable"),
    "LK-004": ("legal_links", "Support / contact information is reachable"),
    "CX-001": ("cancellation", "How to cancel is explained"),
    "DP-001": ("dark_patterns", "No urgency countdown timer"),
    "DP-002": ("dark_patterns", "No fake scarcity or pressure claims"),
    "DP-003": ("dark_patterns", "No confirmshaming decline copy"),
    "UP-001": ("consent", "No pre-checked add-ons, upsells or consent boxes"),
    "UI-001": ("ui_affordances", "Close / dismiss affordance exists and dismisses"),
    "UI-002": ("ui_affordances", "Restore Purchases is available (mobile IAP)"),
    "UI-003": ("ui_affordances", "Subscription title / duration shown (App Store 3.1.2)"),
    "UI-004": ("ui_affordances", "No hidden or delayed close control"),
}

MOBILE_ONLY = {"UI-002", "UI-003"}
WEB_ONLY = {"CX-001"}

CUR = "$\u20ac\u00a3\u00a5\u20b9\u20bd\u20a9"
PRICE = (r"(?:[" + CUR + r"]\s?\d+(?:[.,]\d{1,2})?"
         r"|\b\d+(?:[.,]\d{1,2})?\s?(?:[" + CUR + r"]|USD|EUR|GBP|CAD|AUD)\b)")
PRICE_RE = re.compile(PRICE, re.I)
PERIOD_RE = re.compile(
    r"(?:/|per\s+|a\s+|every\s+|each\s+|billed\s+(?:every\s+)?)\s*(?:\d+\s*)?"
    r"(?:day|week|month|quarter|year|mo|yr|wk)s?\b"
    r"|\b(?:daily|weekly|monthly|quarterly|yearly|annually|annual)\b"
    r"|\b\d+[-\s](?:day|week|month|year)s?\s+(?:plan|subscription|access|membership)\b"
    r"|\b(?:\d+|one|three|six|twelve)[-\s](?:month|week|year)s?\b",
    re.I,
)
PER_UNIT_RE = re.compile(PRICE + r"\s*(?:/|per\s+|a\s+)\s*(?:day|week|wk)\b", re.I)
BILLED_TOTAL_RE = re.compile(
    r"\b(?:billed|charged|you(?:'ll| will)? pay|total)\b[^.]{0,40}?" + PRICE, re.I)
SUBSCRIPTION_RE = re.compile(
    r"\b(?:subscri\w*|auto[-\s]?renew\w*|renew\w*|recurring|membership|premium|"
    r"free trial|trial|monthly|weekly|yearly|annual\w*|billed)\b"
    r"|/\s?(?:month|week|year|mo|yr)\b|\bper\s+(?:month|week|year)\b",
    re.I,
)
AUTORENEW_RE = re.compile(
    r"auto[-\s]?renew\w*|automatically renew\w*|renews? automatically|"
    r"will (?:automatically )?renew|renews? (?:every|each|at|for|until)|"
    r"recurring (?:billing|payment|charge|subscription)|charged automatically|"
    r"until (?:you )?cancel|unless (?:you )?cancel",
    re.I,
)
TRIAL_RE = re.compile(
    r"\b(?:free trial|\d+[-\s]days?(?: free)? trial|\d+[-\s]days? free|"
    r"try (?:it )?(?:for )?free|start (?:my |your )?free trial|free for \d+|"
    r"[$]\s?0(?:\.00)? (?:today|now)|intro(?:ductory)? (?:offer|price)|"
    r"first (?:week|month) for)\b",
    re.I,
)
TRIAL_CONVERSION_RE = re.compile(
    r"(?:\bthen\b|\bafter (?:the |your )?(?:\d+[-\s]day )?(?:free )?trial\b|\bafter \d+ days?\b|"
    r"\bonce (?:the |your )?trial ends\b)[^.]{0,80}?" + PRICE +
    r"|" + PRICE + r"[^.]{0,40}?\b(?:after|following) (?:the |your )?(?:\d+[-\s]day )?(?:free )?trial\b"
    r"|\b(?:will be|you'll be|you will be) (?:automatically )?charged\b",
    re.I | re.S,
)
ONE_TIME_CTA_RE = re.compile(
    r"\b(?:buy now|buy it now|purchase now|pay now|get (?:it|the plan|access|my plan)(?: now)?|"
    r"claim (?:my |your )?(?:plan|offer|discount)|unlock (?:now|access|my plan)|"
    r"start now|order now|yes,? i want)\b",
    re.I,
)
VAGUE_CTA_RE = re.compile(
    r"^\s*(?:continue|next|get started|start|let'?s go|go|proceed|submit)\s*[\u2192>!\u00bb]*\s*$", re.I)
EXPLICIT_CTA_RE = re.compile(r"subscri|\btrial\b|\bpay\b|purchase|upgrade|\bjoin\b|" + PRICE, re.I)
ORDER_CTA_RE = re.compile(r"subscri|\btrial\b|\bbuy\b|\bpay\b|purchase|order with obligation to pay", re.I)
TERMS_RE = re.compile(
    r"terms (?:of (?:use|service)|and conditions|&amp; conditions|& conditions|\(eula\))|"
    r"\bterms\b|\beula\b|user agreement|licen[cs]e agreement|/terms",
    re.I,
)
PRIVACY_RE = re.compile(r"privacy|/privacy", re.I)
REFUND_RE = re.compile(
    r"refund|money[- ]back|cancellation policy|subscription policy|return policy|/refund", re.I)
SUPPORT_RE = re.compile(
    r"\bsupport\b|\bcontact\b|[\w.+-]+@[\w-]+\.[a-z]{2,}|help cent(?:er|re)|\bhelp\b|"
    r"customer (?:service|care)|mailto:",
    re.I,
)
CANCEL_HOWTO_RE = re.compile(
    r"cancel (?:anytime|any time|at any time|online|in (?:your )?(?:account|settings|profile)|"
    r"from (?:your )?(?:account|settings|profile)|via|through|by (?:email|e-mail|contacting)|"
    r"with one click|in one click)|how to cancel|manage (?:your )?subscription|"
    r"account settings|subscription settings",
    re.I,
)
COUNTDOWN_RE = re.compile(
    r"\bcountdown\b|\btimer\b|\bexpires? in\b|\boffer ends in\b|\bends in\b|"
    r"\bprice reserved for\b|\breserved for\b|\bhurry\b|\b\d{1,2}:\d{2}(?::\d{2})?\b",
    re.I,
)
SCARCITY_RE = re.compile(
    r"only \d+ (?:spots?|places?|seats?|left|remaining)|\d+ (?:spots?|places?|seats?) (?:left|remaining)|"
    r"limited (?:spots?|places?|seats?|availability)|last chance|almost sold out|"
    r"\d+ people (?:are )?(?:viewing|looking)|selling (?:out )?fast|don'?t miss out|"
    r"today only|price (?:will )?(?:go|goes) up",
    re.I,
)
CONFIRMSHAME_RE = re.compile(
    r"no,? (?:thanks,? )?i (?:don'?t|do not) want to (?:be|get|lose|save|improve|succeed|have)|"
    r"i (?:prefer|want) to (?:stay|remain|be) (?:fat|poor|unhappy|stressed|overweight|unhealthy|broke)|"
    r"i(?:'ll| will) (?:stay|remain) (?:fat|poor|unhappy|stressed|overweight|unhealthy|broke)|"
    r"no,? i (?:hate|like wasting)",
    re.I,
)
RESTORE_RE = re.compile(r"\brestore\b", re.I)
CLOSE_WORD_RE = re.compile(
    r"^\s*(?:close|dismiss|skip|not now|maybe later|no,? thanks|later|x|\u00d7|\u2715|\u2716|\u2717|\u2573)\s*$",
    re.I,
)
CLOSE_HINT_RE = re.compile(r"close|dismiss|\bskip\b|not[-_ ]?now|maybe[-_ ]?later|no[-_ ]?thanks", re.I)
DELAYED_CLOSE_RE = re.compile(
    r"close[_-]?(?:delay|after|timeout)|delay(?:ed)?[_-]?close|showClose(?:Button)?After|"
    r"hideClose|closeHidden|close[_-]?hidden",
    re.I,
)
SUB_TITLE_RE = re.compile(r"\b(?:premium|pro|plus|gold|vip|subscription|membership|plan|access)\b", re.I)
ADDON_WORDS_RE = re.compile(
    r"\badd\b|add[- _]?on|upsell|upgrade|extra|bonus|insurance|protection|priority|bundle|"
    r"coach|e-?book|guide|meal plan|order bump|bump|newsletter|marketing|"
    r"agree|accept|consent|terms|toggle|switch",
    re.I,
)

BUTTONISH_KEYS = {"button", "buttons", "cta", "cta_text", "button_text", "buttontext",
                  "action_text", "submit_text", "primary_button"}
LINKISH_KEYS = {"href", "url", "link", "links", "to"}
CHECKED_KEYS = {"checked", "default_checked", "defaultchecked", "prechecked", "pre_checked",
                "preselected", "pre_selected", "default_on", "is_checked",
                "selected_by_default", "initially_checked"}
TIMER_TYPE_RE = re.compile(r"timer|countdown", re.I)
CLOSE_TYPE_RE = re.compile(r"close|dismiss|^skip", re.I)
HIDDEN_STYLE_RE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0+)?\s*(?:;|$)", re.I)

CODE_EXT = {".swift", ".kt", ".kts", ".dart", ".jsx", ".tsx", ".js", ".ts", ".m", ".java"}
HTML_EXT = {".html", ".htm", ".xhtml", ".vue", ".svelte"}
JSON_EXT = {".json"}


def _clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _snippet(s, pos, width=60):
    return _clean(s[max(0, pos - width):pos + width])


class Doc:
    """Normalised view of one input."""

    def __init__(self, source, kind):
        self.source = source
        self.kind = kind
        self.texts = []
        self.buttons = []
        self.links = []
        self.checkboxes = []
        self.timers = []
        self.strike = []
        self.close = []
        self.hidden_close = []
        self.close_actions = []
        self.raw = ""

    @property
    def text(self):
        return _clean(" ".join(t for t in self.texts if t))


VOID = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "area", "col", "path"}


def _strike_style(style):
    return "line-through" in (style or "").lower()


class _HTMLDoc(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "head", "title"}

    def __init__(self, doc):
        super().__init__(convert_charrefs=True)
        self.doc = doc
        self.stack = []
        self.skip_depth = 0

    @staticmethod
    def _attrs(attrs):
        return {k.lower(): (v if v is not None else "") for k, v in attrs}

    @staticmethod
    def _is_hidden(a):
        return ("hidden" in a or a.get("aria-hidden", "").lower() == "true"
                or bool(HIDDEN_STYLE_RE.search(a.get("style", ""))))

    def _hidden_now(self):
        return any(e["hidden"] for e in self.stack)

    def _record_close(self, a, ident, hidden):
        action = " ".join(x for x in [a.get("href", ""), a.get("onclick", ""), a.get("data-action", "")] if x)
        if hidden or self._hidden_now():
            self.doc.hidden_close.append(_clean(ident) or "hidden close")
        else:
            self.doc.close.append(_clean(ident) or "close control")
            self.doc.close_actions.append(action)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        a = self._attrs(attrs)
        cls = a.get("class", "")
        ident = " ".join(v for v in [cls, a.get("id", ""), a.get("data-testid", ""),
                                     a.get("aria-label", ""), a.get("title", "")] if v)
        if tag in self.SKIP:
            self.skip_depth += 1
            if tag not in VOID:
                self.stack.append({"tag": tag, "hidden": False, "skip": True})
            return
        if self.skip_depth:
            return
        hidden = self._is_hidden(a)
        entry = {"tag": tag, "hidden": hidden}

        if tag == "img":
            alt = _clean(a.get("alt", ""))
            if alt and not self._hidden_now() and not hidden:
                self.doc.texts.append(alt)
            if CLOSE_HINT_RE.search(ident + " " + alt):
                self._record_close(a, ident or alt, hidden)
            return

        role = a.get("role", "").lower()
        itype = a.get("type", "").lower()
        if tag == "input":
            if itype in {"submit", "button"}:
                label = _clean(a.get("value", ""))
                if label:
                    self.doc.buttons.append(label)
            elif itype == "checkbox":
                self.doc.checkboxes.append({"checked": "checked" in a, "label": "",
                                            "context": _clean(ident) or "checkbox", "id": a.get("id", "")})
            return

        is_button = tag == "button" or role == "button"
        if is_button:
            entry["button"] = {"text": [], "ident": ident, "attrs": a, "hidden": hidden}
            if CLOSE_HINT_RE.search(ident):
                self._record_close(a, ident, hidden)
        elif CLOSE_HINT_RE.search(cls + " " + a.get("id", "") + " " + a.get("aria-label", "")) \
                and tag in {"div", "span", "i", "a"}:
            self._record_close(a, ident, hidden)
        if tag == "a":
            entry["link"] = {"href": a.get("href", ""), "text": []}
        if tag == "label":
            entry["label"] = {"for": a.get("for", ""), "text": []}
        if tag in {"s", "del", "strike"} or _strike_style(a.get("style", "")) or \
                re.search(r"\b(?:strike|strikethrough|line-through|old-price|crossed|was-price)\b", cls, re.I):
            entry["strike"] = []

        if TIMER_TYPE_RE.search(cls + " " + a.get("id", "") + " " + a.get("data-type", "")) or \
                "data-countdown" in a or "data-timer" in a:
            self.doc.timers.append("<" + tag + " " + _clean(cls + " " + a.get("id", "")) + ">")
        if DELAYED_CLOSE_RE.search(ident + " " + " ".join(a.keys())):
            self.doc.hidden_close.append("delayed close: " + _clean(ident))

        if tag not in VOID:
            self.stack.append(entry)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in VOID:
            return
        idx = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                idx = i
                break
        if idx is None:
            return
        closing = self.stack[idx:]
        del self.stack[idx:]
        for e in closing:
            if e.get("skip"):
                self.skip_depth = max(0, self.skip_depth - 1)
                continue
            if e.get("button") is not None:
                b = e["button"]
                label = _clean(" ".join(b["text"])) or _clean(b["attrs"].get("aria-label", ""))
                if label:
                    self.doc.buttons.append(label)
                    if CLOSE_WORD_RE.match(label):
                        if b["hidden"]:
                            self.doc.hidden_close.append(label)
                        elif label not in self.doc.close:
                            self.doc.close.append(label)
                            self.doc.close_actions.append(b["attrs"].get("onclick", ""))
            if e.get("link") is not None:
                text = _clean(" ".join(e["link"]["text"]))
                self.doc.links.append((e["link"]["href"], text))
                if CLOSE_WORD_RE.match(text) and text not in self.doc.close:
                    self.doc.close.append(text)
                    self.doc.close_actions.append(e["link"]["href"])
            if e.get("strike") is not None:
                s = _clean(" ".join(e["strike"]))
                if s:
                    self.doc.strike.append(s)
            if e.get("label") is not None:
                lb = e["label"]
                text = _clean(" ".join(lb["text"]))
                target = None
                if lb["for"]:
                    for cb in self.doc.checkboxes:
                        if cb["id"] and cb["id"] == lb["for"]:
                            target = cb
                if target is None:
                    target = next((cb for cb in reversed(self.doc.checkboxes) if not cb["label"]), None)
                if target is not None:
                    target["label"] = _clean(target["label"] + " " + text)

    def handle_data(self, data):
        if self.skip_depth or self._hidden_now():
            return
        t = _clean(data)
        if not t:
            return
        self.doc.texts.append(t)
        for e in self.stack:
            if e.get("button") is not None:
                e["button"]["text"].append(t)
            if e.get("link") is not None:
                e["link"]["text"].append(t)
            if e.get("label") is not None:
                e["label"]["text"].append(t)
            if e.get("strike") is not None:
                e["strike"].append(t)


def _scan_framework_defaults(content, doc):
    """defaultChecked / checked={true} / default-on toggle state in component code."""
    for m in re.finditer(r"\bdefaultChecked\b(?!\s*=\s*\{\s*false\s*\})|\bchecked\s*=\s*\{\s*true\s*\}", content):
        doc.checkboxes.append({"checked": True, "label": _snippet(content, m.start(), 120),
                               "context": "defaultChecked"})
    pats = [
        (r"@State\s+(?:private\s+)?var\s+(\w*(?:[tT]oggle|[eE]nabled|[aA]dd[oO]n|[uU]psell|[aA]gree|[aA]ccepted|[cC]hecked|[oO]pt[iI]n)\w*)\s*(?::\s*Bool\s*)?=\s*true",
         "Swift @State = true"),
        (r"\bbool\s+(_?\w*(?:[tT]oggle|[eE]nabled|[aA]dd[oO]n|[uU]psell|[aA]gree|[aA]ccepted|[cC]hecked|[oO]pt[iI]n)\w*)\s*=\s*true",
         "Dart bool = true"),
    ]
    for pat, label in pats:
        for m in re.finditer(pat, content):
            doc.checkboxes.append({"checked": True, "label": m.group(1), "context": label})
    for m in re.finditer(r"mutableStateOf\(\s*true\s*\)|useState(?:<boolean>)?\(\s*true\s*\)", content):
        ctx = content[max(0, m.start() - 120):m.start() + 250]
        if re.search(r"toggle|switch|check|addon|add-on|upsell|agree", ctx, re.I):
            doc.checkboxes.append({"checked": True, "label": _snippet(content, m.start(), 100),
                                   "context": "state initialised to true"})


def _attach_wrapped_labels(content, doc):
    """Fill labels for checkboxes wrapped in <label> that have no explicit label."""
    boxes = re.findall(r"<label\b[^>]*>(.*?)</label>", content, re.I | re.S)
    wrapped = [b for b in boxes if re.search(r"type\s*=\s*[\"']?checkbox", b, re.I)]
    unlabeled = [cb for cb in doc.checkboxes if not cb["label"] and not cb.get("id")]
    for cb, frag in zip(unlabeled, wrapped):
        cb["label"] = _clean(re.sub(r"<[^>]+>", " ", frag))


def parse_html(content, source):
    doc = Doc(source, "html")
    doc.raw = content
    p = _HTMLDoc(doc)
    p.feed(content)
    p.close()
    _attach_wrapped_labels(content, doc)
    _scan_framework_defaults(content, doc)
    return doc


STR_LIT_RE = re.compile(
    r"\"\"\"([\s\S]*?)\"\"\"|'''([\s\S]*?)'''|\"((?:[^\"\\\n]|\\.)*)\"|'((?:[^'\\\n]|\\.)*)'|\x60((?:[^\x60\\]|\\.)*)\x60",
)


def parse_code(content, source):
    doc = Doc(source, "code")
    doc.raw = content
    stripped = re.sub(r"/\*[\s\S]*?\*/", " ", content)
    stripped = re.sub(r"(?m)^\s*//.*$", " ", stripped)
    for m in STR_LIT_RE.finditer(stripped):
        s = next((g for g in m.groups() if g is not None), "")
        s = s.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'")
        if re.search(r"<\w+[^>]*>", s):
            sub = parse_html(s, source)
            doc.texts.extend(sub.texts)
            doc.links.extend(sub.links)
            doc.buttons.extend(sub.buttons)
            s = _clean(re.sub(r"<[^>]+>", " ", s))
        s = _clean(s)
        if not s or len(s) > 2000:
            continue
        if re.match(r"^(?:https?://|mailto:|/)", s) and " " not in s:
            doc.links.append((s, ""))
            doc.texts.append(s)
            continue
        if re.fullmatch(r"[\w./:#-]+", s) and not PRICE_RE.search(s) and re.search(r"[_/.-:#]|[a-z][A-Z]", s):
            if re.search(r"close|dismiss", s, re.I) and not re.search(r"disclos", s, re.I):
                doc.close.append(s)
            if TIMER_TYPE_RE.search(s):
                doc.timers.append(s)
            if re.search(r"restore", s, re.I):
                doc.texts.append(s)
            continue
        before = stripped[max(0, m.start() - 60):m.start()]
        doc.texts.append(s)
        if re.search(r"(?:Button|CTA|Cta|cta|button|Pressable|TouchableOpacity|onPressed|label)\W{0,6}$", before):
            doc.buttons.append(s)
        if CLOSE_WORD_RE.match(s):
            doc.close.append(s)
    for m in re.finditer(r">\s*([^<>{}\n][^<>{}]*?)\s*<", stripped):
        t = _clean(m.group(1))  # JSX text nodes
        if t and not re.search(r"[;=]|\breturn\b", t):
            doc.texts.append(t)
            if CLOSE_WORD_RE.match(t):
                doc.close.append(t)
    for m in re.finditer(
            r"\b\w*(?:close|dismiss)(?:Button|Btn|Icon|Action|Tapped|Pressed)?\w*\b|\bxmark\b|\bIcons\.close\b",
            stripped, re.I):
        tok = m.group(0)
        if not re.search(r"disclos|^closed$", tok, re.I):
            doc.close.append(tok)
    if re.search(r"\b\w*countdown\w*\b|\bTimer\.(?:publish|scheduledTimer)|\b\w+Timer\b", stripped):
        doc.timers.append("timer/countdown identifier in code")
    for m in DELAYED_CLOSE_RE.finditer(stripped):
        doc.hidden_close.append(m.group(0))
    for m in re.finditer(r"<(?:s|del|strike)>(.*?)</(?:s|del|strike)>", content, re.I | re.S):
        doc.strike.append(_clean(re.sub(r"<[^>]+>", " ", m.group(1))))
    for m in re.finditer(r"lineThrough|line-through", stripped):
        ctx = stripped[max(0, m.start() - 160):m.start() + 160]
        pm = PRICE_RE.search(ctx)
        if pm:
            doc.strike.append(pm.group(0))
    _scan_framework_defaults(stripped, doc)
    if re.search(r"<(?:div|button|a|section|input|p)\b", content, re.I):
        sub = parse_html(content, source)
        doc.buttons.extend(sub.buttons)
        doc.links.extend(sub.links)
        doc.checkboxes.extend(sub.checkboxes)
        doc.timers.extend(sub.timers)
        doc.strike.extend(sub.strike)
        doc.close.extend(sub.close)
        doc.hidden_close.extend(sub.hidden_close)
    doc.close = list(dict.fromkeys(doc.close))
    return doc


def _walk_json(node, doc, key=None, parent=None):
    if isinstance(node, dict):
        btype = node.get("type", "")
        btype = btype if isinstance(btype, str) else ""
        if btype and TIMER_TYPE_RE.search(btype):
            doc.timers.append("block type=" + btype)
        if btype and CLOSE_TYPE_RE.search(btype):
            doc.close.append("block type=" + btype)
        for ck in CHECKED_KEYS:
            if ck in node:
                v = node[ck]
                if v is True or (isinstance(v, str) and v.lower() in {"true", "1", "yes", "checked", "on"}):
                    label = " ".join(str(node.get(k, "")) for k in ("label", "content", "text", "title", "name")
                                     if isinstance(node.get(k, ""), (str, int, float)))
                    doc.checkboxes.append({"checked": True, "label": _clean(re.sub(r"<[^>]+>", " ", label)),
                                           "context": "json key " + ck})
        blob = " ".join(str(node.get(k, "")) for k in ("type", "id", "class", "action", "name"))
        for hk in ("hidden", "visible", "display", "show", "hide"):
            if hk in node:
                v = node[hk]
                is_hidden = (hk in {"hidden", "hide"} and (v is True or v in {"true", "hide", "hidden"})) or \
                    (hk in {"visible", "show"} and v is False) or \
                    (hk == "display" and isinstance(v, str) and v.lower() in {"none", "hide", "hidden"})
                if is_hidden and CLOSE_HINT_RE.search(blob):
                    doc.hidden_close.append("hidden close block " + _clean(blob))
        css = node.get("css_variables")
        if isinstance(css, dict):
            for ck, cv in css.items():
                if isinstance(cv, str) and "line-through" in cv and isinstance(node.get("content"), str):
                    doc.strike.append(_clean(re.sub(r"<[^>]+>", " ", node["content"])))
                if isinstance(cv, str) and re.search(r"close", ck, re.I) and HIDDEN_STYLE_RE.search(cv):
                    doc.hidden_close.append(ck + ": " + cv)
        for k, v in node.items():
            if k == "css_variables":
                continue
            _walk_json(v, doc, key=k, parent=node)
    elif isinstance(node, list):
        for item in node:
            _walk_json(item, doc, key=key, parent=parent)
    elif isinstance(node, str):
        k = (key or "").lower()
        s = node
        if k in LINKISH_KEYS or (re.match(r"^(?:https?://|mailto:|/)", s) and " " not in s):
            doc.links.append((s, ""))
        if re.search(r"<\w+[^>]*>", s):
            sub = parse_html(s, doc.source)
            doc.texts.extend(sub.texts)
            doc.links.extend(sub.links)
            doc.buttons.extend(sub.buttons)
            doc.strike.extend(sub.strike)
            doc.checkboxes.extend(sub.checkboxes)
            doc.timers.extend(sub.timers)
            doc.close.extend(sub.close)
            s = _clean(re.sub(r"<[^>]+>", " ", s))
        else:
            s = _clean(s)
        if not s:
            return
        if isinstance(parent, dict):
            ptype = str(parent.get("type", "")).lower()
            if ptype in {"button", "cta", "submit", "buy-button", "payment-button", "button-payment"} and \
                    k in {"content", "text", "label", "title", "button_text"}:
                doc.buttons.append(s)
                if CLOSE_WORD_RE.match(s):
                    doc.close.append(s)
            if CLOSE_TYPE_RE.search(ptype) and k in {"content", "text", "label"}:
                doc.close.append(s)
        if k in BUTTONISH_KEYS and s not in doc.buttons:
            doc.buttons.append(s)
        if k in {"id", "screen_id"}:
            return
        doc.texts.append(s)


def parse_json(content, source):
    doc = Doc(source, "json")
    doc.raw = content
    _walk_json(json.loads(content), doc)
    return doc


MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def parse_text(content, source):
    doc = Doc(source, "text")
    doc.raw = content
    for m in MD_LINK_RE.finditer(content):
        doc.links.append((m.group(2), m.group(1)))
    for m in re.finditer(r"~~(.*?)~~", content):
        doc.strike.append(_clean(m.group(1)))
    body = MD_LINK_RE.sub(lambda m: " " + m.group(1) + " " + m.group(2) + " ", content)
    body = re.sub(r"~~(.*?)~~", r"\1", body)
    for line in body.splitlines():
        l = _clean(line)
        if not l:
            continue
        bm = re.match(r"^(?:\[|\()\s*(?:button|cta)\s*[:=]?\s*(.*?)\s*(?:\]|\))$", l, re.I)
        if bm:
            doc.buttons.append(_clean(bm.group(1)))
            l = _clean(bm.group(1))
        cb = re.match(r"^[-*]?\s*\[( |x|X)\]\s*(.*)$", l)
        if cb:
            doc.checkboxes.append({"checked": cb.group(1).lower() == "x", "label": cb.group(2),
                                   "context": "markdown checkbox"})
            l = cb.group(2)
        if re.match(r"^\[(?:x|close|\u00d7)\]$", l, re.I) or CLOSE_WORD_RE.match(l):
            doc.close.append(l)
        doc.texts.append(l)
    return doc


def detect_kind(content, name):
    ext = os.path.splitext((name or "").split("?")[0])[1].lower()
    stripped = content.lstrip()
    if ext in JSON_EXT or stripped[:1] in "{[":
        try:
            json.loads(content)
            return "json"
        except ValueError:
            if ext in JSON_EXT:
                raise
    if ext in HTML_EXT or re.search(r"<(?:html|body|div|section|button|a|p|span|input)\b", content, re.I):
        return "html"
    if ext in CODE_EXT:
        return "code"
    return "text"


def parse(content, source, kind=None):
    kind = kind or detect_kind(content, source)
    return {"json": parse_json, "html": parse_html, "code": parse_code, "text": parse_text}[kind](content, source)


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

def _evidence(text, m, width=70):
    if not m:
        return ""
    s = max(0, m.start() - width)
    e = min(len(text), m.end() + width)
    return ("..." if s else "") + _clean(text[s:e]) + ("..." if e < len(text) else "")


def _link_blob(doc):
    return " ".join((h or "") + " " + (t or "") for h, t in doc.links)


class Issue:
    def __init__(self, rule_id, severity, message, evidence="", suggested_fix="", auto_fixable=True):
        self.rule_id = rule_id
        self.severity = severity
        self.category = RULES[rule_id][0]
        self.message = message
        self.evidence = evidence
        self.suggested_fix = suggested_fix
        self.auto_fixable = auto_fixable

    def to_dict(self):
        return {"rule_id": self.rule_id, "severity": self.severity, "category": self.category,
                "evidence": self.evidence, "message": self.message,
                "auto_fixable": self.auto_fixable, "suggested_fix": self.suggested_fix}


def evaluate(doc, surface="all"):
    text = doc.text
    links = _link_blob(doc)
    all_text = _clean(text + " " + links + " " + " ".join(doc.buttons))
    issues, passed, skipped = [], [], []
    na = set()
    if surface == "web2app":
        na |= MOBILE_ONLY
    if surface in {"ios", "android"}:
        na |= WEB_ONLY

    is_sub = bool(SUBSCRIPTION_RE.search(all_text)) or (bool(PRICE_RE.search(text)) and bool(PERIOD_RE.search(text)))
    has_price = bool(PRICE_RE.search(text))
    has_trial = bool(TRIAL_RE.search(text))

    def applicable(rid):
        if rid in na:
            skipped.append(rid)
            return False
        return True

    if applicable("AR-001"):
        if not is_sub or AUTORENEW_RE.search(text):
            passed.append("AR-001")
        else:
            issues.append(Issue("AR-001", "critical",
                                "Subscription offer without a visible auto-renewal disclosure.",
                                _evidence(text, SUBSCRIPTION_RE.search(text) or PRICE_RE.search(text)),
                                "Add next to the purchase button: \"Renews automatically at {price}/{period} "
                                "until you cancel. Cancel anytime in your account settings.\""))

    if applicable("TR-001"):
        if not has_trial or TRIAL_CONVERSION_RE.search(text):
            passed.append("TR-001")
        else:
            issues.append(Issue("TR-001", "critical",
                                "Free trial / intro offer does not state the price and period charged when it ends.",
                                _evidence(text, TRIAL_RE.search(text)),
                                "State it beside the trial CTA: \"{trial_days}-day free trial, then {price}/{period}. "
                                "Cancel at least 24 hours before the trial ends to avoid being charged.\""))

    if applicable("PR-001"):
        if not is_sub:
            passed.append("PR-001")
        elif not has_price:
            issues.append(Issue("PR-001", "high",
                                "No price found on a subscription screen (it may be injected at runtime; "
                                "verify the rendered page).",
                                _evidence(text, SUBSCRIPTION_RE.search(text)),
                                "Show the full billed amount and period on each plan, e.g. \"$39.99 per 3 months\".",
                                auto_fixable=False))
        elif not PERIOD_RE.search(text):
            issues.append(Issue("PR-001", "critical", "Price shown without a billing period.",
                                _evidence(text, PRICE_RE.search(text)),
                                "Add the billing period to every price: \"$39.99\" -> \"$39.99 every 3 months\"."))
        else:
            passed.append("PR-001")

    if applicable("PR-002"):
        pu = PER_UNIT_RE.search(text)
        if pu and not BILLED_TOTAL_RE.search(text):
            issues.append(Issue("PR-002", "medium",
                                "Per-day/per-week price shown without an explicit billed total next to it.",
                                _evidence(text, pu),
                                "Make the billed total the most prominent price: "
                                "\"$39.99 every 3 months (about $0.44/day)\"."))
        else:
            passed.append("PR-002")

    if applicable("PR-003"):
        bad = None
        for s in doc.strike:
            if not PRICE_RE.search(s):
                continue
            idx = text.find(_clean(s))
            after = text[idx + len(_clean(s)): idx + len(_clean(s)) + 60] if idx >= 0 else ""
            if re.search(r"\b(?:then|after|renew\w*)\b", s + " " + after, re.I):
                bad = s
                break
        if bad:
            issues.append(Issue("PR-003", "high",
                                "Struck-through price appears to be the renewal price the customer will be charged.",
                                bad,
                                "Only strike through a real former price; show the renewal price unstruck."))
        else:
            passed.append("PR-003")

    buttons = [b for b in doc.buttons if b]
    if applicable("CTA-001"):
        bad = None
        if is_sub:
            for b in buttons:
                if VAGUE_CTA_RE.match(b):
                    bad = (b, "medium", "Purchase button uses neutral wording that does not signal a paid subscription.")
                    break
                if ONE_TIME_CTA_RE.search(b) and not EXPLICIT_CTA_RE.search(b):
                    bad = (b, "high", "Purchase button reads like a one-time action on a recurring subscription.")
                    break
        if bad:
            issues.append(Issue("CTA-001", bad[1], bad[2], "button: " + bad[0],
                                "Rename the button to state the commitment, e.g. \"Start 7-day free trial\" or "
                                "\"Subscribe for $39.99 / 3 months\", and keep the renewal terms directly beside it."))
        else:
            passed.append("CTA-001")

    if applicable("CTA-002"):
        if surface == "web2app" and is_sub and buttons and not any(ORDER_CTA_RE.search(b) for b in buttons):
            issues.append(Issue("CTA-002", "low",
                                "For EU consumers the final order button must indicate an obligation to pay.",
                                "buttons: " + "; ".join(buttons[:4]),
                                "Use wording such as \"Subscribe and pay\" or \"Start free trial\" on the order button."))
        else:
            passed.append("CTA-002")

    def link_check(rid, rx, severity, what, fix):
        if not applicable(rid):
            return
        if rx.search(text) or rx.search(links):
            passed.append(rid)
        else:
            issues.append(Issue(rid, severity, what + " not found.", "", fix))

    link_check("LK-001", TERMS_RE, "critical", "Terms of Use / Terms of Service link",
               "Add a visible \"Terms of Use\" link in the paywall footer.")
    link_check("LK-002", PRIVACY_RE, "critical", "Privacy Policy link",
               "Add a visible \"Privacy Policy\" link in the paywall footer.")
    link_check("LK-003", REFUND_RE, "high" if surface == "web2app" else "medium", "Refund / cancellation policy link",
               "Add a \"Refund Policy\" link (and state money-back terms if a guarantee is advertised).")
    link_check("LK-004", SUPPORT_RE, "medium", "Support / contact information",
               "Add a support email or \"Contact support\" link to the paywall footer and receipts.")

    if applicable("CX-001"):
        if not is_sub or CANCEL_HOWTO_RE.search(text):
            passed.append("CX-001")
        else:
            issues.append(Issue("CX-001", "medium", "Subscription sold without explaining how to cancel.", "",
                                "Add: \"Cancel anytime in your account settings or by emailing {support_email}.\""))

    if applicable("DP-001"):
        m = COUNTDOWN_RE.search(text)
        if m or doc.timers:
            issues.append(Issue("DP-001", "medium",
                                "Countdown / urgency timer detected. Allowed only if the offer really ends at zero "
                                "and does not reset.",
                                _evidence(text, m) if m else "; ".join(list(dict.fromkeys(doc.timers))[:3]),
                                "Remove the timer, or bind it to a real deadline that ends the discount and does "
                                "not restart on reload.", auto_fixable=False))
        else:
            passed.append("DP-001")

    if applicable("DP-002"):
        m = SCARCITY_RE.search(text)
        if m:
            issues.append(Issue("DP-002", "medium",
                                "Scarcity / pressure claim detected; it must be truthful and substantiated.",
                                _evidence(text, m),
                                "Remove the scarcity claim unless it is literally true and verifiable."))
        else:
            passed.append("DP-002")

    if applicable("DP-003"):
        m = CONFIRMSHAME_RE.search(all_text)
        if m:
            issues.append(Issue("DP-003", "medium", "Confirmshaming decline copy detected.",
                                _evidence(all_text, m), "Use a neutral decline: \"Not now\" or \"No thanks\"."))
        else:
            passed.append("DP-003")

    if applicable("UP-001"):
        pre = [cb for cb in doc.checkboxes if cb.get("checked")]
        if pre:
            ev = "; ".join(_clean((cb.get("label") or "") + " [" + cb.get("context", "") + "]") for cb in pre[:3])
            addon = any(ADDON_WORDS_RE.search((cb.get("label") or "") + " " + cb.get("context", "")) for cb in pre)
            issues.append(Issue("UP-001", "critical" if addon else "high",
                                "Pre-checked checkbox / default-on toggle detected (add-ons, upsells and consent "
                                "must be opt-in).", ev,
                                "Render the checkbox/toggle unchecked by default and require an explicit opt-in."))
        else:
            passed.append("UP-001")

    if applicable("UI-001"):
        if doc.close:
            bad = [a for a in doc.close_actions if a and re.search(r"upsell|offer|discount|checkout|/pay", a, re.I)]
            if bad:
                issues.append(Issue("UI-001", "high",
                                    "Close control appears to open another offer instead of dismissing the paywall.",
                                    bad[0], "Make close dismiss the paywall on the first tap.", auto_fixable=False))
            else:
                passed.append("UI-001")
        elif surface == "web2app":
            passed.append("UI-001")
        else:
            issues.append(Issue("UI-001", "high" if surface in {"ios", "android"} else "medium",
                                "No close / dismiss / skip affordance found.", "",
                                "Add a visible close (X) or \"Not now\" control that dismisses the paywall immediately."))

    if applicable("UI-004"):
        if doc.hidden_close:
            issues.append(Issue("UI-004", "high", "Close control is hidden or delayed.",
                                "; ".join(list(dict.fromkeys(doc.hidden_close))[:3]),
                                "Show the close control immediately and keep it visible and tappable.",
                                auto_fixable=False))
        else:
            passed.append("UI-004")

    if applicable("UI-002"):
        if RESTORE_RE.search(all_text):
            passed.append("UI-002")
        else:
            issues.append(Issue("UI-002", "critical" if surface == "ios" else "medium",
                                "No Restore Purchases control found.", "",
                                "Add a \"Restore Purchases\" button that calls the store restore API and shows the result."))

    if applicable("UI-003"):
        if not is_sub or (SUB_TITLE_RE.search(text) and PERIOD_RE.search(text)):
            passed.append("UI-003")
        else:
            issues.append(Issue("UI-003", "medium",
                                "Subscription title and/or duration not clearly shown (App Store 3.1.2).", "",
                                "Show the subscription name and length, e.g. \"Premium - 1 year\"."))

    issues.sort(key=lambda i: (SEVERITY_ORDER[i.severity], i.rule_id))
    score = max(0, 100 - sum(SEVERITY_WEIGHT[i.severity] for i in issues))
    sevs = {i.severity for i in issues}
    verdict = "fail" if "critical" in sevs else ("pass_with_warnings" if issues else "pass")
    return {"verdict": verdict, "score": score, "issues": issues, "passed": passed,
            "skipped": skipped, "kind": doc.kind}


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

VERDICT_LABEL = {"fail": "FAIL", "pass_with_warnings": "PASS WITH WARNINGS", "pass": "PASS"}


def build_result(source, surface, res):
    issues = [i.to_dict() for i in res["issues"]]
    counts = {s: sum(1 for i in issues if i["severity"] == s) for s in SEVERITY_WEIGHT}
    summary = (f"{VERDICT_LABEL[res['verdict']]}: score {res['score']}/100, "
               f"{counts['critical']} critical, {counts['high']} high, {counts['medium']} medium, "
               f"{counts['low']} low; {len(res['passed'])} checks passed.")
    return {
        "tool": "paywall-compliance/check_compliance.py",
        "version": VERSION,
        "source": source,
        "surface": surface,
        "input_kind": res["kind"],
        "verdict": res["verdict"],
        "score": res["score"],
        "summary": summary,
        "issues": issues,
        "passed_rules": [{"rule_id": r, "description": RULES[r][1]} for r in res["passed"]],
        "skipped_rules": [{"rule_id": r, "reason": "not applicable to surface " + surface} for r in res["skipped"]],
        "disclaimer": "Automated pre-screen, not legal advice and not a guarantee of store approval.",
    }


def _md(s):
    return (s or "").replace("|", "\\|").replace("\n", " ")


def render_markdown(r):
    out = [f"# Paywall compliance report: {r['source']}", "", "## 1. Verdict & Score", "",
           f"- **Verdict:** {VERDICT_LABEL[r['verdict']]}", f"- **Score:** {r['score']}/100",
           f"- **Surface:** {r['surface']}  |  **Input:** {r['input_kind']}", f"- {r['summary']}"]
    crit = [i for i in r["issues"] if i["severity"] == "critical"]
    warn = [i for i in r["issues"] if i["severity"] != "critical"]

    def table(items):
        rows = ["| Rule | Severity | Category | Finding | Evidence |", "|---|---|---|---|---|"]
        for i in items:
            rows.append(f"| {i['rule_id']} | {i['severity']} | {i['category']} | {_md(i['message'])} | {_md(i['evidence'])} |")
        return rows

    out += ["", "## 2. Critical Blockers", ""] + (table(crit) if crit else ["None."])
    out += ["", "## 3. Warnings", ""] + (table(warn) if warn else ["None."])
    out += ["", "## 4. Passed Checks", ""]
    out += [f"- {p['rule_id']}: {p['description']}" for p in r["passed_rules"]] or ["None."]
    if r["skipped_rules"]:
        out += ["", "Skipped for this surface: " + ", ".join(s["rule_id"] for s in r["skipped_rules"])]
    out += ["", "## 5. Actionable Auto-Fix Plan", ""]
    if r["issues"]:
        for n, i in enumerate(r["issues"], 1):
            tag = "auto-fixable" if i["auto_fixable"] else "needs review"
            out.append(f"{n}. **{i['rule_id']}** ({tag}): {i['suggested_fix']}")
    else:
        out.append("No fixes needed.")
    out += ["", f"_{r['disclaimer']}_", ""]
    return "\n".join(out)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def fetch_url(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "paywall-compliance-checker/" + VERSION})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
    return data.decode(charset, errors="replace")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic paywall / web2app funnel compliance checker.")
    ap.add_argument("files", nargs="*", help="HTML, JSON, Markdown/text, JSX/TSX, Swift, Kotlin or Dart files")
    ap.add_argument("--url", action="append", default=[], help="Fetch and check a URL (repeatable)")
    ap.add_argument("--stdin", action="store_true", help="Read input from stdin")
    ap.add_argument("--stdin-name", default="stdin.html", help="Filename hint for stdin content type")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--surface", choices=["web2app", "ios", "android", "all"], default="all")
    ap.add_argument("--version", action="version", version=VERSION)
    args = ap.parse_args(argv)

    inputs = []
    try:
        for f in args.files:
            with open(f, "r", encoding="utf-8", errors="replace") as fh:
                inputs.append((f, fh.read()))
        for u in args.url:
            inputs.append((u, fetch_url(u)))
        if args.stdin:
            inputs.append((args.stdin_name, sys.stdin.read()))
    except (OSError, urllib.error.URLError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not inputs:
        ap.print_usage(sys.stderr)
        print("error: provide at least one file, --url or --stdin", file=sys.stderr)
        return 2

    results = []
    for name, content in inputs:
        try:
            doc = parse(content, name)
        except ValueError as e:
            print(f"error: cannot parse {name}: {e}", file=sys.stderr)
            return 2
        results.append(build_result(name, args.surface, evaluate(doc, args.surface)))

    if args.format == "json":
        print(json.dumps(results[0] if len(results) == 1 else results, indent=2, ensure_ascii=False))
    else:
        print("\n\n".join(render_markdown(r) for r in results))
    return 1 if any(r["verdict"] == "fail" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
