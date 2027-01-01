#include "../ui_host_abi.h"
#include <stdio.h>
#include <time.h>
typedef uint64_t (*UiEditorRequest)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                    const void *, size_t, const void *, size_t, float *, size_t);
#include <pango/pangocairo.h>
#include <math.h>
#include <unistd.h>
#include "editor.inc"
#include "gtk.inc"

typedef struct {
    int w, h;
    float z;
    uint8_t *pixels;
    bool light, visible;
    Native x;
} Surface;
static Surface *surfaces[UI_MAX_WINDOWS + 1];
static Surface *surface(uint64_t host) { return host <= UI_MAX_WINDOWS ? surfaces[host] : NULL; }
static uint64_t active;
static uint64_t answering; // The window whose check last gave Blood something to do.
static void release_surface(Surface *s) {
    g_free(s->pixels);
    s->pixels = NULL;
}
static void present(Surface *s);
static void create_window(Surface *s);
extern void sml_closed(uint64_t) __attribute__((weak));

uint64_t blood_ui_open(uint64_t w, uint64_t h, const uint8_t *title, uint64_t n, uint64_t kind) {
    bool headless = kind & UI_WINDOW_HEADLESS_DAEMON;
    // Tests of the font package link ui without the document app.
    if (!headless && !sml_closed) return 0;
    if (!headless) init_display();
    float z = headless ? (kind & UI_WINDOW_SCALE_1X ? 1 : 2) : scale();
    if (!w || !h || w > 16384 / z || h > 16384 / z) return 0;
    for (unsigned i = 1; i <= UI_MAX_WINDOWS; i++)
        if (!surfaces[i]) {
            Surface *s = g_new0(Surface, 1);
            s->w = w * z;
            s->h = h * z;
            s->z = z;
            s->light = kind & UI_WINDOW_LIGHT;
            s->visible = !(kind & UI_WINDOW_START_HIDDEN);
            surfaces[i] = s;
            s->x.host=i;
            if (!headless) create_window(s);
            active = i;
            return i;
        }
    return 0;
}
uint64_t blood_ui_close(uint64_t host) {
    Surface *s = surface(host);
    if (!s) return 0;
    blood_ui_editor_attach(host, 0, NULL, 0, NULL);
    release_surface(s);
    if (s->x.win) {
        gtk_im_context_set_client_window(s->x.im,NULL);
        gtk_widget_destroy(s->x.win);
        g_object_unref(s->x.im);
        g_queue_clear_full(&s->x.events, g_free);
    }
    if (sml_closed) sml_closed(host);
    g_free(s);
    surfaces[host] = NULL;
    if (active == host) active = 0;
    if (answering == host) answering = 0;
    return 0; // A nonzero result tells Window.close to retain its live resize state.
}
uint64_t sm_key(void) { return active; }
uint64_t blood_ui_set_theme(uint64_t host, uint64_t light) {
    Surface *s = surface(host);
    if (!s) return 0;
    s->light = light;
    return 1;
}
uint64_t blood_ui_screenshot(uint64_t host, const uint8_t *path, uint64_t n) {
    Surface *s = surface(host);
    if (!s || !s->pixels || !n || memchr(path, 0, n)) return 0;
    char *name = g_strndup((char *)path, n);
    cairo_surface_t *img =
        cairo_image_surface_create_for_data(s->pixels, CAIRO_FORMAT_ARGB32, s->w, s->h, 4 * s->w);
    int status = cairo_surface_write_to_png(img, name);
    cairo_surface_destroy(img);
    g_free(name);
    return status == CAIRO_STATUS_SUCCESS;
}
uint64_t blood_ui_read_pixels(uint64_t host, uint8_t *dst, uint64_t cap) {
    Surface *s = surface(host);
    if (!s) return 0;
    if (!cap) return ((uint64_t)s->w << 32) | s->h;
    size_t n = 4ULL * s->w * s->h;
    if (!s->pixels || cap < n) return 0;
    memcpy(dst, s->pixels, n);
    return n;
}
#include "paint.inc"
uint64_t blood_ui_capabilities(void) { return 0; }
uint64_t blood_ui_panel_origin(uint64_t host, float *xy_out_ptr, uint64_t xy_out_len) { return 0; }
float blood_ui_measure_text(uint64_t host, const uint8_t *text_ptr, uint64_t text_len, float size_pt,
                            uint64_t weight, const uint8_t *family_ptr, uint64_t family_len) {
    return 0;
}
uint64_t blood_ui_font_metrics(uint64_t host, float size_pt, uint64_t face, float *out_ptr, uint64_t out_len) {
    return 0;
}
uint64_t blood_ui_now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000ULL + t.tv_nsec;
}

#include "events.inc"

// Blood lays out its own text here: 0 means no offsets from the host. GTK sends finished input
// through the editor bridge, so these two queues stay empty.
uint64_t blood_ui_field_offsets(uint64_t host, const uint8_t *text, uint64_t n, float size, uint64_t face,
                                const uint64_t *bytes, uint64_t count, float *out, uint64_t cap) { return 0; }
uint64_t blood_ui_ime_preedit(uint64_t host, uint8_t *out, uint64_t cap) { return 0; }
uint64_t blood_ui_ime_commit(uint64_t host, uint8_t *out, uint64_t cap) { return 0; }
