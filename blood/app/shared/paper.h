#pragma once
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#define PAPER_MARGIN 43.2f
static inline float band_origin(float y, float top, float scale) {
    return PAPER_MARGIN + y - top * scale;
}
static inline bool paper_size(float w, float h) {
    return w>0 && h>0 && w<=1000 && h<=1400;
}
