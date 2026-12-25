<h1 align="center">Vikno</h1>

<p align="center">A quiet desk display for people who decide when to take their own breaks.</p>

<p align="center">
  <img src="docs/vikno/public/images/clock.webp" alt="A SmallTV running Vikno: a small black cube with the time, weather, calendar strip and two AI accounts" width="420">
</p>

**Vikno** (Ukrainian *вікно*, "window") is also the word for a free gap between
meetings. It has two parts: firmware for the GeekMagic SmallTV, a small desk
cube, and a Windows app that sends it your calendar, walk times and AI usage.

- **One screen.** No pages to flip, no blinking, no alerts.
- **Your day at a glance.** A strip from 06:00 to midnight shows busy and free
  time. In the evening it shows tomorrow.
- **Time for a walk.** It says when the weather, daylight and your calendar leave
  a gap, and how long it is.
- **English or Ukrainian.** One setting for the screen, the settings page and the
  Windows app.
- **AI usage, if you want it.** Up to three accounts, such as Claude and Codex,
  with their limits and resets, or none at all.
- **A Windows app that does the work.** It sits by the taskbar clock, merges your
  calendars, checks the weather and reads your AI limits.
- **Private.** Calendar links and event details stay on your computer.

<p align="center">
  <img src="docs/vikno/public/images/day.png" alt="The screen at midday, with a 45-minute walk hint and two accounts" width="240">
  <img src="docs/vikno/public/images/calm.png" alt="The screen without AI accounts" width="240">
  <img src="docs/vikno/public/images/tomorrow.png" alt="The evening screen, showing tomorrow" width="240">
  <img src="docs/vikno/public/images/three.png" alt="The screen with three accounts" width="240">
</p>

The four screen pictures are drawn by the clock's own code, with example data.

## Get started

You need a GeekMagic SmallTV with an ESP8266. The SmallTV-ultra has the same
hardware but has not been tested. The ESP32 models do not work with Vikno.

| Chip | Memory | Screen | Wi-Fi |
| --- | --- | --- | --- |
| ESP8266 | 4 MB flash | 1.54″, 240 × 240, ST7789 | 2.4 GHz |

The maker's page for the current model is
[GeekMagic SmallTV Ultra](https://geekmagic.cc/products/smalltv-ultra/). I earn nothing
from this link. The hardware may change under the same name and stop being compatible,
so [check the specification](docs/vikno/content/docs/device.md) before you buy.

1. Download `vikno-firmware.bin` from [Releases](https://github.com/ctalebap/vikno/releases)
   and upload it at `http://<clock address>/update`. This replaces the stock
   firmware, so [save a copy first](https://giovi321.github.io/smalltv-mod/getting-started/flashing/#uart-header-for-recovery-or-a-direct-install)
   if you may want it back.
2. Join the clock's `SmallTV-Setup` Wi-Fi, choose your network, then open the
   address on the screen and search for your city.
3. On Windows, download `vikno-windows.zip` from the same Releases page, unpack it
   and double-click `install-tray.cmd` to add your calendar and AI accounts.

The [install guide](docs/vikno/content/docs/install.md) has every step. See also
[reading the screen](docs/vikno/content/docs/screen.md),
[AI accounts](docs/vikno/content/docs/accounts.md) and
[what leaves your computer](docs/vikno/content/docs/privacy.md).

Without the Windows app the clock shows only the time and the weather.

The clock has no password at first. On a shared network,
[set one](docs/vikno/content/docs/privacy.md#on-your-own-network).

## Contributing

Bug reports and ideas are welcome. The [contributor guide](CONTRIBUTING.md) says
what fits, and [Building from source](docs/vikno/content/docs/building.md) how to
try a change. Report a security problem [in private](SECURITY.md).

## Credits

Vikno is a modified version of [smalltv-mod](https://github.com/giovi321/smalltv-mod)
by giovi321. For a stock ticker, a plane radar, Home Assistant screens or theme
clocks, use smalltv-mod; the source of those features is still here, but the
Vikno firmware leaves them out.

- The dashboard and the Codex reader began in [SmallTV-ultra-mod](https://github.com/msdxlab/SmallTV-ultra-mod)
- The Claude reader began with [clawdmeter-daemon](https://github.com/giovi321/clawdmeter-daemon)
- Weather data by [Open-Meteo](https://open-meteo.com) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
- Libraries: [Arduino_GFX](https://github.com/moononournation/Arduino_GFX), [ArduinoJson](https://arduinojson.org/)
- [smalltv-mod's own credits](https://github.com/giovi321/smalltv-mod#credits-and-references) name the hardware research behind it

## License

[PolyForm Noncommercial 1.0.0](LICENSE), as in smalltv-mod. You may use, change
and share Vikno for personal and other noncommercial purposes. Selling it, or
clocks with it installed, is not allowed.

Required Notice: Copyright giovi321 (https://github.com/giovi321/smalltv-mod)

There is no warranty. You install the firmware at your own risk. Vikno is not
affiliated with GeekMagic, Anthropic, OpenAI or Google.
