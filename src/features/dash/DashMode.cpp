#include "config.h"
#if WITH_ACCOUNT_DASHBOARD
#include "DashMode.h"
#include <Arduino_GFX_Library.h>
#include <math.h>
#include "Gfx.h"
#include "Clock.h"
#include "WeatherClient.h"
#include "UsageClient.h"
#include "CodexClient.h"

DashMode g_dashMode;

static constexpr uint16_t AMBER = 0xFD20;
static constexpr uint16_t CLAUDE = 0xDBAA;
static constexpr uint16_t CODEX = 0x150F;
static constexpr uint16_t MUTED = 0xA514;
static constexpr uint16_t TRACK = 0x2124;
static constexpr int CLAUDE_Y = 106;
static constexpr int CODEX_Y = 175;
static constexpr int ROW_STEP = 34;
static constexpr int WEEK_MINUTES = 7 * 24 * 60;

static void text(Arduino_GFX& g, int x, int y, int size, uint16_t color,
                 const char* value, int width, int heightScale = 0) {
  g.setTextSize(size, heightScale ? heightScale : size);
  g.setTextColor(color, C_BLACK);
  g.setCursor(x, y);
  int length = 0;
  for (; length < width && value[length]; ++length) g.write(value[length]);
  for (; length < width; ++length) g.write(' ');
}

static void formatReset(int minutes, char* out, size_t size) {
  if (minutes >= 1440) {
    snprintf(out, size, "%dd%dh", minutes / 1440, (minutes % 1440) / 60);
  } else if (minutes >= 60) {
    snprintf(out, size, "%dh%02dm", minutes / 60, minutes % 60);
  } else if (minutes > 0) {
    snprintf(out, size, "%dm", minutes);
  } else {
    strlcpy(out, "now", size);
  }
}

static void drawRow(Arduino_GFX& g, int y, const char* window, bool available,
                    float used, int reset, int windowMinutes, uint16_t brand,
                    const char* unavailable) {
  // 2-char window, 4-char percentage and 6-char reset fit beside the bar at 240 px.
  constexpr int barX = 101;
  constexpr int barWidth = 62;
  constexpr int barHeight = 21;
  text(g, 2, y, 2, brand, window, 2, 3);
  char percent[8] = "  --";
  char countdown[12];
  strlcpy(countdown, unavailable, sizeof(countdown));
  int filled = 0;
  int pace = 0;
  if (available) {
    used = constrain(used, 0.0f, 100.0f);
    snprintf(percent, sizeof(percent), "%3d%%", (int)lroundf(used));
    formatReset(reset, countdown, sizeof(countdown));
    filled = (int)lroundf(used * barWidth / 100.0f);
    int elapsed = windowMinutes - constrain(reset, 0, windowMinutes);
    pace = (int)lroundf(barWidth * (float)elapsed / windowMinutes);
  }
  int onPace = min(filled, pace);
  text(g, 27, y, 3, C_WHITE, percent, 4);
  if (onPace) g.fillRect(barX, y, onPace, barHeight, brand);
  if (filled > onPace) g.fillRect(barX + onPace, y, filled - onPace, barHeight, C_YELLOW);
  if (filled < barWidth)
    g.fillRect(barX + filled, y, barWidth - filled, barHeight, TRACK);
  if (windowMinutes == WEEK_MINUTES && filled < pace) {
    constexpr int tickHeight = 17;
    int tickWidth = min(2, barWidth - filled);
    g.fillRect(barX + min(pace, barWidth - tickWidth),
               y + (barHeight - tickHeight) / 2, tickWidth, tickHeight, MUTED);
  }
  text(g, 167, y, 2, C_WHITE, countdown, 6, 3);
}

static void drawMeter(Arduino_GFX& g, int y, uint16_t color,
                      bool fresh, bool error, bool hasSession, float session,
                      int sessionReset, float weekly, int weeklyReset) {
  const char* unavailable = fresh ? "--" : error ? "error" : "wait";
  drawRow(g, y, "5h", fresh && hasSession, session, sessionReset, 5 * 60, color, unavailable);
  drawRow(g, y + ROW_STEP, "7d", fresh, weekly, weeklyReset, WEEK_MINUTES, color, unavailable);
}

static void drawMiniIcon(Arduino_GFX* g, int cx, int cy, uint8_t kind, bool isDay) {
  switch (kind) {
    case WX_CLEAR:
      if (isDay) {
        g->fillCircle(cx, cy, 8, AMBER);
        for (int i = 0; i < 8; i++) {
          float a = (float)i * (float)(M_PI / 4.0);
          g->drawLine(cx + (int)lroundf(cosf(a) * 10), cy + (int)lroundf(sinf(a) * 10),
                      cx + (int)lroundf(cosf(a) * 13), cy + (int)lroundf(sinf(a) * 13), AMBER);
        }
      } else {
        g->fillCircle(cx, cy, 8, 0xC618);
        g->fillCircle(cx + 4, cy - 3, 8, C_BLACK);
      }
      break;
    case WX_PARTLY:
    case WX_CLOUD:
    case WX_FOG:
      g->fillCircle(cx - 5, cy + 2, 5, 0xAD75);
      g->fillCircle(cx + 2, cy - 2, 7, 0xAD75);
      g->fillCircle(cx + 8, cy + 2, 5, 0xAD75);
      g->fillRect(cx - 5, cy + 2, 14, 5, 0xAD75);
      break;
    case WX_DRIZZLE:
    case WX_RAIN:
      g->fillCircle(cx - 4, cy - 2, 5, 0xAD75);
      g->fillCircle(cx + 3, cy - 4, 6, 0xAD75);
      g->fillRect(cx - 4, cy - 4, 8, 5, 0xAD75);
      for (int i = 0; i < 3; i++)
        g->drawLine(cx - 6 + i * 6, cy + 4, cx - 8 + i * 6, cy + 10, 0x449F);
      break;
    case WX_SNOW:
      g->fillCircle(cx, cy - 3, 7, 0xAD75);
      for (int i = 0; i < 3; i++) g->fillCircle(cx - 6 + i * 6, cy + 7, 2, 0xDFFF);
      break;
    case WX_STORM:
      g->fillCircle(cx, cy - 3, 7, 0xAD75);
      g->fillTriangle(cx - 2, cy + 3, cx + 4, cy + 3, cx - 1, cy + 11, C_YELLOW);
      break;
    default:
      break;
  }
}

static void drawHeader(Arduino_GFX& g, const Settings& s, const tm& now, bool haveTime,
                       bool redrawIcon) {
  const WeatherSettings& weather = s.weather;
  const WeatherData& wx = weatherGet();
  bool showWeather = weather.enabled && wx.valid;

  char time[8] = "--:--";
  char date[24] = "";
  const char* suffix = "";
  if (haveTime) {
    int hour = weather.format24h ? now.tm_hour : (now.tm_hour + 11) % 12 + 1;
    snprintf(time, sizeof(time), "%02u:%02u", (unsigned)hour, (unsigned)now.tm_min);
    strftime(date, sizeof(date), "%a %d %b", &now);
    if (!weather.format24h) suffix = now.tm_hour < 12 ? "AM" : "PM";
  }

  text(g, 2, 3, 4, AMBER, time, 5, 5);
  text(g, 100, 43, 2, MUTED, suffix, 2, 1);
  text(g, 2, 53, 2, C_WHITE, date, 10, 3);
  text(g, 2, 81, 2, MUTED, weather.city.c_str(), 10);

  char temp[10] = "";
  char humidity[8] = "";
  char nextTemp[10] = "";
  bool showNext = showWeather && wx.nextValid;
  const char unit = weather.unitsF ? 'F' : 'C';
  if (showWeather) {
    snprintf(temp, sizeof(temp), "%d%c", (int)lroundf(wx.tempNow), unit);
    if (weather.showHumidity && wx.humidity >= 0 && wx.humidity <= 100)
      snprintf(humidity, sizeof(humidity), "%d%%", wx.humidity);
  }
  if (showNext) snprintf(nextTemp, sizeof(nextTemp), "%d%c", (int)lroundf(wx.nextTemp), unit);
  text(g, 132, 2, 2, MUTED, showWeather ? "NOW" : "", 3);
  text(g, 180, 2, 2, MUTED, showNext ? (wx.isDay ? "NIGHT" : "DAY") : "", 5);
  text(g, 132, 47, 2, C_WHITE, temp, 4, 3);
  text(g, 132, 73, 2, C_WHITE, humidity, 4, 3);
  text(g, 192, 47, 2, C_WHITE, nextTemp, 4, 3);
  if (redrawIcon) {
    g.fillRect(132, 18, 108, 28, C_BLACK);
    if (showWeather) drawMiniIcon(&g, 149, 32, wx.kind, wx.isDay);
    if (showNext) drawMiniIcon(&g, 210, 32, wx.nextKind, !wx.isDay);
  }
}

void DashMode::begin(const Settings& s) {
  weatherInit(s);
  needRender_ = true;
}

void DashMode::invalidate(const Settings& s) {
  begin(s);
  weatherForceRefresh();
}

void DashMode::service(const Settings& s) {
  if (s.usage.usageUrl.length() >= 8) usageService(s);
  if (s.codex.usageUrl.length() >= 8) codexService(s);
  weatherService(s);

  tm now{};
  bool haveTime = clockNow(now);
  uint32_t uptime = millis();
  int32_t minute = haveTime ? now.tm_yday * 1440 + now.tm_hour * 60 + now.tm_min : -1;
  if (!needRender_ && minute == lastMinute_ &&
      (haveTime || uptime - lastDrawMs_ < 60000UL)) return;

  Arduino_GFX* g = gfxDev();
  if (!g) return;
  if (needRender_) {
    g->fillScreen(C_BLACK);
    g->drawFastHLine(2, 100, TFT_WIDTH - 4, TRACK);
    g->drawFastHLine(2, 169, TFT_WIDTH - 4, TRACK);
  }
  const WeatherData& wx = weatherGet();
  int icon = (s.weather.enabled && wx.valid)
      ? ((int)wx.kind * 2 + (int)wx.isDay) * 16 + (wx.nextValid ? wx.nextKind : 15) : -1;
  drawHeader(*g, s, now, haveTime, needRender_ || icon != lastIcon_);

  const UsageData& u = usageGet();
  const CodexData& c = codexGet();
  bool uFresh = usageFresh((uint32_t)s.usage.pollSec * 2000UL + USAGE_STALE_GRACE_MS);
  bool cFresh = codexFresh((uint32_t)s.codex.pollSec * 2000UL + USAGE_STALE_GRACE_MS);
  drawMeter(*g, CLAUDE_Y, CLAUDE, uFresh, u.error, !s.usage.hide5h,
            u.sessionPct, u.sessionResetMin, u.weeklyPct, u.weeklyResetMin);
  drawMeter(*g, CODEX_Y, CODEX, cFresh, c.error, c.hasSession(),
            c.sessionPct, c.sessionResetMin, c.weeklyPct, c.weeklyResetMin);

  lastMinute_ = minute;
  lastDrawMs_ = uptime;
  lastIcon_ = icon;
  needRender_ = false;
}
#endif
