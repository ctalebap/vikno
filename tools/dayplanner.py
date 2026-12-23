"""Merge private calendars locally and send only availability and weather to SmallTV."""

from datetime import datetime, timedelta
import json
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
CLOCK_COPY = Path.home() / ".smalltv-clock.json"  # Last settings read from the clock.
FORECAST = "https://api.open-meteo.com/v1/forecast"
FIELDS = ("apparent_temperature", "wind_speed_10m", "wind_gusts_10m",
          "precipitation_probability", "precipitation", "cloud_cover", "is_day")
CALENDAR_LIFETIME = 6 * 3600  # Seconds to reuse the last good copy of a feed.
FORECAST_LIFETIME = 3 * 3600
WALK_FEELS = (-10, 26)
EVENING_HOUR = 18  # Earliest switch to tomorrow, once today's events are over.
LATE_HOUR = 21     # Switch time on a day without timed events.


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


def show_tomorrow(events, now):
    """Keep today visible until its last timed event ends, even late at night."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = midnight + timedelta(days=1)
    ends = [end for begin, end, _ in events if begin < tomorrow and end > midnight]
    if not ends:
        return now.hour >= LATE_HOUR
    return now.hour >= EVENING_HOUR and max(ends) <= now


def timeline(events, now, wide=True, tomorrow=False):
    origin = (now + timedelta(days=tomorrow)).replace(hour=6 if wide else 8, minute=0, second=0, microsecond=0)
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
        "daily": "sunrise,sunset", "timezone": "auto",
        "timeformat": "unixtime", "forecast_days": 3, "past_days": 1,
    })
    response.raise_for_status()
    body = response.json()
    hourly, daily = body["hourly"], body["daily"]
    return (list(zip(hourly["time"], *(hourly[key] for key in FIELDS), strict=True)),
            list(zip(daily["sunrise"], daily["sunset"], strict=True)))


def opportunity(rows, days, now, free):
    stamp = now.timestamp()
    # The hourly is_day flag can lag sunset by most of an hour.
    light = next((int((sunset - stamp) // 60) for sunrise, sunset in days
                  if sunrise <= stamp < sunset), 0)
    hours = [row for row in rows if stamp - 3600 < row[0] <= stamp + 10800]
    if len(hours) < 3 or any(None in row for row in hours):
        return "-"
    states = []
    for epoch, feels, wind, gust, probability, amount, clouds, daylight in hours:
        wet = probability >= 50 or amount >= 0.1
        walk = (not wet and probability < 30
                and WALK_FEELS[0] <= feels <= WALK_FEELS[1]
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
    sunshine = min(dry, remaining(3), light)
    sunny = sunny and sunshine > 0
    if sunny and sunshine <= 60:
        return indicator("s", sunshine)
    window = min(free, remaining(2), light)
    if walk and window >= 20:
        return indicator("w", window)
    return indicator("s", sunshine) if sunny else indicator("d", dry)


def retry_delay(failures):
    """Wait 1, 2, 4... seconds after failures, up to the normal minute."""
    return min(60, 2 ** min(failures - 1, 6)) if failures else 60


def clock_settings(client, base):
    """The location, time zone and features of the clock.

    A web password hides the settings page from this app too. It then uses the
    settings it last saw, so the calendar and walks go on.
    """
    response = client.get(base + "/api/config")
    if response.status_code == 401:
        try:
            saved = json.loads(CLOCK_COPY.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        if saved.get("base") != base:
            raise PermissionError("The clock has a password")
        return saved
    response.raise_for_status()
    config = response.json()
    clock = config["clock"]
    settings = {"base": base, "clock": {key: clock.get(key) for key in ("tz", "lat", "lon")},
                "features": config.get("features", {})}
    text = json.dumps(settings)
    try:
        if not CLOCK_COPY.exists() or CLOCK_COPY.read_text(encoding="utf-8") != text:
            CLOCK_COPY.write_text(text, encoding="utf-8")
    except OSError as exc:
        logging.warning("Could not keep the clock settings (%s)", type(exc).__name__)
    return settings


class Planner:
    def __init__(self, base):
        self.base = base
        self.refresh = threading.Event()
        self.summary = "Day planner starting"
        self.events = []
        self.feeds = {}
        self.stale = False
        self.rows = []
        self.days = []
        self.rows_at = 0
        self.next_calendar = self.next_weather = 0
        self.sources = None
        self.location = None

    def load_calendars(self, client, feeds, now, tick):
        """Merge every feed, reusing a recent copy of any that fails."""
        merged, stale, copies = [], False, {}
        for feed in feeds:
            address, url = feed
            try:
                response = client.get(url, follow_redirects=True)
                response.raise_for_status()
                raw, loaded_at = response.content, tick
                events = list(intervals(raw, now, address))
            except Exception as exc:
                logging.warning("Calendar feed failed (%s)", type(exc).__name__)
                raw, loaded_at = self.feeds.get(feed, (None, 0))
                if raw is None or tick - loaded_at > CALENDAR_LIFETIME:
                    raise
                events = list(intervals(raw, now, address))
                stale = True
            copies[feed] = (raw, loaded_at)
            merged.extend(events)
        self.feeds, self.events, self.stale = copies, merged, stale

    def sample(self, client, clock, wide=True, can_show_tomorrow=False):
        now = datetime.now(ZoneInfo(clock.get("tz") or "UTC"))
        tick = time.monotonic()
        strip, free = "3" * (180 if wide else 120), 180
        tomorrow = False
        try:
            feeds = read_feeds()
            sources = (feeds, now.date(), now.tzinfo)
            if sources != self.sources or tick >= self.next_calendar:
                # Pace attempts here so quick clock retries do not refetch feeds.
                self.sources = sources
                self.next_calendar = tick + 55
                self.events = None
                self.load_calendars(client, feeds, now, tick)
                if not self.stale:
                    self.next_calendar = tick + 300
            if self.events is None:
                raise RuntimeError("Calendars unavailable")
            if feeds:
                tomorrow = can_show_tomorrow and show_tomorrow(self.events, now)
                strip, free = timeline(self.events, now, wide, tomorrow)
            calendar_status = f"Calendars: {len(feeds)}" if feeds else "No calendars"
            if self.stale:
                # An outdated schedule must never imply that a walk fits.
                free = 0
                calendar_status = "Calendars: last good copy"
        except Exception:
            # A partial schedule must never imply that a walk fits.
            free = 0
            calendar_status = "Check calendar links"
        try:
            location = (clock["lat"], clock["lon"])
            if location != self.location or tick >= self.next_weather:
                if location != self.location:
                    self.rows = []
                    self.location = location
                self.next_weather = tick + 55
                try:
                    self.rows, self.days = forecast(client, clock)
                    self.rows_at = tick
                    self.next_weather = tick + 900
                except Exception as exc:
                    logging.warning("Forecast failed (%s)", type(exc).__name__)
                    if tick - self.rows_at > FORECAST_LIFETIME:
                        self.rows = []
            icon = opportunity(self.rows, self.days, now, free)
        except Exception:
            icon = "-"
        self.summary = calendar_status + (" · Forecast unavailable" if icon == "-" else " · Forecast ready")
        return strip + icon + ("t" if tomorrow else "")

    def run(self, stop, update):
        failures = 0
        with httpx.Client(timeout=12, trust_env=False) as client:
            while not stop.is_set():
                try:
                    config = clock_settings(client, self.base)
                    features = config["features"]
                    plan = self.sample(client, config["clock"], features.get("widePlan", False),
                                       features.get("tomorrowPlan", False))
                    client.post(self.base + "/api/plan", content=plan,
                                headers={"Content-Type": "text/plain"}).raise_for_status()
                    failures = 0
                except Exception as exc:
                    failures += 1
                    logging.warning("Day planner unavailable (%s)", type(exc).__name__)
                    self.summary = ("Remove the clock's password once, so this app can read its location"
                                    if isinstance(exc, PermissionError) else "Check clock settings or firmware")
                if stop.is_set():
                    return
                update()
                if self.refresh.wait(retry_delay(failures)):
                    self.refresh.clear()
                    self.next_calendar = self.next_weather = 0
