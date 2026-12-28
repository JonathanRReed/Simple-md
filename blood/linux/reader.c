// The types below follow pkg/page/shaper.blood. Single thread, fixed note.
#include <pango/pangocairo.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { uint32_t id; float up, down, zero, x_height; } PageFont;
typedef struct { uint32_t to, font, rgba; float shift, track, lead, trail, box_w, box_up, box_down; } Run;
typedef struct { uint32_t from, to, flags; float x, width, up, down; } Line;

static PangoContext *context;
static PangoFontDescription *fonts[64];
static PangoLayout *texts[128];
static cairo_t *ink;

static void check(int ok, const char *why) {
    if (!ok) { fprintf(stderr, "%s\n", why); exit(1); }
}

void sml_start(void) {
    PangoFontMap *map = pango_cairo_font_map_new_for_font_type(CAIRO_FONT_TYPE_FT);
    check(map != NULL, "FreeType unavailable");
    context = pango_font_map_create_context(map);
    // A transparent glyph plane needs grayscale edges even on an RGB display.
    cairo_font_options_t *options = cairo_font_options_create();
    cairo_font_options_set_antialias(options, CAIRO_ANTIALIAS_GRAY);
    pango_cairo_context_set_font_options(context, options);
    cairo_font_options_destroy(options);
    pango_context_set_round_glyph_positions(context, FALSE);
    g_object_unref(map);
}

void sml_finish(void) {
    for (unsigned i = 1; i < G_N_ELEMENTS(texts); i++) check(!texts[i], "layout still held");
    for (unsigned i = 1; i < G_N_ELEMENTS(fonts); i++)
        if (fonts[i]) pango_font_description_free(fonts[i]);
    g_object_unref(context);
}

static float px(int value) { return (float)value / PANGO_SCALE; }

void sml_font(const char *family, uint64_t len, float size, uint32_t weight, uint32_t flags, PageFont *out) {
    PangoFontDescription *font = pango_font_description_new();
    const char *name = (flags & 4) || (len == 4 && !memcmp(family,"mono",4)) ? "DejaVu Sans Mono" :
                       len == 4 && !memcmp(family,"sans",4) ? "DejaVu Sans" : "DejaVu Serif";
    pango_font_description_set_family(font, name);
    pango_font_description_set_absolute_size(font, size * PANGO_SCALE);
    pango_font_description_set_weight(font, weight);
    if (flags & 1) pango_font_description_set_style(font, PANGO_STYLE_ITALIC);
    unsigned id = 1;
    while (id < G_N_ELEMENTS(fonts) && fonts[id] && !pango_font_description_equal(font, fonts[id])) id++;
    check(id < G_N_ELEMENTS(fonts), "too many fonts");
    if (fonts[id]) pango_font_description_free(font);
    else fonts[id] = font;
    PangoFontMetrics *m = pango_context_get_metrics(context, fonts[id], NULL);
    PangoLayout *sample = pango_layout_new(context);
    pango_layout_set_font_description(sample, fonts[id]);
    pango_layout_set_text(sample, "x", 1);
    PangoRectangle bounds;
    pango_layout_get_extents(sample, &bounds, NULL);
    *out = (PageFont){id, px(pango_font_metrics_get_ascent(m)), px(pango_font_metrics_get_descent(m)),
                  px(pango_font_metrics_get_approximate_digit_width(m)), px(bounds.height)};
    g_object_unref(sample);
    pango_font_metrics_unref(m);
}

static void span(PangoAttrList *list, PangoAttribute *attr, unsigned start, unsigned end) {
    attr->start_index = start;
    attr->end_index = end;
    pango_attr_list_insert(list, attr);
}

uint64_t sml_shape(const char *s, uint64_t len, const Run *runs, uint64_t count,
                   float width, uint32_t how, Line *out, uint64_t cap) {
    unsigned id = 1;
    while (id < G_N_ELEMENTS(texts) && texts[id]) id++;
    check(id < G_N_ELEMENTS(texts), "too many layouts");
    PangoLayout *layout = texts[id] = pango_layout_new(context);
    pango_layout_set_text(layout, s, len);
    if (!(how & 2)) pango_layout_set_width(layout, width * PANGO_SCALE);
    pango_layout_set_wrap(layout, PANGO_WRAP_WORD_CHAR);
    PangoAttrList *attrs = pango_attr_list_new();
    unsigned start = 0;
    for (uint64_t i = 0; i < count; i++) {
        Run r = runs[i];
        check(r.font < G_N_ELEMENTS(fonts) && fonts[r.font] && r.to <= len, "unknown run");
        span(attrs, pango_attr_font_desc_new(fonts[r.font]), start, r.to);
        unsigned rgb = r.rgba >> 8;
        span(attrs, pango_attr_foreground_new((rgb >> 16)*257, ((rgb >> 8)&255)*257,
                                              (rgb&255)*257), start, r.to);
        if (r.track) span(attrs, pango_attr_letter_spacing_new(r.track * PANGO_SCALE), start, r.to);
        if (r.shift) span(attrs, pango_attr_rise_new(r.shift * PANGO_SCALE), start, r.to);
        start = r.to;
    }
    pango_layout_set_attributes(layout, attrs);
    pango_attr_list_unref(attrs);
    check(!pango_layout_get_unknown_glyphs_count(layout), "missing glyph");
    unsigned n = pango_layout_get_line_count(layout);
    check(n <= cap, "line buffer too short");
    for (unsigned i = 0; i < n; i++) {
        PangoLayoutLine *l = pango_layout_get_line_readonly(layout, i);
        PangoRectangle r;
        pango_layout_line_get_extents(l, NULL, &r);
        out[i] = (Line){l->start_index, l->start_index + l->length, l->resolved_dir == PANGO_DIRECTION_RTL,
                        0, px(r.width), px(-r.y), px(r.height + r.y)};
    }
    return ((uint64_t)id << 32) | n;
}

void sml_drop(uint32_t id) {
    if (id) g_clear_object(&texts[id]);
}

float sml_caret(uint32_t id, uint32_t line, uint32_t at) {
    int x;
    pango_layout_line_index_to_x(pango_layout_get_line_readonly(texts[id], line), at, FALSE, &x);
    return px(x);
}

// Render only glyphs here. Blood composites this premultiplied BGRA plane over the page.
void sml_begin(uint32_t w, uint32_t h) {
    cairo_surface_t *plane = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, w, h);
    ink = cairo_create(plane);
    cairo_surface_destroy(plane);
    cairo_scale(ink, 2, 2);
}

void sml_words(uint32_t id, uint32_t line, float x, float base, float left, float top, float w, float h) {
    cairo_save(ink);
    cairo_rectangle(ink, left, top, w, h);
    cairo_clip(ink);
    cairo_move_to(ink, x, base);
    pango_cairo_show_layout_line(ink, pango_layout_get_line_readonly(texts[id], line));
    cairo_restore(ink);
}

void sml_end(uint8_t *out, uint64_t n) {
    cairo_surface_t *plane = cairo_get_target(ink);
    cairo_surface_flush(plane);
    check(!cairo_status(ink) && n == (uint64_t)cairo_image_surface_get_stride(plane) *
          cairo_image_surface_get_height(plane), "invalid glyph plane");
    memcpy(out, cairo_image_surface_get_data(plane), n);
    cairo_destroy(ink);
}

// Xvfb at depth 24. XPutImage copies the pixels before Blood reuses the frame.
static int show(uint8_t *pixels, unsigned w, unsigned h) {
    static Display *display;
    static Window win;
    static Atom close;
    if (!display) {
        display = XOpenDisplay(NULL);
        check(display != NULL, "no X display");
        int screen = DefaultScreen(display);
        Visual *v = DefaultVisual(display, screen);
        check(DefaultDepth(display, screen) == 24 && v->red_mask == 0xff0000 &&
              v->green_mask == 0xff00 && v->blue_mask == 0xff, "expected 24-bit TrueColor");
        win = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, w, h, 0, 0, 0);
        XStoreName(display, win, "SimpleMD Blood");
        XSelectInput(display, win, ExposureMask | ButtonPressMask | KeyPressMask);
        close = XInternAtom(display, "WM_DELETE_WINDOW", False);
        XSetWMProtocols(display, win, &close, 1);
        XMapWindow(display, win);
    }
    int screen = DefaultScreen(display);
    XImage *image = XCreateImage(display, DefaultVisual(display, screen), 24, ZPixmap,
                                 0, (char *)pixels, w, h, 32, w*4);
    check(image && image->bits_per_pixel == 32, "expected BGRA pixels");
    int by = 0;
    for (;;) {
        XPutImage(display, win, DefaultGC(display, screen), image, 0, 0, 0, 0, w, h);
        XEvent e;
        XNextEvent(display, &e);
        if (e.type == ButtonPress && (e.xbutton.button == Button4 || e.xbutton.button == Button5)) {
            by = e.xbutton.button == Button5 ? 88 : -88;
            break;
        }
        if ((e.type == KeyPress && XLookupKeysym(&e.xkey, 0) == XK_Escape) ||
            (e.type == ClientMessage && (Atom)e.xclient.data.l[0] == close)) break;
    }
    image->data = NULL;
    XDestroyImage(image);
    if (!by) XCloseDisplay(display);
    return by;
}

int32_t sml_present(uint8_t *pixels, uint64_t len, uint32_t w, uint32_t h, uint32_t window) {
    check(len == (uint64_t)w*h*4, "invalid frame");
    if (window) return show(pixels, w, h);
    cairo_surface_t *image = cairo_image_surface_create_for_data(pixels, CAIRO_FORMAT_ARGB32, w, h, w*4);
    check(!cairo_surface_write_to_png(image, "note.png"), "PNG write failed");
    cairo_surface_destroy(image);
    return 0;
}
