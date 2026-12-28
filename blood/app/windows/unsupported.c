// Unsupported host calls return the failure or empty result of the app ABI.
#include <stdint.h>
#include <stddef.h>
#include <time.h>
#include <stdlib.h>
typedef struct Ink Ink;
extern void unavailable(const char *);
static void saving(void) { unavailable("Saving"); }

uint32_t sm_existing_export(const uint8_t *path, size_t n) { return 0; }
uint64_t sm_stage_export(const uint8_t *dir, size_t n, uint8_t *out, size_t cap) {
    unavailable("Export");
    return 0;
}
void sm_drop_export(const uint8_t *stage, size_t n) {}
uint32_t sm_publish_export(const uint8_t *input, size_t a, const uint8_t *out, size_t b, const uint8_t *stage,
                           size_t c, uint32_t force) {
    return 0;
}
uint32_t sm_install_cli(const uint8_t *raw, size_t n) {
    unavailable("Command installation");
    return 1;
}
int32_t sm_wait_ticket(const uint8_t *path, size_t n) { return -1; }
void sm_wait_closed(int32_t ticket) {}
void sm_stream_done(uint32_t failed) {}
uint32_t sm_cli_client(uint32_t stream, uint32_t partial) { return 2; }
uint64_t sm_spelling(const uint8_t *raw, size_t n, uint64_t *ranges, size_t cap) { return 0; }
int32_t sm_compare(uint64_t host, const uint8_t *draft, size_t n, const uint8_t *file, size_t m,
                   const uint64_t *left, size_t l, const uint64_t *right, size_t r) {
    unavailable("Compare");
    return 0;
}
void sm_check_word(uint64_t host, uint64_t rev, const uint8_t *bytes, size_t n) {}
uint64_t sm_correction(uint64_t host, uint64_t rev, uint8_t *out, size_t cap) { return 0; }
uint64_t sm_guesses(const uint8_t *raw, size_t n, uint8_t *out, size_t cap) { return 0; }
void sm_learn(const uint8_t *raw, size_t n) { unavailable("Spelling"); }
uint64_t sm_prepare_drag(const uint8_t *title, size_t n, uint32_t html, uint8_t *out, size_t cap) {
    unavailable("Prepare drag");
    return 0;
}
uint32_t sm_output_proof(void) { return 0; }
uint32_t sm_progress(uint32_t action) { return 0; }
uint32_t sm_retry_export(const uint8_t *reason, size_t n) { return 0; }
uint64_t sm_export_panel(const uint8_t *root, size_t n, const uint8_t *prepared, size_t m, uint8_t *out,
                         size_t cap) {
    unavailable("Export");
    return 0;
}
uint32_t sm_copy_chart(const uint8_t *svg, size_t n, const uint8_t *rgba, size_t len, uint32_t w, uint32_t h,
                       uint32_t testing) {
    unavailable("Copy chart");
    return 0;
}
uint32_t sm_close_choice(const uint8_t *path, size_t n, uint32_t revert) {
    saving();
    return 0;
}
uint32_t sm_save_problem(const uint8_t *path, size_t n, const uint8_t *reason, size_t m, uint32_t missing) {
    saving();
    return 0;
}
uint64_t sm_language(const uint8_t *raw, size_t n, uint8_t *out, size_t cap) { return 0; }
uint32_t sm_image_budget(uint32_t reset) { return 0; }
uint64_t sm_region(uint8_t *out, size_t cap) { return 0; }
uint32_t sm_begin_pdf(float width, float height, const uint8_t *title, size_t n) {
    unavailable("PDF export");
    return 0;
}
void sm_sheet(void) {}
void sm_band(float y, float top, float scale) {}
void sm_heading(const uint8_t *name, size_t n, const uint8_t *anchor, size_t m, float y) {}
void sm_pdf_link(const uint8_t *name, size_t n, float x, float y, float w, float h) {}
void sm_rect(float x, float y, float w, float h, uint32_t rgba, uint32_t edge, float line, float radius) {}
void sm_tick(float x, float y, float size) {}
void sm_actual(const uint8_t *s, size_t n) {}
void sm_end_actual(void) {}
void sm_line(uint32_t text, uint32_t line, float x, float base, uint32_t decoration) {}
void sm_pdf_chart(const uint8_t *pixels, size_t n, uint32_t pw, uint32_t ph, float x, float y, float w,
                  float h) {}
void sm_pdf_picture(const uint8_t *path, size_t n, float x, float y, float w, float h) {}
uint64_t sm_finish_pdf(void) { return 0; }
void sm_pdf_bytes(uint8_t *out, size_t cap) {}
uint32_t sm_print(const uint8_t *data, size_t n) {
    unavailable("Print");
    return 0;
}
uint64_t sm_encode_picture(const uint8_t *path, size_t n, float w, float h) { return 0; }
void sm_png_bytes(uint8_t *out, size_t cap) {}
uint32_t sm_prefer(uint64_t host) { return 1; }
uint32_t sm_test_image(const uint8_t *path, size_t n, uint32_t panel) { return 0; }
uint64_t sm_board_image(uint8_t *out, size_t cap) { return 0; }
uint32_t sm_asset(const uint8_t *root, size_t n, const uint8_t *relative, size_t len, const uint8_t *bytes,
                  size_t size) {
    unavailable("Image insertion");
    return 0;
}
void sm_picker(uint64_t host, uint32_t open) {}
void sm_cancel_nearby(uint64_t host) {}
uint64_t sm_picture_start(const uint8_t *raw, size_t n) {
    unavailable("Online pictures");
    return 0;
}
uint32_t sm_picture_state(uint64_t token, uint32_t remove) { return 0; }
uint64_t sm_visible_matches(uint64_t host, uint64_t *positions, size_t cap) { return 0; }
uint32_t sm_expand(uint64_t host) { return 0; }
uint32_t sm_increase_contrast(void) { return getenv("SIMPLEMD_BLOOD_TEST_CONTRAST") != NULL; }
uint32_t sm_always_scroll(void) { return 0; }
uint32_t sm_reduce_motion(void) { return 0; }
uint64_t sm_seconds(void) { return time(NULL); }
uint32_t sm_accent(void) { return 0x2468ce; }
uint32_t sm_dark(void) { return 0; }
void sm_capture(uint64_t host) {}
uint32_t sm_open_link(const uint8_t *url, size_t n) {
    unavailable("Open link");
    return 0;
}
void sm_reveal(const uint8_t *path, size_t n) { unavailable("Show in folder"); }
void sm_look_up(uint64_t host, const uint8_t *word, size_t n, float x, float y) { unavailable("Dictionary"); }
void sm_unwatch(int32_t id) {}
void sm_leave_after(uint32_t seconds) {}
uint64_t sm_moved(int32_t id, const uint8_t *old, size_t n, uint64_t dev, uint64_t ino, uint8_t *out,
                  size_t cap) {
    return 0;
}
void sm_watch(int32_t id, const uint8_t *path, size_t n) {}
void sm_test_copy(const uint8_t *s, size_t n) {}
uint32_t sm_test_step(uint64_t host, const uint8_t *a, size_t n, const uint8_t *b, size_t m, float x,
                      float y) {
    return 0;
}
uint32_t sm_confirm_replace(const uint8_t *path, size_t n, uint64_t bytes) { return 0; }
uint64_t sm_save_panel(const uint8_t *root, size_t n, const uint8_t *name, size_t m, uint8_t *out,
                       size_t cap) {
    saving();
    return 0;
}
uint64_t sm_edit_prompt(uint32_t kind, uint8_t *out, size_t cap) {
    unavailable("This dialog");
    return 0;
}
uint64_t sm_table_html(uint8_t *out, size_t cap) { return 0; }
uint64_t sm_image_path(const uint8_t *folder, size_t n, uint8_t *out, size_t cap) {
    unavailable("Image path");
    return 0;
}
uint32_t sm_launch(void) { return 0; }
int32_t sm_stdin_chunk(uint8_t *out, size_t cap) { return -2; }
int64_t sm_local_target(const uint8_t *base, size_t n, const uint8_t *path, size_t m, uint8_t *out,
                        size_t cap) {
    return -2;
}
uint32_t sm_context_target(const uint8_t *root, size_t n, const uint8_t *relative, size_t m) { return 0; }
uint32_t sm_allowed(const uint8_t *root, size_t n, const uint8_t *name, size_t m) { return 0; }
uint64_t smt_crossings(unsigned id, unsigned i, unsigned from, unsigned to, float top, float bottom,
                       float *out, uint64_t cap) {
    return 0;
}
unsigned smt_glyphs(const void *list, uint64_t count) { return 0; }
unsigned smt_math(float size) { return 0; }
uint64_t smt_font_file(unsigned font, uint8_t *out, uint64_t cap) { return 0; }
uint64_t smt_glyph_boxes(unsigned font, unsigned from, unsigned count, float *out, uint64_t cap) { return 0; }
void sm_search(uint64_t host, uint32_t open) {
    if (open)
        unavailable("Search");
}
void sm_find_seed(uint64_t host, const uint8_t *data, size_t n) {}
uint32_t sm_begin_search(uint64_t host, uint64_t at, uint64_t len) { return 0; }
uint32_t sm_search_chunk(uint64_t host, const uint8_t *data, size_t n, uint32_t last) { return 0; }
uint64_t sm_matches(uint64_t host, uint64_t offset, uint64_t *out, size_t cap) { return 0; }
uint32_t sm_search_ready(uint64_t host) { return 0; }
uint32_t sm_field_action(uint64_t host, int32_t action) { return 0; }
void sm_find_count(uint64_t host, uint64_t at, uint64_t len) {}
uint64_t sm_replacement(uint64_t host, uint64_t index, uint8_t *out, size_t cap) { return 0; }
void sm_advances(const uint8_t *text, size_t n, float *out, size_t cap) {}
uint32_t sm_chart(const Ink *ops, size_t n, const uint8_t *text, size_t len, uint32_t w, uint32_t h,
                  float scale, uint8_t *out, size_t cap) {
    return 0;
}
void sm_probe_pin(uint64_t host, int32_t index, const uint8_t *raw, size_t n) {}
uint64_t sm_project(const uint8_t *path, size_t n, uint8_t *out, size_t cap) { return 0; }
void sm_siblings(uint64_t host, int32_t turn, int32_t direction, const uint8_t *path, size_t n) {}
void sm_nearby(uint64_t host, int32_t turn, uint32_t everywhere, const uint8_t *path, size_t n) {}
uint64_t sm_file_url(const uint8_t *path, size_t n, uint8_t *out, size_t cap) { return 0; }
uint64_t sm_relative(const uint8_t *path, size_t n, uint8_t *out, size_t cap) { return 0; }
uint32_t sm_find_write(const uint8_t *data, size_t n) { return 0; }
uint64_t sm_find_read(uint8_t *out, size_t cap) { return 0; }
uint32_t sm_pattern(const uint8_t *q, size_t n, uint32_t exact, uint64_t remaining_ns) { return 0; }
uint32_t sm_pattern_ranges(const uint8_t *s, size_t n, uint32_t *out, size_t cap) { return UINT32_MAX - 2; }
uint64_t smt_picture_root(const uint8_t *folder, uint64_t n, uint8_t *out, uint64_t cap) { return 0; }
uint64_t smt_real_folder(const uint8_t *folder, uint64_t len, uint8_t *out, uint64_t cap) { return 0; }
uint32_t smt_picture_size(const uint8_t *path, uint64_t n, float *out) { return 0; }
uint32_t smt_picture_pixels(const uint8_t *path, uint64_t n, uint32_t w, uint32_t h, uint8_t *out,
                            uint64_t cap) {
    return 0;
}
void sm_share(uint64_t host, const uint8_t *path, size_t n, float x, float y) { unavailable("Sharing"); }
uint32_t sm_window_request(uint32_t action) { return 0; }
void sm_announce(uint64_t host, const uint8_t *words, size_t n, uint32_t urgent) {}
uint32_t sm_login_launch(void) { return 0; }
void sm_background(uint32_t hidden) {}
void sm_status_menu(uint32_t enabled, uint32_t mode, uint32_t theme, uint32_t login) {}
void sm_toolbar(uint64_t host, uint32_t mode, uint32_t writable, uint32_t ready) {}
uint32_t sm_menu_proof(uint32_t which, uint32_t index, const uint8_t *title, size_t n, int32_t tag, uint32_t enabled) {
    return 0; // No Dock or macOS status menu here.
}
uint32_t sm_insert_filter(const uint8_t *types, size_t count) { return 0; }
uint32_t sm_learned(const uint8_t *word, size_t n) { return 0; }

// The CPU desk shapes via smt_shape and has no asynchronous GPU submissions.
uint64_t blood_ui_gpu_fence(uint64_t host, uint64_t token) { return 0; }
uint64_t blood_ui_set_overlay_hits(uint64_t host, const void *rects, uint64_t n, uint64_t blocking) { return 0; }
uint64_t blood_ui_toggle_fullscreen(uint64_t host) { return 0; }
uint64_t blood_ui_set_ime_cursor(uint64_t host, const void *cursor, uint64_t n) { return 0; }
float blood_ui_measure_text(uint64_t host, const uint8_t *text, uint64_t n, float size, uint64_t weight,
                            const uint8_t *family, uint64_t len) { return 0; }
uint64_t blood_ui_font_metrics(uint64_t host, float size, uint64_t face, float *out, uint64_t len) { return 0; }
