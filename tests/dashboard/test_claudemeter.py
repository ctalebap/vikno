"""Claude usage checks with made-up reports. Run with the tray's Python environment."""

import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import claudemeter

NOW = 1_800_000_000     # 2027-01-15 08:00 UTC
LIMITS = [{"kind": "session", "percent": 23.6, "resets_at": "2027-01-15T09:30:00+00:00", "severity": "warning"},
          {"kind": "weekly_all", "percent": 41, "resets_at": "2027-01-14T08:00:00Z", "severity": "normal"},
          {"kind": "weekly_scoped", "percent": 99, "resets_at": None, "severity": "normal"}]


def answer(limits=LIMITS, turns=0):
    """What Claude Code prints, one message on each line."""
    report = {"rate_limits": {"limits": limits} if limits else None}
    lines = ({"type": "system"}, {"type": "assistant", "usage_report": report}, {"type": "result", "num_turns": turns})
    return ("a warning\n" + "\n".join(map(json.dumps, lines))).encode(), 0


class PayloadCase(unittest.TestCase):
    def test_values(self):
        self.assertEqual(claudemeter.build_payload(LIMITS, NOW),
                         {"s": 24, "sr": 90, "w": 41, "wr": 0, "st": "warning", "ok": True})

    def test_missing_windows(self):
        self.assertEqual(claudemeter.build_payload([{"kind": "session", "percent": 0, "resets_at": None}], NOW),
                         {"s": 0, "sr": 0, "w": 0, "wr": 0, "st": "allowed", "ok": True})


class ReadingCase(unittest.TestCase):
    def setUp(self):
        self.tick = 100.0
        self.answer = answer()
        self.meter = claudemeter.ClaudeUsage()
        self.program = mock.Mock(side_effect=lambda *_, **__: self.answer)
        for target, name, value in ((claudemeter, "run_program", self.program),
                                    (claudemeter, "find_claude", lambda: "claude"),
                                    (claudemeter.time, "monotonic", lambda: self.tick)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def minutes(self, count):
        """How many of the readings, one a minute, had usage."""
        good = 0
        for _ in range(count):
            try:
                good += self.meter.read()["ok"]
            except RuntimeError:
                pass
            self.tick += 60
        return good

    def test_asks_every_five_minutes(self):
        self.assertEqual(self.minutes(10), 10)
        self.assertEqual(self.program.call_count, 2)

    def test_keeps_the_last_usage_for_a_while(self):
        self.minutes(1)
        self.answer = answer(None)
        self.assertEqual(self.minutes(30), 15)
        self.answer = answer()
        self.assertGreater(self.minutes(3), 0)

    def test_first_failure_is_tried_again_soon(self):
        self.answer = b"error: unknown option", 1
        self.assertEqual(self.minutes(2), 0)
        self.answer = answer()
        self.assertEqual(self.minutes(1), 1)

    def test_stops_when_the_command_was_taken_for_a_prompt(self):
        self.answer = answer(None, turns=1)
        self.assertEqual(self.minutes(60), 0)
        self.program.assert_called_once()

    def test_never_opens_the_sign_in(self):
        with mock.patch("builtins.open", side_effect=AssertionError), \
             mock.patch.object(Path, "read_text", side_effect=AssertionError):
            self.assertTrue(self.meter.read()["ok"])


if __name__ == "__main__":
    unittest.main()
