// DashMode.h — the "Everything" screen (see Mode.h).
//
// One static face carrying the whole device: clock + weather header, then the
// meters of up to three AI accounts stacked below. It owns no data of its own — it reads
// the same UsageClient / CodexClient / WeatherClient globals the dedicated
// screens use, so whichever transport is feeding them also feeds this.
#pragma once
#include "Mode.h"
#include "config.h"

class DashMode : public DisplayMode {
 public:
  const char* id() const override { return "all"; }
  uint8_t modeConst() const override { return MODE_ALL; }

  void begin(const Settings& s) override;
  void service(const Settings& s) override;
  void invalidate(const Settings& s) override;
  void wake(const Settings& s) override { needRender_ = true; }

 private:
  int32_t lastMinute_ = -1;
  uint32_t lastDrawMs_ = 0;
  int lastIcon_ = -1;
  int accounts_ = -1;
  bool needRender_ = true;
};

extern DashMode g_dashMode;

// How long a reading counts as recent: two missed readings. The poll interval
// applies only to a helper address; the tray app sends one every minute.
inline uint32_t meterFreshMs(const String& url, uint16_t pollSec) {
  return (url.length() >= 8 ? pollSec : 60) * 2000UL + USAGE_STALE_GRACE_MS;
}

bool dashboardPlanApply(const String& body);
const char* dashboardPlan();
