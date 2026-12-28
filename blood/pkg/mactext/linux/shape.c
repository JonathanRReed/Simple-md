#include <stdint.h>
typedef struct { uint32_t to, font, rgba; float shift, track, lead, trail, box_w, box_up, box_down; } Run;
typedef struct { uint32_t from, to, flags; float x, width, up, down; } Line;
typedef struct { uint32_t id; float up, down, zero, x_height; } Font;
typedef struct { uint32_t font, glyph, rgba; float x, y; } Glyph;
uint32_t smt_font(const uint8_t *name, uint64_t len, float size, uint32_t weight, uint32_t flags, Font *out) { return 0; }
void smt_drop(uint32_t id) {  }
uint64_t smt_live(void) { return 0; }
uint64_t smt_shape(const uint8_t *s, uint64_t len, const Run *runs, uint64_t run_count, float width, float tab, uint32_t how, Line *out, uint64_t cap) { return 0; }
uint64_t smt_lines(uint32_t id, Line *out, uint64_t cap) { return 0; }
float smt_caret(uint32_t id, uint32_t line, uint32_t byte) { return 0; }
uint32_t smt_at(uint32_t id, uint32_t line, float x) { return 0; }
uint64_t smt_spans(uint32_t id, uint32_t line, uint32_t from, uint32_t to, float *out, uint64_t cap) { return 0; }
uint64_t smt_crossings(uint32_t id, uint32_t line, uint32_t from, uint32_t to, float top, float bottom, float *out, uint64_t cap) { return 0; }
uint32_t smt_glyphs(const Glyph *list, uint64_t count) { return 0; }
uint32_t smt_math(float size) { return 0; }
uint64_t smt_font_file(uint32_t font, uint8_t *out, uint64_t cap) { return 0; }
uint64_t smt_glyph_boxes(uint32_t font, uint32_t from, uint32_t count, float *out, uint64_t cap) { return 0; }
uint64_t smt_word(const uint8_t *s, uint64_t len, uint32_t at) { return 0; }
void smt_connect(void) {  }
uint64_t smt_picture_root(const uint8_t *folder,uint64_t n,uint8_t *out,uint64_t cap) { return 0; }
uint64_t smt_real_folder(const uint8_t *folder, uint64_t len, uint8_t *out, uint64_t cap) { return 0; }
uint32_t smt_picture_size(const uint8_t *path, uint64_t len, float *out) { return 0; }
uint32_t smt_picture_pixels(const uint8_t *path, uint64_t len, uint32_t w, uint32_t h, uint8_t *out, uint64_t cap) { return 0; }
