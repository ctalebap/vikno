# Contributing to Vikno

## What fits

Ask one question about a new feature: does it help someone working alone decide
what to do next, without interrupting them?

- There is one screen. No carousel, page changes, blinking or alerts.
- The calendar and walks are the core. AI accounts stay optional.
- A setting must do something in this build. Leave it out if it does not.

For anything larger than a fix, open an issue first.

Changes to the shared firmware, such as Wi-Fi, updates, recovery, other boards or
the other display modes, belong in
[smalltv-mod](https://github.com/giovi321/smalltv-mod). Vikno receives them when
it merges a new version.

## Reporting a problem

Say which clock you have, the version from the **System** tab, and what you
expected. Remove calendar links, event titles, Wi-Fi names and passwords from
pictures and logs. Do not attach a settings backup.

## Making a change

[Building from source](docs/vikno/content/docs/building.md) has the setup, and the
[development notes](docs/vikno-development.md) explain the design.

- `src/vikno.html` is the settings page. After editing it, run
  `python tools/gzip_webui.py` and commit `src/vikno_html.h` with it.
- Leave `src/webui.html` and upstream's documentation (`docs/src`) unchanged, so
  that merges stay simple.
- Keep the drawing in `src/features/dash/DashMode.cpp` and the preview in
  `src/vikno.html` in step.
- The clock has little free memory: keep long text in flash, and do not let a
  block of memory grow with input.
- Every web handler starts with `requireAuth()`.
- Never commit calendar links, passwords, tokens or captures from a real clock.
- Name commits `type(scope): summary`, for example `fix(tray): ...`.

Run the checks for what you changed:

```powershell
python tests/dashboard/test_dayplanner.py
python tests/dashboard/test_claudemeter.py
python tests/dashboard/test_antigravitymeter.py
node tests/dashboard/test_webui.js
python tools/gzip_webui.py --check
```

GitHub does not test pull requests by itself: a maintainer starts the full
firmware build and tests by hand. In your pull request, say which checks you ran
and whether you tried the change on a real clock.

## License

Contributions are accepted under the
[PolyForm Noncommercial License 1.0.0](LICENSE), the license of the whole project.
By opening a pull request you agree to license your contribution under it.
