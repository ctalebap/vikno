"""Claude usage checks with a made-up sign-in. Run with the tray's Python environment."""

import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import claudemeter

NOW = 1_800_000_000     # 2027-01-15 08:00 UTC
USAGE = {"five_hour": {"utilization": 23.6, "resets_at": "2027-01-15T09:30:00.000000+00:00"},
         "seven_day": {"utilization": 41.0, "resets_at": "2027-01-14T08:00:00+00:00"},
         "limits": [{"kind": "weekly_all", "severity": "normal"}, {"kind": "session", "severity": "warning"}]}


class PayloadCase(unittest.TestCase):
    def test_values(self):
        self.assertEqual(claudemeter.build_payload(USAGE, NOW),
                         {"s": 24, "sr": 90, "w": 41, "wr": 0, "st": "warning", "ok": True})

    def test_missing_windows(self):
        self.assertEqual(claudemeter.build_payload({"five_hour": None, "limits": None}, NOW),
                         {"s": 0, "sr": 0, "w": 0, "wr": 0, "st": "allowed", "ok": True})


class SignInCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "credentials.json"
        self.valid = {"new"}
        self.renewal = lambda: self.sign_in("new", 3600)
        self.tick = 100.0
        self.meter = claudemeter.ClaudeUsage()
        for target, name, value in ((claudemeter, "CREDENTIALS", self.file),
                                    (claudemeter.httpx, "get", self.get),
                                    (claudemeter.time, "monotonic", lambda: self.tick)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(claudemeter.subprocess, "run", side_effect=lambda *_, **__: self.renewal())
        self.claude = patch.start()
        self.addCleanup(patch.stop)

    def sign_in(self, token, seconds):
        self.file.write_text(json.dumps({"claudeAiOauth": {
            "accessToken": token, "refreshToken": "r", "expiresAt": (time.time() + seconds) * 1000}}))

    def get(self, url, headers, timeout):
        valid = headers["Authorization"].removeprefix("Bearer ") in self.valid
        return httpx.Response(200 if valid else 401, json=USAGE, request=httpx.Request("GET", url))

    def test_valid_sign_in_is_only_read(self):
        self.sign_in("new", 3600)
        before = self.file.read_bytes()
        self.assertEqual(self.meter.read()["s"], 24)
        self.claude.assert_not_called()
        self.assertEqual(self.file.read_bytes(), before)

    def test_claude_code_renews_an_expired_sign_in(self):
        self.sign_in("old", 60)
        self.assertTrue(self.meter.read()["ok"])
        self.claude.assert_called_once()

    def test_claude_code_renews_a_refused_sign_in(self):
        self.sign_in("old", 3600)
        self.assertTrue(self.meter.read()["ok"])
        self.claude.assert_called_once()

    def test_failed_renewal_waits_before_the_next(self):
        self.sign_in("old", -60)
        self.renewal = lambda: None
        for _ in range(3):
            with self.assertRaises(claudemeter.SignInExpired):
                self.meter.read()
        self.claude.assert_called_once()
        self.tick += claudemeter.RENEW_INTERVAL
        self.renewal = lambda: self.sign_in("new", 3600)
        self.assertTrue(self.meter.read()["ok"])

    def test_other_errors_do_not_start_claude_code(self):
        self.sign_in("new", 3600)
        busy = httpx.Response(429, request=httpx.Request("GET", claudemeter.USAGE_URL))
        with mock.patch.object(claudemeter.httpx, "get", return_value=busy), self.assertRaises(httpx.HTTPStatusError):
            self.meter.read()
        self.claude.assert_not_called()

    def test_asks_every_three_minutes_and_keeps_the_last_usage_when_refused(self):
        self.sign_in("new", 3600)
        busy = httpx.Response(429, request=httpx.Request("GET", claudemeter.USAGE_URL))
        with mock.patch.object(claudemeter.httpx, "get", side_effect=self.get) as get:
            for _ in range(6):
                self.assertTrue(self.meter.read()["ok"])
                self.tick += 60
            self.assertEqual(get.call_count, 2)
            get.side_effect = lambda *_, **__: busy
            for _ in range(12):     # up to 15 minutes after the last answer
                self.assertTrue(self.meter.read()["ok"])
                self.tick += 60
            self.assertEqual(get.call_count, 2 + 4)
            self.tick += 60
            with self.assertRaises(httpx.HTTPStatusError):
                self.meter.read()


if __name__ == "__main__":
    unittest.main()
