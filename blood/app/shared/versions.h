// Two versions of a note next to each other, for the three comparison sheets.
// Lines without a difference stand level while the person scrolls either side.
#pragma once
#include <stddef.h>
#include <stdint.h>

enum { VERSIONS_IDENTICAL = 1, VERSIONS_ENDINGS = 2, VERSIONS_KEEP = 4 };

static const char *versions_title(uint32_t flags) {
    if (flags & VERSIONS_IDENTICAL) return "The two versions are identical";
    if (flags & VERSIONS_ENDINGS) return "Only the line endings differ";
    return "The file changed on disk while you were editing.";
}

// `from` and `to` hold the top and bottom of each difference on the side that moved and on the other.
// Between two places the other side moves in proportion. Both reach their ends together.
static double versions_follow(double y, const double *from, const double *to, size_t n, double from_end, double to_end) {
    if (y <= 0) return 0;
    if (y >= from_end || to_end <= 0) return to_end < 0 ? 0 : to_end;
    double a = 0, b = 0;
    for (size_t i = 0; i < n; i++) {
        double c = from[i] > a ? from[i] : a, d = to[i] > b ? to[i] : b, part = 1;
        if (c > from_end) part = (from_end - a) / (c - a);
        if (d > to_end && (to_end - b) / (d - b) < part) part = (to_end - b) / (d - b);
        c = a + part * (c - a);
        d = b + part * (d - b);
        if (y <= c) return c > a ? b + (y - a) / (c - a) * (d - b) : d;
        a = c;
        b = d;
        if (part < 1) break;
    }
    return from_end > a ? b + (y - a) / (from_end - a) * (to_end - b) : to_end;
}
