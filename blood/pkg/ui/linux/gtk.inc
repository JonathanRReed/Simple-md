#include <gtk/gtk.h>
#include <gdk/gdkx.h>
#include <gtk/gtk-a11y.h>
#include <limits.h>
#include <stdatomic.h>
typedef struct {
    GtkWidget *win, *area, *field;
    GtkIMContext *im;
    GQueue events;
    GdkRectangle restore;
    uint64_t host;
    unsigned cursor;
    unsigned button, clicks, last;
    int last_x, last_y;
    bool picking, marked, composing, controls_dirty;
} Native;
static float forced_scale;
static _Atomic int awake;
void sm_wake(void) {
    awake = 1;
    g_main_context_wakeup(NULL);
}
static void init_display(void) {
    static bool ready;
    if (ready)
        return;
    const char *value = getenv("SIMPLEMD_BLOOD_SCALE");
    if (value)
        forced_scale = !strcmp(value,"1.5") ? 1.5f : atoi(value) >= 2 ? 2 : 1;
    if (!gtk_init_check(NULL, NULL)) {
        fprintf(stderr, "No display available. Start a desktop session or use --headless-render.\n");
        exit(1);
    }
    ready = true;
}
static float scale(void) {
    if (forced_scale)
        return forced_scale;
    GdkMonitor *monitor = gdk_display_get_primary_monitor(gdk_display_get_default());
    return monitor ? gdk_monitor_get_scale_factor(monitor) : 1;
}
static uint8_t *allocate(Native *x, int w, int h) {
    return g_try_malloc0(4ULL * w * h);
}
