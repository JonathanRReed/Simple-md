// Only the layout sees these blank inline objects. Each object has a real
// advance and no source bytes. The original text and run offsets stay intact.
#pragma once
#include <stdlib.h>
#include <string.h>
typedef struct {
    uint32_t *at;
    unsigned count;
} Edges;

// The reader's start point is just inside the left inset. Its end point
// includes the right inset, matching the code background in dress_row.
static unsigned layout_offset(const Edges *e, unsigned byte, int before) {
    unsigned lo = 0, hi = e->count;
    while (lo < hi) {
        unsigned m = lo + (hi - lo) / 2;
        if (e->at[m] < byte || (!before && e->at[m] == byte)) lo = m + 1;
        else hi = m;
    }
    return byte + 3 * lo;
}
static unsigned source_offset(const Edges *e, unsigned byte) {
    unsigned lo = 0, hi = e->count;
    while (lo < hi) {
        unsigned m = lo + (hi - lo) / 2;
        if (e->at[m] + 3 * m < byte) lo = m + 1;
        else hi = m;
    }
    if (lo && byte < e->at[lo-1] + 3 * lo) return e->at[lo-1];
    return byte - 3 * lo;
}

typedef struct {
    uint8_t *bytes;
    Run *runs;
    Edges edges;
} Padded;
static int add_edges(Padded *p, const uint8_t *src, uint64_t n, const Run *runs, uint64_t count) {
    unsigned extra = 0, start = 0;
    for (unsigned i = 0; i < count; ++i) {
        if (runs[i].to < start || runs[i].to > n) return 0;
        if (runs[i].to > start) extra += (runs[i].lead > 0) + (runs[i].trail > 0);
        start = runs[i].to;
    }
    if (!extra) return 1;
    p->bytes = (uint8_t *)malloc(n + 3ULL * extra);
    p->runs = (Run *)calloc(count + extra, sizeof(Run));
    p->edges.at = (uint32_t *)malloc(extra * sizeof(uint32_t));
    if (!p->bytes || !p->runs || !p->edges.at) {
        free(p->bytes); free(p->runs); free(p->edges.at);
        return 0;
    }
    start = 0;
    for (unsigned i = 0; i < count; ++i) {
        const Run r = runs[i];
        for (unsigned side = 0; side < 2; ++side) {
            unsigned at = side ? r.to : start;
            unsigned offset = at + 3 * p->edges.count;
            unsigned k = i + p->edges.count + side;
            float width = side ? r.trail : r.lead;
            if (r.to > start && width > 0) {
                memcpy(p->bytes + offset, "\xef\xbf\xbc", 3);
                p->edges.at[p->edges.count++] = at;
                Run *box = &p->runs[k++];
                box->to = offset += 3;
                box->font = r.font;
                box->rgba = r.rgba;
                box->box_w = width;
                if (side) box->trail = width;
                else box->lead = width;
            }
            if (!side) {
                memcpy(p->bytes + offset, src + start, r.to - start);
                p->runs[k] = r;
                p->runs[k].to = offset + r.to - start;
                p->runs[k].lead = p->runs[k].trail = 0;
            }
        }
        start = r.to;
    }
    memcpy(p->bytes + start + 3 * extra, src + start, n - start);
    return 1;
}
