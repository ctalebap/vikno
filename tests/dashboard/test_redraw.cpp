// The minute update of the dashboard must be calm: no pixel may show a colour
// other than its old and its new one, and nothing of the old picture may stay.
// Runs DashMode.cpp on a recording display through a day of changing data and
// compares every update with a full repaint. See tests/dashboard/run.sh.
#include <LittleFS.h>
#include <ESP8266WiFi.h>
#include <stdio.h>
#include "Settings.h"
#include "features/dash/DashMode.h"
#include "features/dash/DashText.h"
#include "features/codex/CodexClient.h"
#include "features/clockface/WeatherClient.h"
#include "UsageClient.h"
#include "Clock.h"
#include "Gfx.h"
#include <Arduino_GFX_Library.h>

FSClass LittleFS;
EspClass ESP;

static Arduino_GFX display;
static UsageData usage;
static CodexData codex;
static OtherData other;
static WeatherData weather;
static int minuteOfDay = -1;

uint32_t millis() { return 1000; }
Arduino_GFX* gfxDev() { return &display; }
uint16_t gfxTint(uint16_t c) { return c; }
String netIP() { return "192.168.100.200"; }
bool clockNow(struct tm& out) {
  if (minuteOfDay < 0) return false;
  out = tm();
  out.tm_year = 126; out.tm_mon = 11; out.tm_mday = 23; out.tm_wday = 3; out.tm_yday = 356;
  out.tm_hour = minuteOfDay / 60; out.tm_min = minuteOfDay % 60;
  return true;
}
const UsageData& usageGet() { return usage; }
const CodexData& codexGet() { return codex; }
const OtherData& otherGet() { return other; }
const WeatherData& weatherGet() { return weather; }
bool usageFresh(uint32_t) { return usage.valid; }
bool codexFresh(uint32_t) { return codex.valid; }
bool otherFresh() { return other.valid; }
void usageService(const Settings&) {}
void codexService(const Settings&) {}
void weatherService(const Settings&) {}
void weatherInit(const Settings&) {}
void weatherForceRefresh() {}
void usageForceRefresh() {}
void codexForceRefresh() {}

static int failed = 0, updates = 0;

static void check(bool ok, const char* what, int detail) {
  if (ok) return;
  if (++failed <= 20) printf("FAIL %02d:%02d %s (%d)\n", minuteOfDay / 60, minuteOfDay % 60, what, detail);
}

// Draws the current data as an update, then again from scratch.
static void update(const Settings& s, bool calm) {
  ++updates;
  display.startRecording();
  g_dashMode.service(s);
  if (calm) check(display.flashes() == 0, "pixels flashed", display.flashes());
  static uint16_t updated[240 * 240];
  memcpy(updated, display.pixel, sizeof updated);
  g_dashMode.wake(s);
  g_dashMode.service(s);
  int stale = 0;
  for (int i = 0; i < 240 * 240; ++i) stale += updated[i] != display.pixel[i];
  check(!stale, "pixels differ from a full repaint", stale);
}

static String plan(int minute, char icon, bool tomorrow) {
  String p;
  for (int i = 0; i < 180; ++i) p += "0012"[(i / 9 + minute / 240) % 4];
  p += icon;
  if (icon != '-') {
    int left = 240 - minute % 240;
    p += left >= 180 ? String("3h+") : left >= 100 ? String("2h") : String(left) + "m";
  }
  if (tomorrow) p += 't';
  return p;
}

template <class Data> static void setMeter(Data& d, float session, float week, int minute) {
  d.valid = true;
  d.sessionPct = session;
  d.weeklyPct = week;
  d.sessionResetMin = 299 - minute % 300;
  d.weeklyResetMin = 10079 - minute * 7;
}

static void day(int accounts) {
  Settings s;
  s.setDefaults();
  s.weather.city = "Kyiv";
  usage.clear(); codex.clear(); other = OtherData(); other.clear(); weather.clear();
  s.accounts.claude = accounts > 0 ? ACCOUNT_ON : ACCOUNT_OFF;
  s.accounts.codex = accounts > 1 ? ACCOUNT_ON : ACCOUNT_OFF;
  s.accounts.other = accounts > 2 ? ACCOUNT_ON : ACCOUNT_OFF;
  minuteOfDay = 0;
  g_dashMode.begin(s);
  g_dashMode.service(s);

  char lastIcon = 0;
  bool lastTomorrow = false;
  int lastKind = -1;
  for (minuteOfDay = 1; minuteOfDay < 1440; ++minuteOfDay) {
    const int m = minuteOfDay;
    s.weather.format24h = m < 1000;
    if (m > 30) {
      setMeter(usage, (m / 7) % 101, (m / 3) % 101, m);
      setMeter(codex, m % 500 < 250 ? CODEX_NO_WINDOW : (m / 5) % 101, (m / 11) % 101, m);
      setMeter(other, (m * 3) % 101, m % 101, m);
    }
    int kind = m < 60 ? -1 : (m / 90) % 8;
    if (kind >= 0) {
      weather.valid = weather.nextValid = true;
      weather.kind = kind; weather.nextKind = 7 - kind;
      weather.isDay = m > 480 && m < 960;
      weather.tempNow = (m / 20) % 60 - 25; weather.nextTemp = 104 - (m / 15) % 96;
      weather.humidity = (m / 13) % 101;
    }
    char icon = "-wdrse"[(m / 120) % 6];
    bool tomorrow = m >= 1200;
    if (m >= 20 && !dashboardPlanApply(plan(m, icon, tomorrow))) check(false, "plan refused", 0);
    // A part may be cleared only when it changes its kind.
    bool calm = m > 20 && icon == lastIcon && tomorrow == lastTomorrow &&
                kind * 2 + weather.isDay == lastKind;
    update(s, calm);
    lastIcon = icon; lastTomorrow = tomorrow; lastKind = kind * 2 + weather.isDay;
  }
  check(!dashboardPlanApply("nonsense"), "a bad plan is refused", 0);
  check(dashboardPlanApply(String(std::string(180, '3')) + "-"), "no calendar", 0);
  update(s, false);
  weather.valid = false;
  minuteOfDay = 0;   // new data shows with the next minute
  update(s, false);
  s.weather.city = "";   // a new clock shows its address
  minuteOfDay = 1;
  update(s, false);
  minuteOfDay = 2;
  update(s, true);
}

// Without its 5-hour limit Claude has one row, in the middle of its space.
static void weeklyOnly() {
  Settings s;
  s.setDefaults();
  s.accounts.claude = ACCOUNT_ON;
  s.accounts.codex = s.accounts.other = ACCOUNT_OFF;
  setMeter(usage, 40, 50, 0);
  for (int hide = 0; hide < 2; ++hide) {
    s.usage.hide5h = hide;
    g_dashMode.invalidate(s);
    g_dashMode.service(s);
    int first = 240, last = 0;
    for (int i = 101 * 240; i < 240 * 240; ++i) if (display.pixel[i]) { first = min(first, i / 240); last = std::max(last, i / 240); }
    check(hide ? first >= 145 && last < 190 : first < 130 && last > 200, "usage rows in the wrong place", first);
  }
}

static void ukrainian() {
  char out[24];
  tm now = {};
  now.tm_wday = 3; now.tm_mday = 23; now.tm_mon = 11;
  dashSetLanguage("uk");
  dashDate(now, out, sizeof out);
  check(!strcmp(out, "Ср 23 гру") && dashLength(out) == 9, "Ukrainian date", 0);
  dashUnits("2d23h", out, sizeof out);
  check(!strcmp(out, "2д23г"), "Ukrainian units", 0);
  dashUnits("5h09m", out, sizeof out);
  check(!strcmp(out, "5г09х"), "Ukrainian units", 0);
  // Every letter has a shape of its own, and other scripts show as '?'.
  static const char* const letters[] = {
    "А","Б","В","Г","Ґ","Д","Е","Є","Ж","З","И","І","Ї","Й","К","Л","М","Н","О","П","Р","С","Т","У","Ф","Х","Ц","Ч","Ш","Щ","Ь","Ю","Я",
    "а","б","в","г","ґ","д","е","є","ж","з","и","і","ї","й","к","л","м","н","о","п","р","с","т","у","ф","х","ц","ч","ш","щ","ь","ю","я"};
  std::vector<std::vector<uint16_t> > shapes;
  auto shape = [](const char* text) {
    display.fillScreen(0);
    dashDraw(display, 0, 0, 1, 1, 1, 0, text);
    return std::vector<uint16_t>(display.pixel, display.pixel + 240 * 8);
  };
  const std::vector<uint16_t> unknown = shape("?");
  for (const char* letter : letters) {
    std::vector<uint16_t> s = shape(letter);
    check(s != unknown && std::find(shapes.begin(), shapes.end(), s) == shapes.end(), letter, 0);
    shapes.push_back(s);
  }
  check(shape("\u05D0") == unknown && shape("\xD0") == unknown, "unknown and cut characters", 0);
}

int main() {
  weeklyOnly();
  check(meterFreshMs("", 10) == 140000 && meterFreshMs("http://a/", 10) == 40000,
        "the poll interval counts only with a helper address", 0);
  for (int accounts = 0; accounts <= 3; ++accounts) day(accounts);
  ukrainian();
  for (int accounts = 0; accounts <= 3; ++accounts) day(accounts);
  check(!display.outside, "pixels outside the screen", display.outside);
  printf("redraw: %d updates, %d failed\n", updates, failed);
  return failed ? 1 : 0;
}
