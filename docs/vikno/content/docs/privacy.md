---
title: Privacy
description: What Vikno sends, and where.
---

Vikno has no account, no server of its own and no tracking.

| What | Where it goes |
| --- | --- |
| Calendar links and events | They stay on your computer. The clock receives only free, tentative and busy times, and a hint about going outside |
| Claude usage | Your computer asks Claude Code, which asks Anthropic. Vikno never reads the sign-in. The clock receives percentages and reset times |
| Codex usage | Your computer asks the Codex app. The clock receives percentages and reset times |
| Antigravity usage | Its own `agy` tool asks Google. The clock receives percentages and reset times |
| Your location | The clock and the tray app send it to [Open-Meteo](https://open-meteo.com) for the weather. A city search on the settings page goes there too |

## On your own network

- **The clock has no password at first.** Until you set one on the **System** tab
  of its page, anyone on your network can change its settings or its firmware. Do
  set one if you share the network with people you do not know.
- With a password set, other devices can still send the clock a calendar strip or
  usage numbers. They cannot read or change its settings.
- The tray app, your browser and the clock talk without encryption. Use a password
  that you use nowhere else, and do not open the clock to the internet.
- The setup hotspot is open until you give it a password on the **Wi-Fi** tab.
- The clock does not check who answers its weather requests. Someone who controls
  your network could show it wrong weather or see its location.

## On your computer

The tray app's log has times and errors, without event titles or calendar links.
