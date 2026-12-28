#include <gtk/gtk.h>
#include <poppler.h>
#include <stdbool.h>
#include <sys/syscall.h>
#include <linux/fs.h>

uint32_t sm_existing_export(const uint8_t *path, size_t n) {
    g_autofree char *file = g_strndup((char *)path, n);
    struct stat st;
    return !lstat(file, &st);
}
uint64_t sm_stage_export(const uint8_t *dir, size_t n, uint8_t *out, size_t cap) {
    if (!n || n + 32 >= cap || *dir != '/' || memchr(dir, 0, n))
        return 0;
    memcpy(out, dir, n);
    strcpy((char *)out + n, "/.simplemd.XXXXXX");
    if (!mkdtemp((char *)out))
        return 0;
    strcat((char *)out, "/output");
    return strlen((char *)out);
}
void sm_drop_export(const uint8_t *stage, size_t n) {
    g_autofree char *file = g_strndup((char *)stage, n);
    g_autofree char *dir = g_path_get_dirname(file);
    unlink(file);
    rmdir(dir);
}
// The edit journal remains memory-only. Only the export path calls this
// operation. Publish the complete bytes under an unused name or fail.
uint32_t sm_create_output(const uint8_t *raw, size_t n, const uint8_t *bytes, size_t len) {
    if (!n || !len || *raw != '/' || memchr(raw, 0, n))
        return 1;
    g_autofree char *file = g_strndup((char *)raw, n);
    g_autofree char *dir = g_path_get_dirname(file);
    g_autofree char *leaf = g_path_get_basename(file);
    int d = open(dir, O_RDONLY | O_CLOEXEC | O_DIRECTORY);
    if (d < 0)
        return 1;
    char tmp[48];
    snprintf(tmp, sizeof tmp, ".simplemd.%08x%08x", arc4random(), arc4random());
    int fd = openat(d, tmp, O_CREAT | O_WRONLY | O_EXCL | O_CLOEXEC, 0600);
    if (fd < 0) {
        close(d);
        return 1;
    }
    while (len) {
        ssize_t wrote = write(fd, bytes, len);
        if (wrote < 0 && errno == EINTR)
            continue;
        if (wrote <= 0)
            break;
        bytes += wrote;
        len -= wrote;
    }
    int failed = len || fsync(fd);
    if (close(fd))
        failed = 1;
    int result = 1;
    if (!failed) {
        if (!renameat2(d, tmp, d, leaf, RENAME_NOREPLACE))
            result = fsync(d) != 0;
        else {
            result = errno == EEXIST ? 2 : 1;
            unlinkat(d, tmp, 0);
        }
    }
    if (failed)
        unlinkat(d, tmp, 0);
    close(d);
    return result;
}
uint32_t sm_publish_export(const uint8_t *input, size_t a, const uint8_t *out, size_t b, const uint8_t *stage,
                           size_t c, uint32_t force) {
    g_autofree char *src = g_strndup((char *)input, a);
    g_autofree char *dest = g_strndup((char *)out, b);
    g_autofree char *file = g_strndup((char *)stage, c);
    g_autofree char *parent = g_path_get_dirname(dest);
    struct stat original, old, st;
    if (stat(src, &original))
        return 1;
    bool exists = !lstat(dest, &old);
    if (!exists && errno != ENOENT)
        return 1;
    if (exists) {
        if (old.st_dev == original.st_dev && old.st_ino == original.st_ino)
            return 4;
        if (!force)
            return 2;
        if (!S_ISREG(old.st_mode) || old.st_nlink != 1)
            return 3;
        const char *ext = strrchr(dest, '.');
        if (ext && (!strcasecmp(ext, ".md") || !strcasecmp(ext, ".mdx") || !strcasecmp(ext, ".markdown") ||
                    !strcasecmp(ext, ".mkd") || !strcasecmp(ext, ".mdown")))
            return 3;
    }
    int fd = open(file, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0)
        return 1;
    bool failed = fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_nlink != 1 ||
                  fchmod(fd, exists ? old.st_mode & 0777 : 0600) || fsync(fd);
    close(fd);
    if (failed)
        return 1;
    if (renameat2(AT_FDCWD, file, AT_FDCWD, dest, exists ? 0 : RENAME_NOREPLACE))
        return errno == EEXIST ? 2 : 1;
    int dir = open(parent, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (dir >= 0) {
        fsync(dir);
        close(dir);
    }
    return 0;
}
static bool dialogs(void) {
    return !offscreen && gtk_init_check(NULL, NULL);
}
static char *choose_file(const char *folder, const char *name, const char *extensions) {
    if (!dialogs())
        return NULL;
    GtkFileChooserNative *dialog =
        gtk_file_chooser_native_new(name ? "Export" : "Insert Image", NULL,
                                    name ? GTK_FILE_CHOOSER_ACTION_SAVE : GTK_FILE_CHOOSER_ACTION_OPEN,
                                    name ? "Export" : "Insert", "Cancel");
    GtkFileChooser *picker = GTK_FILE_CHOOSER(dialog);
    gtk_file_chooser_set_local_only(picker, TRUE);
    if (folder && *folder)
        gtk_file_chooser_set_current_folder(picker, folder);
    if (name)
        gtk_file_chooser_set_current_name(picker, name);
    GtkFileFilter *filter = gtk_file_filter_new();
    gtk_file_filter_set_name(filter, extensions);
    g_auto(GStrv) types = g_strsplit(extensions, " ", -1);
    for (int i = 0; types[i]; i++) {
        g_autofree char *pattern = g_strdup_printf("*.%s", types[i]);
        g_autofree char *upper = g_ascii_strup(pattern, -1);
        gtk_file_filter_add_pattern(filter, pattern);
        gtk_file_filter_add_pattern(filter, upper);
    }
    gtk_file_chooser_add_filter(picker, filter);
    char *file = gtk_native_dialog_run(GTK_NATIVE_DIALOG(dialog)) == GTK_RESPONSE_ACCEPT
                     ? gtk_file_chooser_get_filename(picker)
                     : NULL;
    g_object_unref(dialog);
    return file;
}
uint32_t sm_output_proof(void) {
    return offscreen && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
}
static gint64 started, print_deadline;
static bool printing, shown;
uint32_t sm_progress(uint32_t action) {
    if (action == 1 || action == 2) {
        printing = action == 2;
        shown = false;
        started = g_get_monotonic_time();
        print_deadline = started + 15000000;
        return 0;
    }
    if (!started)
        return 0;
    gint64 elapsed = g_get_monotonic_time() - started;
    const char *clock = sm_output_proof() ? getenv("SIMPLEMD_BLOOD_OUTPUT_TEST") : NULL;
    if (clock && g_ascii_isdigit(*clock))
        elapsed = g_ascii_strtoll(clock, NULL, 10) * 1000;
    if (action == 3)
        started = 0;
    if (action == 4 && elapsed >= 2000000)
        return 2;
    if (elapsed >= 15000000)
        return 1;
    if (!shown && elapsed >= 300000) {
        shown = true;
        fprintf(stderr, "progress: %s\n", printing ? "Preparing to print…" : "Preparing export…");
    }
    return 0;
}
uint32_t sm_retry_export(const uint8_t *reason, size_t n) {
    g_autofree char *message = g_strndup((char *)reason, n);
    if (offscreen) {
        static int retries;
        fprintf(stderr, "export error: %s\n", message);
        return sm_output_proof() && !strcmp(getenv("SIMPLEMD_BLOOD_OUTPUT_TEST"), "retry") && !retries++;
    }
    if (!dialogs())
        return 0;
    GtkWidget *alert =
        gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_ERROR, GTK_BUTTONS_NONE, "%s", message);
    gtk_dialog_add_buttons(GTK_DIALOG(alert), "Cancel", GTK_RESPONSE_CANCEL, "Try Again", GTK_RESPONSE_ACCEPT,
                           NULL);
    int result = gtk_dialog_run(GTK_DIALOG(alert));
    gtk_widget_destroy(alert);
    return result == GTK_RESPONSE_ACCEPT;
}
uint64_t sm_prepare_drag(const uint8_t *title, size_t n, uint32_t html, uint8_t *out, size_t cap) {
    const char *folder = offscreen ? getenv("SIMPLEMD_BLOOD_EDIT_ONLY") : g_get_tmp_dir();
    if (!folder)
        return 0;
    size_t len = sm_stage_export((uint8_t *)folder, strlen(folder), out, cap);
    if (!len)
        return 0;
    g_autofree char *name = n ? g_strndup((char *)title, MIN(n, 220)) : g_strdup("Untitled");
    while (*name && !g_utf8_validate(name, -1, NULL))
        name[strlen(name) - 1] = 0;
    for (char *p = name; *p; p++)
        if (*p == '/' || (unsigned char)*p < 32)
            *p = '_';
    g_autofree char *dir = g_path_get_dirname((char *)out);
    g_autofree char *file = g_strdup_printf("%s/%s.%s", dir, name, html ? "html" : "pdf");
    if (strlen(file) > cap) {
        sm_drop_export(out, len);
        return 0;
    }
    memcpy(out, file, strlen(file));
    return strlen(file);
}
uint64_t sm_export_panel(const uint8_t *root, size_t n, const uint8_t *prepared, size_t m, uint8_t *out,
                         size_t cap) {
    g_autofree char *file = g_strndup((char *)prepared, m);
    g_autofree char *folder = n ? g_strndup((char *)root, n) : NULL;
    g_autofree char *name = g_path_get_basename(file);
    const char *ext = g_str_has_suffix(name, ".html") ? "html" : "pdf";
    g_autofree char *path = NULL;
    if (sm_output_proof()) {
        static int calls;
        path = g_strdup_printf("%s/result%d.%s", getenv("SIMPLEMD_BLOOD_EDIT_ONLY"), ++calls, ext);
        fprintf(stderr, "prepared: %s in %s filter %s\n", file, folder,
                *ext == 'h' ? "public.html" : "com.adobe.pdf");
    } else {
        path = choose_file(folder, name, ext);
        sm_drop_export(prepared, m);
    }
    if (!path || strlen(path) > cap)
        return 0;
    memcpy(out, path, strlen(path));
    return strlen(path);
}

static void print_page(GtkPrintOperation *job, GtkPrintContext *context, int index, PopplerDocument *doc) {
    PopplerPage *page = poppler_document_get_page(doc, index);
    double w, h;
    poppler_page_get_size(page, &w, &h);
    double scale =
        MIN(1., MIN(gtk_print_context_get_width(context) / w, gtk_print_context_get_height(context) / h));
    cairo_t *cr = gtk_print_context_get_cairo_context(context);
    cairo_scale(cr, scale, scale);
    poppler_page_render_for_printing(page, cr);
    g_object_unref(page);
}
uint32_t sm_print(const uint8_t *data, size_t n) {
    g_autoptr(GBytes) bytes = g_bytes_new_static(data, n);
    PopplerDocument *doc = poppler_document_new_from_bytes(bytes, NULL, NULL);
    if (!doc)
        return 3;
    int pages = poppler_document_get_n_pages(doc);
    uint32_t answer = 3;
    bool late = g_get_monotonic_time() >= print_deadline;
    if (sm_output_proof()) {
        static int attempts;
        const char *mode = getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
        if (!strcmp(mode, "late-print") || (!strcmp(mode, "retry") && !attempts++))
            late = true;
    }
    if (late)
        answer = 2;
    else if (offscreen) {
        for (int i = 0; i < pages; i++) {
            PopplerPage *page = poppler_document_get_page(doc, i);
            g_autofree char *text = poppler_page_get_text(page);
            fprintf(stderr, "print: %s\n", text);
            g_object_unref(page);
        }
        answer = 1;
    } else if (dialogs()) {
        GtkPrintOperation *job = gtk_print_operation_new();
        gtk_print_operation_set_unit(job, GTK_UNIT_POINTS);
        gtk_print_operation_set_n_pages(job, pages);
        g_signal_connect(job, "draw-page", G_CALLBACK(print_page), doc);
        GtkPrintOperationResult result =
            gtk_print_operation_run(job, GTK_PRINT_OPERATION_ACTION_PRINT_DIALOG, NULL, NULL);
        answer = result == GTK_PRINT_OPERATION_RESULT_ERROR ? 3 : result == GTK_PRINT_OPERATION_RESULT_APPLY;
        g_object_unref(job);
    }
    g_object_unref(doc);
    return answer;
}
