#include "../ui_host_abi.h"
#include <stdio.h>
#include <time.h>
typedef uint64_t (*UiEditorRequest)(uint64_t, uint64_t, uint64_t, uint64_t,
    uint64_t, uint64_t, uint64_t, const void *, size_t, const void *, size_t, float *, size_t);

uint64_t blood_ui_capabilities(void) { return 0; }
uint64_t blood_ui_open(uint64_t w, uint64_t h, const uint8_t *title_ptr, uint64_t title_len, uint64_t kind) { fprintf(stderr,"Window unavailable on Linux\n"); return 0; }
uint64_t blood_ui_close(uint64_t host) { return 0; }
uint64_t blood_ui_set_visible(uint64_t host, uint64_t visible) { return 0; }
uint64_t blood_ui_set_theme(uint64_t host, uint64_t light) { return 0; }
uint64_t blood_ui_set_min_size(uint64_t host, float min_w_pt, float min_h_pt) { return 0; }
uint64_t blood_ui_set_cursor(uint64_t host, uint32_t kind) { return 0; }
uint64_t blood_ui_poll_live(uint64_t host, uint64_t wait_ms, HostEvent *ev_ptr, uint64_t ev_len, UiLiveEventFn on_live, uint64_t ctx) { return 0; }
uint64_t blood_ui_present_frame(uint64_t host, const QuadInst *quads_ptr, uint64_t quads_len, const TriInst *tris_ptr, uint64_t tris_len, const IconRun *icons_ptr, uint64_t icons_len, const TextRun *runs_ptr, uint64_t runs_len, const uint8_t *text_bytes_ptr, uint64_t text_bytes_len, const StrokeInst *strokes_ptr, uint64_t strokes_len, const ImageInst *images_ptr, uint64_t images_len, const ClipRect *clips_ptr, uint64_t clips_len, uint64_t flags, uint64_t sidebar_w_milli) { return 0; }
uint64_t blood_ui_clipboard_read(uint64_t host, uint8_t *out_ptr, uint64_t out_len) { return 0; }
uint64_t blood_ui_clipboard_write(uint64_t host, const uint8_t *text_ptr, uint64_t text_len) { return 0; }
uint64_t blood_ui_image(uint64_t host, uint64_t id, const uint8_t *rgba_ptr, uint64_t rgba_len, uint64_t w, uint64_t h) { return 0; }
uint64_t blood_ui_image_release(uint64_t host, uint64_t id) { return 0; }
uint64_t blood_ui_screenshot(uint64_t host, const uint8_t *path_ptr, uint64_t path_len) { return 0; }
uint64_t blood_ui_read_pixels(uint64_t host, uint8_t *dst_ptr, uint64_t dst_len) { return 0; }
uint64_t blood_ui_panel_origin(uint64_t host, float *xy_out_ptr, uint64_t xy_out_len) { return 0; }
uint64_t blood_ui_a11y_update(uint64_t host, const A11yNode *nodes_ptr, uint64_t nodes_len, const uint64_t *removed_ptr, uint64_t removed_len, const uint8_t *text_bytes_ptr, uint64_t text_bytes_len, uint64_t focus_id, uint64_t focus_changed) { return 0; }
uint64_t blood_ui_editor_attach(uint64_t host, uint64_t box, const void *bytes, uint64_t n, UiEditorRequest callback) { return 0; }
uint64_t blood_ui_editor_boundary(uint64_t host, uint64_t at) { return 0; }
uint64_t blood_ui_editor_splice(uint64_t host, uint64_t at, uint64_t len, const void *bytes, uint64_t n) { return 0; }
uint64_t blood_ui_editor_read(uint64_t host, uint64_t at, uint64_t len, void *out, uint64_t cap) { return 0; }
uint64_t blood_ui_editor_notify(uint64_t host, uint64_t flags) { return 0; }
uint64_t blood_ui_editor_line(uint64_t host, uint64_t at) { return 0; }
uint64_t blood_ui_editor_activate(uint64_t host, uint64_t box) { return 0; }
float blood_ui_measure_text(uint64_t host, const uint8_t *text_ptr, uint64_t text_len, float size_pt, uint64_t weight, const uint8_t *family_ptr, uint64_t family_len) { return 0; }
uint64_t blood_ui_font_metrics(uint64_t host, float size_pt, uint64_t face, float *out_ptr, uint64_t out_len) { return 0; }
