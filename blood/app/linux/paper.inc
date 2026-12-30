// Page breaking, anchors and the positions of every row come from paper.blood.
#include <cairo-pdf.h>
#include <math.h>
#include <unicode/uloc.h>
extern void smt_draw(cairo_t *, unsigned, unsigned, double, double);
extern void smt_outline(cairo_t *, unsigned, unsigned, double, double);
extern int smt_open_picture(const uint8_t *, size_t, float *);

uint64_t sm_language(const uint8_t *raw, size_t n, uint8_t *out, size_t cap) {
    if (!n || n > 64 || memchr(raw, 0, n))
        return 0;
    g_autofree char *tag = g_strndup((char *)raw, n);
    char locale[ULOC_FULLNAME_CAPACITY], base[ULOC_FULLNAME_CAPACITY];
    UErrorCode err = U_ZERO_ERROR;
    int parsed = 0;
    uloc_forLanguageTag(tag, locale, sizeof locale, &parsed, &err);
    if (U_FAILURE(err) || parsed != (int)n || !*uloc_getISO3Language(locale))
        return 0;
    uloc_getBaseName(locale, base, sizeof base, &err);
    int len = uloc_toLanguageTag(base, (char *)out, cap, TRUE, &err);
    return U_SUCCESS(err) && len > 0 ? len : 0;
}
uint64_t sm_region(uint8_t *out, size_t cap) {
    UErrorCode err = U_ZERO_ERROR;
    return uloc_getCountry(NULL, (char *)out, cap, &err) == 2 && U_SUCCESS(err) ? 2 : 0;
}
static GHashTable *pictures;
#include "../shared/paper.h"
#include "../shared/images.h"
#include "../shared/original.h"
static char *encoded;
static bool fast_html;
uint32_t sm_image_budget(uint32_t reset) {
    g_clear_pointer(&pictures, g_hash_table_unref);
    g_clear_pointer(&encoded, g_free);
    fast_html = reset == 2;
    if (reset) {
        pictures = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, g_free);
        reset_images();
    }
    return !exceeded;
}
static GdkPixbuf *raster(const uint8_t *path, size_t n, float w, float h, char **key, GByteArray *original) {
    if (!(w > 0 && h > 0) || exceeded)
        return NULL;
    float size[2];
    int fd = smt_open_picture(path, n, size);
    if (fd < 0)
        return NULL;
    struct stat st;
    if (fstat(fd, &st)) {
        close(fd);
        return NULL;
    }
    g_autofree char *id = g_strdup_printf("%lu:%lu", st.st_dev, st.st_ino);
    if (pictures && !g_hash_table_contains(pictures, id)) {
        if (!charge_image(st.st_size, false)) {
            close(fd);
            return NULL;
        }
        g_hash_table_insert(pictures, g_strdup(id), NULL);
    }
    bool svg = n >= 4 && !g_ascii_strncasecmp((char *)path + n - 4, ".svg", 4);
    float scale = picture_scale(w,h,size[0],size[1],svg);
    int pw = MAX(1, round(size[0] * scale)), ph = MAX(1, round(size[1] * scale));
    if (key && pictures) {
        *key = g_strdup_printf("%s:%dx%d", id, pw, ph);
        if (g_hash_table_contains(pictures, *key)) {
            close(fd);
            return NULL;
        }
    }
    g_autoptr(GdkPixbufLoader) loader = gdk_pixbuf_loader_new();
    gdk_pixbuf_loader_set_size(loader, pw, ph);
    uint8_t buf[16384];
    bool capture = original && !svg && (n<4 || memcmp(path,"web:",4));
    ssize_t got;
    while ((got = read(fd, buf, sizeof buf)) > 0 && gdk_pixbuf_loader_write(loader, buf, got, NULL)) {
        if (capture && original->len+got<=25u*1024*1024) g_byte_array_append(original,buf,got);
        else if (capture) { capture=false; g_byte_array_set_size(original,0); }
    }
    close(fd);
    if (!gdk_pixbuf_loader_close(loader, NULL) || got)
        return NULL;
    GdkPixbuf *image = gdk_pixbuf_loader_get_pixbuf(loader);
    return image ? gdk_pixbuf_apply_embedded_orientation(image) : NULL;
}
uint64_t sm_encode_picture(const uint8_t *path, size_t n, float w, float h) {
    g_autofree char *key = NULL;
    g_autoptr(GByteArray) original=g_byte_array_new();
    g_autoptr(GdkPixbuf) image = raster(path, n, w, h, &key, original);
    g_clear_pointer(&encoded, g_free);
    if (image) {
        const char *kind=original_image(original->data,original->len);
        if (kind) {
            g_autofree char *body=g_base64_encode(original->data,original->len);
            encoded=g_strdup_printf("data:image/%s;base64,%s",kind,body);
        } else {
            g_autofree char *png = NULL;
            size_t len;
            // Same freshly decoded pixels. The HTML writer can retry with
            // the original compression if the larger stream exceeds its cap.
            if (!gdk_pixbuf_save_to_buffer(image, &png, &len, "png", NULL,
                                           "compression", fast_html ? "1" : "6", NULL))
                return 0;
            encoded = g_base64_encode((uint8_t *)png, len);
        }
        if (key)
            g_hash_table_insert(pictures, g_strdup(key), g_strdup(encoded));
    } else if (key) {
        encoded = g_strdup(g_hash_table_lookup(pictures, key));
        if (encoded && sm_output_proof())
            fprintf(stderr, "reused raster\n");
    }
    if (!encoded)
        return 0;
    size_t len = strlen(encoded);
    if (!charge_image(len, true)) {
        return 0;
    }
    return len;
}
void sm_png_bytes(uint8_t *out, size_t cap) {
    if (encoded && cap == strlen(encoded))
        memcpy(out, encoded, cap);
    g_clear_pointer(&encoded, g_free);
}

static struct {
    cairo_t *cr;
    cairo_surface_t *surface;
    GByteArray *data;
    double w, h;
    int page;
} pdf;
static cairo_status_t append_pdf(void *unused, const uint8_t *bytes, unsigned n) {
    if (pdf.data->len + n > 256 * 1024 * 1024)
        return CAIRO_STATUS_WRITE_ERROR;
    g_byte_array_append(pdf.data, bytes, n);
    return CAIRO_STATUS_SUCCESS;
}
uint32_t sm_begin_pdf(float w, float h, const uint8_t *title, size_t n) {
    if (pdf.cr || !paper_size(w,h))
        return 0;
    pdf.w = w;
    pdf.h = h;
    pdf.page = 0;
    g_clear_pointer(&pdf.data, g_byte_array_unref);
    pdf.data = g_byte_array_new();
    pdf.surface = cairo_pdf_surface_create_for_stream(append_pdf, NULL, w, h);
    g_autofree char *name = n ? g_strndup((char *)title, n) : g_strdup("");
    cairo_pdf_surface_set_metadata(pdf.surface, CAIRO_PDF_METADATA_TITLE, name);
    pdf.cr = cairo_create(pdf.surface);
    return 1;
}
void sm_sheet(void) {
    cairo_t *cr = pdf.cr;
    if (pdf.page)
        cairo_show_page(cr);
    cairo_identity_matrix(cr);
    char label[24];
    snprintf(label, sizeof label, "%d", ++pdf.page);
    cairo_set_source_rgb(cr, .25, .25, .25);
    cairo_select_font_face(cr, "sans", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_NORMAL);
    cairo_set_font_size(cr, 9);
    cairo_text_extents_t bounds;
    cairo_text_extents(cr, label, &bounds);
    cairo_move_to(cr, (pdf.w - bounds.x_advance) * .5, pdf.h - 20);
    cairo_show_text(cr, label);
}
void sm_band(float y, float top, float scale) {
    cairo_identity_matrix(pdf.cr);
    cairo_translate(pdf.cr, PAPER_MARGIN, band_origin(y,top,scale));
    cairo_scale(pdf.cr, scale, scale);
}
static char *attribute(const uint8_t *s, size_t n) {
    GString *v = g_string_new(NULL);
    for (size_t i = 0; i < n; i++) {
        if (s[i] == '\'' || s[i] == '\\')
            g_string_append_c(v, '\\');
        if (s[i] >= 32)
            g_string_append_c(v, s[i]);
    }
    return g_string_free(v, FALSE);
}
void sm_heading(const uint8_t *name, size_t n, const uint8_t *anchor, size_t m, float y) {
    double x = 0, top = y;
    cairo_user_to_device(pdf.cr, &x, &top);
    g_autofree char *label = g_strndup((char *)name, n);
    g_autofree char *link = g_strdup_printf("page=%d pos=[%g %g]", pdf.page, x, top);
    cairo_pdf_surface_add_outline(pdf.surface, CAIRO_PDF_OUTLINE_ROOT, label, link, 0);
    if (!m)
        return;
    g_autofree char *id = attribute(anchor, m);
    g_autofree char *attrs = g_strdup_printf("name='%s' x=%g y=%g", id, x, top);
    cairo_tag_begin(pdf.cr, CAIRO_TAG_DEST, attrs);
    cairo_tag_end(pdf.cr, CAIRO_TAG_DEST);
}
void sm_pdf_link(const uint8_t *name, size_t n, float x, float y, float w, float h) {
    if (!n || w <= 0 || h <= 0)
        return;
    int internal = *name == '#';
    g_autofree char *target = attribute(name + internal, n - internal);
    double left = x, top = y, width = w, height = h;
    cairo_user_to_device(pdf.cr, &left, &top);
    cairo_user_to_device_distance(pdf.cr, &width, &height);
    g_autofree char *attrs = g_strdup_printf("%s='%s' rect=[%g %g %g %g]", internal ? "dest" : "uri", target,
                                             left, top, width, height);
    cairo_tag_begin(pdf.cr, CAIRO_TAG_LINK, attrs);
    cairo_tag_end(pdf.cr, CAIRO_TAG_LINK);
}
static void paper_color(uint32_t v) {
    cairo_set_source_rgba(pdf.cr, (v >> 24) / 255., ((v >> 16) & 255) / 255., ((v >> 8) & 255) / 255.,
                          (v & 255) / 255.);
}
void sm_rect(float x, float y, float w, float h, uint32_t rgba, uint32_t edge, float line, float r) {
    cairo_t *cr = pdf.cr;
    r = MIN(r, MIN(w, h) * .5);
    cairo_new_path(cr);
    cairo_arc(cr, x + w - r, y + r, r, -M_PI_2, 0);
    cairo_arc(cr, x + w - r, y + h - r, r, 0, M_PI_2);
    cairo_arc(cr, x + r, y + h - r, r, M_PI_2, M_PI);
    cairo_arc(cr, x + r, y + r, r, M_PI, 3 * M_PI_2);
    cairo_close_path(cr);
    paper_color(rgba);
    if (line > 0) {
        cairo_fill_preserve(cr);
        paper_color(edge);
        cairo_set_line_width(cr, line);
        cairo_stroke(cr);
    } else
        cairo_fill(cr);
}
void sm_tick(float x, float y, float size) {
    cairo_set_source_rgb(pdf.cr, 1, 1, 1);
    cairo_set_line_width(pdf.cr, size * .14);
    cairo_move_to(pdf.cr, x + size * .18, y + size * .50);
    cairo_line_to(pdf.cr, x + size * .43, y + size * .75);
    cairo_line_to(pdf.cr, x + size * .83, y + size * .24);
    cairo_stroke(pdf.cr);
}
// Pango emits Unicode clusters for normal lines. Outline repeated headers
// so copying the body across sheets only includes their first appearance.
void sm_actual(const uint8_t *s, size_t n) {
}
void sm_end_actual(void) {
}
void sm_line(uint32_t text, uint32_t line, float x, float base, uint32_t decoration) {
    cairo_save(pdf.cr);
    cairo_set_source_rgb(pdf.cr, 0, 0, 0);
    if (decoration)
        smt_outline(pdf.cr, text, line, x, base);
    else
        smt_draw(pdf.cr, text, line, x, base);
    cairo_restore(pdf.cr);
}
static void draw_bitmap(cairo_surface_t *surface, float x, float y, float w, float h) {
    cairo_save(pdf.cr);
    cairo_translate(pdf.cr, x, y);
    cairo_scale(pdf.cr, w / cairo_image_surface_get_width(surface),
                h / cairo_image_surface_get_height(surface));
    cairo_set_source_surface(pdf.cr, surface, 0, 0);
    cairo_paint(pdf.cr);
    cairo_restore(pdf.cr);
    cairo_surface_destroy(surface);
}
void sm_pdf_chart(const uint8_t *data, size_t n, uint32_t pw, uint32_t ph, float x, float y, float w,
                  float h) {
    if (!pw || !ph || pw > 4096 || ph > 4096 || n != 4ULL * pw * ph)
        return;
    cairo_surface_t *image = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, pw, ph);
    uint8_t *dest = cairo_image_surface_get_data(image);
    if (dest) {
        for (size_t i = 0; i < n; i += 4) {
            dest[i] = data[i + 2];
            dest[i + 1] = data[i + 1];
            dest[i + 2] = data[i];
            dest[i + 3] = data[i + 3];
        }
        cairo_surface_mark_dirty(image);
    }
    draw_bitmap(image, x, y, w, h);
}

void sm_pdf_picture(const uint8_t *path, size_t n, float x, float y, float w, float h) {
    g_autoptr(GdkPixbuf) image = raster(path, n, w, h, NULL, NULL);
    if (!image)
        return;
    int pw = gdk_pixbuf_get_width(image), ph = gdk_pixbuf_get_height(image);
    int channels = gdk_pixbuf_get_n_channels(image);
    cairo_surface_t *surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, pw, ph);
    uint8_t *data = cairo_image_surface_get_data(surface);
    if (!data) {
        cairo_surface_destroy(surface);
        return;
    }
    for (int row = 0; row < ph; row++) {
        const uint8_t *src = gdk_pixbuf_read_pixels(image) + row * gdk_pixbuf_get_rowstride(image);
        uint8_t *dst = data + row * cairo_image_surface_get_stride(surface);
        for (int col = 0; col < pw; col++, dst += 4, src += channels) {
            dst[3] = channels == 4 ? src[3] : 255;
            for (int i = 0; i < 3; i++)
                dst[i] = (src[2 - i] * dst[3] + 127) / 255;
        }
    }
    cairo_surface_mark_dirty(surface);
    draw_bitmap(surface, x, y, w, h);
}
uint64_t sm_finish_pdf(void) {
    cairo_show_page(pdf.cr);
    cairo_status_t status = cairo_status(pdf.cr);
    cairo_destroy(pdf.cr);
    pdf.cr = NULL;
    cairo_surface_finish(pdf.surface);
    if (!status)
        status = cairo_surface_status(pdf.surface);
    cairo_surface_destroy(pdf.surface);
    if (status) {
        fprintf(stderr, "PDF: %s\n", cairo_status_to_string(status));
        return 0;
    }
    return pdf.data->len;
}
void sm_pdf_bytes(uint8_t *out, size_t cap) {
    if (pdf.data && pdf.data->len == cap)
        memcpy(out, pdf.data->data, cap);
    g_clear_pointer(&pdf.data, g_byte_array_unref);
}
