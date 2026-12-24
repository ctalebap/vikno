// The stand-in core of the fuzz target plus the clock the drawing code reads.
#pragma once
#include_next <Arduino.h>
#include "progmem.h"
#ifndef strcpy_P
#define strcpy_P strcpy
#endif
#ifndef pgm_read_word
#define pgm_read_word(p) (*(p))
#endif
uint32_t millis();
