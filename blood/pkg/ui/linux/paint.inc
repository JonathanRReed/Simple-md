typedef struct {
    uint32_t kind, offset, pitch, polarity;
    float x, y, w, h, left, top, right, bottom, b, g, r, a, radius, cx, cy, ex, ey, sx, sy, tr, br, bl, edge, eb,
        eg, er, ea;
} PaintItem;
_Static_assert(sizeof(PaintItem) == 124, "paint.Item");
extern void sm_paint(void *, size_t, uint64_t, uint64_t, uint64_t, const PaintItem *, size_t, const void *, size_t,
                     uint64_t) __attribute__((weak));
extern void smt_draw(cairo_t *, unsigned, unsigned, double, double) __attribute__((weak));
typedef struct {
    unsigned offset, w, h;
} Photo;
static Photo photos[4096];
static GByteArray *bank;
uint64_t blood_ui_image_release(uint64_t host, uint64_t id) {
    if (!id || id >= G_N_ELEMENTS(photos) || !photos[id].w) return 0;
    Photo p = photos[id];
    unsigned n = p.w * p.h * 4;
    g_byte_array_remove_range(bank, p.offset, n);
    for (unsigned j = 1; j < G_N_ELEMENTS(photos); j++)
        if (photos[j].offset > p.offset) photos[j].offset -= n;
    photos[id] = (Photo){0};
    return 1;
}
uint64_t blood_ui_image(uint64_t host, uint64_t id, const uint8_t *rgba, uint64_t len, uint64_t w, uint64_t h) {
    if (!id)
        for (id = 1; id < G_N_ELEMENTS(photos) && photos[id].w; id++);
    if (!w || !h || w > 16384 || h > 16384 || len < 4 * w * h || id >= G_N_ELEMENTS(photos)) return 0;
    if (!bank) bank = g_byte_array_new();
    if (4 * w * h + bank->len > 128 * 1024 * 1024) return 0;
    blood_ui_image_release(host, id);
    photos[id] = (Photo){bank->len, w, h};
    unsigned start = bank->len;
    g_byte_array_set_size(bank, start + 4 * w * h);
    for (unsigned k = 0; k < 4 * w * h; k += 4) {
        uint8_t *p = bank->data + start + k;
        p[0] = rgba[k + 2];
        p[1] = rgba[k + 1];
        p[2] = rgba[k];
        p[3] = rgba[k + 3];
    }
    return id;
}
static PaintItem item(unsigned kind, blood_f32x4 r, blood_f32x4 clip, blood_f16x4 ink, float z) {
    r *= z;
    clip *= z;
    return (PaintItem){.kind = kind,
                       .x = r[0],
                       .y = r[1],
                       .w = r[2],
                       .h = r[3],
                       .left = clip[0],
                       .top = clip[1],
                       .right = clip[0] + clip[2],
                       .bottom = clip[1] + clip[3],
                       .r = ink[0],
                       .g = ink[1],
                       .b = ink[2],
                       .a = ink[3],
                       .sx = 1,
                       .sy = 1};
}
static void clip_to(cairo_t *cr, blood_f32x4 r) {
    cairo_rectangle(cr, r[0], r[1], r[2], r[3]);
    cairo_clip(cr);
}
static void icon(cairo_t *cr, IconRun r, const uint8_t *names, size_t len) {
    if ((uint64_t)r.byte_off + r.byte_len > len) return;
    char *name = g_strndup((char *)names + r.byte_off, r.byte_len);
    cairo_save(cr);
    clip_to(cr, r.clip);
    cairo_set_source_rgba(cr, r.rgba[0] / 255., r.rgba[1] / 255., r.rgba[2] / 255., r.rgba[3] / 255.);
    cairo_translate(cr, r.rect[0], r.rect[1]);
    cairo_scale(cr, r.rect[2] / 16., r.rect[3] / 16.);
    cairo_set_line_width(cr, 1.6);
    cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
    cairo_set_line_join(cr, CAIRO_LINE_JOIN_ROUND);
    if (!strcmp(name, "magnifyingglass")) {
        cairo_arc(cr, 6.6, 6.6, 5, 0, 2 * M_PI);
        cairo_move_to(cr, 10.3, 10.3);
        cairo_line_to(cr, 14.4, 14.4);
    } else if (!strcmp(name, "folder")) {
        cairo_move_to(cr, 1, 3);
        cairo_line_to(cr, 6, 3);
        cairo_line_to(cr, 8, 5);
        cairo_line_to(cr, 15, 5);
        cairo_line_to(cr, 15, 13);
        cairo_line_to(cr, 1, 13);
        cairo_close_path(cr);
    } else if (!strcmp(name, "doc.text") || !strcmp(name, "square.and.pencil")) {
        cairo_rectangle(cr, 3, 1, 10, 14);
        for (int y = 5; y < 12; y += 3) {
            cairo_move_to(cr, 5.5, y);
            cairo_line_to(cr, 10.5, y);
        }
    } else if (strstr(name, "chevron") || strstr(name, "arrowtriangle")) {
        cairo_translate(cr, 8, 8);
        if (strstr(name, "down")) cairo_rotate(cr, M_PI_2);
        if (strstr(name, "up")) cairo_rotate(cr, -M_PI_2);
        if (strstr(name, "left")) cairo_rotate(cr, M_PI);
        cairo_move_to(cr, -2.5, -5);
        cairo_line_to(cr, 2.5, 0);
        cairo_line_to(cr, -2.5, 5);
        if (strstr(name, "arrowtriangle")) cairo_fill(cr);
    } else {
        const char *mark = !strcmp(name, "checkmark")    ? "✓"
                           : !strcmp(name, "number")     ? "#"
                           : !strcmp(name, "textformat") ? "Aa"
                           : !strcmp(name, "xmark")      ? "×"
                           : !strcmp(name, "command")    ? "›"
                           : strstr(name, "exclamation") ? "!"
                                                         : "ⓘ";
        cairo_select_font_face(cr, "DejaVu Sans", 0, 0);
        cairo_set_font_size(cr, !strcmp(mark, "Aa") ? 12 : 16);
        cairo_text_extents_t b;
        cairo_text_extents(cr, mark, &b);
        cairo_move_to(cr, (16 - b.width) / 2 - b.x_bearing, (16 - b.height) / 2 - b.y_bearing);
        cairo_show_text(cr, mark);
    }
    cairo_stroke(cr);
    cairo_restore(cr);
    g_free(name);
}
uint64_t blood_ui_present_frame(uint64_t host, const QuadInst *quads, uint64_t qn, const TriInst *tris, uint64_t tn,
                                const IconRun *icons, uint64_t ni, const TextRun *runs, uint64_t rn,
                                const uint8_t *names, uint64_t len, const StrokeInst *strokes, uint64_t sn,
                                const ImageInst *images, uint64_t np, const ClipRect *clips, uint64_t cn,
                                uint64_t flags, uint64_t sidebar) {
    Surface *s = surface(host);
    if (!s || !sm_paint || !smt_draw) return 0;
    unsigned z = s->z;
    size_t size = 4ULL * s->w * s->h;
    if (!s->pixels) s->pixels = allocate(&s->x, s->w, s->h);
    if (!s->pixels) return 0;
    PaintItem *list = g_new(PaintItem, qn + sn + np + 1);
    cairo_surface_t *img =
        cairo_image_surface_create_for_data(s->pixels, CAIRO_FORMAT_ARGB32, s->w, s->h, 4 * s->w);
    cairo_t *cr = cairo_create(img);
    cairo_scale(cr, z, z);
    for (int over = 0; over < 2; over++) {
        unsigned n = 0;
        for (unsigned i = 0; i < qn; i++) {
            QuadInst q = quads[i];
            if (!!(q.flags & 4) != over) continue;
            PaintItem v = item(0, q.rect, q.clip, q.fill, z);
            v.radius = q.radii[0] * z;
            v.tr = q.radii[1] * z;
            v.br = q.radii[2] * z;
            v.bl = q.radii[3] * z;
            v.edge = q.border[0] * z;
            v.er = q.second_ink[0];
            v.eg = q.second_ink[1];
            v.eb = q.second_ink[2];
            v.ea = q.second_ink[3];
            list[n++] = v;
        }
        for (unsigned i = 0; i < sn; i++) {
            StrokeInst q = strokes[i];
            if (!!(q.meta[2] & 4) != over) continue;
            blood_f32x4 clip = q.meta[0] < cn ? clips[q.meta[0]].rect : (blood_f32x4){0, 0, s->w, s->h};
            PaintItem v = item(3, q.ctrl, clip, q.ink, z);
            v.cx = v.w;
            v.cy = v.h;
            v.ex = q.end_w[0] * z;
            v.ey = q.end_w[1] * z;
            v.radius = q.end_w[2] * z;
            list[n++] = v;
        }
        for (unsigned i = 0; i < np; i++) {
            ImageInst q = images[i];
            if (!!(q.flags & 4) != over || q.image >= G_N_ELEMENTS(photos)) continue;
            Photo p = photos[q.image];
            if (!p.w) continue;
            PaintItem v = item(2, q.rect, q.clip, q.tint, z);
            v.pitch = 4 * p.w;
            v.offset = p.offset;
            v.sx = p.w / v.w;
            v.sy = p.h / v.h;
            v.cx = p.w;
            v.cy = p.h;
            if ((q.flags & 32) && (q.flags >> 16) < cn) {
                ClipRect c = clips[q.flags >> 16];
                v.radius = c.radii[0] * z;
                v.tr = c.radii[1] * z;
                v.br = c.radii[2] * z;
                v.bl = c.radii[3] * z;
            }
            list[n++] = v;
        }
        cairo_surface_flush(img);
        if (n)
            sm_paint(s->pixels, size, s->w * 4, s->w, 0, list, n, bank ? bank->data : NULL, bank ? bank->len : 0,
                     size / 4);
        cairo_surface_mark_dirty(img);
        for (unsigned i = 0; i < ni; i++)
            if ((icons[i].kind >> 7) == over) icon(cr, icons[i], names, len);
        for (unsigned i = 0; i < rn; i++) {
            TextRun r = runs[i];
            if ((r.align >> 7) != over || r.face != 255) continue;
            cairo_save(cr);
            clip_to(cr, r.clip);
            smt_draw(cr, r.byte_off, r.byte_len, r.rect[0] + 16, r.rect[1] + r.size_milli / 16.);
            cairo_restore(cr);
        }
    }
    cairo_destroy(cr);
    cairo_surface_destroy(img);
    g_free(list);
    if (s->x.win) present(s);
    return 1;
}
