---
title: Which clock to buy
description: The hardware Vikno needs, where to find it, and how to check it before you buy.
---

Vikno runs on the GeekMagic SmallTV with an **ESP8266** chip. Similar cubes are sold
with other chips, and Vikno does not work on those.

## What makes it compatible

| Part | What Vikno needs |
| --- | --- |
| Chip | ESP8266 (also written ESP8266EX, ESP-12F or ESP-12E) |
| Memory | 4 MB flash |
| Screen | 1.54-inch IPS, 240 × 240 pixels, ST7789 controller |
| Wi-Fi | 2.4 GHz |
| Size and power | 45 × 35 × 40 mm, USB-C, 5 V |

The chip matters most. The screen and the case are the same on models that do not
work.

## Where to find it

The maker's own page for the current model:
**[GeekMagic SmallTV Ultra](https://geekmagic.cc/products/smalltv-ultra/)**.

On 24 December 2026 it listed an ESP8266EX, 4 MB of memory and a 1.54-inch 240 × 240
screen, which matches the table.

Vikno itself has been tested only on the older plain SmallTV, which GeekMagic no
longer lists. smalltv-mod, which Vikno is built on, does run on the Ultra. The Ultra
needs one more step the first time, described in the
[install guide](/vikno/install/#1-put-the-firmware-on-the-clock).

:::caution[Check before you buy]
- **I earn nothing from this link.** It is not an affiliate link, and Vikno is not
  connected with GeekMagic or any shop.
- **The hardware may change.** A maker or a seller can switch to another chip under
  the same name and pictures, and Vikno would then not work. Compare the
  specification on the day you buy, and ask the seller if the chip is not named.
- Installing Vikno replaces the original firmware, at your own risk. GeekMagic does
  not support it.
:::

## Models that do not work

| Model | Why |
| --- | --- |
| SmallTV Pro | ESP32 chip. It has a touch button on top |
| "Smart weather clock" cubes with an ESP32-C2 or ESP8684 | Another chip in the same case, often under a similar listing |
| NM-TV-154, a Bitcoin miner | ESP32 chip in the same cube |

[smalltv-mod](https://giovi321.github.io/smalltv-mod/getting-started/hardware/)
supports these and has photos of the boards.

## If you already have one

Look at the board through the vents, or open the case, which is held by four clips.
An ESP8266 module is a small metal-covered board, often marked **ESP-12F** or
**ESP8266**. If the chip says **ESP8684** or **ESP32**, do not install Vikno.

If your clock matches, continue with the [install guide](/vikno/install/).
