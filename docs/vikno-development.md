# Vikno development notes

How the parts fit together, and why they work the way they do. See the
[contributor guide](../CONTRIBUTING.md) for what fits the project.

| Location | Responsibility |
| --- | --- |
| [DashMode.cpp](../src/features/dash/DashMode.cpp) | On-device header, timeline, outdoor indicator, usage rows, and planner payload validation |
| [vikno.html](../src/vikno.html) | Settings page and browser preview of the dashboard build |
| [vikno_html.h](../src/vikno_html.h) | Generated gzip content served by the device |
| [WebPortal.cpp](../src/WebPortal.cpp) | Planner and meter push endpoints, configuration, status, and OTA |
| [metertray.py](../tools/metertray.py) | Windows tray menu, refresh controls, and push workers |
| [claudemeter.py](../tools/claudemeter.py), [codexmeter.py](../tools/codexmeter.py) and [antigravitymeter.py](../tools/antigravitymeter.py) | Claude, Codex and Antigravity usage readings |
| [helpers.py](../tools/helpers.py) | Runs another program with a time limit and ends what it leaves running |
| [dayplanner.py](../tools/dayplanner.py) | Calendar download, parsing in a process of its own, merging, outdoor forecast calculation, and planner payload |
| [build-dashboard.ps1](../tools/build-dashboard.ps1) and [deploy-dashboard.ps1](../tools/deploy-dashboard.ps1) | Windows build and OTA workflow |

## Checks

[Building from source](vikno/content/docs/building.md) has the setup.
`tools/build-dashboard.ps1` checks the tray imports, updates the packed settings
page, runs the page and calendar checks, and builds the firmware with a checksum
beside it. Keep the drawing on the clock and the preview on the page in step.
`tests/dashboard/run.sh` compares every minute of a day with a full repaint and
fails if a pixel flashes. For planner changes, pass synthetic calendars to
`read_events` and `timeline`; cover recurrence, overlaps, all-day events, midnight
and missing data.

`tools/deploy-dashboard.ps1` checks the image, the clock and the scheduled task,
uploads the image, waits for the restart, restarts the tray app and waits for a
new plan. If an upload may already have finished, check the uptime in
`/api/status` before sending it again.

Keep calendar links, attendees, titles and tokens out of logs, recorded output
and Git. Response codes, feed counts and slot counts are enough to debug with.

The installed tray app is a copy in `%USERPROFILE%\.vikno`, started by the
scheduled task `Vikno tray`. Run the installer again after changing its code.

## Current behavior and why it was chosen

### Firmware and deployment

- The focused build compiles out ticker, plane radar, rain radar, themes,
  Home Assistant and notifications. Keeping their source and normal upstream build targets preserves the other
  variants. Upstream GitHub self-update is disabled for this focused image.
- The tray app and the scripts live beside the firmware, so that both ends of the
  planner format change together.
- `heap` and `maxblk` in `/api/status` are different measurements. A live
  allocation can split a large free range while total free memory stays almost
  constant. With the calendar and both meters running, a settled spot check
  showed roughly 33.6 KiB free and a 33.2 KiB largest block. It also sampled a
  27.3 KiB block once. Treat those as observations and sample over time before
  attributing a change to any feature flag.

### Security

- The Claude reader asks Claude Code itself (`claude -p /usage`) and takes its
  `usage_report`. Anthropic allows the sign-in only in its own software, so never
  read it or call its API with it. The report is marked experimental: if an older
  or newer Claude Code takes `/usage` for a prompt, the reader stops, because each
  prompt counts against the limits.
- Anyone can send an invitation, so a calendar is hostile input. Broken events are
  left out one by one, rules that repeat more than about once an hour are refused,
  and the parsing runs in a process that is ended after 30 seconds. An event that
  could not be read hides the walk hint.
- Calendar links are secrets. The app follows redirects over HTTPS only.
- `tools/requirements-tray.txt` holds every package with checksums. When a version
  changes, update the packages it needs as well.
- The clock uses HTTPS for the weather without checking the certificate, for lack
  of memory. The request carries the location, never a password.
- `/api/plan` and `/api/usage` accept data without the password, so that the app
  does not have to store it. Every other handler needs it.

### Calendar and forecast

- The PC parses iCalendar recurrence, merges calendars and computes a walking
  window. The ESP8266 receives only availability slots and the outdoor icon and
  duration. That keeps calendar credentials and event metadata on the PC and
  avoids downloading full calendars or running additional HTTPS clients for the
  planner on the clock.
- Use **Edit calendars** in the tray to open `%USERPROFILE%\.smalltv-calendars.txt`.
  The file accepts one HTTPS or webcal iCalendar subscription per line and an
  optional attendee email prefix. Google Calendar provides one as the **Secret
  address in iCal format**. Ordinary Google Calendar page links returned HTTP
  200 with a sign-in page, so checking only the response code was misleading.
  Confirm a feed contains `BEGIN:VCALENDAR` without recording its URL or content.
  Use **Refresh all** after saving.
- The strip shows the whole day rather than only the next event. The first
  strip used 08:00–20:00. It now runs 06:00 to midnight to show morning and
  evening commitments. Each of the 180 slots is six minutes wide. An overnight
  event paints up to midnight. The new tray sends the old 120-slot format to
  firmware that lacks `features.widePlan`.
- The first implementation hid events marked **Free**. This made a real
  20:00 event disappear. Free and tentative timed events now remain visible as
  dashed orange and leave walking time available. Busy time is blue and wins
  overlaps. All-day, cancelled and declined events are excluded. The optional
  attendee email allows a personal RSVP to affect that classification.
- `POST /api/plan` sends plain text to the LAN device. After the slot prefix
  comes one icon character and up to three countdown characters. `0` is free,
  `1` is nonblocking, `2` is busy, and a strip of `3` signals no usable calendar.
  `-` hides the icon, `w` is walk, `d` dry, `r` rain approaching, `s` sun,
  and `e` rain ending. The new firmware accepts both widths. It clears stale
  planner data after 150 seconds. A gray strip of `0`s means the feeds loaded
  and no timed events overlap the display window. A trailing `t` marks a strip
  for tomorrow, and the tray sends it only when the clock reports
  `features.tomorrowPlan`.
- When a feed fails, the tray reuses its last good copy for up to six hours
  while other feeds stay current. Walks are suppressed until every feed loads
  again. Without a usable copy it falls back to the city. A failed forecast
  refresh reuses the last forecast for up to three hours. Failed downloads are
  retried about once per minute.
- Failed planner pushes retry after 1, 2, 4, 8, 16 and 32 seconds, then every
  60 seconds without giving up. Each attempt sends a newly computed plan. Meter
  pushes retry five times with the same reading before the next usage poll.
  Dropped connections had left up to a minute between attempts, close to the
  150-second limit after which the clock hides the planner.
- The strip switches to tomorrow after today's last timed event ends, but not
  before 18:00, or at 21:00 when today has no timed events. An event that is
  still ahead or running keeps today visible, even past 21:00. Tomorrow's bar
  is shorter to fit the **TOMORROW** label and has no current-time line. In
  today's view, elapsed slots are drawn at half brightness.
- The tray reads location and time zone from the clock. It normally refreshes
  calendar feeds every five minutes, caches hourly Open-Meteo forecasts for
  15 minutes, and sends planner updates roughly once per minute. The weather
  header uses the device's separate weather fetch. The outdoor indicator
  prioritizes rain ending and imminent rain, then a short sun window, then
  a walk if at least 20 minutes fit, then sun or dry weather. Walks need daylight,
  bounded by the exact sunrise and sunset because hourly flags can lag sunset,
  and an apparent temperature from -10 to 26 °C. The walk is capped
  by the forecast and by the next busy event, with a five-minute return buffer.
  The horizon is three hours, so countdowns are forecast estimates. See
  `opportunity()` for the selected thresholds. In the absence of configured
  calendars, the clock can show a weather-only outdoor window.

### Display

- The humidity replaced the redundant **NOW** label. **DAY** and **NIGHT** still
  identify the next weather period. The date shares the temperature row so the
  wide calendar can occupy more vertical space. Noon and 18:00 have stronger
  marks, and the white line shows the current time inside the display window.
- A small drawn degree ring keeps the forecast compact in either unit setting.
  Temperatures and the outdoor duration share fixed right edges within their
  respective columns. That keeps each column aligned as the number of digits
  changes. The outdoor icon and duration align to the center of the colored
  calendar bar above the tick marks.
- The yellow usage segment already shows where spending crosses the elapsed
  fraction of the quota window. The muted white pace marker is useful when
  weekly usage is below that fraction. It vanishes when yellow is present.
  It grew from 1 × 7 to roughly 2 × 17 pixels on the 21-pixel bar because the
  smaller mark looked like a scratch. Five-hour bars only use the yellow
  above-pace treatment. The marker is a usage reference independent of provider
  reset timing.

## Languages

`clock.lang` (`en` or `uk`) is one setting for the screen, the settings page and
the tray app. English text stays in the code, next to or as the key of its
Ukrainian:

- The clock: `TR("English", "Українська")` from `DashText.h`. Its Ukrainian
  letters are drawn there, because the library's font has none. `dashText()` has
  one buffer, so use a text before asking for the next.
- The settings page: the `UK` table in `vikno.html`, by English text. Texts in the
  markup are found by themselves; texts in the script go through `tr()`.
- The tray app: `tools/language.py`. The clock answers each `/api/plan` with
  `OK` and its language, because a password hides `/api/config`.
- The installer: `T 'English' 'Українська'`. It follows Windows, or `-Language`.
  `install-tray.ps1` needs its byte order mark.

The tests fail on a text without its Ukrainian. The pictures of the Ukrainian
guide are `docs/vikno/public/images/uk-*.png`.

## Merging upstream

`webui.html` and `webui.h` are upstream's, unchanged: take their version in a
merge. The dashboard page is `vikno.html`. Its `/*@webui START @@ END*/` lines
copy shared parts, such as the time zone table, out of `webui.html` when
`tools/gzip_webui.py` runs, which stops with an error if upstream moved one.
`DASHBOARD_ONLY` selects that page, fixes the mode, and brings in the account
dashboard. Other builds no longer contain it.

Since 3.24.0 the web routes are one table, `kRoutes` in `WebPortal.cpp`. Add
dashboard endpoints there, not with `server.on`. Run
`tools/gzip_webui.py` after a merge. On Windows, run the
`test_wiring.js` checks on a copy with LF line endings
(`git -c core.autocrlf=false archive`), because they fail on CRLF sources.

`README.md` and `CONTRIBUTING.md` are Vikno's own: keep them in a merge. So is the
website, `docs/astro.config.vikno.mjs` and `docs/vikno/`. Upstream's documentation
stays in `docs/src`.
