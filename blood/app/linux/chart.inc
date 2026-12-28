#include <pango/pangocairo.h>
#include <math.h>

struct Ink {
    uint32_t kind, rgba;
    float x, y, w, h, a, b, line, dash;
    uint32_t start, count;
};
static PangoLayout *label(cairo_t *cr, float size, unsigned weight, int italic) {
    PangoLayout *p = pango_cairo_create_layout(cr);
    PangoFontDescription *d = pango_font_description_new();
    pango_font_description_set_family(d, "Noto Serif");
    pango_font_description_set_absolute_size(d, size * PANGO_SCALE);
    pango_font_description_set_weight(d, weight);
    if (italic) pango_font_description_set_style(d, PANGO_STYLE_ITALIC);
    pango_layout_set_font_description(p, d);
    pango_font_description_free(d);
    return p;
}
void sm_advances(const uint8_t *text, size_t n, float *out, size_t cap) {
    cairo_surface_t *s = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, 1, 1);
    cairo_t *cr = cairo_create(s);
    PangoLayout *p = label(cr, 100, 400, 0);
    for (const char *c = (char *)text; c < (char *)text + n && cap; c = g_utf8_next_char(c), cap--) {
        pango_layout_set_text(p, c, g_utf8_next_char(c) - c);
        int w;
        pango_layout_get_pixel_size(p, &w, NULL);
        *out++ = w / 100.f;
    }
    g_object_unref(p);
    cairo_destroy(cr);
    cairo_surface_destroy(s);
}
uint32_t sm_chart(const Ink *ops, size_t n, const uint8_t *text, size_t len, uint32_t w, uint32_t h, float scale,
                  uint8_t *out, size_t cap) {
    if (!w || !h || w > 4096 || h > 4096 || cap < 4ULL * w * h) return 0;
    cairo_surface_t *s = cairo_image_surface_create_for_data(out, CAIRO_FORMAT_ARGB32, w, h, w * 4);
    cairo_t *cr = cairo_create(s);
    cairo_scale(cr, scale, scale);
    cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
    for (size_t i = 0; i < n; i++) {
        Ink v = ops[i];
        cairo_set_source_rgba(cr, (v.rgba >> 24) / 255., ((v.rgba >> 16) & 255) / 255.,
                              ((v.rgba >> 8) & 255) / 255., (v.rgba & 255) / 255.);
        if (v.kind == 0) {
            double r = MIN(v.a, MIN(v.w, v.h) / 2), x = v.x, y = v.y;
            cairo_arc(cr, x + v.w - r, y + r, r, -M_PI_2, 0);
            cairo_arc(cr, x + v.w - r, y + v.h - r, r, 0, M_PI_2);
            cairo_arc(cr, x + r, y + v.h - r, r, M_PI_2, M_PI);
            cairo_arc(cr, x + r, y + r, r, M_PI, 3 * M_PI_2);
            cairo_fill(cr);
        } else if (v.kind == 1) {
            if (!v.count || v.count > n - i) break;
            for (size_t j = 0; j < v.count; j++) {
                Ink t = ops[i + j];
                cairo_move_to(cr, t.x, t.y);
                cairo_line_to(cr, t.w, t.h);
                cairo_line_to(cr, t.a, t.b);
                cairo_close_path(cr);
            }
            cairo_fill(cr);
            i += v.count - 1;
        } else if (v.kind < 5) {
            double dash = v.dash / 2;
            cairo_set_dash(cr, &dash, dash > 0, 0);
            cairo_set_line_width(cr, v.line);
            if (v.kind == 4)
                cairo_arc(cr, v.x, v.y, v.w, v.a, v.b);
            else {
                cairo_move_to(cr, v.x, v.y);
                if (v.kind == 3)
                    cairo_curve_to(cr, (v.x + 2 * v.a) / 3, (v.y + 2 * v.b) / 3, (v.w + 2 * v.a) / 3,
                                   (v.h + 2 * v.b) / 3, v.w, v.h);
                else
                    cairo_line_to(cr, v.w, v.h);
            }
            cairo_stroke(cr);
        } else if ((size_t)v.start + v.count <= len) {
            cairo_save(cr);
            cairo_translate(cr, v.x + v.w / 2, v.y + v.h / 2);
            if (v.kind == 6) cairo_rotate(cr, -M_PI_2);
            PangoLayout *p = label(cr, v.a, v.line, v.dash != 0);
            pango_layout_set_text(p, (char *)text + v.start, v.count);
            int width, height;
            pango_layout_get_pixel_size(p, &width, &height);
            cairo_move_to(cr, (v.w - width) * v.b - v.w / 2, -height / 2.);
            pango_cairo_show_layout(cr, p);
            g_object_unref(p);
            cairo_restore(cr);
        }
    }
    int ok = !cairo_status(cr);
    cairo_destroy(cr);
    cairo_surface_destroy(s);
    for (unsigned i = 0; i < w * h * 4; i += 4) {
        uint8_t b = out[i];
        out[i] = out[i + 2];
        out[i + 2] = b;
    }
    return ok;
}
