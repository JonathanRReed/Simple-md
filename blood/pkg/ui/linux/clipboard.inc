// GTK negotiates selections, including the incremental X11 protocol. Keep
// our own immutable bytes until the clipboard manager takes ownership.
#include <gtk/gtk.h>
enum { TEXT, HTML, PNG, SVG, FORMATS };
typedef struct {
    GBytes *data[FORMATS];
} Board;
static const char *types[] = {"UTF8_STRING", "text/html", "image/png", "image/svg+xml"};
static void release_board(GtkClipboard *clipboard, gpointer data) {
    Board *b = data;
    for (int i = 0; i < FORMATS; i++)
        g_clear_pointer(&b->data[i], g_bytes_unref);
    g_free(b);
}
static void provide(GtkClipboard *clipboard, GtkSelectionData *selection, guint type, gpointer data) {
    Board *b = data;
    size_t n;
    const void *bytes = g_bytes_get_data(b->data[type], &n);
    if (type == TEXT)
        gtk_selection_data_set_text(selection, bytes, n);
    else
        gtk_selection_data_set(selection, gtk_selection_data_get_target(selection), 8, bytes, n);
}
static GtkClipboard *board(void) {
    return gtk_init_check(NULL, NULL) ? gtk_clipboard_get(GDK_SELECTION_CLIPBOARD) : NULL;
}
static uint32_t publish(Board *b) {
    GtkClipboard *clipboard = board();
    GtkTargetList *list = gtk_target_list_new(NULL, 0);
    if (b->data[TEXT])
        gtk_target_list_add_text_targets(list, TEXT);
    for (int i = HTML; i < FORMATS; i++)
        if (b->data[i])
            gtk_target_list_add(list, gdk_atom_intern_static_string(types[i]), 0, i);
    int count;
    GtkTargetEntry *entries = gtk_target_table_new_from_list(list, &count);
    gtk_target_list_unref(list);
    bool ok = clipboard && count &&
              gtk_clipboard_set_with_data(clipboard, entries, count, provide, release_board, b);
    gtk_target_table_free(entries, count);
    if (ok)
        gtk_clipboard_set_can_store(clipboard, NULL, 0);
    else
        release_board(clipboard, b);
    return ok;
}
uint64_t blood_ui_clipboard_write(uint64_t host, const uint8_t *text, uint64_t n) {
    if (n > 50000000)
        return 0;
    Board *b = g_new0(Board, 1);
    b->data[TEXT] = g_bytes_new(text, n);
    return publish(b);
}
uint32_t sm_rich(const uint8_t *text, size_t n, const uint8_t *markup, size_t size, uint32_t testing) {
    if (testing || n > 50000000 || size > 50000000)
        return 0;
    Board *b = g_new0(Board, 1);
    b->data[TEXT] = g_bytes_new(text, n);
    b->data[HTML] = g_bytes_new(markup, size);
    return publish(b);
}
uint32_t sm_copy_chart(const uint8_t *svg, size_t n, const uint8_t *rgba, size_t len, uint32_t w, uint32_t h,
                       uint32_t testing) {
    if (testing)
        return 0;
    Board *b = g_new0(Board, 1);
    if (n) {
        b->data[SVG] = g_bytes_new(svg, n);
        b->data[TEXT] = g_bytes_ref(b->data[SVG]);
    } else if (w && h && w <= 4096 && h <= 4096 && len == 4ULL * w * h) {
        g_autoptr(GdkPixbuf) image = gdk_pixbuf_new(GDK_COLORSPACE_RGB, TRUE, 8, w, h);
        if (image) {
            uint8_t *dest = gdk_pixbuf_get_pixels(image);
            for (size_t i = 0; i < len; i += 4) {
                dest[i + 3] = rgba[i + 3];
                for (int k = 0; k < 3; k++)
                    dest[i + k] = rgba[i + 3] ? MIN(255, rgba[i + k] * 255 / rgba[i + 3]) : 0;
            }
            char *png;
            size_t size;
            if (gdk_pixbuf_save_to_buffer(image, &png, &size, "png", NULL, NULL))
                b->data[PNG] = g_bytes_new_take(png, size);
        }
    }
    return publish(b);
}
static GBytes *receive(int type) {
    GtkClipboard *c = board();
    if (!c)
        return NULL;
    if (type == TEXT) {
        char *text = gtk_clipboard_wait_for_text(c);
        return text ? g_bytes_new_take(text, strlen(text)) : NULL;
    }
    if (type == PNG &&
        (gtk_clipboard_wait_is_text_available(c) ||
         gtk_clipboard_wait_is_target_available(c, gdk_atom_intern_static_string("text/html"))))
        return NULL;
    // Some programs answer every request with their plain text.
    GdkAtom kind = gdk_atom_intern_static_string(types[type]);
    if (type != TEXT && !gtk_clipboard_wait_is_target_available(c, kind))
        return NULL;
    GtkSelectionData *data = gtk_clipboard_wait_for_contents(c, kind);
    if (!data)
        return NULL;
    int len = gtk_selection_data_get_length(data);
    const uint8_t *src = gtk_selection_data_get_data(data);
    GBytes *bytes = NULL;
    if (len > 0 && gtk_selection_data_get_format(data) == 8) {
        if (type == HTML && len >= 2 &&
            ((src[0] == 255 && src[1] == 254) || (src[0] == 254 && src[1] == 255))) {
            size_t n;
            char *utf = g_convert((char *)src, len, "UTF-8", "UTF-16", NULL, &n, NULL);
            if (utf)
                bytes = g_bytes_new_take(utf, n);
        } else
            bytes = g_bytes_new(src, len);
    }
    gtk_selection_data_free(data);
    return bytes;
}
// GTK keeps handing out keys while another program prepares its text. They belong
// after the paste, in the order they were pressed.
static int receiving;
static GQueue held = G_QUEUE_INIT;
static gboolean hold(const GdkEvent *event) {
    if (receiving)
        g_queue_push_tail(&held, gdk_event_copy(event));
    return receiving > 0;
}
static GBytes *receive_in_order(int type) {
    receiving++;
    GBytes *bytes = receive(type);
    receiving--;
    for (GdkEvent *event; !receiving && (event = g_queue_pop_head(&held)); gdk_event_free(event))
        gdk_display_put_event(gdk_display_get_default(), event);
    return bytes;
}
static uint64_t read_board(int type, uint8_t *out, size_t cap) {
    static GBytes *cache[FORMATS];
    if (!cap || !cache[type]) {
        g_clear_pointer(&cache[type], g_bytes_unref);
        cache[type] = receive_in_order(type);
    }
    if (!cache[type])
        return 0;
    size_t n;
    const void *data = g_bytes_get_data(cache[type], &n);
    if (!cap)
        return n;
    if (cap >= n && n)
        memcpy(out, data, n);
    g_clear_pointer(&cache[type], g_bytes_unref);
    return cap >= n ? n : 0;
}
uint64_t blood_ui_clipboard_read(uint64_t host, uint8_t *out, uint64_t cap) {
    return read_board(TEXT, out, cap);
}
uint64_t sm_table_html(uint8_t *out, size_t cap) {
    return read_board(HTML, out, cap);
}
uint64_t sml_board_image(uint8_t *out, size_t cap) {
    return read_board(PNG, out, cap);
}
