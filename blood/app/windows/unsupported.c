// Unsupported host calls return the failure or empty result of the app ABI.
#include <stdint.h>
#include <stddef.h>
#include <windows.h>
#include <dwmapi.h>
#include <time.h>
#include <stdlib.h>
extern void unavailable(const char *);

void sm_check_word(uint64_t host, uint64_t rev, const uint8_t *bytes, size_t n) {}
uint64_t sm_correction(uint64_t host, uint64_t rev, uint8_t *out, size_t cap) { return 0; }
uint32_t sm_prefer(uint64_t host) { return 1; }
uint64_t sm_visible_matches(uint64_t host, uint64_t *positions, size_t cap) { return 0; }
uint32_t sm_expand(uint64_t host) { return 0; }
uint32_t sm_always_scroll(void) { return 0; }
uint64_t sm_seconds(void) { return time(NULL); }
uint32_t sm_accent(void) {
    if (getenv("SIMPLEMD_BLOOD_TEST_ACCENT") && getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) return 0xc04012;
    DWORD color;
    BOOL opaque;
    if (SUCCEEDED(DwmGetColorizationColor(&color,&opaque))) return color&0xffffff;
    COLORREF c=GetSysColor(COLOR_HIGHLIGHT);
    return GetRValue(c)<<16 | GetGValue(c)<<8 | GetBValue(c);
}
void sm_capture(uint64_t host) {}
void sm_look_up(uint64_t host, const uint8_t *word, size_t n, float x, float y) { unavailable("Dictionary"); }
void sm_test_copy(const uint8_t *s, size_t n) {}
uint32_t sm_test_step(uint64_t host, const uint8_t *a, size_t n, const uint8_t *b, size_t m, float x,
                      float y) {
    return 0;
}
uint64_t smt_crossings(unsigned id, unsigned i, unsigned from, unsigned to, float top, float bottom,
                       float *out, uint64_t cap) {
    return 0;
}
uint32_t sm_login_launch(void) { return 0; }
uint64_t sm_preview_sandbox(const uint8_t *path, size_t n, const uint8_t *ip, size_t m, uint32_t port) { return 0; }
void sm_background(uint32_t hidden) {}
// The CPU desk shapes via smt_shape and has no asynchronous GPU submissions.
uint64_t blood_ui_gpu_fence(uint64_t host, uint64_t token) { return 0; }
uint64_t blood_ui_set_overlay_hits(uint64_t host, const void *rects, uint64_t n, uint64_t blocking) { return 0; }
uint64_t blood_ui_toggle_fullscreen(uint64_t host) { return 0; }
float blood_ui_measure_text(uint64_t host, const uint8_t *text, uint64_t n, float size, uint64_t weight,
                            const uint8_t *family, uint64_t len) { return 0; }
uint64_t blood_ui_font_metrics(uint64_t host, float size, uint64_t face, float *out, uint64_t len) { return 0; }
uint64_t blood_ui_field_offsets(uint64_t host, const uint8_t *text, uint64_t n, float size, uint64_t face,
                                const uint64_t *bytes, uint64_t count, float *out, uint64_t cap) { return 0; }
