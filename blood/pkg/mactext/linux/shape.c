#include <stdint.h>
typedef struct {
    uint32_t to, font, rgba;
    float shift, track, lead, trail, box_w, box_up, box_down;
} Run;
typedef struct {
    uint32_t from, to, flags;
    float x, width, up, down;
} Line;
typedef struct {
    uint32_t id;
    float up, down, zero, x_height;
} Font;
typedef struct {
    uint32_t font, glyph, rgba;
    float x, y;
} Glyph;
// The layout owns both shaping and drawing. Keep Pango byte offsets all
// the way through selection, including each visual piece of a bidi range.
#include <pango/pangocairo.h>
#include <pango/pangofc-font.h>
#include <unicode/ubrk.h>
#include <math.h>

#include "../edges.h"

#define U PANGO_SCALE
#define PX(x) ((x) / (float)U)
typedef struct {
    PangoFontDescription *desc;
    PangoFont *face;
    Font metrics;
    unsigned flags;
} Face;
static Face faces[1024];
static unsigned used = 1;
static PangoContext *context;

uint32_t smt_font(const uint8_t *name, uint64_t len, float size, uint32_t weight, uint32_t flags, Font *out) {
    if (!context) {
        context = pango_font_map_create_context(pango_cairo_font_map_get_default());
        pango_context_set_round_glyph_positions(context, FALSE);
        cairo_font_options_t *options = cairo_font_options_create();
        cairo_font_options_set_hint_metrics(options, CAIRO_HINT_METRICS_OFF);
        pango_cairo_context_set_font_options(context, options);
        cairo_font_options_destroy(options);
    }
    char *raw = g_strndup((const char *)name, len);
    const char *family = raw;
    if (!strcmp(raw, "mono") || !strcmp(raw, "ui-monospace"))
        family = "DejaVu Sans Mono";
    else if (!strcmp(raw, "sans") || !strcmp(raw, "system-ui") || !strcmp(raw, "sans-serif"))
        family = "Inter, Noto Sans";
    else if (!strcmp(raw, "math"))
        family = "DejaVu Math TeX Gyre";
    else if (!strcmp(raw, "serif") || !strcmp(raw, "ui-serif") || !strcmp(raw, "New York") ||
             !strcmp(raw, "Charter") || !strcmp(raw, "Georgia"))
        family = "Noto Serif";
    PangoFontDescription *d = pango_font_description_new();
    // A Mac family in a shared profile may be absent here. Code must
    // still have fixed advances when the requested face cannot be found.
    g_autofree char *fallback = (flags & 4) ? g_strconcat(family, ", DejaVu Sans Mono", NULL) : NULL;
    pango_font_description_set_family(d, fallback ? fallback : family);
    g_free(raw);
    pango_font_description_set_absolute_size(d, size * U);
    pango_font_description_set_weight(d, weight);
    if (flags & 1) pango_font_description_set_style(d, PANGO_STYLE_ITALIC);
    for (unsigned i = 1; i < used; i++)
        if (flags == faces[i].flags && pango_font_description_equal(d, faces[i].desc)) {
            pango_font_description_free(d);
            *out = faces[i].metrics;
            return i;
        }
    PangoFont *f = pango_context_load_font(context, d);
    if (!f || used == G_N_ELEMENTS(faces)) {
        pango_font_description_free(d);
        if (f) g_object_unref(f);
        *out = faces[1].metrics;
        return out->id;
    }
    unsigned id = used++;
    PangoFontMetrics *m = pango_font_get_metrics(f, NULL);
    hb_font_t *hb = pango_font_get_hb_font(f);
    hb_codepoint_t zero, x;
    hb_glyph_extents_t box;
    float advance =
        hb_font_get_nominal_glyph(hb, '0', &zero) ? PX(hb_font_get_glyph_h_advance(hb, zero)) : size * .6;
    float ex = hb_font_get_nominal_glyph(hb, 'x', &x) && hb_font_get_glyph_extents(hb, x, &box) ? PX(box.y_bearing)
                                                                                                : size * .5;
    *out = (Font){id, PX(pango_font_metrics_get_ascent(m)), PX(pango_font_metrics_get_descent(m)), advance, ex};
    faces[id] = (Face){d, f, *out, flags};
    pango_font_metrics_unref(m);
    return id;
}

typedef struct {
    PangoLayout *layout;
    Edges edges;
    Line *lines;
    unsigned count;
    Glyph *glyphs;
    unsigned ng;
} Text;
static GHashTable *texts;
static uint32_t serial;
static Text *lookup(unsigned id) { return texts ? g_hash_table_lookup(texts, GUINT_TO_POINTER(id)) : NULL; }
static uint32_t keep(Text *t) {
    if (!texts) texts = g_hash_table_new(NULL, NULL);
    do {
        serial++;
    } while (!serial || lookup(serial));
    g_hash_table_insert(texts, GUINT_TO_POINTER(serial), t);
    return serial;
}
void smt_drop(unsigned id) {
    Text *t = lookup(id);
    if (!t) return;
    g_hash_table_remove(texts, GUINT_TO_POINTER(id));
    if (t->layout) g_object_unref(t->layout);
    free(t->edges.at);
    g_free(t->glyphs);
    g_free(t->lines);
    g_free(t);
}
uint64_t smt_live(void) { return texts ? g_hash_table_size(texts) : 0; }
static void attr(PangoAttrList *a, PangoAttribute *v, unsigned from, unsigned to) {
    v->start_index = from;
    v->end_index = to;
    pango_attr_list_insert(a, v);
}
static void balance(PangoLayout *p, float width) {
    int count = pango_layout_get_line_count(p);
    if (count < 2 || count > 6) return;
    float lo = 1;
    while (width - lo > .5f) {
        float mid = (lo + width) / 2;
        pango_layout_set_width(p, mid * U);
        if (pango_layout_get_line_count(p) > count)
            lo = mid;
        else
            width = mid;
    }
    pango_layout_set_width(p, width * U);
}

uint64_t smt_shape(const uint8_t *s, uint64_t len, const Run *runs, uint64_t nr, float width, float tab,
                   uint32_t how, Line *out, uint64_t cap) {
    if (!len || !nr || len > (1 << 26) || !context) return 0;
    Padded pad = {0};
    if (!add_edges(&pad, s, len, runs, nr)) return 0;
    if (pad.bytes) {
        s = pad.bytes; runs = pad.runs;
        nr += pad.edges.count; len += pad.edges.count * 3;
    }
    PangoLayout *p = pango_layout_new(context);
    pango_layout_set_text(p, (const char *)s, len);
    pango_layout_set_wrap(p, PANGO_WRAP_WORD_CHAR);
    pango_layout_set_width(p, (how & 2) ? -1 : CLAMP(width, 1, 1000000) * U);
    if (tab > 0) {
        PangoTabArray *tabs = pango_tab_array_new(2, FALSE);
        pango_tab_array_set_tab(tabs, 0, PANGO_TAB_LEFT, tab * U);
        pango_tab_array_set_tab(tabs, 1, PANGO_TAB_LEFT, tab * 2 * U);
        pango_layout_set_tabs(p, tabs);
        pango_tab_array_free(tabs);
    }
    PangoAttrList *a = pango_attr_list_new();
    unsigned from = 0;
    for (unsigned i = 0; i < nr; i++) {
        Run r = runs[i];
        if (r.to <= from || r.to > len) continue;
        Face f = faces[r.font && r.font < used ? r.font : 1];
        attr(a, pango_attr_font_desc_new(f.desc), from, r.to);
        attr(a,
             pango_attr_foreground_new((r.rgba >> 24) * 257, ((r.rgba >> 16) & 255) * 257,
                                       ((r.rgba >> 8) & 255) * 257),
             from, r.to);
        attr(a, pango_attr_foreground_alpha_new((r.rgba & 255) * 257), from, r.to);
        if (r.shift) attr(a, pango_attr_rise_new(r.shift * U), from, r.to);
        if (r.track) attr(a, pango_attr_letter_spacing_new(r.track * U), from, r.to);
        if (f.flags & 6)
            attr(a, pango_attr_font_features_new(f.flags & 4 ? "liga=0,clig=0,calt=0" : "tnum=1"), from, r.to);
        if (r.box_w > 0) {
            PangoRectangle box = {0, -r.box_up * U, r.box_w * U, (r.box_up + r.box_down) * U};
            attr(a, pango_attr_shape_new(&box, &box), from, r.to);
        }
        // Keep each blank with its neighboring grapheme during wrapping.
        if (r.lead || r.trail) {
            const char *base = (const char *)s;
            unsigned begin = r.trail && from ? g_utf8_prev_char(base + from) - base : from;
            unsigned end = r.lead && r.to < len ? g_utf8_next_char(base + r.to) - base : r.to;
            attr(a, pango_attr_allow_breaks_new(FALSE), begin, end);
        }
        if (pad.bytes && (f.flags & 4)) attr(a, pango_attr_insert_hyphens_new(FALSE), from, r.to);
        from = r.to;
    }
    pango_layout_set_attributes(p, a);
    pango_attr_list_unref(a);
    if ((how & 3) == 1) balance(p, width);
    Text *t = g_new0(Text, 1);
    t->layout = p;
    t->edges = pad.edges;
    t->count = pango_layout_get_line_count(p);
    if (t->count > 1 && s[len - 1] == '\n') t->count--;
    t->lines = g_new0(Line, t->count);
    unsigned i = 0, j = 0;
    for (GSList *it = pango_layout_get_lines_readonly(p); it && i < t->count; it = it->next, i++) {
        PangoLayoutLine *l = it->data;
        Line *v = t->lines + i;
        v->from = l->start_index;
        v->to = it->next ? (unsigned)((PangoLayoutLine *)it->next->data)->start_index : len;
        v->flags = l->resolved_dir == PANGO_DIRECTION_RTL;
        PangoRectangle rect;
        pango_layout_line_get_extents(l, NULL, &rect);
        v->width = PX(rect.width);
        while (j < nr && runs[j].to <= v->from) j++;
        for (unsigned k = j; k < nr; k++) {
            v->up = MAX(v->up, runs[k].box_up);
            v->down = MAX(v->down, runs[k].box_down);
            if (runs[k].to >= v->to) break;
        }
        v->from = source_offset(&t->edges, v->from);
        v->to = source_offset(&t->edges, v->to);
        if (i < cap) out[i] = *v;
    }
    free(pad.bytes); free(pad.runs);
    return ((uint64_t)keep(t) << 32) | t->count;
}
uint64_t smt_lines(unsigned id, Line *out, uint64_t cap) {
    Text *t = lookup(id);
    if (!t || !t->lines) return 0;
    memcpy(out, t->lines, MIN(cap, t->count) * sizeof(Line));
    return t->count;
}
static PangoLayoutLine *line_at(unsigned id, unsigned i) {
    Text *t = lookup(id);
    return t && i < t->count && t->layout ? pango_layout_get_line_readonly(t->layout, i) : NULL;
}
float smt_caret(unsigned id, unsigned i, unsigned byte) {
    PangoLayoutLine *l = line_at(id, i);
    if (!l) return 0;
    int x;
    // At a line boundary Pango otherwise returns the right edge even
    // for a right-to-left paragraph. Ask for the last cluster's trailing edge.
    byte = layout_offset(&lookup(id)->edges, byte, 0);
    int at = CLAMP((int)byte, l->start_index, l->start_index + l->length);
    bool end = l->length && at == l->start_index + l->length;
    if (end) {
        const char *text = pango_layout_get_text(l->layout);
        at = g_utf8_prev_char(text + at) - text;
    }
    pango_layout_line_index_to_x(l, at, end, &x);
    return PX(x);
}
unsigned smt_at(unsigned id, unsigned i, float x) {
    PangoLayoutLine *l = line_at(id, i);
    if (!l) return 0;
    int byte, trail;
    pango_layout_line_x_to_index(l, x * U, &byte, &trail);
    const char *s = pango_layout_get_text(l->layout);
    Text *t = lookup(id);
    // Pango clamps the last hit of a soft wrap to the preceding caret.
    // Preserve the trailing half of the last cell on this visual row.
    if (t->edges.count && !trail && i+1<t->count && byte<l->start_index+l->length &&
        g_utf8_next_char(s+byte)==s+l->start_index+l->length && s[byte]!='\n' && s[byte]!='\r') {
        int left, right;
        pango_layout_line_index_to_x(l, byte, FALSE, &left);
        pango_layout_line_index_to_x(l, byte, TRUE, &right);
        if (fabsf(x-PX(right)) < fabsf(x-PX(left))) trail=1;
    }
    unsigned pos = g_utf8_offset_to_pointer(s + byte, trail) - s;
    unsigned res = source_offset(&t->edges, pos);
    // Keep hits before an inline-code inset snapped to the nearest real caret.
    if (t->edges.count && res > t->lines[i].from) {
        unsigned before = layout_offset(&t->edges, res, 1);
        unsigned after = layout_offset(&t->edges, res, 0);
        if (before < after && before > (unsigned)l->start_index && before < (unsigned)(l->start_index + l->length)) {
            int n_attrs = 0;
            const PangoLogAttr *attrs = pango_layout_get_log_attrs_readonly(l->layout, &n_attrs);
            int start_ch = g_utf8_pointer_to_offset(s, s + l->start_index);
            int ch = g_utf8_pointer_to_offset(s, s + before) - 1;
            while (ch > start_ch && ch < n_attrs && !attrs[ch].is_cursor_position) ch--;
            unsigned prev = source_offset(&t->edges, g_utf8_offset_to_pointer(s, ch) - s);
            if (prev < res && fabsf(x - smt_caret(id, i, prev)) < fabsf(x - smt_caret(id, i, res)))
                return prev;
        }
    }
    return res;
}
uint64_t smt_spans(unsigned id, unsigned i, unsigned from, unsigned to, float *out, uint64_t cap) {
    PangoLayoutLine *l = line_at(id, i);
    if (!l) return 0;
    const Edges *edges = &lookup(id)->edges;
    from = layout_offset(edges, from, 0);
    to = layout_offset(edges, to, 0);
    int a = MAX((int)from, l->start_index), b = MIN((int)to, l->start_index + l->length);
    if (a >= b) return 0;
    int *ranges, n;
    pango_layout_line_get_x_ranges(l, a, b, &ranges, &n);
    PangoRectangle rect;
    pango_layout_line_get_extents(l, NULL, &rect);
    int offset = l->resolved_dir == PANGO_DIRECTION_RTL && pango_layout_get_width(l->layout) > 0
                     ? pango_layout_get_width(l->layout) - rect.width
                     : 0;
    unsigned count = 0;
    for (int k = 0; k < n && count + 2 <= cap; k++) {
        float left = PX(ranges[k * 2] - offset), right = PX(ranges[k * 2 + 1] - offset);
        if (count && fabsf(out[count - 1] - left) < .1f)
            out[count - 1] = right;
        else {
            out[count++] = left;
            out[count++] = right;
        }
    }
    g_free(ranges);
    return count;
}
uint64_t smt_crossings(unsigned id, unsigned i, unsigned from, unsigned to, float top, float bottom, float *out,
                       uint64_t cap) {
    PangoLayoutLine *l = line_at(id, i);
    if (!l) return 0;
    const Edges *edges = &lookup(id)->edges;
    from = layout_offset(edges, from, 0);
    to = layout_offset(edges, to, 0);
    unsigned n = 0;
    int x = 0;
    for (GSList *it = l->runs; it; it = it->next) {
        PangoGlyphItem *r = it->data;
        for (int j = 0; j < r->glyphs->num_glyphs; j++) {
            unsigned byte = r->item->offset + r->glyphs->log_clusters[j];
            PangoGlyphInfo g = r->glyphs->glyphs[j];
            if (byte >= from && byte < to && n + 2 <= cap) {
                PangoRectangle box;
                pango_font_get_glyph_extents(r->item->analysis.font, g.glyph, &box, NULL);
                float y = PX(box.y + g.geometry.y_offset - r->y_offset);
                if (y <= bottom && y + PX(box.height) >= top) {
                    out[n++] = PX(x + g.geometry.x_offset + box.x);
                    out[n] = out[n - 1] + PX(box.width);
                    n++;
                }
            }
            x += g.geometry.width;
        }
    }
    return n;
}
unsigned smt_glyphs(const Glyph *list, uint64_t count) {
    if (!count) return 0;
    Text *t = g_new0(Text, 1);
    t->glyphs = g_memdup2(list, count * sizeof(Glyph));
    t->ng = count;
    return keep(t);
}
unsigned smt_math(float size) {
    Font f;
    return smt_font((const uint8_t *)"math", 4, size, 400, 0, &f);
}
uint64_t smt_font_file(unsigned font, uint8_t *out, uint64_t cap) {
    if (!font || font >= used) return 0;
    FcChar8 *file;
    if (FcPatternGetString(pango_fc_font_get_pattern(PANGO_FC_FONT(faces[font].face)), FC_FILE, 0, &file) !=
        FcResultMatch)
        return 0;
    GMappedFile *m = g_mapped_file_new((char *)file, FALSE, NULL);
    if (!m) return 0;
    size_t n = g_mapped_file_get_length(m);
    if (cap >= n) memcpy(out, g_mapped_file_get_contents(m), n);
    g_mapped_file_unref(m);
    return n;
}
uint64_t smt_glyph_boxes(unsigned font, unsigned from, unsigned count, float *out, uint64_t cap) {
    if (!font || font >= used || cap < 4ULL * count) return 0;
    hb_font_t *hb = pango_font_get_hb_font(faces[font].face);
    int x, y;
    hb_font_get_scale(hb, &x, &y);
    for (unsigned i = 0; i < count; i++, out += 4) {
        hb_glyph_extents_t b = {0};
        hb_font_get_glyph_extents(hb, from + i, &b);
        out[0] = (float)b.x_bearing / x;
        out[1] = (float)(b.y_bearing + b.height) / y;
        out[2] = (float)(b.x_bearing + b.width) / x;
        out[3] = (float)b.y_bearing / y;
    }
    return count;
}
uint64_t smt_word(const uint8_t *s, uint64_t len, unsigned at) {
    if (!len) return 0;
    UErrorCode err = U_ZERO_ERROR;
    UText *t = utext_openUTF8(NULL, (const char *)s, len, &err);
    UBreakIterator *it = ubrk_open(UBRK_WORD, NULL, NULL, 0, &err);
    ubrk_setUText(it, t, &err);
    int end = ubrk_following(it, MIN(at, len - 1));
    int start = ubrk_previous(it);
    ubrk_close(it);
    utext_close(t);
    return U_SUCCESS(err) && start >= 0 && end >= 0 ? ((uint64_t)start << 32) | end : 0;
}
void smt_connect(void) {}
// As shapes, a PDF shows the text without offering it to copy.
static void paint(cairo_t *cr, unsigned id, unsigned line, double x, double y, gboolean shapes) {
    Text *t = lookup(id);
    if (!t) return;
    PangoLayoutLine *l = line_at(id, line);
    if (l) {
        cairo_move_to(cr, x, y);
        if (shapes) {
            pango_cairo_layout_line_path(cr, l);
            cairo_fill(cr);
        } else
            pango_cairo_show_layout_line(cr, l);
    }
    for (unsigned j = 0; j < t->ng; j++) {
        Glyph g = t->glyphs[j];
        if (!g.font || g.font >= used) continue;
        cairo_set_source_rgba(cr, (g.rgba >> 24) / 255., ((g.rgba >> 16) & 255) / 255.,
                              ((g.rgba >> 8) & 255) / 255., (g.rgba & 255) / 255.);
        cairo_set_scaled_font(cr, pango_cairo_font_get_scaled_font(PANGO_CAIRO_FONT(faces[g.font].face)));
        cairo_glyph_t glyph = {g.glyph, x + g.x, y - g.y};
        // Keep the math pen fixed and reflect just its outline.
        if (faces[g.font].flags & 8) {
            cairo_save(cr);
            cairo_matrix_t matrix;
            cairo_get_font_matrix(cr, &matrix);
            cairo_matrix_scale(&matrix, -1, 1);
            cairo_set_font_matrix(cr, &matrix);
        }
        if (shapes) {
            cairo_glyph_path(cr, &glyph, 1);
            cairo_fill(cr);
        } else
            cairo_show_glyphs(cr, &glyph, 1);
        if (faces[g.font].flags & 8) cairo_restore(cr);
    }
}
void smt_draw(cairo_t *cr, unsigned id, unsigned line, double x, double y) { paint(cr, id, line, x, y, FALSE); }
void smt_outline(cairo_t *cr, unsigned id, unsigned line, double x, double y) { paint(cr, id, line, x, y, TRUE); }
#include "picture.inc"

int smt_open_picture(const uint8_t *path, size_t n, float *size, size_t *bytes) { return picture(path, n, size, bytes); }
