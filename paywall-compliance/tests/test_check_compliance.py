"""Tests for paywall-compliance/scripts/check_compliance.py (stdlib unittest)."""
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "check_compliance.py")
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import check_compliance as cc  # noqa: E402


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def run(content, name="x.html", surface="all"):
    return cc.evaluate(cc.parse(content, name), surface)


def ids(res):
    return {i.rule_id for i in res["issues"]}


def sev(res, rule_id):
    for i in res["issues"]:
        if i.rule_id == rule_id:
            return i.severity
    return None


def cli(*args, stdin=None):
    p = subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


GOOD_WEB_TAIL = (
    '<p>Your subscription renews automatically until you cancel. Cancel anytime in your account settings.</p>'
    '<footer><a href="/terms">Terms of Use</a> <a href="/privacy">Privacy Policy</a> '
    '<a href="/refund">Refund Policy</a> <a href="mailto:help@example.com">Support</a></footer>'
)


class TestFixtures(unittest.TestCase):
    def test_web2app_fail_html(self):
        res = run(fixture("web2app_fail.html"), "web2app_fail.html", "web2app")
        self.assertEqual(res["verdict"], "fail")
        found = ids(res)
        for rid in ["AR-001", "LK-002", "LK-003", "LK-004", "CTA-001", "DP-001", "DP-002", "DP-003",
                    "UP-001", "PR-002", "CX-001"]:
            self.assertIn(rid, found, rid)
        self.assertEqual(sev(res, "UP-001"), "critical")
        self.assertLess(res["score"], 50)

    def test_web2app_pass_html(self):
        res = run(fixture("web2app_pass.html"), "web2app_pass.html", "web2app")
        self.assertEqual(res["verdict"], "pass", [i.to_dict() for i in res["issues"]])
        self.assertEqual(res["score"], 100)
        self.assertIn("UI-002", res["skipped"])

    def test_w2w_funnel_fail_json(self):
        res = run(fixture("w2w_funnel_fail.json"), "w2w_funnel_fail.json", "web2app")
        self.assertEqual(res["kind"], "json")
        self.assertEqual(res["verdict"], "fail")
        found = ids(res)
        for rid in ["AR-001", "LK-001", "LK-002", "UP-001", "CTA-001", "DP-001", "DP-002", "PR-002"]:
            self.assertIn(rid, found, rid)

    def test_w2w_funnel_pass_json(self):
        res = run(fixture("w2w_funnel_pass.json"), "w2w_funnel_pass.json", "web2app")
        self.assertEqual(res["verdict"], "pass", [i.to_dict() for i in res["issues"]])

    def test_ios_fail_swift(self):
        res = run(fixture("ios_paywall_fail.swift"), "ios_paywall_fail.swift", "ios")
        self.assertEqual(res["kind"], "code")
        self.assertEqual(res["verdict"], "fail")
        found = ids(res)
        for rid in ["AR-001", "TR-001", "LK-001", "LK-002", "UI-001", "UI-002", "UP-001", "DP-003", "CTA-001"]:
            self.assertIn(rid, found, rid)
        self.assertEqual(sev(res, "UI-002"), "critical")
        self.assertIn("CX-001", res["skipped"])

    def test_ios_pass_swift(self):
        res = run(fixture("ios_paywall_pass.swift"), "ios_paywall_pass.swift", "ios")
        self.assertEqual(res["verdict"], "pass", [i.to_dict() for i in res["issues"]])


class TestRules(unittest.TestCase):
    def test_ar001_missing_autorenew(self):
        html = '<h1>Premium</h1><p>$9.99 per month</p><button>Subscribe</button>' + \
            '<a href="/t">Terms</a><a href="/p">Privacy Policy</a>'
        self.assertEqual(sev(run(html), "AR-001"), "critical")

    def test_ar001_present(self):
        html = '<h1>Premium</h1><p>$9.99 per month</p><button>Subscribe</button>' + GOOD_WEB_TAIL
        self.assertNotIn("AR-001", ids(run(html)))

    def test_tr001_trial_without_conversion_terms(self):
        html = '<h1>Start your free trial</h1><p>Premium</p><button>Start free trial</button>' + GOOD_WEB_TAIL
        self.assertEqual(sev(run(html), "TR-001"), "critical")

    def test_tr001_trial_with_conversion_terms(self):
        html = '<p>3-day free trial, then $29.99 per year</p><button>Start free trial</button>' + GOOD_WEB_TAIL
        self.assertNotIn("TR-001", ids(run(html)))

    def test_pr001_price_without_period(self):
        html = '<h1>Premium subscription</h1><p>$49.99</p><button>Subscribe</button>' + GOOD_WEB_TAIL
        self.assertEqual(sev(run(html), "PR-001"), "critical")

    def test_pr002_per_day_only(self):
        html = '<h1>Premium</h1><p>$0.50/day</p><p>Monthly plan</p>' + GOOD_WEB_TAIL
        self.assertIn("PR-002", ids(run(html)))

    def test_pr003_struck_renewal_price(self):
        html = '<h1>Premium</h1><p><s>$59.99</s> then $59.99 per year</p><p>$9.99 first year</p>' + GOOD_WEB_TAIL
        self.assertIn("PR-003", ids(run(html)))

    def test_cta001_continue_on_subscription(self):
        html = '<h1>Premium</h1><p>$9.99 per month</p><button>Continue</button>' + GOOD_WEB_TAIL
        self.assertIn("CTA-001", ids(run(html)))

    def test_cta001_one_time_wording(self):
        html = '<h1>Premium</h1><p>$9.99 per month</p><button>Buy now</button>' + GOOD_WEB_TAIL
        self.assertEqual(sev(run(html), "CTA-001"), "high")

    def test_cta001_explicit(self):
        html = '<h1>Premium</h1><p>$9.99 per month</p><button>Subscribe for $9.99/month</button>' + GOOD_WEB_TAIL
        self.assertNotIn("CTA-001", ids(run(html)))

    def test_legal_links(self):
        html = '<h1>Premium</h1><p>$9.99 per month</p><button>Subscribe</button>'
        found = ids(run(html))
        for rid in ["LK-001", "LK-002", "LK-003", "LK-004"]:
            self.assertIn(rid, found)
        self.assertEqual(sev(run(html), "LK-001"), "critical")

    def test_links_detected_from_href_only(self):
        html = ('<p>$9.99 per month. Renews automatically.</p><button>Subscribe</button>'
                '<a href="https://example.com/terms-of-use"><img src="t.png"></a>'
                '<a href="/legal/privacy"></a><a href="/refund-policy">x</a><a href="mailto:a@b.co">y</a>')
        found = ids(run(html))
        for rid in ["LK-001", "LK-002", "LK-003", "LK-004"]:
            self.assertNotIn(rid, found)

    def test_hidden_disclosure_does_not_count(self):
        html = ('<p>$9.99 per month</p><button>Subscribe</button>'
                '<div style="display:none">Renews automatically until you cancel. Terms of Use. Privacy Policy.</div>')
        found = ids(run(html))
        self.assertIn("AR-001", found)
        self.assertIn("LK-001", found)

    def test_dp001_countdown(self):
        html = '<div class="countdown">10:00</div><p>$9.99 per month</p>' + GOOD_WEB_TAIL
        self.assertIn("DP-001", ids(run(html)))

    def test_dp001_timer_block_in_json(self):
        data = json.dumps([{"id": "p", "content": [{"type": "timer", "seconds": 600},
                                                   {"type": "paragraph", "content": "$9.99 per month"}]}])
        self.assertIn("DP-001", ids(run(data, "f.json", "web2app")))

    def test_dp002_scarcity(self):
        html = '<p>Only 2 spots left</p><p>$9.99 per month</p>' + GOOD_WEB_TAIL
        self.assertIn("DP-002", ids(run(html)))

    def test_dp003_confirmshaming(self):
        html = '<p>$9.99 per month</p><a href="#">No, I don\'t want to save money</a>' + GOOD_WEB_TAIL
        self.assertIn("DP-003", ids(run(html)))

    def test_up001_prechecked_html(self):
        html = '<label><input type="checkbox" id="up" checked> Add VIP support</label><p>$9.99/month</p>' + GOOD_WEB_TAIL
        self.assertEqual(sev(run(html), "UP-001"), "critical")

    def test_up001_unchecked_ok(self):
        html = '<label><input type="checkbox" id="up"> Add VIP support</label><p>$9.99/month</p>' + GOOD_WEB_TAIL
        self.assertNotIn("UP-001", ids(run(html)))

    def test_up001_json_default_checked(self):
        data = json.dumps({"screens": [{"content": [{"type": "checkbox", "content": "Add coach", "default_checked": True},
                                                    {"type": "paragraph", "content": "$9.99 per month"}]}]})
        self.assertIn("UP-001", ids(run(data, "f.json", "web2app")))

    def test_up001_jsx_default_checked(self):
        jsx = '<label><input type="checkbox" defaultChecked /> Add insurance</label><p>$9.99 per month</p>'
        self.assertIn("UP-001", ids(run(jsx, "Paywall.tsx", "web2app")))

    def test_up001_markdown_checked(self):
        md = "# Premium\n$9.99 per month\n- [x] Add premium support add-on\n"
        self.assertIn("UP-001", ids(run(md, "paywall.md", "web2app")))

    def test_ui001_missing_close_mobile(self):
        html = '<h1>Premium</h1><p>$9.99 per month. Renews automatically.</p><button>Subscribe</button>'
        self.assertIn("UI-001", ids(run(html, "p.html", "ios")))
        self.assertNotIn("UI-001", ids(run(html, "p.html", "web2app")))

    def test_ui001_close_present(self):
        html = ('<button class="close-btn" aria-label="Close">\u00d7</button><h1>Premium</h1>'
                '<p>$9.99 per month. Renews automatically.</p><button>Subscribe</button>')
        self.assertNotIn("UI-001", ids(run(html, "p.html", "ios")))

    def test_ui001_close_opens_offer(self):
        html = ('<a class="close" href="/upsell-offer">\u00d7</a><h1>Premium</h1>'
                '<p>$9.99 per month. Renews automatically.</p><button>Subscribe</button>')
        self.assertIn("UI-001", ids(run(html, "p.html", "ios")))

    def test_ui004_hidden_close(self):
        html = ('<button class="close" style="display:none">X</button><h1>Premium</h1>'
                '<p>$9.99 per month. Renews automatically.</p>')
        self.assertIn("UI-004", ids(run(html, "p.html", "ios")))

    def test_ui002_restore(self):
        html = '<button aria-label="Close">X</button><p>$9.99 per month. Renews automatically.</p>'
        self.assertEqual(sev(run(html, "p.html", "ios"), "UI-002"), "critical")
        self.assertEqual(sev(run(html, "p.html", "android"), "UI-002"), "medium")
        self.assertNotIn("UI-002", ids(run(html, "p.html", "web2app")))
        self.assertNotIn("UI-002", ids(run(html + '<button>Restore Purchases</button>', "p.html", "ios")))

    def test_kotlin_and_dart_parse(self):
        kt = 'Text("Premium")\nText("$4.99 per month")\nButton(onClick = {}) { Text("Continue") }'
        res = run(kt, "Paywall.kt", "android")
        self.assertEqual(res["kind"], "code")
        self.assertIn("AR-001", ids(res))
        dart = "Text('Premium'), Text('$4.99 per month'),"
        self.assertEqual(run(dart, "paywall.dart", "android")["kind"], "code")

    def test_surface_all_includes_mobile_rules(self):
        res = run('<p>$9.99 per month</p>', "p.html", "all")
        self.assertNotIn("UI-002", res["skipped"])


class TestCli(unittest.TestCase):
    def test_markdown_output_layers(self):
        code, out, _ = cli(os.path.join(FIX, "web2app_fail.html"), "--surface", "web2app")
        self.assertEqual(code, 1)
        for h in ["## 1. Verdict & Score", "## 2. Critical Blockers", "## 3. Warnings",
                  "## 4. Passed Checks", "## 5. Actionable Auto-Fix Plan"]:
            self.assertIn(h, out)

    def test_json_output_schema(self):
        code, out, _ = cli(os.path.join(FIX, "web2app_pass.html"), "--surface", "web2app", "--format", "json")
        self.assertEqual(code, 0)
        r = json.loads(out)
        for k in ["verdict", "score", "summary", "issues", "passed_rules"]:
            self.assertIn(k, r)
        self.assertEqual(r["verdict"], "pass")
        code, out, _ = cli(os.path.join(FIX, "w2w_funnel_fail.json"), "--format", "json")
        self.assertEqual(code, 1)
        r = json.loads(out)
        self.assertTrue(r["issues"])
        for k in ["rule_id", "severity", "category", "evidence", "message", "auto_fixable", "suggested_fix"]:
            self.assertIn(k, r["issues"][0])

    def test_stdin(self):
        code, out, _ = cli("--stdin", "--stdin-name", "p.html", "--format", "json",
                           stdin=fixture("web2app_pass.html"))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["input_kind"], "html")

    def test_multiple_files_json_list(self):
        code, out, _ = cli(os.path.join(FIX, "web2app_pass.html"), os.path.join(FIX, "web2app_fail.html"),
                           "--format", "json")
        self.assertEqual(code, 1)
        self.assertEqual(len(json.loads(out)), 2)

    def test_url(self):
        body = fixture("web2app_fail.html").encode()

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            code, out, _ = cli("--url", f"http://127.0.0.1:{srv.server_port}/paywall", "--format", "json")
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["verdict"], "fail")

    def test_usage_errors(self):
        code, _, err = cli()
        self.assertEqual(code, 2)
        code, _, err = cli("/nonexistent/file.html")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
