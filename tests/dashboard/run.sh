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
  -I"$JSON_INCLUDE" tests/dashboard/test_redraw.cpp src/features/dash/DashMode.cpp src/Settings.cpp -lm \
  -o /tmp/smalltv-dashboard-redraw-tests
/tmp/smalltv-dashboard-redraw-tests
node tests/dashboard/test_webui.js
echo "dashboard tests: all passed"
