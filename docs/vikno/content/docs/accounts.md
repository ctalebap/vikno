---
title: AI accounts
description: Show Claude, Codex, Antigravity or another service, or none.
---

The screen shows up to three accounts. An account appears with its first reading
and keeps its place after a restart. Untick it under **AI usage** on the settings
page to hide it.

![The screen with three accounts](/vikno/images/three.png)

- **Claude** asks Claude Code on your computer for its `/usage` report every five
  minutes. It sends no prompt and never reads the sign-in. It needs a subscription
  and a recent Claude Code.
- **Codex** asks the Codex app or command-line tool on your computer.
- **Antigravity** is experimental. It needs `agy` 1.5.22 or newer, signed in, and
  the tray app asks it every 10 minutes. It sends no prompt and never reads the
  sign-in.

The installer asks which ones to show. Run it again to change your answer. To
turn Antigravity on without questions, run:

```powershell
tools\install-tray.cmd -Yes -Antigravity
```

## Another service

Any program on your network can fill the third place. Send its usage about once a
minute:

```powershell
curl.exe -X POST http://smalltv.local/api/usage3 -H "Content-Type: application/json" -d '{"n":"My service","c":"9b8afb","s":12,"sr":142,"w":30,"wr":4200}'
```

| Field | Meaning |
| --- | --- |
| `n` | Name on the settings page (optional) |
| `c` | Colour as RRGGBB (optional) |
| `s`, `sr` | Percentage used in the 5-hour window, and minutes until it resets. Leave both out if there is none |
| `w`, `wr` | The same for the week |

Use the clock's own address in place of `smalltv.local`.
