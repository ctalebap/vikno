# Vikno: purpose and release plan

**Vikno** (Ukrainian *вікно*, "window") is the public name chosen for this
dashboard on 2026-12-23. The word also means a free gap between classes or
meetings, the moment when a walk fits.

## Purpose

Vikno is a quiet desk display for people who manage their own time, often
working alone from home or a shared workspace. It sits in peripheral view and
shows how the day is filling up, the weather, AI quota, and when there is a good
gap for a walk.

- One screen. No carousel, page changes, blinking or attention-seeking alerts.
- The calendar and walks are the core. AI usage is optional.
- Test for a new feature: does it help someone working alone decide what to do
  next, without interrupting them?

## Decided

- Claude and Codex become optional. The layout should also allow a third
  account, such as Google Antigravity, or another service.
- Smaller preferences stay: location, 12/24-hour time, Celsius/Fahrenheit.
- Settings that do nothing in this build leave the web page. The dashboard has
  its own page file, and upstream's page stays untouched for easier merges.

## Proposed, not yet confirmed

- Publish from a new GitHub fork of `giovi321/smalltv-mod`, and keep the
  current development repository private.
- Treat Antigravity as experimental and leave it off by default. There is no
  quota API, but Google documents `agy usage --json` for scripts. Do not sign in
  through Antigravity's own OAuth client or read its sign-in. Built on
  `vikno/antigravity-usage` and running on the clock since 2026-12-23.

## Work order

1. Merge upstream 3.24.0. Done on `vikno/merge-3.24.0` and
   running on the clock since 2026-12-23.
2. Build the simplified settings page and always start on the dashboard. Built
   on `vikno/settings-page` and running on the clock since 2026-12-23. With
   the longer send limit (`sendBody`), 66 of 66 page loads were complete at
   about -75 dBm; before it, up to half were cut short.
3. Make accounts optional, with layouts for zero to three. Built on
   `vikno/optional-accounts`: Claude and Codex keep their endpoints, and
   `/api/usage3` takes any other service with a name and a colour.
   Running on the clock since 2026-12-23; a test third account worked.
4. Redraw without flashing. Built on `vikno/calm-redraw`: the minute update
   writes each pixel once, and `tests/dashboard/test_redraw.cpp` checks a whole
   day. Before it, about 4,000 pixels went black for a moment every minute.
   Saving settings no longer clears the usage and weather readings.
   Running on the clock since 2026-12-23.
5. Simplify installation. Built on `vikno/easy-install`: `tools/install-tray.cmd`
   finds the clock and sets up the tray app, a new clock shows the address of
   its settings page, and `docs/vikno-install.md` is the guide. Without a PC
   the clock shows the time and the weather; the calendar still needs the tray app.
   Firmware and installed tray app in use since 2026-12-23.
6. Prepare the public repository: README with photos, credits, firmware
   downloads, automated builds and a contributor guide.

## Before publishing

- Upstream has used PolyForm Noncommercial 1.0.0 since 3.20.0. Keep `LICENSE`
  and its `Required Notice` line, and distribute for noncommercial use only.
- Credit smalltv-mod, SmallTV-ultra-mod, clawdmeter-daemon and Open-Meteo.
- Scan the files and every outgoing commit for private data again.
