// The stand-in core of the fuzz target plus the clock the drawing code reads.
#pragma once
#include_next <Arduino.h>
uint32_t millis();
