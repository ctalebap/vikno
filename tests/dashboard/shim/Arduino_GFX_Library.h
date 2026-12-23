// A recording stand-in for the display: it keeps the picture and, for one
// redraw, every colour each pixel took on the way.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <vector>

using std::min;
#ifndef PI
#define PI 3.14159265358979
#endif

class Arduino_GFX {
 public:
  static const int W = 240, H = 240;
  uint16_t pixel[W * H];
  std::vector<std::vector<uint16_t> > path;
  int outside = 0;

  Arduino_GFX() : path(W * H) { memset(pixel, 0, sizeof pixel); }
  void startRecording() { for (auto& p : path) p.clear(); }
  // Pixels that showed a colour other than the one they ended on.
  int flashes() const {
    int n = 0;
    for (int i = 0; i < W * H; ++i)
      for (uint16_t c : path[i]) if (c != pixel[i]) { ++n; break; }
    return n;
  }

  void set(int x, int y, uint16_t c) {
    if (x < 0 || y < 0 || x >= W || y >= H) { ++outside; return; }
    path[y * W + x].push_back(c);
    pixel[y * W + x] = c;
  }
  void fillRect(int x, int y, int w, int h, uint16_t c) {
    for (int j = 0; j < h; ++j) for (int i = 0; i < w; ++i) set(x + i, y + j, c);
  }
  void fillScreen(uint16_t c) { fillRect(0, 0, W, H, c); }
  void drawFastHLine(int x, int y, int w, uint16_t c) { fillRect(x, y, w, 1, c); }
  void drawFastVLine(int x, int y, int h, uint16_t c) { fillRect(x, y, 1, h, c); }
  void drawLine(int x0, int y0, int x1, int y1, uint16_t c) {
    int n = std::max(abs(x1 - x0), abs(y1 - y0));
    for (int i = 0; i <= n; ++i)
      set(x0 + (n ? (int)lround((x1 - x0) * double(i) / n) : 0), y0 + (n ? (int)lround((y1 - y0) * double(i) / n) : 0), c);
  }
  void fillCircle(int x, int y, int r, uint16_t c) {
    for (int j = -r; j <= r; ++j) for (int i = -r; i <= r; ++i) if (i * i + j * j <= r * r + r) set(x + i, y + j, c);
  }
  void drawCircle(int x, int y, int r, uint16_t c) {
    for (int j = -r; j <= r; ++j) for (int i = -r; i <= r; ++i) {
      int d = i * i + j * j;
      if (d <= r * r + r && d > r * r - r) set(x + i, y + j, c);
    }
  }
  void fillTriangle(int x0, int y0, int x1, int y1, int x2, int y2, uint16_t c) {
    auto side = [](int ax, int ay, int bx, int by, int px, int py) { return (bx - ax) * (py - ay) - (by - ay) * (px - ax); };
    for (int y = min(y0, min(y1, y2)); y <= std::max(y0, std::max(y1, y2)); ++y)
      for (int x = min(x0, min(x1, x2)); x <= std::max(x0, std::max(x1, x2)); ++x) {
        int a = side(x0, y0, x1, y1, x, y), b = side(x1, y1, x2, y2, x, y), d = side(x2, y2, x0, y0, x, y);
        if ((a >= 0 && b >= 0 && d >= 0) || (a <= 0 && b <= 0 && d <= 0)) set(x, y, c);
      }
  }

  // Like the library's built-in font: 6 x 8 cells, each pixel written once. The
  // shapes are made up; only a space is blank.
  void setTextSize(int x, int y) { sx_ = x; sy_ = y; }
  void setTextColor(uint16_t c, uint16_t bg) { color_ = c; back_ = bg; }
  void setTextBound(int, int y, int, int h) { bottom_ = y + h; }
  void setCursor(int x, int y) { x_ = x; y_ = y; }
  void write(char ch) {
    uint32_t bits = ch == ' ' ? 0 : (uint32_t)(unsigned char)ch * 2654435761u | 1;
    for (int row = 0; row < 8; ++row) for (int col = 0; col < 6; ++col) {
      if (y_ + (row + 1) * sy_ > bottom_) continue;
      bool ink = row < 7 && col < 5 && (bits >> ((row * 5 + col) % 32) & 1);
      fillRect(x_ + col * sx_, y_ + row * sy_, sx_, sy_, ink ? color_ : back_);
    }
    x_ += 6 * sx_;
  }

 private:
  int sx_ = 1, sy_ = 1, x_ = 0, y_ = 0, bottom_ = H;
  uint16_t color_ = 0, back_ = 0;
};
