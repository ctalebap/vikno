---
title: Building from source
description: Build the Vikno firmware and run the tray app from a checkout.
---

You need Windows, Python 3.11 or newer, Node.js and
[PlatformIO](https://platformio.org/). Then, from the project folder:

```powershell
python -m pip install -r tools/requirements-tray.txt
.\tools\build-dashboard.ps1
```

This updates the packed settings page, runs the checks and builds
`.pio/build/smalltv_dashboard/firmware.bin`. Upload it on the clock's **System**
tab, or let the script check the clock, install the build and restart the tray
app:

```powershell
.\tools\deploy-dashboard.ps1 -Clock smalltv.local -ExpectedHostname smalltv -CheckOnly
.\tools\deploy-dashboard.ps1 -Clock smalltv.local -ExpectedHostname smalltv
```

Remove the clock's password first; the script does not sign in.

After a change, run Vikno's tests. Add `--firmware` to build and check the clock
firmware too:

```powershell
python tools/test_vikno.py
```

To run the tray app without installing it, quit the installed one and use:

```powershell
python tools/metertray.py --clock smalltv.local --claude
```

How the parts fit together, and why, is in the
[development notes](https://github.com/ctalebap/vikno/blob/main/docs/vikno-development.md).
