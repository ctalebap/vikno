---
title: The Windows app
description: What the Vikno app for Windows does, its menu and its limits.
---

The clock is small and does little thinking of its own. The Windows app does the
work: it reads your calendars, the forecast and your AI usage on your computer, and
sends the clock a short result about once a minute.

| | Clock alone | With the app |
| --- | --- | --- |
| Time and weather | Yes | Yes |
| Your day, and tomorrow in the evening | No | Yes |
| Time for a walk, sun and rain countdowns | No | Yes |
| Claude, Codex and Antigravity usage | No | Yes |

The app has no window. It is an icon in the notification area, by the taskbar
clock. [Install it](/vikno/install/#3-add-the-windows-app) after the clock is on
your Wi-Fi.

## The icon

With AI accounts, the icon has a bar for each, in the account's
colour. Yellow means that you are ahead of pace, as on the clock. Without accounts
it is a small orange window. Point at it to see the numbers.

## The menu

Right-click the icon:

| Item | What it does |
| --- | --- |
| Account lines | How much of each limit is used, and when it resets |
| **Tray bars** | Which limit the icon shows: five-hour, weekly, or whichever is used more |
| Calendar line | Whether your calendars and the forecast are up to date |
| **Edit calendars** | Opens your list of calendar links |
| **Refresh all** | Reads everything again now. Clicking the icon does the same |
| **Open clock settings** | Opens the clock's [settings page](/vikno/settings/) |
| **Start with Windows** | Starts the app when you sign in |
| **Quit** | Stops it. After that the clock behaves as when the computer is off, see below |

## Your calendars

Any calendar that offers a private iCalendar (ICS) link works, such as Google
Calendar. Put one link on each line. The app merges them into one strip.

Events that repeat are included. All-day and cancelled events are left out. For
the app to leave out events that you declined, put your email address before the
link, separated by a space:

```text
you@example.com https://calendar.example.com/private/basic.ics
```

New and changed events appear within about five minutes. Some calendar services
take longer to update the link itself.

## When the computer is off or asleep

The app stops too. After a few minutes the strip and the walk hint disappear from
the clock, and the account rows say **wait**. Everything returns when the computer
wakes up. The computer and the clock must be on the same
network.

## What it needs

- Windows, and Python 3.11 or newer.
- For Claude: Claude Code, signed in on this computer.
- For Codex: the Codex app or its command-line tool, signed in.
- For Antigravity, which is experimental: `agy` 1.5.22 or newer, signed in.

There is no version for macOS or Linux.
