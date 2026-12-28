// Build on Linux with pkg-config's pangocairo, pangoft2, gdk-pixbuf-2.0 and icu-i18n.
#include <stdio.h>
#include <assert.h>
#include "../pkg/mactext/linux/shape.c"

int main(void) {
    Font font;
    assert(smt_font((uint8_t *)"sans", 4, 18, 400, 0, &font));
    assert(font.up > 0 && font.down > 0 && font.zero > 0 && font.x_height > 0);
    const char mixed[] = "ax אבג 12\n東京\tend";
    Run r = {.font = font.id, .to = sizeof mixed - 1, .rgba = 255};
    Line l[8];
    uint64_t key = smt_shape((uint8_t *)mixed, r.to, &r, 1, 400, 80, 0, l, 8);
    unsigned id = key >> 32;
    assert((uint32_t)key == 2 && l[1].from == l[0].to && l[1].to == r.to);
    float x = smt_caret(id, 0, 1);
    assert(x > 0 && smt_at(id, 0, x) == 1);
    assert(smt_caret(id, 0, 5) > smt_caret(id, 0, 7));
    float spans[16];
    assert(smt_spans(id, 0, 0, 5, spans, 16) == 4 && spans[1] < spans[2]);
    assert(fabs(smt_caret(id, 1, r.to - 3) - 80) < .02);
    assert(pango_layout_get_unknown_glyphs_count(lookup(id)->layout) == 0);
    smt_drop(id);
    r.to = 6;
    key = smt_shape((uint8_t *)"אבג", 6, &r, 1, 400, 0, 0, l, 8);
    id = key >> 32;
    assert(l[0].flags && smt_spans(id, 0, 0, 6, spans, 16) == 2);
    assert(fabsf(spans[0]) < .02 && fabsf(spans[1] - l[0].width) < .02);
    assert(fabsf(smt_caret(id, 0, 6)) < .02);
    assert(smt_at(id, 0, l[0].width) == 0);
    smt_drop(id);
    r.to = 4;
    key = smt_shape((uint8_t *)"gggg", 4, &r, 1, 400, 0, 0, l, 8);
    assert(smt_crossings(key >> 32, 0, 0, 4, 1, 2, spans, 16) == 8);
    smt_drop(key >> 32);
    assert(smt_word((uint8_t *)"one two", 7, 5) == ((4ULL << 32) | 7));
    r.to = 8;
    key = smt_shape((uint8_t *)"one two!", 8, &r, 1, 48, 0, 1, l, 8);
    assert((uint32_t)key >= 2);
    smt_drop(key >> 32);
    id = smt_math(24);
    assert(id && smt_font_file(id, NULL, 0) > 10000);
    float boxes[4];
    assert(smt_glyph_boxes(id, 36, 1, boxes, 4) == 1 && boxes[2] > boxes[0]);
    assert(!smt_live());
    puts("Linux shape, wrap, hit, bidi selection, fallback, tabs and math passed");
}
