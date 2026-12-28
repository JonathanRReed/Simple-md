#pragma once
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
static inline float picture_scale(float w, float h, float pw, float ph, bool vector_image) {
    float scale = fminf(2048, ceilf(2*fmaxf(w,h))) / fmaxf(pw,ph);
    return vector_image ? scale : fminf(1, scale);
}
static uint64_t unique_bytes, encoded_bytes;
static bool exceeded;
static void reset_images(void) { unique_bytes = encoded_bytes = 0; exceeded = false; }
static bool charge_image(uint64_t bytes, bool encoded) {
    uint64_t *total = encoded ? &encoded_bytes : &unique_bytes;
    uint64_t limit = encoded ? 128u<<20 : 64u<<20;
    if (bytes > limit-*total) exceeded = true;
    else *total += bytes;
    return !exceeded;
}
