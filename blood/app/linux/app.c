#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <string.h>
typedef struct {
    uint32_t kind;
    int32_t tag;
    uint64_t host, len;
} SmOrder;
static void unavailable(const char *what);
#include "folders.inc"
typedef struct Ink Ink;
static int offscreen;

static void saving(void) { unavailable("Saving"); }

uint64_t sm_cwd(uint8_t *out, size_t cap) { return getcwd((char *)out, cap) ? strlen((char *)out) : 0; }
#include "export.inc"
#include "cli.inc"
int32_t sm_compare(uint64_t host, const uint8_t *draft, size_t n, const uint8_t *file, size_t m,
                   const uint64_t *left, size_t l, const uint64_t *right, size_t r) {
    unavailable("Compare");
    return 0;
}
void sm_check_word(uint64_t host, uint64_t rev, const uint8_t *bytes, size_t n) {}
uint64_t sm_correction(uint64_t host, uint64_t rev, uint8_t *out, size_t cap) { return 0; }
uint32_t sm_close_choice(const uint8_t *path, size_t n, uint32_t revert) {
    saving();
    return 0;
}
uint32_t sm_save_problem(const uint8_t *path, size_t n, const uint8_t *reason, size_t m, uint32_t missing) {
    saving();
    return 0;
}
#include "assets.inc"
#include "paper.inc"
#include "services.inc"
uint32_t sm_prefer(uint64_t host) { return 1; }

#include "web.inc"
uint64_t sm_visible_matches(uint64_t host, uint64_t *positions, size_t cap) { return 0; }
uint32_t sm_expand(uint64_t host) { return 0; }
void sm_start(uint32_t testing) {
    orders = g_async_queue_new();
    offscreen = testing == 2;
    // A file argument can open the first window without a window_request.
    // Also register that reader for a later --new-window on the same bus.
    if (!testing) register_desktop();
}
uint32_t sm_increase_contrast(void) { return getenv("SIMPLEMD_BLOOD_TEST_CONTRAST") != NULL; }
uint32_t sm_always_scroll(void) { return 0; }
uint32_t sm_reduce_motion(void) {
    if (offscreen) {
        const char *test=getenv("SIMPLEMD_BLOOD_TEST_REDUCE");
        return test && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && !strcmp(test,"1");
    }
    gboolean enabled=TRUE;
    GtkSettings *settings=gtk_settings_get_default();
    if (settings) g_object_get(settings,"gtk-enable-animations",&enabled,NULL);
    return !enabled;
}
uint64_t sm_seconds(void) { return time(NULL); }
uint32_t sm_accent(void) { return offscreen && getenv("SIMPLEMD_BLOOD_TEST_ACCENT") ? 0xc04012 : 0x2468ce; }
uint32_t sm_dark(void) { return 0; }
void sm_capture(uint64_t host) {}

void sm_look_up(uint64_t host, const uint8_t *word, size_t n, float x, float y) { unavailable("Dictionary"); }
void sm_unwatch(int32_t id) {}
void sm_leave_after(uint32_t seconds) {}
uint64_t sm_moved(int32_t id, const uint8_t *old, size_t n, uint64_t dev, uint64_t ino, uint8_t *out, size_t cap) {
    return 0;
}
void sm_watch(int32_t id, const uint8_t *path, size_t n) {}
void sm_pump(double seconds) {
    if (!offscreen) {
        while (g_main_context_iteration(NULL,FALSE)) {}
        seconds=MIN(seconds,.05);
    }
    if (seconds > 0) usleep(seconds * 1000000);
}
void sm_test_copy(const uint8_t *s, size_t n) {}
uint32_t sm_test_step(uint64_t host, const uint8_t *a, size_t n, const uint8_t *b, size_t m, float x, float y) {
    return 0;
}
uint32_t sm_confirm_replace(const uint8_t *path, size_t n, uint64_t bytes) { return 0; }
uint64_t sm_save_panel(const uint8_t *root, size_t n, const uint8_t *name, size_t m, uint8_t *out, size_t cap) {
    saving();
    return 0;
}
uint32_t sm_launch(void) {
    // All drawing uses Cairo and the CPU. Avoid starting a GL driver for
    // the first GTK frame. Keep an explicit desktop override intact.
    setenv("GDK_GL","disable",0);
    char *args = NULL;
    size_t n;
    if (!g_file_get_contents("/proc/self/cmdline", &args, &n, NULL)) return 0;
    gboolean valid = TRUE;
    for (size_t i = 0; i < n; i += strlen(args + i) + 1) valid &= g_utf8_validate(args + i, -1, NULL);
    g_free(args);
    return valid ? 0 : 2;
}
int32_t sm_config_watch(const uint8_t *path, size_t n) {
    g_autofree char *s = g_strndup((char *)path, n);
    struct stat st;
    if (lstat(s, &st)) return errno == ENOENT ? 0 : -1;
    return S_ISREG(st.st_mode) && st.st_nlink == 1 && st.st_size < 1000000 ? 3 : -1;
}
#include "find.inc"
// Poll instead of blocking a worker that has to join when the tab closes.
#include <poll.h>
int32_t sm_stdin_chunk(uint8_t *out, size_t cap) {
    struct pollfd p = {.fd = STDIN_FILENO, .events = POLLIN};
    int ready = poll(&p, 1, 0);
    if (!ready || (ready < 0 && errno == EINTR)) return 0;
    if (ready < 0) return -2;
    ssize_t n = read(STDIN_FILENO, out, MIN(cap, 32768));
    if (n < 0 && (errno == EINTR || errno == EAGAIN)) return 0;
    if (n < 0) return -2;
    return n ? (int32_t)n : -1;
}
#include "chart.inc"

#include "desktop.inc"
#include "portal.inc"

#include "review.inc"
