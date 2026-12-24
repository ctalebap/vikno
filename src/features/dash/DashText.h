// DashText.h - the screen's text in English or Ukrainian (settings: clock.lang).
//
// The built-in 6x8 font has no Cyrillic. The Ukrainian letters are here, in the
// same 5x7 style. Both languages of a text stand side by side where it is drawn,
// as TR("English", "Ukrainian"), and stay in flash.
#pragma once
#include <Arduino.h>
#include <time.h>
#include "config.h"

#if DASHBOARD_ONLY
class Arduino_GFX;

void dashSetLanguage(const char* code);
bool dashUkrainian();

// Copies the text into a buffer that the next call uses again.
const char* dashText(PGM_P text);
#define TR_P(en, uk) (dashUkrainian() ? PSTR(uk) : PSTR(en))
#define TR(en, uk)   dashText(TR_P(en, uk))

// "2d23h" in the language of the screen, one letter for each unit.
void dashUnits(const char* text, char* out, size_t cap);
// "Wed 23 Dec"
void dashDate(const tm& now, char* out, size_t cap);

size_t dashLength(const char* text);   // characters, not bytes
// Draws UTF-8 text and blanks up to `width` characters. With bg == color the
// background stays.
void dashDraw(Arduino_GFX& g, int x, int y, int scaleX, int scaleY, uint16_t color,
              uint16_t bg, const char* text, size_t width = 0);
#else
#define TR_P(en, uk) PSTR(en)
#define TR(en, uk)   en
#endif
