#include "config.h"
#if WITH_ACCOUNT_DASHBOARD
#include "DashMode.h"
#include <Arduino_GFX_Library.h>
#include <math.h>
#include "Gfx.h"
#include "DashText.h"
#include "Clock.h"
#include "Net.h"
#include "WeatherClient.h"
#include "UsageClient.h"
#include "CodexClient.h"

DashMode g_dashMode;

// One character per six minutes, then icon, duration and an optional 't' when
// the strip describes tomorrow.
static constexpr unsigned LEGACY_SLOTS = 120;
static constexpr unsigned PLAN_SLOTS = 180;
static char plan[PLAN_SLOTS + 6];
static unsigned planSlots;
static uint32_t planAt;
static bool planChanged;

bool dashboardPlanApply(const String& body) {
  unsigned slots = body.length() > PLAN_SLOTS ? PLAN_SLOTS : LEGACY_SLOTS;
  unsigned end = body.length();
  if (end > slots + 1 && body[end - 1] == 't') --end;
  if (end < slots + 1 || end > slots + 4) return false;
  for (unsigned i = 0; i < slots; ++i) {
    if (body[i] < '0' || body[i] > '3') return false;
  }
  if (!body[slots] || !strchr("-wdrse", body[slots])) return false;
  for (unsigned i = slots + 1; i < end; ++i) {
    if (!body[i] || !strchr("0123456789mh+", body[i])) return false;
  }
  planChanged = planChanged || body != dashboardPlan();
  strlcpy(plan, body.c_str(), sizeof(plan));
  planSlots = slots;
  planAt = millis();
  return true;
}

const char* dashboardPlan() {
  if (millis() - planAt > 150000UL) plan[0] = 0;
  return plan;
}

static constexpr uint16_t AMBER = 0xFD20;
static constexpr uint16_t CLAUDE = 0xDBAA;
static constexpr uint16_t CODEX = 0x150F;
static constexpr uint16_t MUTED = 0xA514;
static constexpr uint16_t TRACK = 0x2124;
static constexpr int HEADER_HEIGHT = 100;
static constexpr int WEEK_MINUTES = 7 * 24 * 60;

// Where the usage rows go for 1, 2 and 3 accounts: the first row, the 7-day row
// below it, the next account, and the height of the characters.
struct MeterLayout { uint8_t first, week, account, scale; };
static constexpr MeterLayout METERS[] = {{122, 58, 0, 4}, {106, 34, 69, 3}, {106, 21, 46, 2}};

// The minute update writes every pixel once, in its final colour, so nothing
// flashes. A part is cleared first only when it changes its kind; these hold
// what is on the screen. A full repaint resets them.
static int stripKind = -1;
static char outdoorIcon = 0;

// Top of the header. Without any account it moves to the middle of the screen.
static int top = 0;

static void text(Arduino_GFX& g, int x, int y, int size, uint16_t color,
                 const char* value, int width, int heightScale = 0) {
  dashDraw(g, x, y, size, heightScale ? heightScale : size, color, C_BLACK, value, width);
}

static void formatReset(int minutes, char* out, size_t size) {
  char english[12];
  if (minutes >= 1440) {
    snprintf(english, sizeof(english), "%dd%dh", minutes / 1440, (minutes % 1440) / 60);
  } else if (minutes >= 60) {
    snprintf(english, sizeof(english), "%dh%02dm", minutes / 60, minutes % 60);
  } else if (minutes > 0) {
    snprintf(english, sizeof(english), "%dm", minutes);
  } else {
    strlcpy(out, TR("now", "зараз"), size);
    return;
  }
  dashUnits(english, out, size);
}

static void drawRow(Arduino_GFX& g, int y, const char* window, bool available,
                    float used, int reset, int windowMinutes, uint16_t brand,
                    const char* unavailable, int scale) {
  // 2-char window, 4-char percentage and 6-char reset fit beside the bar at 240 px.
  constexpr int barX = 101;
  constexpr int barWidth = 62;
  const int barHeight = 7 * scale;   // the visible part of the characters
  text(g, 2, y, 2, brand, window, 2, scale);
  char percent[8] = "  --";
  char countdown[16];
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
  text(g, 27, y, 3, C_WHITE, percent, 4, scale);
  if (onPace) g.fillRect(barX, y, onPace, barHeight, brand);
  if (filled > onPace) g.fillRect(barX + onPace, y, filled - onPace, barHeight, C_YELLOW);
  int rest = filled;
  if (windowMinutes == WEEK_MINUTES && filled < pace) {
    int tickWidth = min(2, barWidth - filled);
    int tick = min(pace, barWidth - tickWidth);
    if (tick > filled) g.fillRect(barX + filled, y, tick - filled, barHeight, TRACK);
    g.fillRect(barX + tick, y, tickWidth, 2, TRACK);
    g.fillRect(barX + tick, y + 2, tickWidth, barHeight - 4, MUTED);
    g.fillRect(barX + tick, y + barHeight - 2, tickWidth, 2, TRACK);
    rest = tick + tickWidth;
  }
  if (rest < barWidth) g.fillRect(barX + rest, y, barWidth - rest, barHeight, TRACK);
  text(g, 167, y, 2, C_WHITE, countdown, 6, scale);
}

static void drawMeter(Arduino_GFX& g, int y, uint16_t color,
                      bool fresh, bool error, bool hasSession, float session,
                      int sessionReset, float weekly, int weeklyReset,
                      const MeterLayout& layout, bool weeklyOnly = false) {
  char unavailable[12];
  strlcpy(unavailable, fresh ? "--" : error ? TR("error", "збій") : TR("wait", "чекаю"), sizeof(unavailable));
  if (weeklyOnly) y -= layout.week / 2;   // one row, in the middle of the account's space
  else drawRow(g, y, TR("5h", "5г"), fresh && hasSession, session, sessionReset, 5 * 60, color, unavailable, layout.scale);
  drawRow(g, y + layout.week, TR("7d", "7д"), fresh, weekly, weeklyReset, WEEK_MINUTES, color,
          unavailable, layout.scale);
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

static uint16_t dimmed(uint16_t color) { return (color >> 1) & 0x7BEF; }

static void drawOutdoorIcon(Arduino_GFX& g, char icon, int centerY, uint16_t color) {
  if (icon == 'w') {
    g.fillCircle(192, centerY - 8, 2, color);
    g.drawLine(191, centerY - 5, 188, centerY + 4, color);
    g.drawLine(184, centerY + 1, 191, centerY - 5, color);
    g.drawLine(191, centerY - 5, 197, centerY, color);
    g.drawLine(189, centerY + 2, 184, centerY + 10, color);
    g.drawLine(189, centerY + 2, 194, centerY + 5, color);
    g.drawFastVLine(194, centerY + 5, 6, color);
  } else if (icon == 's') {
    g.fillCircle(191, centerY, 5, color);
    for (int i = 0; i < 8; ++i) {
      float a = i * PI / 4;
      g.drawLine(191 + round(7 * cos(a)), centerY + round(7 * sin(a)),
                 191 + round(9 * cos(a)), centerY + round(9 * sin(a)), color);
    }
  } else if (icon == 'd') {
    g.fillTriangle(191, centerY - 9, 185, centerY + 2, 197, centerY + 2, color);
    g.fillCircle(191, centerY + 3, 6, color);
    g.drawLine(185, centerY + 9, 198, centerY - 6, C_BLACK);
    g.drawLine(184, centerY + 9, 197, centerY - 6, C_BLACK);
    g.drawLine(185, centerY + 11, 200, centerY - 6, color);
  } else if (icon == 'e') {
    drawMiniIcon(&g, 191, centerY, WX_RAIN, true);
  } else {
    g.fillCircle(191, centerY, 9, color);
    g.fillRect(182, centerY + 1, 19, 10, C_BLACK);
    g.drawFastVLine(191, centerY - 10, 18, color);
    g.drawLine(191, centerY + 7, 188, centerY + 9, color);
    g.drawLine(188, centerY + 9, 186, centerY + 7, color);
  }
}

static void drawPlan(Arduino_GFX& g, const Settings& s, int minute) {
  const char* data = dashboardPlan();
  bool tomorrow = *data && data[strlen(data) - 1] == 't';
  bool noPlan = !*data || data[0] == '3';
  // A new clock tells where to set it up.
  bool isNew = noPlan && !s.weather.city.length() && s.clock.lat == 0 && s.clock.lon == 0;
  int kind = isNew ? 1 : noPlan ? 0 : tomorrow ? 1000 + planSlots : planSlots;
  if (kind != stripKind) {
    stripKind = kind;
    g.fillRect(2, top + 65, PLAN_SLOTS, 34, C_BLACK);
  }
  if (isNew) {
    text(g, 2, top + 65, 2, MUTED, TR("SET UP AT", "ВІДКРИЙТЕ"), 9, 1);
    text(g, 2, top + 77, 2, C_WHITE, netIP().c_str(), 15);
  } else if (noPlan) {
    text(g, 2, top + 81, 2, MUTED, s.weather.city.c_str(), 10);
  } else {
    int width = planSlots;
    int tickInterval = planSlots == PLAN_SLOTS ? 30 : 40;
    int firstMinute = planSlots == PLAN_SLOTS ? 6 * 60 : 8 * 60;
    // Tomorrow's strip is shorter to leave room for its label.
    int barY = top + (tomorrow ? 75 : 66);
    int barHeight = top + 88 - barY;
    if (tomorrow) text(g, 2, top + 65, 2, AMBER, TR("TOMORROW", "ЗАВТРА"), 8, 1);
    int now = !tomorrow && minute >= firstMinute && minute < firstMinute + width * 6
        ? min(width - 2, (minute - firstMinute) / 6) : -2;
    for (int i = 0; i < width; ++i) {
      if (i == now || i == now + 1) {
        g.drawFastVLine(2 + i, top + 65, 24, C_WHITE);
        continue;
      }
      if (!tomorrow) {   // where the current time line stood
        g.drawFastVLine(2 + i, top + 65, 1, C_BLACK);
        g.drawFastVLine(2 + i, top + 88, 1, C_BLACK);
      }
      bool past = !tomorrow && firstMinute + (i + 1) * 6 <= minute;
      uint16_t color = data[i] == '2' ? 0x74FB : 0x31A8;
      if (past) color = dimmed(color);
      if (data[i] == '1') {
        uint16_t stripe = i % 4 < 2 ? 0xF590 : 0x89E4;
        g.drawFastVLine(2 + i, barY, 3, color);
        g.drawFastVLine(2 + i, barY + 3, barHeight - 6, past ? dimmed(stripe) : stripe);
        g.drawFastVLine(2 + i, barY + barHeight - 3, 3, color);
      } else {
        g.drawFastVLine(2 + i, barY, barHeight, color);
      }
    }
    for (int x = 0; x <= width; x += tickInterval) {
      int tickMinute = firstMinute + x * 6;
      if (tickMinute == 12 * 60 || tickMinute == 18 * 60)
        g.fillRect(2 + x, top + 89, 2, 9, 0xDEDB);
      else
        g.drawFastVLine(2 + min(x, width - 1), top + 93, 5, MUTED);
    }
  }
  const int centerY = top + 77;
  char icon = *data ? data[planSlots] : '-';
  bool newIcon = icon != outdoorIcon;
  if (newIcon) {
    outdoorIcon = icon;
    g.fillRect(182, top + 65, 58, 34, C_BLACK);
  }
  if (icon == '-') return;
  uint16_t color = icon == 'w' ? 0x8F35 : icon == 's' ? AMBER : 0x74FF;
  if (newIcon) drawOutdoorIcon(g, icon, centerY, color);
  char english[4], countdown[8];
  snprintf(english, sizeof(english), "%*.*s", 3,
           (int)strlen(data + planSlots + 1) - tomorrow, data + planSlots + 1);
  dashUnits(english, countdown, sizeof(countdown));
  text(g, 204, centerY - 10, 2, color, countdown, 3, 3);
}

static void drawTemperature(Arduino_GFX& g, int x, bool visible, float value) {
  const int y = top + 47;
  char number[8] = "";
  if (visible) snprintf(number, sizeof(number), "%3ld", constrain(lroundf(value), -99L, 999L));
  text(g, x + 3, y, 2, C_WHITE, number, 3, 2);
  g.drawCircle(x + 41, y + 3, 2, visible ? C_WHITE : C_BLACK);
}

static void drawHeader(Arduino_GFX& g, const Settings& s, const tm& now, bool haveTime,
                       bool redrawIcon) {
  const WeatherSettings& weather = s.weather;
  const WeatherData& wx = weatherGet();
  bool showWeather = weather.enabled && wx.valid;

  char time[8] = "--:--";
  char date[24] = "";
  char suffix[8] = "";
  if (haveTime) {
    int hour = weather.format24h ? now.tm_hour : (now.tm_hour + 11) % 12 + 1;
    snprintf(time, sizeof(time), "%02u:%02u", (unsigned)hour, (unsigned)now.tm_min);
    dashDate(now, date, sizeof(date));
    if (!weather.format24h)
      strlcpy(suffix, now.tm_hour < 12 ? TR("AM", "дп") : TR("PM", "пп"), sizeof(suffix));
  }

  // Without the blank last row of the characters, which would cover AM/PM.
  g.setTextBound(0, 0, TFT_WIDTH, top + 38);
  text(g, 2, top + 3, 4, AMBER, time, 5, 5);
  g.setTextBound(0, 0, TFT_WIDTH, TFT_HEIGHT);
  text(g, 100, top + 39, 2, MUTED, suffix, 2, 1);
  text(g, 2, top + 47, 2, C_WHITE, date, 10);
  drawPlan(g, s, haveTime ? now.tm_hour * 60 + now.tm_min : -1);

  char humidity[8] = "";
  bool showNext = showWeather && wx.nextValid;
  if (showWeather && weather.showHumidity && wx.humidity >= 0 && wx.humidity <= 100)
    snprintf(humidity, sizeof(humidity), "%d%%", wx.humidity);
  text(g, 132, top + 2, 2, MUTED, humidity, 4);
  text(g, 180, top + 2, 2, MUTED, !showNext ? "" : wx.isDay ? TR("NIGHT", "НІЧ") : TR("DAY", "ДЕНЬ"), 5);
  drawTemperature(g, 132, showWeather, wx.tempNow);
  drawTemperature(g, 192, showNext, wx.nextTemp);
  if (redrawIcon) {
    g.fillRect(132, top + 18, 108, 28, C_BLACK);
    if (showWeather) drawMiniIcon(&g, 149, top + 32, wx.kind, wx.isDay);
    if (showNext) drawMiniIcon(&g, 210, top + 32, wx.nextKind, !wx.isDay);
  }
}

static bool shown(AccountShow show, bool valid, const String& url) {
  return show == ACCOUNT_ON || (show == ACCOUNT_AUTO && (valid || url.length() >= 8));
}

static uint16_t color565(const char* hex) {
  uint32_t rgb = strtoul(hex, nullptr, 16);
  return ((rgb >> 8) & 0xF800) | ((rgb >> 5) & 0x07E0) | ((rgb >> 3) & 0x001F);
}

void DashMode::begin(const Settings& s) {
  weatherInit(s);
  needRender_ = true;
}

void DashMode::invalidate(const Settings& s) {
  begin(s);
  usageForceRefresh();
  codexForceRefresh();
}

void DashMode::service(const Settings& s) {
  if (s.usage.usageUrl.length() >= 8) usageService(s);
  if (s.codex.usageUrl.length() >= 8) codexService(s);
  weatherService(s);

  const UsageData& u = usageGet();
  const CodexData& c = codexGet();
  const OtherData& o = otherGet();
  const bool showClaude = shown(s.accounts.claude, u.valid, s.usage.usageUrl);
  const bool showCodex = shown(s.accounts.codex, c.valid, s.codex.usageUrl);
  const bool showOther = shown(s.accounts.other, o.valid, String());
  const int accounts = showClaude + showCodex + showOther;
  if (accounts != accounts_) needRender_ = true;

  tm now{};
  bool haveTime = clockNow(now);
  uint32_t uptime = millis();
  int32_t minute = haveTime ? now.tm_yday * 1440 + now.tm_hour * 60 + now.tm_min : -1;
  if (!needRender_ && !planChanged && minute == lastMinute_ &&
      (haveTime || uptime - lastDrawMs_ < 60000UL)) return;

  Arduino_GFX* g = gfxDev();
  if (!g) return;
  planChanged = false;
  if (needRender_) {
    g->fillScreen(C_BLACK);
    stripKind = -1;
    outdoorIcon = 0;
    top = accounts ? 0 : (TFT_HEIGHT - HEADER_HEIGHT) / 2;
    for (int i = 0; i < accounts; ++i)
      g->drawFastHLine(2, HEADER_HEIGHT + i * METERS[accounts - 1].account, TFT_WIDTH - 4, TRACK);
  }
  const WeatherData& wx = weatherGet();
  int icon = (s.weather.enabled && wx.valid)
      ? ((int)wx.kind * 2 + (int)wx.isDay) * 16 + (wx.nextValid ? wx.nextKind : 15) : -1;
  drawHeader(*g, s, now, haveTime, needRender_ || icon != lastIcon_);

  if (accounts) {
    const MeterLayout& layout = METERS[accounts - 1];
    int y = layout.first;
    if (showClaude) {
      bool fresh = usageFresh(meterFreshMs(s.usage.usageUrl, s.usage.pollSec));
      drawMeter(*g, y, CLAUDE, fresh, u.error, true,
                u.sessionPct, u.sessionResetMin, u.weeklyPct, u.weeklyResetMin, layout, s.usage.hide5h);
      y += layout.account;
    }
    if (showCodex) {
      bool fresh = codexFresh(meterFreshMs(s.codex.usageUrl, s.codex.pollSec));
      drawMeter(*g, y, CODEX, fresh, c.error, c.hasSession(),
                c.sessionPct, c.sessionResetMin, c.weeklyPct, c.weeklyResetMin, layout);
      y += layout.account;
    }
    if (showOther)
      drawMeter(*g, y, color565(o.color), otherFresh(), o.error, o.hasSession(),
                o.sessionPct, o.sessionResetMin, o.weeklyPct, o.weeklyResetMin, layout);
  }

  accounts_ = accounts;
  lastMinute_ = minute;
  lastDrawMs_ = uptime;
  lastIcon_ = icon;
  needRender_ = false;
}
#endif
