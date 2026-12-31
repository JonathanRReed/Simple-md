// The Save As panel, and the comparison dialog with no, one and many differences, wide and narrow. Runs under Xvfb.
#include "app.c"
#include "../app/shared/versions_tests.h"
void sm_wake(void) {}
uint64_t sm_key(void) { return 1; }
void sml_refresh(uint64_t host) {}
uint64_t sml_xid(uint64_t host) { return 0; }
uint64_t blood_ui_clipboard_read(uint64_t host, uint8_t *data, uint64_t n) { return 0; }
uint64_t blood_ui_clipboard_write(uint64_t host, const uint8_t *data, uint64_t n) { return 0; }
void sm_frame(uint64_t host, float *out, size_t n) {}

static void settle(void) {
    for (int i = 0; i < 30; i++) {
        while (gtk_events_pending()) gtk_main_iteration();
        g_usleep(5000);
    }
}
static GtkWidget *button(GtkWidget *in, const char *name) {
    if (GTK_IS_BUTTON(in)) return g_strcmp0(gtk_button_get_label(GTK_BUTTON(in)), name) ? NULL : in;
    if (!GTK_IS_CONTAINER(in)) return NULL;
    g_autoptr(GList) all = gtk_container_get_children(GTK_CONTAINER(in));
    for (GList *i = all; i; i = i->next) {
        GtkWidget *found = button(i->data, name);
        if (found) return found;
    }
    return NULL;
}
static double top(Versions *v, int side, size_t i) {
    return version_y(v, side, i, 0) - gtk_adjustment_get_value(v->bars[side]);
}
static bool at_end(Versions *v, int side) {
    return fabs(gtk_adjustment_get_value(v->bars[side]) - version_end(v, side)) < 1;
}

static void check_save_panel(void) {
    g_autoptr(GtkFileChooserNative) panel = save_chooser("/usr", "Walk.mdx");
    GtkFileChooser *picker = GTK_FILE_CHOOSER(panel);
    settle();
    g_autofree char *folder = gtk_file_chooser_get_current_folder(picker), *name = gtk_file_chooser_get_current_name(picker);
    assert(!strcmp(folder, "/usr") && !strcmp(name, "Walk.mdx") && gtk_file_chooser_get_do_overwrite_confirmation(picker));
    GSList *filters = gtk_file_chooser_list_filters(picker);
    assert(g_slist_length(filters) == 1);
    const char *shown[] = {"a.md", "a.markdown", "a.mdx"}, *hidden[] = {"a.txt", "a.png", "md"};
    for (int i = 0; i < 3; i++) {
        GtkFileFilterInfo info = {.contains = GTK_FILE_FILTER_DISPLAY_NAME | GTK_FILE_FILTER_FILENAME, .display_name = shown[i], .filename = shown[i]};
        assert(gtk_file_filter_filter(filters->data, &info));
        info.display_name = info.filename = hidden[i];
        assert(!gtk_file_filter_filter(filters->data, &info));
    }
    g_slist_free(filters);
    const char *names[][2] = {{"/a.b/Walk", "/a.b/Walk.md"}, {"/a/Walk.md", "/a/Walk.md"}, {"/a/Walk.txt", "/a/Walk.txt"}, {"/a/.walk", "/a/.walk"}};
    for (int i = 0; i < 4; i++) {
        g_autofree char *got = with_ending(g_strdup(names[i][0]));
        assert(!strcmp(got, names[i][1]));
    }
    assert(!with_ending(NULL));
}

int main(int argc, char **argv) {
    gtk_init(&argc, &argv);
    check_save_panel();
    check_versions();
    // Ten changed lines, each after a moon that takes two UTF-16 units. The disk also has 60 lines more at line 110.
    GString *text[2] = {g_string_new(""), g_string_new("")};
    uint64_t pairs[44], at[2] = {0, 0};
    size_t n = 0;
    for (int line = 0; line < 400; line++) {
        for (int side = 0; side < 2; side++) {
            uint64_t from = at[side];
            if (line == 110) {
                for (int i = 0; side && i < 60; i++) { g_string_append(text[1], "only here\n"); at[1] += 10; }
            } else {
                bool changed = line % 40 == 20;
                g_autofree char *words = g_strdup_printf("\U0001F319 line %03d %s\n", line, changed ? side ? "disk" : "mine" : "same");
                g_string_append(text[side], words);
                at[side] += g_utf8_strlen(words, -1) + 1;
                if (!changed) continue;
            }
            pairs[n * 4 + side * 2] = from;
            pairs[n * 4 + side * 2 + 1] = at[side];
        }
        if (line == 110 || line % 40 == 20) n++;
    }
    assert(n == 11);
    int widths[] = {600, 1000};
    for (int w = 0; w < 2; w++) {
        Versions v = {.pairs = pairs, .count = n};
        GtkWidget *d = versions_dialog(&v, (uint8_t *)text[0]->str, text[0]->len, (uint8_t *)text[1]->str, text[1]->len,
                                       w ? VERSIONS_KEEP : 0, NULL, widths[w]);
        settle();
        int width, height;
        gtk_window_get_size(GTK_WINDOW(d), &width, &height);
        assert(width <= widths[w] && height <= 640);
        assert(!!button(d, "Save My Version") == w);
        GtkAllocation a, b;
        gtk_widget_get_allocation(GTK_WIDGET(v.views[0]), &a);
        gtk_widget_get_allocation(GTK_WIDGET(v.views[1]), &b);
        GtkWidget *one = gtk_widget_get_parent(GTK_WIDGET(v.views[0])), *two = gtk_widget_get_parent(GTK_WIDGET(v.views[1]));
        int x, y;
        gtk_widget_translate_coordinates(one, two, 0, 0, &x, &y);
        assert(w ? x < 0 && y == 0 : x == 0 && y < 0);
        assert(gtk_widget_get_allocated_height(one) >= 100);
        for (int side = 0; side < 2; side++) {
            GtkTextBuffer *buf = gtk_text_view_get_buffer(v.views[side]);
            GtkTextIter from, to;
            gtk_text_buffer_get_iter_at_mark(buf, &from, gtk_text_buffer_get_mark(buf, "0.0"));
            gtk_text_buffer_get_iter_at_mark(buf, &to, gtk_text_buffer_get_mark(buf, "0.1"));
            g_autofree char *words = gtk_text_buffer_get_text(buf, &from, &to, FALSE);
            assert(!strcmp(words, side ? "\U0001F319 line 020 disk\n" : "\U0001F319 line 020 mine\n"));
        }
        for (size_t i = 0; i <= n; i++) {
            g_autofree char *words = g_strdup_printf("Difference %zu of %zu", i % n + 1, n);
            assert(!strcmp(gtk_label_get_text(GTK_LABEL(v.position)), words));
            for (int side = 0; side < 2; side++) {
                double y = top(&v, side, i % n);
                assert(y >= 0 && y < gtk_adjustment_get_page_size(v.bars[side]));
            }
            gtk_button_clicked(GTK_BUTTON(button(d, "_Next")));
            settle();
        }
        gtk_button_clicked(GTK_BUTTON(button(d, "_Previous")));
        settle();
        assert(!strcmp(gtk_label_get_text(GTK_LABEL(v.position)), "Difference 1 of 11"));
        if (argc > 1) {
            cairo_surface_t *image = cairo_image_surface_create(CAIRO_FORMAT_RGB24, width, height);
            cairo_t *cr = cairo_create(image);
            gtk_widget_draw(d, cr);
            g_autofree char *path = g_strdup_printf("%s/linux-%d.png", argv[1], widths[w]);
            assert(!cairo_surface_write_to_png(image, path));
            cairo_destroy(cr);
            cairo_surface_destroy(image);
        }
        // Lines without a difference stay level from either side, also behind the 60 extra lines.
        for (int side = 0; side < 2; side++) for (size_t i = 0; i + 1 < n; i++) {
            gtk_adjustment_set_value(v.bars[side], version_y(&v, side, i, 1) + 3);
            settle();
            assert(fabs(version_y(&v, 0, i, 1) - gtk_adjustment_get_value(v.bars[0]) -
                        version_y(&v, 1, i, 1) + gtk_adjustment_get_value(v.bars[1])) < 4);
        }
        gtk_adjustment_set_value(v.bars[0], version_end(&v, 0));
        settle();
        assert(at_end(&v, 0) && at_end(&v, 1));
        gtk_adjustment_set_value(v.bars[1], 0);
        settle();
        assert(gtk_adjustment_get_value(v.bars[0]) == 0);
        gtk_widget_destroy(d);
        settle();
    }
    // One difference has a count and nothing to step through. No difference has neither.
    uint64_t one[] = {4, 6, 4, 6};
    const char *titles[] = {"The file changed on disk while you were editing.", "The two versions are identical", "Only the line endings differ"};
    for (uint32_t kind = 0; kind < 3; kind++) {
        Versions v = {.pairs = one, .count = !kind};
        GtkWidget *d = versions_dialog(&v, (uint8_t *)"one\nA\n", 6, (uint8_t *)"one\nB\n", 6, kind, NULL, 1000);
        settle();
        assert(!strcmp(gtk_window_get_title(GTK_WINDOW(d)), titles[kind]));
        assert(!strcmp(gtk_label_get_text(GTK_LABEL(v.position)), kind ? "" : "Difference 1 of 1"));
        assert(!button(d, "_Next") && !button(d, "_Previous"));
        gtk_widget_destroy(d);
        settle();
    }
    puts("save panel and compare: ok");
}
