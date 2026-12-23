"""Merge private calendars locally and send only availability and weather to SmallTV."""

from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
import threading
import time
from zoneinfo import ZoneInfo

import httpx
from icalendar import Calendar
import recurring_ical_events


FEEDS = Path.home() / ".smalltv-calendars.txt"
FORECAST = "https://api.open-meteo.com/v1/forecast"
FIELDS = ("apparent_temperature", "wind_speed_10m", "wind_gusts_10m",
          "precipitation_probability", "precipitation", "cloud_cover", "is_day")


def open_feeds():
    if not FEEDS.exists():
        FEEDS.write_text("# One private HTTPS or webcal iCalendar link per line.\n"
                         "# Optional: put your attendee address before the link, separated by a space.\n",
                         encoding="utf-8")
    os.startfile(str(FEEDS))


def read_feeds():
    if not FEEDS.exists():
        return []
    result = []
    for line in FEEDS.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        address = parts[0].casefold() if len(parts) == 2 else ""
        url = parts[-1].replace("webcal://", "https://", 1)
        if not url.startswith("https://") or (address and "@" not in address):
            raise ValueError("Invalid calendar entry")
        result.append((address, url))
    return result


def local_time(value, zone):
    if value.tzinfo is None:
        return value.replace(tzinfo=zone)
    return value.astimezone(zone)


def intervals(raw, now, address):
    calendar = Calendar.from_ical(raw)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    events = recurring_ical_events.of(calendar).between(start, start + timedelta(days=2))
    for event in events:
        begin = event.decoded("DTSTART")
        end = event.decoded("DTEND", None)
        if not isinstance(begin, datetime) or not isinstance(end, datetime):
            continue
        begin = local_time(begin, now.tzinfo)
        end = local_time(end, now.tzinfo)
        if end <= begin or (begin.time() == end.time() == datetime.min.time()):
            continue
        status = str(event.get("STATUS", "")).upper()
        if status == "CANCELLED":
            continue
        attendees = event.get("ATTENDEE", [])
        if not isinstance(attendees, list):
            attendees = [attendees]
        response = next((str(person.params.get("PARTSTAT", "")).upper()
                         for person in attendees if address and
                         str(person).casefold().removeprefix("mailto:") == address), "")
        busy = str(event.get("X-MICROSOFT-CDO-BUSYSTATUS", "")).upper()
        if response == "DECLINED":
            continue
        nonblocking = ("TENTATIVE" in (response, status, busy) or busy == "FREE"
                       or str(event.get("TRANSP", "")).upper() == "TRANSPARENT")
        yield begin, end, nonblocking


def timeline(events, now, wide=True):
    origin = now.replace(hour=6 if wide else 8, minute=0, second=0, microsecond=0)
    slots = [0] * (180 if wide else 120)
    free = 180
    for begin, end, nonblocking in events:
        if not nonblocking and end.timestamp() > now.timestamp():
            minutes = int((begin.timestamp() - now.timestamp()) // 60)
            free = min(free, max(0, minutes - 5))
        first = max(0, int((begin - origin).total_seconds() // 360))
        last = min(len(slots), -int((origin - end).total_seconds() // 360))
        for index in range(first, last):
            slots[index] = max(slots[index], 1 if nonblocking else 2)
    return "".join(map(str, slots)), free


def forecast(client, clock):
    latitude, longitude = clock["lat"], clock["lon"]
    if not (latitude or longitude):
        raise ValueError("Missing clock location")
    response = client.get(FORECAST, params={
        "latitude": latitude, "longitude": longitude, "hourly": ",".join(FIELDS),
        "timeformat": "unixtime", "forecast_days": 3, "past_days": 1,
    })
    response.raise_for_status()
    hourly = response.json()["hourly"]
    return list(zip(hourly["time"], *(hourly[key] for key in FIELDS), strict=True))


def opportunity(rows, now, free):
    stamp = now.timestamp()
    hours = [row for row in rows if stamp - 3600 < row[0] <= stamp + 10800]
    if len(hours) < 3 or any(None in row for row in hours):
        return "-"
    states = []
    for epoch, feels, wind, gust, probability, amount, clouds, daylight in hours:
        wet = probability >= 50 or amount >= 0.1
        walk = (not wet and probability < 30 and 5 <= feels <= 26
                and wind <= 25 and gust <= 40)
        states.append((epoch, wet, walk, daylight and clouds < 30))

    def remaining(column):
        for state in states[1:]:
            if state[column] != states[0][column]:
                return max(1, int((state[0] - stamp) // 60))
        return 180

    def indicator(code, minutes):
        if minutes >= 180:
            return code + "3h+"
        if minutes >= 100:
            hours, remainder = divmod(minutes, 60)
            return code + str(hours) + ("h+" if remainder else "h")
        return code + f"{minutes}m"

    _, wet, walk, sunny = states[0]
    dry = remaining(1)
    if wet:
        return indicator("e", dry)
    if dry <= 60:
        return indicator("r", dry)
    sunshine = min(dry, remaining(3))
    if sunny and sunshine <= 60:
        return indicator("s", sunshine)
    window = min(free, remaining(2))
    if walk and window >= 20:
        return indicator("w", window)
    return indicator("s", sunshine) if sunny else indicator("d", dry)


class Planner:
    def __init__(self, base):
        self.base = base
        self.refresh = threading.Event()
        self.summary = "Day planner starting"
        self.events = []
        self.rows = []
        self.next_calendar = self.next_weather = 0
        self.sources = None
        self.location = None

    def sample(self, client, clock, wide=True):
        now = datetime.now(ZoneInfo(clock.get("tz") or "UTC"))
        tick = time.monotonic()
        strip, free = "3" * (180 if wide else 120), 180
        try:
            feeds = read_feeds()
            sources = (feeds, now.date(), now.tzinfo)
            if sources != self.sources or tick >= self.next_calendar:
                merged = []
                for address, url in feeds:
                    response = client.get(url, follow_redirects=True)
                    response.raise_for_status()
                    merged.extend(intervals(response.content, now, address))
                self.events = merged
                self.sources = sources
                self.next_calendar = tick + 300
            if feeds:
                strip, free = timeline(self.events, now, wide)
            calendar_status = f"Calendars: {len(feeds)}" if feeds else "No calendars"
        except Exception:
            # A partial schedule must never imply that a walk fits.
            free = 0
            calendar_status = "Check calendar links"
            self.sources = None
        try:
            location = (clock["lat"], clock["lon"])
            if location != self.location or tick >= self.next_weather:
                self.rows = forecast(client, clock)
                self.location = location
                self.next_weather = tick + 900
            icon = opportunity(self.rows, now, free)
        except Exception:
            icon = "-"
        self.summary = calendar_status + (" · Forecast unavailable" if icon == "-" else " · Forecast ready")
        return strip + icon

    def run(self, stop, update):
        with httpx.Client(timeout=12, trust_env=False) as client:
            while not stop.is_set():
                try:
                    response = client.get(self.base + "/api/config")
                    response.raise_for_status()
                    config = response.json()
                    plan = self.sample(client, config["clock"], config.get("features", {}).get("widePlan", False))
                    client.post(self.base + "/api/plan", content=plan,
                                headers={"Content-Type": "text/plain"}).raise_for_status()
                except Exception as exc:
                    logging.warning("Day planner unavailable (%s)", type(exc).__name__)
                    self.summary = "Check clock settings or firmware"
                if stop.is_set():
                    return
                update()
                if self.refresh.wait(60):
                    self.refresh.clear()
                    self.next_calendar = self.next_weather = 0
