// Settings that must take effect as soon as they are saved: the backlight
// direction and a shorter weather interval. The code under test is cut out of
// main.cpp and WeatherClient.cpp by tests/dashboard/run.sh (APPLY_CODE).
#include <ESP8266WiFi.h>
#include <LittleFS.h>
#include <stdio.h>
#include "Settings.h"
#include "SunTimes.h"
#include "WeatherData.h"

FSClass LittleFS;
EspClass ESP;

static Settings g_settings;
static uint32_t now = 1000;
uint32_t millis() { return now; }
int analogRead(int) { return 500; }
bool clockNightActive() { return false; }
bool clockSunSteps(const Settings&, uint8_t, uint8_t&) { return false; }

static int writes = 0;
static bool inverted = false;
void gfxSetBrightnessSteps(uint8_t, bool inv) { ++writes; inverted = inv; }
static uint32_t g_btnWakeUntil = 0, g_lastAutoBr = 0;
static uint8_t g_ldrCache = DEFAULT_BRIGHTNESS;

static WeatherData g_wx;
static uint32_t g_nextPollMs = 0;
static bool g_inited = false;
static int fetches = 0;
static bool fetchWeather(const Settings&) { ++fetches; return true; }

#include APPLY_CODE

static int failed = 0;
static void check(bool ok, const char* what) {
  if (!ok) { ++failed; printf("FAIL %s\n", what); }
}

int main() {
  Settings& s = g_settings;
  s.setDefaults();
  s.backlightInverted = true;
  appApplyBrightness();
  appApplyBrightness();
  check(writes == 1 && inverted, "an unchanged backlight is written once");
  s.backlightInverted = false;
  appApplyBrightness();
  check(writes == 2 && !inverted, "a new direction applies at the same brightness");

  s.clock.lat = 50;
  s.clock.lon = 30;
  s.weather.pollSec = 21600;
  weatherInit(s);
  weatherService(s);
  check(fetches == 1, "the first weather is fetched at once");
  now += 60000;
  s.weather.pollSec = 300;
  weatherInit(s);   // a save
  now += 299000;
  weatherService(s);
  check(fetches == 1, "a save does not fetch by itself");
  now += 1000;
  weatherInit(s);   // another save does not postpone it
  weatherService(s);
  check(fetches == 2, "a shorter interval counts from the save");
  printf("apply: %d failed\n", failed);
  return failed ? 1 : 0;
}
