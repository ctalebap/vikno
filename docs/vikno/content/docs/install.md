---
title: Install Vikno
description: Put Vikno on a GeekMagic SmallTV and add the Windows tray app.
---

Vikno has two parts: the firmware on the clock, and a [Windows app](/vikno/app/)
that adds your calendar, walk suggestions and AI usage. Set up both: without the
app, the clock shows only the time and the weather.

You need a GeekMagic SmallTV with an ESP8266 and a 2.4 GHz Wi-Fi network. The
SmallTV-ultra has the same hardware, but Vikno has been tested only on the plain
SmallTV. The ESP32 models do not work with it. [Which clock to buy](/vikno/device/)
shows how to check yours.

:::caution[If an update fails, the repair needs wires]
Installing or updating the firmware can leave the clock unable to start. This
happened to our test clock after an update to an unreleased version, and the cause
is not known. The USB-C port only gives power, so the repair means opening the case
and connecting a 3.3 V USB-UART adapter
([how it works](https://giovi321.github.io/smalltv-mod/getting-started/flashing/#uart-header-for-recovery-or-a-direct-install)).
Install Vikno only if you accept that risk.
:::

## The simple way: ask an AI agent

If you use an agent that can run commands on your Windows computer, such as Claude
Code or Codex, give it this:

```text wrap
Install Vikno for me. Read https://ctalebap.github.io/vikno/install-agent.txt in full, then follow it. Do what you can yourself and ask me only for what needs my hands. Ask for my permission before you replace the clock's firmware.
```

It does most of the work. You upload the firmware, connect the clock to Wi-Fi
with your phone, and type in passwords and calendar links yourself. You can
[read its instructions](/vikno/install-agent.txt) first. An ordinary chat without
access to your computer can only guide you.

To do everything yourself, follow the steps below.

## 1. Put the firmware on the clock

Download `vikno-firmware.bin` from the
[Releases page](https://github.com/ctalebap/vikno/releases).

Installing it replaces the stock firmware, which is not published. To be able to go back,
[save a copy first](https://giovi321.github.io/smalltv-mod/getting-started/flashing/#uart-header-for-recovery-or-a-direct-install).

1. Find the clock's address on its screen or in its settings.
2. Open `http://<address>/update` and upload `vikno-firmware.bin`.
3. Keep the clock powered until it restarts.

If the page says **Not Enough Space** (SmallTV-ultra and its copies), install
`smalltv-mod-loader.bin` first and upload `vikno-firmware.bin` through it. See
[the loader steps](https://giovi321.github.io/smalltv-mod/getting-started/flashing/#smalltv-ultra-stock-updater-says-not-enough-space).

If the clock already runs smalltv-mod, upload the file on its **System** tab.

## 2. Connect it to Wi-Fi

1. On your phone, join the Wi-Fi network `SmallTV-Setup`. A setup page opens; if
   not, go to `http://192.168.4.1`.
2. Choose your Wi-Fi network, type its password and save. The clock restarts.
3. The clock shows **SET UP AT** and an address. Open it in a browser and search
   for your city. This sets the weather, the time zone and the walk times.

## 3. Add the Windows app

You need Python 3.11 or newer. If you do not have it:

```powershell
winget install Python.Python.3.13
```

Then [download the Windows app](https://github.com/ctalebap/vikno/releases/latest/download/vikno-windows.zip),
unpack it and double-click `install-tray.cmd` in the `Vikno` folder. It finds
the clock, asks which accounts to show, and starts the app at every sign-in. It
needs no administrator rights.

To add calendars, right-click the Vikno icon in the notification area, choose
**Edit calendars**, and paste one private iCalendar link per line. In Google
Calendar the link is under the calendar's settings, **Secret address in iCal
format**. Anyone with that link can read the calendar, so do not share it.

The app starts when you sign in. To change that, right-click its icon and
untick **Start with Windows**. You can then open **Vikno** from the Start menu.

### Set a password for the clock

At first the clock has no password: anyone on your network can open its page,
change its settings or replace its firmware. At home that may be fine. On a shared
network, open the page, choose **System** and set a **Password**.

Do this after the app has run once. With a password set, the app keeps using the
last location it read.

### Update or remove it

Run `install-tray.cmd` again from a newer download to update.
Your start-up choice stays. To remove it,
run this in the unpacked `Vikno` folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\install-tray.ps1 -Uninstall
```

This keeps your calendar list in `%USERPROFILE%\.smalltv-calendars.txt`.

## What leaves your computer

- The tray app reads your calendars on the computer. The clock receives only
  free and busy times and a walk hint, without titles or attendees.
- Claude usage comes from Claude Code and Codex usage from the Codex app, both on
  this computer. The clock receives percentages and reset times.
- Antigravity usage is experimental and off unless you choose it. Its own `agy`
  tool asks Google for it, with its own sign-in.
- The clock and the tray app send your location to Open-Meteo for the weather.

## If something does not work

- **No clock found:** connect the computer and the clock to the same network, or
  pass the address: `.\install-tray.cmd -Clock 192.0.2.10`.
- **No readings:** look in `%USERPROFILE%\.vikno\meters.log`.
- **No Claude readings:** run `claude` in a terminal, then `/usage`. If it shows no
  limits, sign in or update Claude Code, and choose **Refresh all**.
- **Events not readable:** the calendar line in the app's menu says so when an
  event has broken times or repeats more than about once an hour. The rest of the
  calendar still shows, but the walk hint stays off, because that event could be a
  meeting.
- **No Antigravity readings:** run `agy usage` in a terminal. It must be version
  1.5.22 or newer and signed in; `agy login` signs in. Then choose **Refresh all**.
  After a failure the app waits longer each time, up to six hours.
- **Another task already sends data:** disable that task first. Two senders
  would overwrite each other.
