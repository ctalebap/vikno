"""Antigravity usage checks with made-up replies. Run with the tray's Python environment."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import antigravitymeter

NOW = 1_800_000_000     # 2027-01-15 08:00 UTC
WEEK = {"id": "gemini-weekly", "remaining_fraction": 0.876, "reset_time": "2027-01-16T08:00:00Z"}
SESSION = {"id": "gemini-5h", "remaining_fraction": 0.05, "reset_time": "2027-01-15T09:30:00Z"}
OTHERS = {"id": "3p-weekly", "remaining_fraction": 0.5, "reset_time": "2027-01-15T10:00:00Z"}


def reply(*buckets, status="SUCCESS"):
    return json.dumps({"status": status, "command": {"name": "usage", "data": {"groups": [
        {"name": "Notes only"}, {"name": "Models", "buckets": buckets}]}}})


def payload(*buckets, models="gemini", now=NOW):
    return antigravitymeter.build_payload({b["id"]: b for b in buckets}, models, NOW, now)


class PayloadCase(unittest.TestCase):
    def test_values(self):
        self.assertEqual(payload(WEEK, SESSION, OTHERS),
                         {"n": "Antigravity", "c": "9b8afb", "s": 95, "sr": 90, "w": 12, "wr": 1440,
                          "st": "allowed_warning", "ok": True})
        self.assertEqual(payload(WEEK, SESSION, now=NOW + 600)["sr"], 80)   # the same reply, later

    def test_weekly_only_and_other_models(self):
        values = payload(WEEK, OTHERS, models="claude-gpt")
        self.assertEqual([values[k] for k in ("s", "sr", "w", "wr", "st")], [-1, 0, 50, 120, "allowed"])

    def test_unused_limit_has_not_started(self):
        for reset in ("2027-01-22T08:00:00Z", "1970-01-01T00:00:00Z", None):
            values = payload({**WEEK, "remaining_fraction": 1, "reset_time": reset}, now=NOW + 300)
            self.assertEqual((values["w"], values["wr"]), (0, 7 * 24 * 60))
        running = payload({**WEEK, "remaining_fraction": 1})
        self.assertEqual((running["w"], running["wr"]), (0, 1440))

    def test_missing_is_not_zero(self):
        for change in ({"remaining_fraction": None}, {"disabled": True}):
            self.assertEqual(payload(WEEK, {**SESSION, **change})["s"], -1)
            with self.assertRaises(RuntimeError):
                payload({**WEEK, **change}, SESSION)


class ReadCase(unittest.TestCase):
    def setUp(self):
        self.now = NOW
        self.answer = reply(WEEK)
        self.meter = antigravitymeter.AntigravityUsage()
        for target, name, value in ((antigravitymeter.time, "time", lambda: self.now),
                                    (antigravitymeter, "find_agy", lambda: "agy")):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(antigravitymeter, "run_agy", side_effect=lambda *_, **__: self.answer)
        self.agy = patch.start()
        self.addCleanup(patch.stop)

    def run_minutes(self, minutes):
        """Readings that worked, with one tried every minute."""
        worked = 0
        for _ in range(minutes):
            try:
                with self.assertLogs(antigravitymeter.log) as logs:
                    antigravitymeter.log.info("one line, so that assertLogs passes")
                    self.meter.read()
                worked += 1
            except RuntimeError:
                pass
            self.now += 60
        return worked

    def test_asks_every_ten_minutes(self):
        self.assertEqual(self.run_minutes(60), 60)
        self.assertEqual(self.agy.call_count, 6)
        self.agy.assert_called_with("agy", "usage", "--json", timeout=30)

    def test_failure_keeps_the_last_reading_then_waits_longer(self):
        self.run_minutes(1)
        self.answer = "Please sign in"
        self.assertEqual(self.run_minutes(12 * 60), 30)
        self.assertEqual(self.agy.call_count, 1 + 7)    # after 10, 20, 40, 80, 160, 320 and 640 minutes
        self.answer = reply(WEEK)
        self.meter.ask_again()
        self.assertEqual(self.run_minutes(11), 11)
        self.assertEqual(self.agy.call_count, 8 + 2)

    def test_no_reading_without_a_good_reply(self):
        for answer in ("", reply(WEEK, status="ERROR"), '{"status": "SUCCESS", "response": "hi"}'):
            self.answer = answer
            self.meter.ask_again()
            self.assertEqual(self.run_minutes(1), 0)


class ProgramCase(unittest.TestCase):
    def test_skips_a_copy_without_the_usage_command(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            new, old = (home / part / "bin" / "agy.exe" for part in (".gemini", "agy"))
            for file in (new, old):
                file.parent.mkdir(parents=True)
                file.touch()
            versions = {new: "1.6.3", old: "1.1.2"}
            with (mock.patch.object(antigravitymeter.Path, "home", return_value=home),
                  mock.patch.dict(antigravitymeter.os.environ, LOCALAPPDATA=folder),
                  mock.patch.object(antigravitymeter.shutil, "which", return_value=None),
                  mock.patch.object(antigravitymeter, "run_agy", side_effect=lambda file, *_, **__: versions[file])):
                self.assertEqual(antigravitymeter.find_agy(), new)
                versions[new] = "1.5.21"
                with self.assertRaises(FileNotFoundError):
                    antigravitymeter.find_agy()

    def test_time_limit(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            antigravitymeter.run_agy(sys.executable, "-c", "import time; time.sleep(30)", timeout=1)

    @unittest.skipUnless(sys.platform == "win32", "Windows job objects")
    def test_ends_what_the_program_left_running(self):
        with tempfile.TemporaryDirectory() as folder:
            alive = Path(folder) / "alive"
            child = f"import time\nwhile True: open({str(alive)!r}, 'a').write('x'); time.sleep(0.05)"
            parent = (f"import os, subprocess, sys, time; subprocess.Popen([sys.executable, '-c', {child!r}])\n"
                      f"while not os.path.exists({str(alive)!r}): time.sleep(0.05)\nprint('done')")
            self.assertEqual(antigravitymeter.run_agy(sys.executable, "-c", parent, timeout=20).strip(), "done")
            time.sleep(0.3)
            size = alive.stat().st_size
            time.sleep(0.5)
            self.assertEqual(alive.stat().st_size, size)


if __name__ == "__main__":
    unittest.main()
