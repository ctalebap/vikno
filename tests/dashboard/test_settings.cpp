// Settings of the dashboard-only build (DASHBOARD_ONLY): the device always
// shows the dashboard, and settings of older dashboard builds still load.
// Built like tests/mode/test_settings.cpp, see tests/dashboard/run.sh.
#include <ESP8266WiFi.h>
#include <LittleFS.h>
#include "Settings.h"
#include <ArduinoJson.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

FSClass LittleFS;
EspClass ESP;

static int g_failed = 0, g_checks = 0;
#define CHECK(cond, ...)                                                   \
  do {                                                                     \
    g_checks++;                                                            \
    if (!(cond)) {                                                         \
      g_failed++;                                                          \
      printf("FAIL %s:%d: %s  ", __FILE__, __LINE__, #cond);               \
      printf(__VA_ARGS__);                                                 \
      printf("\n");                                                        \
    }                                                                      \
  } while (0)

static void apply(Settings& s, const char* json) {
  JsonDocument doc;
  if (deserializeJson(doc, json)) { printf("bad test json: %s\n", json); g_failed++; return; }
  settingsApplyJson(s, doc.as<JsonObjectConst>());
}

static void testAlwaysTheDashboard() {
  Settings s;
  s.setDefaults();
  CHECK(s.mode == MODE_ALL, "a new device starts on the dashboard");
  for (const char* json : {R"({"mode":"stocks"})", R"({"mode":"carousel"})", R"({"mode":""})", R"({"brightness":40})"}) {
    s.mode = MODE_STOCKS;
    apply(s, json);
    CHECK(s.mode == MODE_ALL, "%s", json);
  }
}

static void testDashboardImport() {
  Settings s;
  s.setDefaults();
  apply(s, R"({"mode":"all","carouselCodex":true,"codex":{"pollSec":45},
    "clock":{"tz":"Europe/Berlin"},
    "weather":{"lat":52.5,"lon":13.4,"source":"direct","webhookUrl":"http://example.test/","unitsF":true}})");
  CHECK(s.carouselCodex && !s.carouselAll, "old display settings migrate");
  CHECK(s.codex.pollSec == 45 && s.weather.unitsF, "Codex and weather settings migrate");
  CHECK(fabsf(s.clock.lat - 52.5f) < 0.0001f && fabsf(s.clock.lon - 13.4f) < 0.0001f,
        "old weather location becomes device location (got %f, %f)", s.clock.lat, s.clock.lon);
  CHECK(!s.weather.webhookUrl.length(), "old direct mode ignores a stored relay URL");

  JsonDocument exportDoc;
  settingsToJson(s, exportDoc.to<JsonObject>(), false);
  Settings restored;
  restored.setDefaults();
  settingsApplyJson(restored, exportDoc.as<JsonObjectConst>());
  CHECK(restored.mode == MODE_ALL && restored.codex.pollSec == 45, "dashboard settings round-trip");
  CHECK(fabsf(restored.clock.lat - 52.5f) < 0.0001f && fabsf(restored.clock.lon - 13.4f) < 0.0001f,
        "device coordinates round-trip (got %f, %f)", restored.clock.lat, restored.clock.lon);
  apply(restored, R"({"clock":{"lat":0,"lon":0},"weather":{"lat":1,"lon":2}})");
  CHECK(restored.clock.lat == 0 && restored.clock.lon == 0, "explicit cleared location wins");
}

static void testAccounts() {
  Settings s;
  s.setDefaults();
  CHECK(s.accounts.claude == ACCOUNT_AUTO && s.accounts.codex == ACCOUNT_AUTO &&
        s.accounts.other == ACCOUNT_AUTO, "accounts wait for a first reading");
  apply(s, R"({"accounts":{"claude":"on","codex":"off","other":"maybe"}})");
  CHECK(s.accounts.claude == ACCOUNT_ON && s.accounts.codex == ACCOUNT_OFF, "choices apply");
  CHECK(s.accounts.other == ACCOUNT_AUTO, "an unknown choice changes nothing");
  apply(s, R"({"accounts":{"codex":"auto"},"brightness":40})");
  CHECK(s.accounts.claude == ACCOUNT_ON && s.accounts.codex == ACCOUNT_AUTO, "a partial save keeps the rest");

  JsonDocument stored;
  settingsToJson(s, stored.to<JsonObject>(), true);
  Settings restored;
  restored.setDefaults();
  settingsApplyJson(restored, stored.as<JsonObjectConst>());
  CHECK(restored.accounts.claude == ACCOUNT_ON && restored.accounts.codex == ACCOUNT_AUTO, "accounts are stored");
}

// Values the clock could not work with keep the stored ones.
static void testUnusableNames() {
  Settings s;
  s.setDefaults();
  apply(s, R"({"hostname":"vikno-2","apSsid":"Desk","apPass":"longenough"})");
  CHECK(s.hostname == "vikno-2" && s.apSsid == "Desk" && s.apPass == "longenough", "good names apply");
  apply(s, R"({"hostname":"My Clock!","apSsid":"","apPass":"short"})");
  CHECK(s.hostname == "vikno-2" && s.apSsid == "Desk" && s.apPass == "longenough", "bad names change nothing");
  apply(s, R"({"hostname":"","apSsid":"123456789012345678901234567890123"})");
  CHECK(s.hostname == "vikno-2" && s.apSsid == "Desk", "empty and overlong names change nothing");
  apply(s, R"({"apPass":"1234567890123456789012345678901234567890123456789012345678901234"})");
  CHECK(s.apPass == "longenough", "an overlong hotspot password changes nothing");
  apply(s, R"({"apPass":""})");
  CHECK(!s.apPass.length(), "an empty password opens the hotspot");
  apply(s, R"({"weather":{"city":"S\u00e3o Paulo de X"}})");
  CHECK(s.weather.city == "So Paulo d", "the city keeps only what the font has (got %s)", s.weather.city.c_str());
  apply(s, u8R"({"weather":{"city":"Кам'янець-Подільський"},"clock":{"lang":"uk"}})");
  CHECK(s.weather.city == u8"Кам'янець-", "ten Ukrainian letters (got %s)", s.weather.city.c_str());
  CHECK(s.clock.lang == "uk", "Ukrainian");
  apply(s, R"({"clock":{"lang":"de"}})");
  CHECK(s.clock.lang == "uk", "a language that the screen lacks keeps the old one");
}

int main() {
  testUnusableNames();
  testAccounts();
  testAlwaysTheDashboard();
  testDashboardImport();
  printf("%d checks, %d failed\n", g_checks, g_failed);
  return g_failed ? 1 : 0;
}
