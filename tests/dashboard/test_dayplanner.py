"""Planner checks on synthetic calendars. Run with the tray's Python environment."""

from datetime import datetime, timedelta
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from zoneinfo import ZoneInfo

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import dayplanner
from dayplanner import Planner, opportunity, read_events, retry_delay, show_tomorrow, timeline
import language
import metertray

ZONE = ZoneInfo("Europe/Kyiv")
CLOCK = {"tz": "Europe/Kyiv", "lat": 50.0, "lon": 30.0, "lang": "en"}
FEED = ("", "https://calendar.test/a.ics")
OTHER = ("", "https://calendar.test/b.ics")
logging.disable(logging.CRITICAL)


def at(hour, minute=0, day=23):
    return datetime(2026, 12, day, hour, minute, tzinfo=ZONE)


def ics(*events):
    body = "".join(f"BEGIN:VEVENT\r\nUID:{i}\r\nDTSTART;TZID=Europe/Kyiv:{begin:%Y%m%dT%H%M%S}\r\n"
                   f"DTEND;TZID=Europe/Kyiv:{end:%Y%m%dT%H%M%S}\r\n{extra}END:VEVENT\r\n"
                   for i, (begin, end, extra) in enumerate(events))
    return f"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:test\r\n{body}END:VCALENDAR\r\n".encode()


def sun(now):
    return [(now.replace(hour=8, minute=20).timestamp(), now.replace(hour=16, minute=26).timestamp())]


def rows(now, feels=10, daylight=1, probability=0, clouds=80):
    start = int(now.timestamp()) // 3600 * 3600
    return [(start + i * 3600, feels, 5, 10, probability, 0, clouds, daylight) for i in range(6)]


class Client:
    def __init__(self, feeds):
        self.feeds = feeds
        self.calls = 0

    def download(self, url):
        self.calls += 1
        if self.feeds[url] is None:
            raise httpx.ConnectError("offline")
        return self.feeds[url]


class PlannerCase(unittest.TestCase):
    def setUp(self):
        self.now, self.tick, self.feeds = at(12), 1000.0, [FEED]
        self.forecast_ok = True
        fake = mock.Mock(wraps=datetime)
        fake.now = lambda zone: self.now
        fake.min = datetime.min

        def load(*_):
            if not self.forecast_ok:
                raise httpx.ConnectError("offline")
            return rows(self.now), sun(self.now)

        for target, value in (("datetime", fake), ("forecast", load), ("read_feeds", lambda: self.feeds),
                              ("download", Client.download), ("read_safely", self.read_here)):
            patch = mock.patch.object(dayplanner, target, value)
            patch.start()
            self.addCleanup(patch.stop)
        clock = mock.patch.object(dayplanner.time, "monotonic", lambda: self.tick)
        clock.start()
        self.addCleanup(clock.stop)
        self.planner = Planner("http://clock.test")

    @staticmethod
    def read_here(raw, now, address):
        # isinstance() in read_events needs the real class.
        with mock.patch.object(dayplanner, "datetime", datetime):
            return read_events(raw, now, address)

    def sample(self, client, tomorrow=True):
        return self.planner.sample(client, CLOCK, True, tomorrow)

    def test_failed_feed_keeps_last_copy_without_walks(self):
        client = Client({FEED[1]: ics((at(16), at(17), ""))})
        good = self.sample(client)
        self.assertEqual(good[180], "w")
        self.assertEqual(good[100:110], "2" * 10)
        client.feeds[FEED[1]] = b"<html>sign in</html>"
        self.tick += 301
        stale = self.sample(client)
        self.assertEqual(stale[:180], good[:180])
        self.assertNotEqual(stale[180], "w")
        self.assertIn("last good copy", self.planner.summary)
        client.feeds[FEED[1]] = ics()
        self.tick += 56
        self.assertEqual(self.sample(client)[:181], "0" * 180 + "w")

    def test_unreadable_event_keeps_the_day_but_hides_walks(self):
        broken = b"BEGIN:VEVENT\r\nUID:x\r\nDTSTART:garbage\r\nEND:VEVENT\r\nEND:VCALENDAR"
        client = Client({FEED[1]: ics((at(16), at(17), "")).replace(b"END:VCALENDAR", broken)})
        plan = self.sample(client)
        self.assertEqual(plan[100:110], "2" * 10)
        self.assertNotEqual(plan[180], "w")
        self.assertIn("events not readable: 1", self.planner.summary)

    def test_one_failed_feed_keeps_the_others_current(self):
        self.feeds = [FEED, OTHER]
        client = Client({FEED[1]: ics((at(14), at(15), "")), OTHER[1]: ics()})
        self.sample(client)
        client.feeds = {FEED[1]: None, OTHER[1]: ics((at(18), at(19), ""))}
        self.tick += 301
        plan = self.sample(client)
        self.assertEqual((plan[80], plan[120]), ("2", "2"))

    def test_copy_expires_and_first_failure_shows_no_calendar(self):
        client = Client({FEED[1]: None})
        self.assertEqual(self.sample(client)[:180], "3" * 180)
        client.feeds[FEED[1]] = ics()
        self.tick += 56
        self.assertEqual(self.sample(client)[:180], "0" * 180)
        client.feeds[FEED[1]] = None
        self.tick += dayplanner.CALENDAR_LIFETIME + 1
        plan = self.sample(client)
        self.assertEqual(plan[:180], "3" * 180)
        self.assertNotEqual(plan[180], "w")
        self.tick += 1
        self.assertEqual(self.sample(client)[:180], "3" * 180)

    def test_quick_retries_do_not_refetch(self):
        client = Client({FEED[1]: None})
        for _ in range(5):
            self.sample(client)
            self.tick += 2
        self.assertEqual(client.calls, 1)

    def test_stale_copy_rolls_over_midnight(self):
        client = Client({FEED[1]: ics((at(10, day=24), at(11, day=24), ""))})
        self.now = at(23, 50)
        self.sample(client)
        client.feeds[FEED[1]] = None
        self.now = at(0, 5, day=24)
        self.tick += 900
        plan = self.sample(client)
        self.assertEqual(plan[40:50], "2" * 10)
        self.assertNotEqual(plan[-1], "t")

    def test_forecast_reused_then_dropped(self):
        client = Client({FEED[1]: ics()})
        self.sample(client)
        self.forecast_ok = False
        self.tick += 901
        self.assertNotEqual(self.sample(client)[180], "-")
        self.tick += dayplanner.FORECAST_LIFETIME
        self.assertEqual(self.sample(client)[180], "-")

    def test_tomorrow_only_when_clock_supports_it(self):
        client = Client({FEED[1]: ics((at(9, day=24), at(10, day=24), ""))})
        self.now = at(21)
        plan = self.sample(client)
        self.assertEqual((plan[29:41], plan[-1]), ("0" + "2" * 10 + "0", "t"))
        self.assertEqual(self.sample(client, tomorrow=False)[:180], "0" * 180)


class HostileCalendarCase(unittest.TestCase):
    """Anyone can send an invitation, so no event may stop the others or the app."""

    GOOD = (at(15), at(16), "")
    SPAN = "DTSTART:20200101T100000Z\r\nDTEND:20200101T100001Z\r\n"

    def read(self, extra, reader=read_events):
        raw = ics(self.GOOD).replace(b"END:VCALENDAR", (
            f"BEGIN:VEVENT\r\nUID:x\r\n{extra}\r\nEND:VEVENT\r\nEND:VCALENDAR").encode())
        events, skipped = reader(raw, at(12), "")
        return [(begin, end) for begin, end, _ in events], skipped

    def test_bad_events_are_skipped_and_counted(self):
        for extra in ("DTSTART:garbage\r\nDTEND:20261223T150000Z", "SUMMARY:no start",
                      "DTSTART:20261223T150000Z\r\nDURATION:P99999999999D",
                      "DTSTART:20261223T150000Z\r\nDTEND:20261223T160000Z\r\nRRULE:FREQ=NOPE",
                      self.SPAN + "RRULE:FREQ=SECONDLY", self.SPAN + "RRULE:FREQ=MINUTELY",
                      self.SPAN + "RRULE:FREQ=HOURLY;BYMONTH=2;BYMONTHDAY=30",
                      self.SPAN + "RRULE:FREQ=DAILY;BYMINUTE=" + ",".join(map(str, range(60)))):
            with self.subTest(extra):
                self.assertEqual(self.read(extra), ([self.GOOD[:2]], 1))

    def test_a_broken_event_long_ago_does_not_count(self):
        self.assertEqual(self.read("DTSTART:20200101T100000Z\r\nDTEND:garbage"), ([self.GOOD[:2]], 0))

    def test_reads_in_a_process_of_its_own(self):
        self.assertEqual(self.read("DTSTART:garbage", dayplanner.read_safely), ([self.GOOD[:2]], 1))
        with self.assertRaises(ValueError):
            dayplanner.read_safely(b"<html>sign in</html>", at(12), "")

    def test_a_calendar_that_takes_too_long_is_ended(self):
        with mock.patch.object(dayplanner, "READ_SECONDS", 0.01), self.assertRaises(subprocess.TimeoutExpired):
            dayplanner.read_safely(ics(self.GOOD), at(12), "")


class DownloadCase(unittest.TestCase):
    def fetch(self, answers):
        self.asked = []

        def answer(request):
            self.asked.append(str(request.url))
            return answers[str(request.url)]

        with httpx.Client(transport=httpx.MockTransport(answer)) as client:
            return dayplanner.download(client, "https://a.test/secret")

    @staticmethod
    def moved(to):
        return httpx.Response(302, headers={"Location": to})

    def test_follows_https_only(self):
        good = httpx.Response(200, content=b"x")
        self.assertEqual(self.fetch({"https://a.test/secret": self.moved("https://b.test/"), "https://b.test/": good}), b"x")
        with self.assertRaises(ValueError):
            self.fetch({"https://a.test/secret": self.moved("http://a.test/secret")})
        self.assertEqual(self.asked, ["https://a.test/secret"])

    def test_limits(self):
        with self.assertRaises(ValueError):
            self.fetch({"https://a.test/secret": self.moved("https://a.test/secret")})
        with mock.patch.object(dayplanner, "FEED_LIMIT", 3), self.assertRaises(ValueError):
            self.fetch({"https://a.test/secret": httpx.Response(200, content=b"four")})
        with self.assertRaises(httpx.HTTPStatusError):
            self.fetch({"https://a.test/secret": httpx.Response(404)})


class ClockSettingsCase(unittest.TestCase):
    """A web password hides the settings from the tray app."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.copy = Path(folder.name) / "clock.json"
        patch = mock.patch.object(dayplanner, "CLOCK_COPY", self.copy)
        patch.start()
        self.addCleanup(patch.stop)
        self.locked = False

    def read(self, base="http://clock.test"):
        def answer(request):
            if self.locked:
                return httpx.Response(401)
            return httpx.Response(200, json={"clock": CLOCK, "features": {"widePlan": True},
                                             "wifi": [{"ssid": "home-network"}]})
        with httpx.Client(transport=httpx.MockTransport(answer)) as client:
            return dayplanner.clock_settings(client, base)

    def test_password_keeps_the_last_settings(self):
        before = self.read()
        self.assertEqual(before["clock"], CLOCK)
        self.assertNotIn("home-network", self.copy.read_text(encoding="utf-8"))
        self.locked = True
        self.assertEqual(self.read(), before)

    def test_password_without_a_copy_of_this_clock(self):
        self.locked = True
        self.assertRaises(PermissionError, self.read)
        self.locked = False
        self.read()
        self.locked = True
        self.assertRaises(PermissionError, self.read, "http://other.test")


class FindCase(unittest.TestCase):
    def test_finds_only_dashboard_clocks(self):
        versions = {"a": b"3.24.0-dashboard", "b": b"3.24.0", "c": None}

        class Zeroconf:
            def get_service_info(self, kind, name, timeout):
                return mock.Mock(server=name + ".local.", properties={b"ver": versions[name]})

            def close(self):
                pass

        def browse(zeroconf, kind, handlers):
            for name in versions:
                handlers[0](zeroconf, kind, name, None)

        with mock.patch.object(metertray, "Zeroconf", Zeroconf), \
             mock.patch.object(metertray, "ServiceBrowser", browse), \
             mock.patch.object(metertray.time, "sleep"):
            self.assertEqual(metertray.find_clocks(0.1), ["a.local"])


class RulesCase(unittest.TestCase):
    def test_retry_delay(self):
        self.assertEqual([retry_delay(n) for n in (0, 1, 2, 3, 6, 7, 99)], [60, 1, 2, 4, 32, 60, 60])

    def test_tomorrow_switch(self):
        lunch = [(at(12), at(13), False)]
        self.assertFalse(show_tomorrow(lunch, at(17, 59)))
        self.assertTrue(show_tomorrow(lunch, at(18)))
        late = [(at(21), at(22), True)]
        self.assertFalse(show_tomorrow(late, at(21, 59)))
        self.assertTrue(show_tomorrow(late, at(22)))
        self.assertFalse(show_tomorrow([], at(20, 59)))
        self.assertTrue(show_tomorrow([], at(21)))
        self.assertFalse(show_tomorrow([(at(23), at(2, day=24), False)], at(23, 30)))

    def test_overnight_event_clips_on_both_days(self):
        events = [(at(23), at(7, day=24), False)]
        self.assertEqual(timeline(events, at(12))[0], "0" * 170 + "2" * 10)
        self.assertEqual(timeline(events, at(12), True, True)[0], "2" * 10 + "0" * 170)

    def test_classification(self):
        raw = ics((at(8), at(9), "TRANSP:TRANSPARENT\r\n"), (at(8, 30), at(9, 30), ""),
                  (at(11), at(12), "STATUS:CANCELLED\r\n"),
                  (at(15, day=1), at(16, day=1), "RRULE:FREQ=DAILY\r\n"))
        strip, _ = timeline(read_events(raw, at(7), "")[0], at(7))
        self.assertEqual((strip[20:25], strip[25:35], strip[50:60], strip[90:100]),
                         ("1" * 5, "2" * 10, "0" * 10, "2" * 10))

    def test_walk_limits(self):
        now = at(12)
        for feels, expected in ((-10, "w"), (-11, "d"), (26, "w"), (27, "d")):
            self.assertEqual(opportunity(rows(now, feels), sun(now), now, 180)[0], expected)
        self.assertNotEqual(opportunity(rows(now), sun(now), now, 0)[0], "w")

    def test_sunset_ends_walks_and_sun(self):
        for now, clouds, expected in ((at(15, 55), 80, "w31m"), (at(16, 10), 80, "d3h+"),
                                      (at(17), 80, "d3h+"), (at(8, 10), 80, "d3h+"),
                                      (at(8, 20), 80, "w3h+"), (at(16), 0, "s26m"),
                                      (at(16, 40), 0, "d3h+")):
            self.assertEqual(opportunity(rows(now, clouds=clouds), sun(now), now, 180), expected)


class CodexReaderCase(unittest.TestCase):
    def test_a_replaced_process_cannot_write_to_the_next_ones_queue(self):
        release = threading.Event()

        def old_output():
            release.wait(5)
            yield '{"id": 1, "result": {"old": true}}\n'

        server = metertray.codexmeter.CodexAppServer("codex")
        threads = []
        real = threading.Thread

        def thread(**kw):
            threads.append(real(**kw))
            return threads[-1]

        process = mock.Mock(stdout=old_output())
        with (mock.patch.object(metertray.codexmeter.subprocess, "Popen", return_value=process),
              mock.patch.object(metertray.codexmeter.threading, "Thread", side_effect=thread),
              mock.patch.object(server, "_request"), mock.patch.object(server, "_notify")):
            server._spawn()
        server.stop()
        release.set()
        threads[0].join(5)
        self.assertFalse(threads[0].is_alive())
        self.assertTrue(server.rx.empty())


class LanguageCase(unittest.TestCase):
    def setUp(self):
        self.addCleanup(language.use, "en")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        copy = mock.patch.object(dayplanner, "CLOCK_COPY", Path(folder.name) / "clock.json")
        copy.start()
        self.addCleanup(copy.stop)

    def test_every_text_has_its_ukrainian(self):
        tools = Path(language.__file__).parent
        source = "".join((tools / name).read_text(encoding="utf-8") for name in ("metertray.py", "dayplanner.py"))
        for text, ukrainian in language.UKRAINIAN.items():
            self.assertIn(f'"{text}"', source)
            fields = [sorted(re.findall(r"{\w+}", value)) for value in (text, ukrainian)]
            self.assertEqual(*fields)
        for text in re.findall(r'\btr\("([^"]+)"', source):
            self.assertIn(text, language.UKRAINIAN)

    def test_account_line(self):
        meter = metertray.Meter("Claude", "http://clock.test/x", None)
        language.use("uk")
        self.assertEqual(meter.summary(detail=True), "Claude: очікування даних")
        meter.snapshot = ({"s": 12, "sr": 135, "w": 53, "wr": 0}, time.monotonic(), "Last reading")
        self.assertEqual(meter.summary(detail=True), "Claude: 5 год: 12% (оновлення через 2 год 15 хв) | "
                                                     "7 дн: 53% (оновлення через мить) [останні дані]")
        language.use("de")      # a language that the app lacks changes nothing
        self.assertEqual(metertray.reset_text(0), "мить")
        language.use("en")
        self.assertIn("5h 12% used (resets in 2h 15m)", meter.summary(detail=True))

    def test_follows_the_clock_even_with_a_password(self):
        answers = {"/api/config": httpx.Response(401), "/api/plan": httpx.Response(200, text="OK uk")}
        dayplanner.CLOCK_COPY.write_text(json.dumps(
            {"base": "http://clock.test", "clock": CLOCK, "features": {}}), encoding="utf-8")
        planner = Planner("http://clock.test")
        stop = threading.Event()
        transport = httpx.MockTransport(lambda request: answers[request.url.path])
        real = httpx.Client
        with (mock.patch.object(dayplanner.httpx, "Client", lambda **_: real(transport=transport)),
              mock.patch.object(dayplanner, "read_feeds", lambda: []),
              mock.patch.object(dayplanner, "forecast", side_effect=httpx.ConnectError("offline"))):
            planner.refresh.set()
            planner.run(stop, stop.set)
        self.assertEqual(planner.summary, "Немає календарів · Прогноз недоступний")


class PushCase(unittest.TestCase):
    def test_push_recovers_without_a_new_reading(self):
        meter = metertray.Meter("Test", "http://clock.test/x", None)
        meter.refresh = mock.Mock(wait=mock.Mock(return_value=False))
        client = mock.Mock()
        client.post.side_effect = [httpx.ConnectError("x"), httpx.ReadTimeout("x"), mock.Mock()]
        self.assertTrue(meter.push(client, {"s": 1}, threading.Event()))
        self.assertEqual([c.args[0] for c in meter.refresh.wait.call_args_list], [1, 2])
        client.post.side_effect = httpx.ConnectError("x")
        self.assertFalse(meter.push(client, {"s": 1}, threading.Event()))
        self.assertEqual(client.post.call_count, 3 + 6)


class TrayCase(unittest.TestCase):
    def test_icon_has_one_bar_for_each_account(self):
        def rows(bars):
            icon = metertray.make_icon(bars)
            return sum(icon.getpixel((40, y)) == (0x56, 0x5F, 0x69, 255) for y in range(64))

        claude, codex, other = ("#ef9b73", None), ("#45d5b3", None), ("#9b8afb", None)
        self.assertEqual([rows([]), rows([claude]), rows([claude, codex]), rows([claude, codex, other])],
                         [0, 30, 60, 48])

    def test_tray_starts_without_accounts(self):
        with (mock.patch.object(sys, "argv", ["metertray.py", "--clock", "clock.test"]),
              mock.patch.object(metertray.codexmeter, "find_codex", return_value=None),
              mock.patch.object(metertray, "Icon") as icon, mock.patch.object(metertray, "RotatingFileHandler"),
              mock.patch.object(metertray.logging, "basicConfig")):
            metertray.main()
        icon.return_value.run.assert_called_once()

    def test_start_with_windows_reports_what_windows_says(self):
        with mock.patch.object(metertray.subprocess, "run") as run:
            run.return_value.stdout = "False\n"
            self.assertIs(metertray.start_with_windows(), False)
            self.assertNotIn("Set-ScheduledTask", run.call_args.args[0][-1])
            self.assertIs(metertray.start_with_windows(True), False)   # the change was refused
            self.assertIn("Enabled = $true", run.call_args.args[0][-1])
            run.return_value.stdout = ""
            self.assertIsNone(metertray.start_with_windows(False))
            run.side_effect = OSError
            self.assertIsNone(metertray.start_with_windows())


if __name__ == "__main__":
    unittest.main()
