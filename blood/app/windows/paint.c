// Keep Clang's packed vector types on the C side of the host ABI.
#include <ui_host_abi.h>
#include <stdlib.h>
#include <string.h>
#include "../shared/photos.inc"

extern uint8_t *frame(uint64_t, int *, int *, float *);
extern void present(uint64_t);
extern void *begin_text(int, int, float, void *);
extern void draw_text(void *, uint32_t, uint32_t, float, float, float, float, float, float);
extern void end_text(void *, int, int, uint8_t *);
typedef struct {
    uint32_t kind, offset, pitch, polarity;
    float x, y, w, h, left, top, right, bottom, b, g, r, a, radius, cx, cy, ex, ey, sx, sy, tr, br, bl, edge,
        eb, eg, er, ea;
} PaintItem;
_Static_assert(sizeof(PaintItem) == 124, "paint.Item");
extern void sm_paint(void *, size_t, uint64_t, uint64_t, uint64_t, const PaintItem *, size_t, const void *,
                     size_t, uint64_t);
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
uint64_t blood_ui_present_frame(uint64_t host, const QuadInst *quads, uint64_t qn, const TriInst *tris,
                                uint64_t tn, const IconRun *icons, uint64_t ni, const TextRun *runs,
                                uint64_t rn, const uint8_t *names, uint64_t len, const StrokeInst *strokes,
                                uint64_t sn, const ImageInst *images, uint64_t np, const ClipRect *clips,
                                uint64_t cn, uint64_t flags, uint64_t sidebar) {
    int width, height;
    float z;
    uint8_t *pixels = frame(host, &width, &height, &z);
    if (!pixels)
        return 0;
    size_t size = 4ULL * width * height;
    // The headless driver can shrink its viewport inside a larger buffer.
    // Pixels outside the new page must not contain the previous editor frame.
    if (qn && (quads[0].rect[2]*z < width || quads[0].rect[3]*z < height))
        memset(pixels, 0, size);
    PaintItem *list = calloc(qn + sn + np + ni * 10 + 1, sizeof(PaintItem));
    if (!list)
        return 0;
    for (int over = 0; over < 2; over++) {
        unsigned n = 0;
        for (unsigned i = 0; i < qn; i++) {
            QuadInst q = quads[i];
            if (!!(q.flags & 4) != over)
                continue;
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
            if (!!(q.meta[2] & 4) != over)
                continue;
            blood_f32x4 clip = q.meta[0] < cn ? clips[q.meta[0]].rect : (blood_f32x4){0, 0, width, height};
            PaintItem v = item(3, q.ctrl, clip, q.ink, z);
            v.cx = v.w;
            v.cy = v.h;
            v.ex = q.end_w[0] * z;
            v.ey = q.end_w[1] * z;
            v.radius = q.end_w[2] * z;
            list[n++] = v;
        }
        for (unsigned i = 0; i < ni; i++) {
            IconRun q = icons[i];
            if ((q.kind >> 7) != over || (!names && q.byte_len) || (uint64_t)q.byte_off + q.byte_len > len)
                continue;
            const char *nm = (const char *)(names + q.byte_off);
            size_t nl = q.byte_len;
            blood_f16x4 color = {q.rgba[0] / 255.f, q.rgba[1] / 255.f, q.rgba[2] / 255.f, q.rgba[3] / 255.f};
            PaintItem base = item(3, q.rect, q.clip, color, z);
            float x = base.x, y = base.y, w = base.w, h = base.h;
            float stroke = .085f * (w < h ? w : h);
            if (stroke < 1.0f) stroke = 1.0f;
            #define SEG(x0, y0, x1, y1) do { \
                PaintItem v = base; \
                v.radius = stroke; \
                v.x = x + (x0) * w; v.y = y + (y0) * h; \
                v.ex = x + (x1) * w; v.ey = y + (y1) * h; \
                v.cx = (v.x + v.ex) * 0.5f; v.cy = (v.y + v.ey) * 0.5f; \
                list[n++] = v; \
            } while (0)
            if (nl == 9 && !memcmp(nm, "checkmark", 9)) {
                stroke = .076f * w;
                SEG(.14f, .52f, .42f, .80f);
                SEG(.42f, .80f, .88f, .20f);
            } else if (nl == 5 && !memcmp(nm, "xmark", 5)) {
                SEG(.22f, .22f, .78f, .78f);
                SEG(.78f, .22f, .22f, .78f);
            } else if (nl == 10 && !memcmp(nm, "chevron.up", 10)) {
                SEG(.18f, .64f, .50f, .32f);
                SEG(.50f, .32f, .82f, .64f);
            } else if (nl == 12 && !memcmp(nm, "chevron.down", 12)) {
                SEG(.18f, .36f, .50f, .68f);
                SEG(.50f, .68f, .82f, .36f);
            } else if (nl == 12 && !memcmp(nm, "chevron.left", 12)) {
                SEG(.64f, .18f, .32f, .50f);
                SEG(.32f, .50f, .64f, .82f);
            } else if (nl == 13 && !memcmp(nm, "chevron.right", 13)) {
                SEG(.36f, .18f, .68f, .50f);
                SEG(.68f, .50f, .36f, .82f);
            } else if (nl == 10 && !memcmp(nm, "textformat", 10)) {
                // Crisp "Aa" glyph strokes for the Find case-sensitivity button.
                SEG(.06f, .82f, .28f, .18f);
                SEG(.28f, .18f, .50f, .82f);
                SEG(.14f, .60f, .42f, .60f);
                SEG(.60f, .46f, .88f, .46f);
                SEG(.88f, .46f, .88f, .82f);
                SEG(.88f, .60f, .60f, .62f);
                SEG(.60f, .62f, .60f, .80f);
                SEG(.60f, .80f, .88f, .80f);
            } else if (nl == 15 && !memcmp(nm, "magnifyingglass", 15)) {
                SEG(.18f, .42f, .42f, .18f);
                SEG(.42f, .18f, .66f, .42f);
                SEG(.66f, .42f, .42f, .66f);
                SEG(.42f, .66f, .18f, .42f);
                SEG(.60f, .60f, .86f, .86f);
            } else if (nl == 6 && !memcmp(nm, "folder", 6)) {
                SEG(.10f, .22f, .42f, .22f);
                SEG(.42f, .22f, .52f, .34f);
                SEG(.52f, .34f, .90f, .34f);
                SEG(.90f, .34f, .90f, .80f);
                SEG(.90f, .80f, .10f, .80f);
                SEG(.10f, .80f, .10f, .22f);
            } else if ((nl == 8 && !memcmp(nm, "doc.text", 8)) ||
                       (nl == 17 && !memcmp(nm, "square.and.pencil", 17))) {
                SEG(.20f, .10f, .80f, .10f);
                SEG(.80f, .10f, .80f, .90f);
                SEG(.80f, .90f, .20f, .90f);
                SEG(.20f, .90f, .20f, .10f);
                SEG(.34f, .34f, .66f, .34f);
                SEG(.34f, .54f, .66f, .54f);
                SEG(.34f, .74f, .66f, .74f);
            }
            #undef SEG
        }
        for (unsigned i = 0; i < np; i++) {
            ImageInst q = images[i];
            if (!!(q.flags & 4) != over || q.image >= 4096) continue;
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
        if (n)
            sm_paint(pixels, size, width * 4, width, 0, list, n, bank, bank_len, size / 4);
        void *layer = NULL;
        for (unsigned i = 0; i < rn; i++) {
            TextRun r = runs[i];
            if ((r.align >> 7) != over || r.face != 255)
                continue;
            if (!layer)
                layer = begin_text(width, height, z, pixels);
            if (!layer) {
                free(list);
                return 0;
            }
            draw_text(layer, r.byte_off, r.byte_len, r.rect[0] + 16, r.rect[1] + r.size_milli / 16.f,
                      r.clip[0], r.clip[1], r.clip[2], r.clip[3]);
        }
        if (layer)
            end_text(layer, width, height, pixels);
    }
    free(list);
    present(host);
    return 1;
}
uint64_t blood_ui_capabilities(void) { return 0; }
