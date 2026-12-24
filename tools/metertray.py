"""One notification-area icon for the SmallTV feeds: calendar, Claude, Codex and Antigravity.

Each account is optional. Without any, the tray still sends the calendar."""

import argparse
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import subprocess
import threading
import time
import webbrowser

import httpx
from PIL import Image, ImageDraw
from pystray import Icon, Menu, MenuItem
from zeroconf import ServiceBrowser, Zeroconf

import antigravitymeter
import claudemeter
import codexmeter
from dayplanner import Planner, open_feeds
from language import tr


log = logging.getLogger(__name__)
PUSH_RETRIES = (1, 2, 4, 8, 16)  # Seconds; the next reading follows a minute later.
WINDOWS = (("5h", "s", "sr", 5 * 60), ("7d", "w", "wr", 7 * 24 * 60))
BAR_MODES = (("5h", "Five-hour"), ("7d", "Weekly"), ("highest", "Higher usage"))
PREFERENCES = Path.home() / ".smalltv-meters.json"
TASK = "Vikno tray"  # Set up by install-tray.ps1, which also leaves the marker file.
INSTALL_DIR = Path(__file__).resolve().parents[1]
INSTALLED = (INSTALL_DIR / "vikno-tray.txt").exists()
# Beside app, which every update replaces. A source checkout stays clean.
LOG_FILE = INSTALL_DIR / "meters.log" if INSTALLED else Path.home() / ".smalltv-meters.log"


def load_bar_mode():
    try:
        mode = json.loads(PREFERENCES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "highest"
    return mode if any(mode == value for value, _ in BAR_MODES) else "highest"


def save_bar_mode(mode):
    temporary = PREFERENCES.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(mode) + "\n", encoding="utf-8")
        temporary.replace(PREFERENCES)
    except OSError as exc:
        log.warning("Could not save the tray bar mode (%s)", type(exc).__name__)


def start_with_windows(enable=None):
    """Whether the installed app starts at sign-in, after changing it if asked.

    None means that Windows did not say. Only the task's trigger changes, so
    the app can still be started from the Start menu.
    """
    change = "" if enable is None else (
        f"$t.Triggers[0].Enabled = ${str(enable).lower()}; $t = Set-ScheduledTask -InputObject $t; ")
    script = (f"$ErrorActionPreference = 'Stop'; $t = Get-ScheduledTask -TaskName '{TASK}'; {change}"
              f"(Get-ScheduledTask -TaskName '{TASK}').Triggers[0].Enabled")
    try:
        result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                                capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        answer = {"True": True, "False": False}.get(result.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        answer = None
    if answer is None or (enable is not None and answer != enable):
        log.warning("Could not read or change the start with Windows")
    return answer


def find_clocks(seconds=6):
    """Names of the Vikno clocks on this network, such as vikno.local."""
    found = {}

    def changed(zeroconf, service_type, name, state_change):
        info = zeroconf.get_service_info(service_type, name, timeout=3000)
        version = (info.properties.get(b"ver") or b"").decode() if info else ""
        if version.endswith("-dashboard"):
            found[info.server.rstrip(".")] = True

    zeroconf = Zeroconf()
    try:
        ServiceBrowser(zeroconf, codexmeter.MDNS_TYPE, handlers=[changed])
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            time.sleep(0.2)
            if found:   # allow a second one a moment to answer
                deadline = min(deadline, time.monotonic() + 1.5)
                time.sleep(1.5)
    finally:
        zeroconf.close()
    return sorted(found)


def reset_text(minutes):
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    parts = [tr(text, n=value) for value, text in
             ((days, "{n}d"), (hours, "{n}h"), (minutes, "{n}m")) if value]
    return " ".join(parts) or tr("now")


class Meter:
    def __init__(self, name, endpoint, read, color="#9b8afb"):
        self.name = name
        self.color = color
        self.endpoint = endpoint
        self.read = read
        self.refresh = threading.Event()
        self.snapshot = (None, 0, "Waiting for data")

    def push(self, client, payload, stop):
        """Send one reading, waiting longer after each failure."""
        for delay in (*PUSH_RETRIES, None):
            try:
                client.post(self.endpoint, json=payload).raise_for_status()
                return True
            except httpx.HTTPError as exc:
                log.warning("%s clock push failed (%s)", self.name, type(exc).__name__)
            if delay is None or self.refresh.wait(delay) or stop.is_set():
                return False

    def run(self, stop, update_menu):
        with httpx.Client(timeout=8, trust_env=False) as client:
            while not stop.is_set():
                self.refresh.clear()
                payload, sampled_at, _ = self.snapshot
                status = ""
                try:
                    reading = self.read()
                    if not reading or not reading.get("ok"):
                        raise RuntimeError("Usage unavailable")
                    payload, sampled_at = reading, time.monotonic()
                except Exception as exc:
                    status = "Last reading" if payload else "Usage unavailable"
                    log.warning("%s read failed (%s)", self.name, type(exc).__name__)
                else:
                    if stop.is_set():
                        break
                    if self.push(client, payload, stop):
                        log.info("%s updated", self.name)
                    else:
                        status = "Clock unreachable"
                self.snapshot = (payload, sampled_at, status)
                if not stop.is_set():
                    update_menu()
                    self.refresh.wait(60)

    def summary(self, *, detail):
        payload, sampled_at, status = self.snapshot
        if payload is None:
            return f"{self.name}: {tr(status)}"
        age = int((time.monotonic() - sampled_at) / 60)
        windows = []
        for label, usage, reset, _ in WINDOWS:
            if payload[usage] >= 0:
                entry = tr("{window} {used}% used", window=tr(label), used=payload[usage])
                if detail:
                    entry += tr(" (resets in {time})", time=reset_text(max(0, payload[reset] - age)))
                windows.append(entry)
        line = f"{self.name}: " + " | ".join(windows)
        return f"{line} [{tr(status)}]" if status and detail else line

    def icon_amounts(self, mode):
        payload, sampled_at, _ = self.snapshot
        if payload is None:
            return None
        age = int((time.monotonic() - sampled_at) / 60)
        windows = []
        for label, usage, reset, duration in WINDOWS:
            if (mode == "highest" or mode == label) and payload[usage] >= 0:
                remaining = min(duration, max(0, payload[reset] - age))
                budget = 100 * (duration - remaining) / duration
                windows.append((payload[usage], budget, label))
        # Keep the highest-used window. For a tie, show the tighter time budget.
        return max(windows, key=lambda window: (window[0], -window[1]), default=None)


def make_icon(bars=()):
    """Draw one bar for each (color, amounts), or a window when there is none."""
    image = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(image)
    if not bars:
        # The logo, docs/vikno/public/favicon.svg.
        draw.rounded_rectangle((2, 2, 61, 61), radius=16, fill="#15233f")
        for x, y, color in ((12, 12, "#6ea0ff"), (34, 12, "#6ea0ff"), (12, 34, "#6ea0ff"), (34, 34, "#ffc933")):
            draw.rounded_rectangle((x, y, x + 17, y + 17), radius=4, fill=color)
        return image
    left, width = 2, 60
    height, gap = (30, 4) if len(bars) < 3 else (16, 8)
    top = (64 - (height + gap) * len(bars) + gap) // 2
    for row, (color, amounts) in enumerate(bars):
        y = top + (height + gap) * row
        bottom = y + height - 1
        draw.rectangle((left, y, left + width - 1, bottom), fill="#565f69")
        if amounts is None:
            continue
        used, budget, window = amounts
        filled = int(width * min(100, used) / 100 + 0.5)
        pace = int(width * budget / 100 + 0.5)
        on_pace = min(filled, pace)
        if on_pace:
            draw.rectangle((left, y, left + on_pace - 1, bottom), fill=color)
        if filled > on_pace:
            draw.rectangle((left + on_pace, y, left + filled - 1, bottom), fill="#ffff00")
        elif window == "7d" and filled < pace:
            # Four source pixels keep the tick visible at 16 px tray size.
            tick_width = min(4, width - filled)
            tick_x = left + max(filled, min(pace - tick_width // 2, width - tick_width))
            tick_y = y + (height - 12) // 2
            draw.rectangle((tick_x, tick_y, tick_x + tick_width - 1, tick_y + 11), fill="#bfc1c3")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--clock", help="Clock hostname or IP address")
    target.add_argument("--find", action="store_true", help="List the clocks on this network and exit")
    parser.add_argument("--claude", action="store_true",
                        help="Read Claude usage from Claude Code on this computer")
    parser.add_argument("--claude-bin", type=Path,
                        help="Directory containing the native Claude Code executable")
    parser.add_argument("--no-codex", action="store_true", help="Do not read Codex usage")
    parser.add_argument("--antigravity", nargs="?", const="gemini", choices=antigravitymeter.MODELS,
                        help="Experimental: read Antigravity usage of these models (default: gemini)")
    args = parser.parse_args()
    if args.find:
        print("\n".join(find_clocks()))
        return

    if args.claude_bin:
        os.environ["PATH"] = str(args.claude_bin.resolve()) + os.pathsep + os.environ.get("PATH", "")
    base = f"http://{args.clock}"
    planner = Planner(base)
    meters = []
    if args.claude:
        meters.append(Meter("Claude Code", base + "/api/usage", claudemeter.ClaudeUsage().read, "#ef9b73"))
    executable = None if args.no_codex else codexmeter.find_codex()
    codex = codexmeter.CodexAppServer(executable) if executable else None
    if codex:
        meters.append(Meter("Codex", base + codexmeter.PUSH_PATH,
                            lambda: codexmeter.build_payload(codex.rate_limits()), "#45d5b3"))
    antigravity = antigravitymeter.AntigravityUsage(args.antigravity) if args.antigravity else None
    if antigravity:
        meters.append(Meter(antigravitymeter.NAME, base + "/api/usage3", antigravity.read, antigravitymeter.COLOR))
    stop = threading.Event()
    update_lock = threading.Lock()
    workers = []
    bar_mode = load_bar_mode()
    autostart = None

    def sync_autostart(enable=None):
        nonlocal autostart
        autostart = start_with_windows(enable)
        update_menu()

    def toggle_autostart(_icon, _item):
        # PowerShell takes a second or two; keep the menu responsive.
        threading.Thread(target=sync_autostart, args=(not autostart,), daemon=True).start()

    def refresh_all(_icon, _item):
        planner.refresh.set()
        if antigravity:
            antigravity.ask_again()
        for meter in meters:
            meter.refresh.set()

    def quit_tray(icon, _item):
        stop.set()
        refresh_all(icon, _item)
        icon.stop()

    def menu_summary(meter):
        return MenuItem(lambda _: meter.summary(detail=True), None, enabled=False)

    def bar_mode_item(value, label):
        def select(_icon, _item):
            nonlocal bar_mode
            bar_mode = value
            save_bar_mode(value)
            update_menu()

        return MenuItem(lambda _: tr(label), select, checked=lambda _: bar_mode == value, radio=True)

    menu = Menu(
        *(menu_summary(meter) for meter in meters),
        Menu.SEPARATOR,
        MenuItem(lambda _: tr("Tray bars"), Menu(*(bar_mode_item(value, label) for value, label in BAR_MODES)),
                 visible=bool(meters)),
        MenuItem(lambda _: planner.summary, None, enabled=False),
        MenuItem(lambda _: tr("Edit calendars"), lambda: open_feeds()),
        MenuItem(lambda _: tr("Refresh all"), refresh_all, default=True),
        MenuItem(lambda _: tr("Open clock settings"), lambda: webbrowser.open(base)),
        MenuItem(lambda _: tr("Start with Windows"), toggle_autostart, checked=lambda _: bool(autostart),
                 enabled=lambda _: autostart is not None, visible=INSTALLED),
        MenuItem(lambda _: tr("Quit"), quit_tray),
    )
    icon = Icon("smalltv-meters", make_icon([(meter.color, None) for meter in meters]), "Vikno", menu)
    icon_values = None

    def update_menu():
        nonlocal icon_values
        with update_lock:
            if not stop.is_set():
                values = tuple(meter.icon_amounts(bar_mode) for meter in meters)
                if values != icon_values:
                    icon.icon = make_icon([(meter.color, value) for meter, value in zip(meters, values)])
                    icon_values = values
                icon.title = "\n".join(meter.summary(detail=False) for meter in meters) or planner.summary
                icon.update_menu()

    def start_workers(tray):
        if stop.is_set():
            return
        tray.visible = True
        if INSTALLED:
            threading.Thread(target=sync_autostart, daemon=True).start()
        planning = threading.Thread(target=planner.run, args=(stop, update_menu), name="Day planner", daemon=True)
        planning.start()
        for meter in meters:
            worker = threading.Thread(target=meter.run, args=(stop, update_menu), name=meter.name)
            worker.start()
            workers.append(worker)

    handler = RotatingFileHandler(LOG_FILE, maxBytes=200_000, backupCount=1)
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logging.basicConfig(handlers=[handler], level=logging.WARNING)
    log.setLevel(logging.INFO)
    try:
        icon.run(setup=start_workers)
    finally:
        stop.set()
        refresh_all(icon, None)
        for worker in workers:
            worker.join()
        if codex:
            codex.stop()


if __name__ == "__main__":
    main()
