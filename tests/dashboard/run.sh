#!/bin/sh
# Native tests of the dashboard-only settings and drawing, and the page tests. Built as
# tests/mode/run.sh is (needs ArduinoJson and node).
set -eu
cd "$(dirname "$0")/../.."
JSON_INCLUDE=${THEME_JSON_INCLUDE:-.pio/libdeps/smalltv_esp32_8mb/ArduinoJson/src}
c++ -std=c++11 -Wall -Wextra -Werror -Wno-unused-parameter -g \
  -DSMALLTV_ESP8266 -DDASHBOARD_ONLY=1 -DARDUINOJSON_USE_DOUBLE=0 -DARDUINOJSON_ENABLE_ARDUINO_STRING=1 \
  -Itests/fuzz/shim -Isrc -Isrc/features/theme -I"$JSON_INCLUDE" \
  tests/dashboard/test_settings.cpp src/Settings.cpp -lm -o /tmp/smalltv-dashboard-settings-tests
/tmp/smalltv-dashboard-settings-tests
# The drawing code on a recording display.
c++ -std=c++11 -O1 -Wall -Wextra -Werror -Wno-unused-parameter -g \
  -DSMALLTV_ESP8266 -DDASHBOARD_ONLY=1 -DARDUINOJSON_USE_DOUBLE=0 -DARDUINOJSON_ENABLE_ARDUINO_STRING=1 \
  -Itests/dashboard/shim -Itests/fuzz/shim -Isrc -Isrc/features/theme -Isrc/features/usage -Isrc/features/clockface -Isrc/features/codex \
  -I"$JSON_INCLUDE" tests/dashboard/test_redraw.cpp src/features/dash/DashMode.cpp src/features/dash/DashText.cpp src/Settings.cpp -lm \
  -o /tmp/smalltv-dashboard-redraw-tests
/tmp/smalltv-dashboard-redraw-tests
# The brightness and weather timing code, cut out of its files.
{ sed -n '/^static int g_lastBr/p;/^static bool g_lastInverted/p;/^static uint8_t appEffectiveBrightness/,/^#ifdef BTN_PIN/p' src/main.cpp | sed '$d'
  sed -n '/^void weatherInit(/,/^}/p;/^void weatherService(/,/^}/p' src/features/clockface/WeatherClient.cpp
} | tr -d '\r' > /tmp/smalltv-dashboard-apply.inc
c++ -std=c++11 -Wall -Wextra -Werror -Wno-unused-parameter -g \
  -DSMALLTV_ESP8266 -DDASHBOARD_ONLY=1 -DARDUINOJSON_USE_DOUBLE=0 -DARDUINOJSON_ENABLE_ARDUINO_STRING=1 \
  -DAPPLY_CODE='"/tmp/smalltv-dashboard-apply.inc"' \
  -Itests/dashboard/shim -Itests/fuzz/shim -Isrc -Isrc/features/theme -Isrc/features/clockface -I"$JSON_INCLUDE" \
  tests/dashboard/test_apply.cpp src/SunTimes.cpp src/Settings.cpp -lm -o /tmp/smalltv-dashboard-apply-tests
/tmp/smalltv-dashboard-apply-tests
node tests/dashboard/test_webui.js
echo "dashboard tests: all passed"
