// cc app/proof/linux_pattern.c $(pkg-config --cflags --libs glib-2.0 icu-i18n) -o build/linux-pattern
// A stalled machine must not refuse a pattern. A pattern that works too long still stops.
#define _GNU_SOURCE
#include <glib.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "../linux/find.inc"

int main(void) {
    uint32_t out[8];
    const uint8_t keep[] = "Keep";
    if (!sm_pattern((const uint8_t *)"K", 1, 1, 150000000)) return 1;
    usleep(200000);
    uint32_t n = sm_pattern_ranges(keep, 4, out, 8);
    if (n != 2 || out[0] != 0 || out[1] != 1) {
        printf("a stall of 0.2 s refused the pattern: %u\n", n);
        return 2;
    }
    char slow[41];
    memset(slow, 'a', 40);
    slow[40] = '!';
    gint64 start = g_get_monotonic_time();
    if (!sm_pattern((const uint8_t *)"(a+)+$", 6, 1, 150000000)) return 3;
    n = sm_pattern_ranges((const uint8_t *)slow, 41, out, 8);
    double took = (g_get_monotonic_time() - start) / 1e6;
    if (n != UINT32_MAX - 1 || took > 2) {
        printf("an endless pattern gave %u after %.2f s\n", n, took);
        return 4;
    }
    printf("Linux pattern time passed, endless pattern stopped after %.2f s\n", took);
    return 0;
}
