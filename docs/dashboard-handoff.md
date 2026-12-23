# SmallTV dashboard handoff

## Start here

The dashboard will be released publicly as **Vikno**. Read the
[purpose and release plan](vikno-plan.md) before changing its scope.

The deployed device is a GeekMagic SmallTV with an ESP8266 and a 240 × 240 display.
The source of truth is the private `ctalebap/smalltv-mod` fork, branch
`codex/account-dashboard`, with `giovi321/smalltv-mod` as upstream. In the original
Windows workspace, the maintained checkout is `.pio/smalltv-maintained` under
the sibling `esp-display` project. Open that nested checkout as the working
directory for repository commands. The containing checkout is a separate Git
repository and has its own firmware history, remotes, and build outputs.

The last device update in this handoff was the OTA build of `963c386`, reported
as `3.24.0-dashboard`. The device rebooted, served the updated preview, and
received the 180-slot calendar and fresh weather, Claude, and Codex readings.
The version label stays the same across local layout builds. Use the deployed
preview, the reboot uptime, and the build artifact to identify a layout revision.

| Location | Responsibility |
| --- | --- |
| [DashMode.cpp](../src/features/dash/DashMode.cpp) | On-device header, timeline, outdoor indicator, usage rows, and planner payload validation |
| [vikno.html](../src/vikno.html) | Settings page and browser preview of the dashboard build |
| [vikno_html.h](../src/vikno_html.h) | Generated gzip content served by the device |
| [WebPortal.cpp](../src/WebPortal.cpp) | Planner and meter push endpoints, configuration, status, and OTA |
| [metertray.py](../tools/metertray.py) | Windows tray menu, refresh controls, and push workers |
| [claudemeter.py](../tools/claudemeter.py), [codexmeter.py](../tools/codexmeter.py) and [antigravitymeter.py](../tools/antigravitymeter.py) | Claude, Codex and Antigravity usage readings |
| [dayplanner.py](../tools/dayplanner.py) | Calendar parsing and merging, outdoor forecast calculation, and planner payload |
| [build-dashboard.ps1](../tools/build-dashboard.ps1) and [deploy-dashboard.ps1](../tools/deploy-dashboard.ps1) | Windows build and OTA workflow |

## Local setup and checks

The Windows scheduled task is `Vikno tray`, set up by `tools/install-tray.cmd`.
It runs a copy of the tray app from `%USERPROFILE%\.vikno`, so run the installer
again after changing the tray code. The earlier task, `SmallTV Usage Tray`, ran
from this checkout; keep only one of them enabled.
Read the task action locally for the current clock address and paths. Keep the
private LAN address and user-specific paths in local configuration. The build
tools' Python environments are next to this checkout, under its parent `.pio`
directory.

From the maintained checkout, the original Windows setup can run:

```powershell
.\tools\build-dashboard.ps1 -Python ..\meters-venv\Scripts\python.exe -PlatformIO ..\venv\Scripts\pio.exe
```

The command checks tray imports, updates the generated web UI, runs Node mode
and calendar checks, and builds `.pio/build/smalltv_dashboard/firmware.bin`
with a checksum manifest beside it. It uses `smalltv_dashboard` for this
ESP8266. Keep both on-device rendering and the web preview in sync for layout
changes. For risky geometry changes, exercise `mdrawAll` with a stub Canvas
and assert coordinates for long and short values, 12-hour mode, midnight,
and missing data. For planner changes, pass synthetic ICS data to `intervals`
and `timeline` and cover recurrence, overlapping busy and free intervals,
all-day exclusion, overnight clipping, and legacy payloads.

Use the task's `--clock` value and the hostname in `/api/config` for OTA:

```powershell
.\tools\deploy-dashboard.ps1 -Clock <address> -ExpectedHostname <hostname> -CheckOnly
.\tools\deploy-dashboard.ps1 -Clock <address> -ExpectedHostname <hostname>
```

Preflight validates the artifact, target and scheduled task. Deployment uploads
that artifact, checks that uptime reset, restarts the tray, and waits for a new
wide planner payload. Afterward confirm `screen == "all"`, a real timeline,
`wx.valid`, and fresh Claude and Codex values in `/api/status`. If the change
affects visuals, also verify the clock serves the updated preview at `/`.
Several HTTP requests can time out while the ESP8266 rejoins Wi-Fi. A partial
response during preflight can be retried. If upload may already have completed,
check uptime and the served preview before sending the firmware again.

Keep calendar URLs, attendees, titles and account tokens out of logs, recorded
tool output, and Git. Use response codes, feed counts, and slot counts to
debug. Review the effective push URL, private visibility, and every outgoing
commit before publishing. OTA, tray restart and GitHub push are separate
operations. Prior automatic reviews required approval of specific new commits.

## Current behavior and why it was chosen

### Firmware and deployment

- The clock moved from the older `esp-display` firmware line, based on
  upstream 2.8.2, to the dashboard port on the maintained upstream fork.
  The installed line advanced from `3.19.1-dashboard` to `3.21.0-dashboard`.
  Upstream provides the clock services, diagnostics, recovery, and Calendar
  mode. The dashboard adds a compact availability strip and outdoor indicator.
- The focused build compiles out ticker, plane radar, rain radar, themes,
  Home Assistant and notifications. Ticker and plane radar were deliberately
  removed from this device's build because the user did not need them.
  Keeping their source and normal upstream build targets preserves the other
  variants. Upstream GitHub self-update is disabled for this focused image.
- The tray once lived in `esp-display` while the firmware lived in
  `smalltv-mod`. Changing the planner wire format required two repositories
  and coordinating a scheduled task with OTA. The tray and deployment scripts
  moved into this fork so sender, receiver and preview can evolve together.
- `heap` and `maxblk` in `/api/status` are different measurements. A live
  allocation can split a large free range while total free memory stays almost
  constant. With the calendar and both meters running, a settled spot check
  showed roughly 33.6 KiB free and a 33.2 KiB largest block. It also sampled a
  27.3 KiB block once. Treat those as observations and sample over time before
  attributing a change to any feature flag.

### Calendar and forecast

- The PC parses iCalendar recurrence, merges calendars and computes a walking
  window. The ESP8266 receives only availability slots and the outdoor icon and
  duration. That keeps calendar credentials and event metadata on the PC and
  avoids downloading full calendars or running additional HTTPS clients for the
  planner on the clock.
- Use **Edit calendars** in the tray to open `%USERPROFILE%\.smalltv-calendars.txt`.
  The file accepts one HTTPS or webcal iCalendar subscription per line and an
  optional attendee email prefix. The existing Google setup uses the **Secret
  address in iCal format**. Ordinary Google Calendar page links returned HTTP
  200 with a sign-in page, so checking only the response code was misleading.
  Confirm a feed contains `BEGIN:VCALENDAR` without recording its URL or content.
  Use **Refresh all** after saving.
- The user wanted a view of the day rather than a next-event label. The first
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

## History to consult

Run `git show <commit>` in the repo that owns the commit.

| Commit | Change |
| --- | --- |
| `be4aeca`, `a9ac39c` | Dashboard port and focused ESP8266 target |
| `1e32e2c`, `23981e0` | Upstream 3.21.0 merge, larger pace marker, and plane radar disabled |
| `e4ac1f7`, `21f21e8` | Planner and outdoor indicator, followed by the wider timeline and moved humidity |
| `895706a` | Tray app and build and OTA scripts moved into the firmware fork |
| `b41fb6b`, `ded2de1`, `6cadd72` | Taller strip, major tick marks, degree signs, and the alignment refinements |
| `b120a5d` in `esp-display` | Timed events marked Free became visible without blocking walks |
| `2aed208` in `esp-display` | The old tray copy was removed after the new one was verified |

No pending layout request remained at the handoff. For device changes, rebuild
from the maintained branch, confirm the intended target, and check the actual
post-reboot feeds. For documentation-only work, the build and OTA can be skipped.
