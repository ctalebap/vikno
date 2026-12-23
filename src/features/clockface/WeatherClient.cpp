#include "config.h"
#if WITH_ACCOUNT_DASHBOARD
#include "WeatherClient.h"
#include "Platform.h"
#include "TlsGate.h"
#include "WaitingStream.h"
#include <ArduinoJson.h>
#include <math.h>

static WeatherData g_wx;
static uint32_t    g_nextPollMs = 0;
static bool        g_inited = false;

// Diagnostics for /api/status (see WeatherClient.h).
static int         g_lastCode = 0;
static const char* g_lastStage = "none";
static uint32_t    g_lastTryMs = 0;

int         weatherLastCode()  { return g_lastCode; }
const char* weatherLastStage() { return g_lastStage; }
uint32_t    weatherLastTryMs() { return g_lastTryMs; }

#if defined(SMALLTV_ESP8266)
// Session resumption: open-meteo is re-fetched every few minutes from the same
// host, and resuming skips the expensive part of the handshake (same trick the
// ticker uses for cash.ch).
static TlsSession g_wxSession;
#endif

// ---------------------------------------------------------------------------
// Called on every settings save: keeps the reading unless it is for another
// place, unit or source.
void weatherInit(const Settings& s) {
  static float lat, lon;
  static bool unitsF;
  static String source;
  if (g_inited && lat == s.clock.lat && lon == s.clock.lon && unitsF == s.weather.unitsF &&
      source == s.weather.webhookUrl) {
    // A shorter interval counts from now, not after the old one has run out.
    const uint32_t interval = (uint32_t)s.weather.pollSec * 1000UL;
    if ((int32_t)(g_nextPollMs - millis()) > (int32_t)interval) g_nextPollMs = millis() + interval;
    return;
  }
  lat = s.clock.lat;
  lon = s.clock.lon;
  unitsF = s.weather.unitsF;
  source = s.weather.webhookUrl;
  g_wx.clear();
  g_nextPollMs = millis();
  g_inited = true;
}

void weatherForceRefresh() { g_nextPollMs = millis(); }

const WeatherData& weatherGet() { return g_wx; }

// ---- parse -----------------------------------------------------------------
// Open-Meteo shape (also what a webhook must return):
// { "current": {"temperature_2m":12.3,"weather_code":3,"is_day":1},
//   "daily":   {"temperature_2m_max":[15.1],"temperature_2m_min":[7.2]} }
static void weatherFilter(JsonDocument& f) {
  JsonObject cur = f["current"].to<JsonObject>();
  cur["time"]               = true;
  cur["temperature_2m"]     = true;
  cur["weather_code"]       = true;
  cur["is_day"]             = true;
  cur["relative_humidity_2m"] = true;
  JsonObject day = f["daily"].to<JsonObject>();
  day["temperature_2m_max"] = true;
  day["temperature_2m_min"] = true;
  JsonObject hours = f["hourly"].to<JsonObject>();
  hours["time"]           = true;
  hours["temperature_2m"] = true;
  hours["weather_code"]   = true;
  hours["is_day"]         = true;
}

static void parseNextPeriod(WeatherData& d, JsonObjectConst hourly, const char* now) {
  d.nextValid = false;
  if (!now) return;

  JsonArrayConst times = hourly["time"].as<JsonArrayConst>();
  JsonArrayConst temps = hourly["temperature_2m"].as<JsonArrayConst>();
  JsonArrayConst codes = hourly["weather_code"].as<JsonArrayConst>();
  JsonArrayConst daylight = hourly["is_day"].as<JsonArrayConst>();
  bool inNextPeriod = false;
  // ISO local times share the same timezone. Use only the first future
  // stretch with opposite daylight, and report its daytime high or nighttime low.
  for (size_t i = 0; i < times.size(); ++i) {
    const char* hour = times[i].as<const char*>();
    if (!hour || strcmp(hour, now) <= 0 || !daylight[i].is<int>()) continue;
    if ((daylight[i].as<int>() != 0) == d.isDay) {
      if (inNextPeriod) break;
      continue;
    }
    inNextPeriod = true;
    if (!temps[i].is<float>() && !temps[i].is<int>()) continue;
    float temp = temps[i].as<float>();
    if (!d.nextValid || (d.isDay ? temp < d.nextTemp : temp > d.nextTemp)) {
      d.nextTemp = temp;
      d.nextKind = wxKindFromCode(codes[i] | -1);
      d.nextValid = true;
    }
  }
}

static bool parseWeather(WeatherData& d, Stream& stream) {
  JsonDocument filter; weatherFilter(filter);
  JsonDocument doc;
  if (deserializeJson(doc, stream, DeserializationOption::Filter(filter))) return false;

  JsonObjectConst cur = doc["current"].as<JsonObjectConst>();
  if (cur.isNull()) return false;
  if (!cur["temperature_2m"].is<float>() && !cur["temperature_2m"].is<int>()) return false;

  d.tempNow  = cur["temperature_2m"].as<float>();
  d.kind     = wxKindFromCode(cur["weather_code"] | -1);
  d.isDay    = (cur["is_day"] | 1) != 0;
  d.humidity = cur["relative_humidity_2m"].is<int>() || cur["relative_humidity_2m"].is<float>()
                 ? (int)lroundf(cur["relative_humidity_2m"].as<float>()) : -1;

  // The daily arrays are optional: without them the face just omits the hi/lo.
  JsonArrayConst hi = doc["daily"]["temperature_2m_max"].as<JsonArrayConst>();
  JsonArrayConst lo = doc["daily"]["temperature_2m_min"].as<JsonArrayConst>();
  d.tempMax = (!hi.isNull() && hi.size()) ? hi[0].as<float>() : d.tempNow;
  d.tempMin = (!lo.isNull() && lo.size()) ? lo[0].as<float>() : d.tempNow;
  parseNextPeriod(d, doc["hourly"].as<JsonObjectConst>(), cur["time"].as<const char*>());

  d.valid = true;
  d.error = false;
  d.lastOkMs = millis();
  return true;
}

// ---- fetch -----------------------------------------------------------------
static String directUrl(const Settings& s) {
  String u = F("https://api.open-meteo.com/v1/forecast?latitude=");
  u += String(s.clock.lat, 4);
  u += F("&longitude="); u += String(s.clock.lon, 4);
  u += F("&current=temperature_2m,weather_code,is_day,relative_humidity_2m");
  u += F("&daily=temperature_2m_max,temperature_2m_min&forecast_days=1&timezone=auto");
  u += F("&hourly=temperature_2m,weather_code,is_day&forecast_hours=36");
  if (s.weather.unitsF) u += F("&temperature_unit=fahrenheit");
  return u;
}

static String webhookUrl(const Settings& s) {
  String u = s.weather.webhookUrl;
  u += (u.indexOf('?') >= 0) ? '&' : '?';
  u += F("lat="); u += String(s.clock.lat, 4);
  u += F("&lon="); u += String(s.clock.lon, 4);
  if (s.weather.unitsF) u += F("&units=imperial");
  return u;
}

static bool fetchWeather(const Settings& s) {
  const uint16_t rxBytes = 5120;
  String url = s.weather.webhookUrl.length() ? webhookUrl(s) : directUrl(s);
  if (url.length() < 8) return false;
  bool https = url.startsWith("https://");

  g_lastTryMs = millis();
  g_lastCode = 0;

  std::unique_ptr<NetClient> client;
  if (https) {
    if (!tlsHeapReady(rxBytes)) { g_lastStage = "heap"; return false; }
#if defined(SMALLTV_ESP8266)
    // open-meteo is ECDHE-only, so it does NOT get the cheap static-RSA suites
    // (unlike Yahoo/GitHub). P-256 is pinned in BearSslTuning.cpp, and the
    // session cache keeps repeat fetches light. The buffer must hold the whole
    // certificate record because this host does not negotiate MFLN.
    client.reset(platformMakeSecureClient(rxBytes, &g_wxSession, 512, /*cheapCiphers=*/false));
#else
    client.reset(platformMakeSecureClient(rxBytes));
#endif
  } else {
    client.reset(new WiFiClient());
  }

  HTTPClient http;
  http.setTimeout(s.httpTimeout);
  // The raw stream parser needs a body without HTTP chunk framing.
  http.useHTTP10(true);
  http.setReuse(false);
  if (!http.begin(*client, url)) { g_lastStage = "begin"; return false; }
  http.addHeader("Accept", "application/json");
  http.addHeader("Accept-Encoding", "identity");

  int code = http.GET();
  g_lastCode = code;
  if (code != HTTP_CODE_OK) { http.end(); g_lastStage = "http"; return false; }

  WaitingStream body(http.getStream(), s.httpTimeout);
  bool ok = parseWeather(g_wx, body);
  http.end();
  g_lastStage = ok ? "ok" : "parse";
  return ok;
}

// ---------------------------------------------------------------------------
void weatherService(const Settings& s) {
  if (!g_inited) weatherInit(s);
  if (!s.weather.enabled || (s.clock.lat == 0 && s.clock.lon == 0)) return;
  if ((int32_t)(millis() - g_nextPollMs) < 0) return;

  bool ok = fetchWeather(s);
  if (!ok) g_wx.error = true;    // keep the last good reading, flag the error

  // Back off hard on failure: weather is decoration, and a retry storm is what
  // starves the TLS handshake on this chip.
  g_nextPollMs = millis() + (uint32_t)(ok ? s.weather.pollSec : 120) * 1000UL;
}
#endif
