// Linux file watching (inotify), shutdown guard, and GTK saving/conflict dialogs.
#include <sys/inotify.h>
#include <pthread.h>

// In pkg/store/native/answers.h.
int smd_answers(const char *path, size_t n, int whole);
void smd_let_go(int fd);
// In looks.h.
uint64_t smd_look(int32_t id, const char *path, size_t n, const void *known, void (*changed)(int32_t));
void smd_look_away(int32_t id);
int smd_silent(const char *path, size_t n);

typedef struct {
    int32_t id;
    int fd;
    int file_wd;
    int dir_wd;
    int target_dir_wd;
    char *path;
    char *dir;
    char *leaf;
    char *target_leaf;
} WatchEntry;

static GMutex watch_lock;
static GHashTable *watches;
static int watch_ifd = -1;
static int watch_pipe[2] = {-1, -1};
static pthread_t watch_tid;

static bool wd_still_used(int wd, int32_t skip_id) {
    if (wd < 0 || !watches) return false;
    GHashTableIter it;
    gpointer k, v;
    g_hash_table_iter_init(&it, watches);
    while (g_hash_table_iter_next(&it, &k, &v)) {
        WatchEntry *e = v;
        if (e->id == skip_id) continue;
        if (e->file_wd == wd || e->dir_wd == wd || e->target_dir_wd == wd) return true;
    }
    return false;
}

static void release_watch_entry(WatchEntry *e) {
    if (!e) return;
    if (watch_ifd >= 0) {
        if (e->file_wd >= 0 && !wd_still_used(e->file_wd, e->id)) inotify_rm_watch(watch_ifd, e->file_wd);
        if (e->dir_wd >= 0 && !wd_still_used(e->dir_wd, e->id)) inotify_rm_watch(watch_ifd, e->dir_wd);
        if (e->target_dir_wd >= 0 && !wd_still_used(e->target_dir_wd, e->id)) inotify_rm_watch(watch_ifd, e->target_dir_wd);
    }
    if (e->fd >= 0) smd_let_go(e->fd);
    g_free(e->path);
    g_free(e->dir);
    g_free(e->leaf);
    g_free(e->target_leaf);
    g_free(e);
}

static void *watch_loop(void *unused) {
    (void)unused;
    char buf[8192] __attribute__((aligned(__alignof__(struct inotify_event))));
    for (;;) {
        struct pollfd fds[2] = {
            {.fd = watch_ifd, .events = POLLIN},
            {.fd = watch_pipe[0], .events = POLLIN},
        };
        int r = poll(fds, 2, -1);
        if (r < 0) {
            if (errno == EINTR) continue;
            break;
        }
        if (fds[1].revents & POLLIN) {
            char drain[64];
            ssize_t ignored = read(watch_pipe[0], drain, sizeof drain);
            (void)ignored;
        }
        if (!(fds[0].revents & POLLIN)) continue;
        for (;;) {
            ssize_t len = read(watch_ifd, buf, sizeof buf);
            if (len < 0) {
                if (errno == EINTR) continue;
                break;
            }
            if (!len) break;
            g_mutex_lock(&watch_lock);
            for (char *p = buf; p < buf + len;) {
                struct inotify_event *ev = (struct inotify_event *)p;
                GHashTableIter it;
                gpointer k, v;
                g_hash_table_iter_init(&it, watches);
                while (g_hash_table_iter_next(&it, &k, &v)) {
                    WatchEntry *e = v;
                    bool hit = false;
                    if (ev->mask == IN_IGNORED) {
                        if (ev->wd == e->file_wd) e->file_wd = -1;
                        if (ev->wd == e->dir_wd) e->dir_wd = -1;
                        if (ev->wd == e->target_dir_wd) e->target_dir_wd = -1;
                        continue;
                    }
                    if (ev->mask & IN_Q_OVERFLOW) {
                        hit = true;
                    } else {
                        if (e->file_wd >= 0 && ev->wd == e->file_wd) {
                            if (ev->mask & IN_IGNORED) e->file_wd = -1;
                            hit = true;
                        }
                        if (e->dir_wd >= 0 && ev->wd == e->dir_wd) {
                            if (ev->mask & IN_IGNORED) e->dir_wd = -1;
                            if (!ev->len || !strcmp(ev->name, e->leaf) ||
                                (e->target_dir_wd < 0 && e->target_leaf && !strcmp(ev->name, e->target_leaf)) ||
                                (ev->mask & (IN_DELETE_SELF | IN_MOVE_SELF)))
                                hit = true;
                        }
                        if (e->target_dir_wd >= 0 && ev->wd == e->target_dir_wd) {
                            if (ev->mask & IN_IGNORED) e->target_dir_wd = -1;
                            if (!ev->len || (e->target_leaf && !strcmp(ev->name, e->target_leaf)) ||
                                (ev->mask & (IN_DELETE_SELF | IN_MOVE_SELF)))
                                hit = true;
                        }
                    }
                    if (hit) post(5, e->id, 0, NULL);
                }
                p += sizeof(*ev) + ev->len;
            }
            g_mutex_unlock(&watch_lock);
        }
    }
    return NULL;
}

// False when the system has no watcher left to give. The next call asks again.
static bool ensure_watcher(void) {
    if (watch_ifd >= 0) return true;
    if (!watches) watches = g_hash_table_new(NULL, NULL);
    watch_ifd = inotify_init1(IN_NONBLOCK | IN_CLOEXEC);
    if (watch_ifd < 0) return false;
    if (pipe2(watch_pipe, O_NONBLOCK | O_CLOEXEC)) {
        close(watch_ifd);
        watch_ifd = -1;
        return false;
    }
    if (pthread_create(&watch_tid, NULL, watch_loop, NULL)) {
        close(watch_ifd);
        close(watch_pipe[0]);
        close(watch_pipe[1]);
        watch_ifd = -1;
        return false;
    }
    pthread_detach(watch_tid);
    return true;
}

static void looked(int32_t id) { post(5, id, 0, NULL); }
uint64_t sm_look(int32_t id, const uint8_t *path, size_t n, const void *known) { return smd_look(id, (const char *)path, n, known, looked); }

void sm_unwatch(int32_t id) {
    smd_look_away(id);
    g_mutex_lock(&watch_lock);
    if (watches) {
        WatchEntry *old = g_hash_table_lookup(watches, GINT_TO_POINTER(id));
        if (old) {
            g_hash_table_remove(watches, GINT_TO_POINTER(id));
            release_watch_entry(old);
        }
    }
    g_mutex_unlock(&watch_lock);
}

typedef struct { int32_t id; char path[]; } Later;

// Wait for a drive that does not answer yet, then have the note read and watched as after any change.
static void *watch_later(void *arg) {
    Later *l = arg;
    struct stat st;
    if (!stat(l->path, &st)) post(5, l->id, 0, NULL);
    g_free(l);
    return NULL;
}

// 1: this drive does not tell what happens on it. 2: a watcher could not start. Then the app looks itself.
int32_t sm_watch(int32_t id, const uint8_t *path, size_t n) {
    if (!n || n >= PATH_MAX || memchr(path, 0, n)) return 0;
    g_autofree char *p = g_strndup((const char *)path, n);
    if (!smd_answers(p, n, 0)) {
        Later *l = g_malloc0(sizeof *l + n + 1);
        l->id = id;
        memcpy(l->path, p, n);
        pthread_t t;
        if (pthread_create(&t, NULL, watch_later, l)) g_free(l);
        else pthread_detach(t);
        return 1;
    }
    int32_t doubt = smd_silent(p, n);
    g_autofree char *dir = g_path_get_dirname(p);
    g_autofree char *leaf = g_path_get_basename(p);
    g_mutex_lock(&watch_lock);
    if (!ensure_watcher()) {
        g_mutex_unlock(&watch_lock);
        return doubt | 2;
    }
    struct stat named;
    int fd = -1;
    if (!lstat(p, &named) && S_ISREG(named.st_mode))
        // Only for its name. A file share takes a real open one for a sign to answer from memory.
        fd = open(p, O_PATH | O_CLOEXEC | O_NOFOLLOW);
    WatchEntry *prev = g_hash_table_lookup(watches, GINT_TO_POINTER(id));
    // A read can finish after a rename. Keep the old descriptor until we can
    // either follow that inode or watch a replacement at its name.
    bool follow = fd < 0 && id > 0 && prev && prev->fd >= 0 && prev->path && !strcmp(prev->path, p);
    int dir_wd = inotify_add_watch(watch_ifd, dir,
                                   IN_CREATE | IN_DELETE | IN_MOVED_FROM | IN_MOVED_TO |
                                   IN_CLOSE_WRITE | IN_ATTRIB | IN_DELETE_SELF | IN_MOVE_SELF);
    if (dir_wd < 0) doubt |= 2;
    if (follow) {
        // The folder can be another one by now, under the same name.
        int old = prev->dir_wd;
        prev->dir_wd = dir_wd;
        if (old >= 0 && old != dir_wd && old != prev->file_wd && old != prev->target_dir_wd && !wd_still_used(old, id)) inotify_rm_watch(watch_ifd, old);
        g_mutex_unlock(&watch_lock);
        return doubt;
    }
    int file_wd = inotify_add_watch(watch_ifd, p,
                                    IN_MODIFY | IN_CLOSE_WRITE | IN_ATTRIB | IN_DELETE_SELF | IN_MOVE_SELF);
    if (file_wd < 0 && errno != ENOENT && errno != ENOTDIR) doubt |= 2;
    int target_dir_wd = -1;
    char *target_leaf = NULL;
    char resolved[PATH_MAX];
    if (realpath(p, resolved)) {
        g_autofree char *rdir = g_path_get_dirname(resolved);
        g_autofree char *rleaf = g_path_get_basename(resolved);
        if (rdir && rleaf) {
            if (strcmp(rdir, dir) != 0) {
                target_dir_wd = inotify_add_watch(watch_ifd, rdir,
                                                  IN_CREATE | IN_DELETE | IN_MOVED_FROM | IN_MOVED_TO |
                                                  IN_CLOSE_WRITE | IN_ATTRIB | IN_DELETE_SELF | IN_MOVE_SELF);
                if (target_dir_wd >= 0) target_leaf = g_strdup(rleaf);
                else doubt |= 2;
            } else if (strcmp(rleaf, leaf) != 0) {
                target_leaf = g_strdup(rleaf);
            }
        }
    } else if (!lstat(p, &named) && S_ISLNK(named.st_mode)) {
        char linkbuf[PATH_MAX];
        ssize_t llen = readlink(p, linkbuf, sizeof linkbuf - 1);
        if (llen > 0) {
            linkbuf[llen] = 0;
            g_autofree char *joined = linkbuf[0] == '/' ? g_strdup(linkbuf) : g_build_filename(dir, linkbuf, NULL);
            g_autofree char *ldir = g_path_get_dirname(joined);
            g_autofree char *lleaf = g_path_get_basename(joined);
            if (ldir && lleaf && realpath(ldir, resolved)) {
                if (strcmp(resolved, dir) != 0) {
                    target_dir_wd = inotify_add_watch(watch_ifd, resolved,
                                                      IN_CREATE | IN_DELETE | IN_MOVED_FROM | IN_MOVED_TO |
                                                      IN_CLOSE_WRITE | IN_ATTRIB | IN_DELETE_SELF | IN_MOVE_SELF);
                    if (target_dir_wd >= 0) target_leaf = g_strdup(lleaf);
                } else if (strcmp(lleaf, leaf) != 0) {
                    target_leaf = g_strdup(lleaf);
                }
            }
        }
    }
    WatchEntry *entry = g_new0(WatchEntry, 1);
    entry->id = id;
    entry->fd = fd;
    entry->file_wd = file_wd;
    entry->dir_wd = dir_wd;
    entry->target_dir_wd = target_dir_wd;
    entry->path = g_strdup(p);
    entry->dir = g_strdup(dir);
    entry->leaf = g_strdup(leaf);
    entry->target_leaf = target_leaf;
    g_hash_table_insert(watches, GINT_TO_POINTER(id), entry);
    if (prev) {
        if (prev->file_wd >= 0 && prev->file_wd != file_wd && prev->file_wd != dir_wd && prev->file_wd != target_dir_wd && !wd_still_used(prev->file_wd, id))
            inotify_rm_watch(watch_ifd, prev->file_wd);
        if (prev->dir_wd >= 0 && prev->dir_wd != file_wd && prev->dir_wd != dir_wd && prev->dir_wd != target_dir_wd && !wd_still_used(prev->dir_wd, id))
            inotify_rm_watch(watch_ifd, prev->dir_wd);
        if (prev->target_dir_wd >= 0 && prev->target_dir_wd != file_wd && prev->target_dir_wd != dir_wd && prev->target_dir_wd != target_dir_wd && !wd_still_used(prev->target_dir_wd, id))
            inotify_rm_watch(watch_ifd, prev->target_dir_wd);
        if (prev->fd >= 0) smd_let_go(prev->fd);
        g_free(prev->path);
        g_free(prev->dir);
        g_free(prev->leaf);
        g_free(prev->target_leaf);
        g_free(prev);
    }
    g_mutex_unlock(&watch_lock);
    return doubt;
}

// The old name must be gone and both the descriptor and new name must
// refer to the exact inode the reader opened. Never follow a backup to Trash.
uint64_t sm_moved(int32_t id, const uint8_t *old, size_t n, uint64_t dev, uint64_t ino, int64_t created, uint8_t *out, size_t cap) {
    (void)created;
    if (!n || n >= PATH_MAX || memchr(old, 0, n)) return 0;
    uint64_t result = 0;
    g_mutex_lock(&watch_lock);
    WatchEntry *e = watches ? g_hash_table_lookup(watches, GINT_TO_POINTER(id)) : NULL;
    if (e && e->fd >= 0 && e->path && strlen(e->path) == n && !memcmp(e->path, old, n)) {
        struct stat st;
        if (lstat(e->path, &st) && (errno == ENOENT || errno == ENOTDIR) &&
            !fstat(e->fd, &st) && S_ISREG(st.st_mode) && st.st_nlink == 1 &&
            (uint64_t)st.st_dev == dev && (uint64_t)st.st_ino == ino) {
            char link[64], resolved[PATH_MAX];
            snprintf(link, sizeof link, "/proc/self/fd/%d", e->fd);
            ssize_t len = readlink(link, resolved, sizeof resolved - 1);
            if (len > 0 && (size_t)len <= cap) {
                resolved[len] = 0;
                const char *slash = strrchr(resolved, '/');
                if (!lstat(resolved, &st) && S_ISREG(st.st_mode) &&
                    (uint64_t)st.st_dev == dev && (uint64_t)st.st_ino == ino &&
                    !strstr(resolved, "/.Trash") && !strstr(resolved, "/.Trashes") &&
                    !strstr(resolved, "/Trash/") && (!slash || slash[1] != '.')) {
                    memcpy(out, resolved, (size_t)len);
                    result = (uint64_t)len;
                }
            }
        }
    }
    g_mutex_unlock(&watch_lock);
    return result;
}

int32_t sm_config_watch(const uint8_t *path, size_t n) {
    sm_unwatch(-1);
    if (!n || n >= PATH_MAX || path[0] != '/' || memchr(path, 0, n)) return -1;
    g_autofree char *file = g_strndup((const char *)path, n);
    g_autofree char *dir = g_path_get_dirname(file);
    struct stat st;
    if (!lstat(dir, &st) && !S_ISDIR(st.st_mode)) return -1;
    int found = !lstat(file, &st);
    if (found ? (!S_ISREG(st.st_mode) || st.st_nlink != 1 || st.st_size >= 1000000) : errno != ENOENT) return -1;
    sm_watch(-1, path, n);
    g_mutex_lock(&watch_lock);
    WatchEntry *e = watches ? g_hash_table_lookup(watches, GINT_TO_POINTER(-1)) : NULL;
    bool ok = e && e->dir_wd >= 0 && (!found || e->file_wd >= 0);
    g_mutex_unlock(&watch_lock);
    return found | (ok ? 0 : 2);
}

static void *leave_thread(void *arg) {
    unsigned seconds = (unsigned)(uintptr_t)arg;
    sleep(seconds);
    _exit(0);
    return NULL;
}

void sm_leave_after(uint32_t seconds) {
    pthread_t t;
    if (!pthread_create(&t, NULL, leave_thread, (void *)(uintptr_t)seconds))
        pthread_detach(t);
}

uint32_t sm_confirm_replace(const uint8_t *path, size_t n, uint64_t bytes) {
    if (!dialogs()) return 0;
    g_autofree char *p = g_strndup((const char *)path, n);
    g_autofree char *base = g_path_get_basename(p);
    GtkWidget *alert = gtk_message_dialog_new(
        NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_QUESTION, GTK_BUTTONS_NONE, "Replace \"%s\"?", base);
    gtk_message_dialog_format_secondary_text(
        GTK_MESSAGE_DIALOG(alert),
        "The file now contains %llu bytes. This will replace its contents.",
        (unsigned long long)bytes);
    gtk_dialog_add_buttons(GTK_DIALOG(alert), "Cancel", GTK_RESPONSE_CANCEL, "Replace", GTK_RESPONSE_ACCEPT, NULL);
    int res = gtk_dialog_run(GTK_DIALOG(alert));
    gtk_widget_destroy(alert);
    return res == GTK_RESPONSE_ACCEPT;
}

static GtkFileChooserNative *save_chooser(const char *folder, const char *leaf) {
    GtkFileChooserNative *dialog = gtk_file_chooser_native_new(
        "Save", NULL, GTK_FILE_CHOOSER_ACTION_SAVE, "Save", "Cancel");
    GtkFileChooser *picker = GTK_FILE_CHOOSER(dialog);
    gtk_file_chooser_set_local_only(picker, TRUE);
    gtk_file_chooser_set_do_overwrite_confirmation(picker, TRUE);
    if (folder && *folder) gtk_file_chooser_set_current_folder(picker, folder);
    gtk_file_chooser_set_current_name(picker, leaf);
    GtkFileFilter *filter = gtk_file_filter_new();
    gtk_file_filter_set_name(filter, "Markdown");
    gtk_file_filter_add_pattern(filter, "*.md");
    gtk_file_filter_add_pattern(filter, "*.markdown");
    gtk_file_filter_add_pattern(filter, "*.mdx");
    gtk_file_chooser_add_filter(picker, filter);
    return dialog;
}

// The panels of the other systems add the ending by themselves. If that file exists, Replace is asked afterwards.
static char *with_ending(char *file) {
    const char *leaf = file ? strrchr(file, '/') : NULL;
    if (!leaf || strchr(leaf, '.')) return file;
    char *named = g_strconcat(file, ".md", NULL);
    g_free(file);
    return named;
}

uint64_t sm_save_panel(const uint8_t *root, size_t n, const uint8_t *name, size_t m, uint8_t *out, size_t cap) {
    if (!dialogs()) return 0;
    g_autofree char *folder = n ? g_strndup((const char *)root, n) : NULL;
    g_autofree char *leaf = m ? g_strndup((const char *)name, m) : g_strdup("Untitled.md");
    GtkFileChooserNative *dialog = save_chooser(folder, leaf);
    g_autofree char *file = with_ending(gtk_native_dialog_run(GTK_NATIVE_DIALOG(dialog)) == GTK_RESPONSE_ACCEPT
                                            ? gtk_file_chooser_get_filename(GTK_FILE_CHOOSER(dialog))
                                            : NULL);
    g_object_unref(dialog);
    if (!file) return 0;
    size_t len = strlen(file);
    if (!len || len > cap) return 0;
    memcpy(out, file, len);
    struct stat st;
    bool existing = !lstat(file, &st);
    return len + (existing ? cap : 0);
}

// 0 asks before closing, 1 before reverting, 2 before moving, 3 before sharing.
uint32_t sm_close_choice(const uint8_t *path, size_t n, uint32_t kind) {
    if (!dialogs()) return 0;
    g_autofree char *p = n ? g_strndup((const char *)path, n) : NULL;
    g_autofree char *name = p ? g_path_get_basename(p) : g_strdup("Untitled");
    GtkWidget *alert;
    if (kind == 1) {
        alert = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_QUESTION, GTK_BUTTONS_NONE,
                                       "Revert \"%s\" to the version on disk?", name);
        gtk_dialog_add_buttons(GTK_DIALOG(alert), "Cancel", 0, "Revert", 2, NULL);
    } else if (kind) {
        alert = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_WARNING, GTK_BUTTONS_NONE,
                                       kind == 2 ? "Save \xe2\x80\x9c%s\xe2\x80\x9d before moving?"
                                                 : "Save \xe2\x80\x9c%s\xe2\x80\x9d before sharing?", name);
        gtk_dialog_add_buttons(GTK_DIALOG(alert), "_Cancel", 0, "_Save", 1, NULL);
        gtk_dialog_set_default_response(GTK_DIALOG(alert), 1);
    } else {
        alert = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_WARNING, GTK_BUTTONS_NONE,
                                       "Save changes to \xe2\x80\x9c%s\xe2\x80\x9d?", name);
        if (p && strchr(p, '/')) gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(alert), "%s", p);
        else gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(alert), "Your changes will be lost if you don\xe2\x80\x99t save them.");
        gtk_dialog_add_buttons(GTK_DIALOG(alert), "_Don't Save", 2, "_Cancel", 0, "_Save", 1, NULL);
        gtk_dialog_set_default_response(GTK_DIALOG(alert), 1);
    }
    int res = gtk_dialog_run(GTK_DIALOG(alert));
    gtk_widget_destroy(alert);
    return (res == 1 || res == 2) ? (uint32_t)res : 0;
}

uint32_t sm_save_problem(const uint8_t *path, size_t n, const uint8_t *reason, size_t m, uint32_t kind) {
    if (!dialogs()) return 0;
    g_autofree char *p = n ? g_strndup((const char *)path, n) : NULL;
    g_autofree char *name = p ? g_path_get_basename(p) : g_strdup("Untitled");
    g_autofree char *msg = g_strndup((const char *)reason, m);
    GtkWidget *alert = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_WARNING, GTK_BUTTONS_NONE,
                                              kind == 2 ? "Close \"%s\"?" : "Could not save \"%s\"", name);
    if (p) gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(alert), "%s\n%s", msg, p);
    else gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(alert), "%s", msg);
    if (kind == 1) gtk_dialog_add_button(GTK_DIALOG(alert), "Discard Changes", 3);
    if (kind == 2) gtk_dialog_add_buttons(GTK_DIALOG(alert), "Cancel", 0, "Close", 1, NULL);
    else gtk_dialog_add_buttons(GTK_DIALOG(alert), "Cancel", 0, "Save As…", 2,
                                kind == 1 ? "Recreate File" : "Retry", 1, NULL);
    int res = gtk_dialog_run(GTK_DIALOG(alert));
    gtk_widget_destroy(alert);
    return (res >= 1 && res <= 3) ? (uint32_t)res : 0;
}

#include "../shared/versions.h"

typedef struct {
    GtkWidget *dialog, *position;
    GtkTextView *views[2];
    GtkAdjustment *bars[2];
    const uint64_t *pairs;
    size_t count, index;
    guint first;
    bool moving;
} Versions;

static void version_text(Versions *v, int side, GtkWidget *area, const char *heading, const uint8_t *text, size_t n) {
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 4);
    GtkWidget *scroll = gtk_scrolled_window_new(NULL, NULL);
    GtkWidget *view = gtk_text_view_new();
    GtkWidget *label = gtk_label_new(heading);
    gtk_label_set_mnemonic_widget(GTK_LABEL(label), view);
    gtk_widget_set_halign(label, GTK_ALIGN_START);
    gtk_box_pack_start(GTK_BOX(box), label, FALSE, FALSE, 0);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    gtk_widget_set_size_request(scroll, 200, 120);
    v->views[side] = GTK_TEXT_VIEW(view);
    v->bars[side] = gtk_scrolled_window_get_vadjustment(GTK_SCROLLED_WINDOW(scroll));
    gtk_text_view_set_editable(v->views[side], FALSE);
    gtk_text_view_set_monospace(v->views[side], TRUE);
    gtk_text_view_set_wrap_mode(v->views[side], GTK_WRAP_WORD_CHAR);
    atk_object_set_name(gtk_widget_get_accessible(view), heading);
    GtkTextBuffer *buf = gtk_text_view_get_buffer(v->views[side]);
    gtk_text_buffer_set_text(buf, (const char *)text, (int)n);
    g_autofree char *theme = NULL;
    g_object_get(gtk_settings_get_default(), "gtk-theme-name", &theme, NULL);
    GtkTextTag *mark = gtk_text_buffer_create_tag(buf, "diff", "background", "#f5e3a1", "foreground", "#000000", NULL);
    if (theme && strstr(theme, "HighContrast")) g_object_set(mark, "underline", PANGO_UNDERLINE_DOUBLE, NULL);
    gtk_container_add(GTK_CONTAINER(scroll), view);
    gtk_box_pack_start(GTK_BOX(box), scroll, TRUE, TRUE, 0);
    gtk_box_pack_start(GTK_BOX(area), box, TRUE, TRUE, 0);
}

// Blood counts UTF-16 units and GTK counts letters. Walk each text once and leave a named place behind.
static void version_places(Versions *v, int side) {
    GtkTextBuffer *buf = gtk_text_view_get_buffer(v->views[side]);
    GtkTextIter at;
    gtk_text_buffer_get_start_iter(buf, &at);
    uint64_t units = 0;
    for (size_t i = 0; i < v->count; i++) {
        GtkTextIter start = at;
        for (int end = 0; end < 2; end++) {
            while (units < v->pairs[i * 4 + side * 2 + end] && !gtk_text_iter_is_end(&at)) {
                units += gtk_text_iter_get_char(&at) > 0xffff ? 2 : 1;
                gtk_text_iter_forward_char(&at);
            }
            if (!end) start = at;
            char name[40];
            snprintf(name, sizeof name, "%zu.%d", i, end);
            gtk_text_buffer_create_mark(buf, name, &at, TRUE);
        }
        gtk_text_buffer_apply_tag_by_name(buf, "diff", &start, &at);
    }
}

static double version_y(Versions *v, int side, size_t i, int end) {
    GtkTextBuffer *buf = gtk_text_view_get_buffer(v->views[side]);
    char name[40];
    snprintf(name, sizeof name, "%zu.%d", i, end);
    GtkTextIter at;
    gtk_text_buffer_get_iter_at_mark(buf, &at, gtk_text_buffer_get_mark(buf, name));
    int y, h;
    gtk_text_view_get_line_yrange(v->views[side], &at, &y, &h);
    return gtk_text_iter_is_end(&at) && !gtk_text_iter_starts_line(&at) ? y + h : y;
}

static double version_end(Versions *v, int side) {
    return gtk_adjustment_get_upper(v->bars[side]) - gtk_adjustment_get_page_size(v->bars[side]);
}

static void version_scrolled(GtkAdjustment *bar, gpointer data) {
    Versions *v = data;
    if (v->moving) return;
    int side = bar == v->bars[1];
    g_autofree double *from = g_new(double, v->count * 2 + 1), *to = g_new(double, v->count * 2 + 1);
    for (size_t i = 0; i < v->count * 2; i++) {
        from[i] = version_y(v, side, i / 2, i & 1);
        to[i] = version_y(v, !side, i / 2, i & 1);
    }
    v->moving = true;
    gtk_adjustment_set_value(v->bars[!side], versions_follow(gtk_adjustment_get_value(bar), from, to, v->count * 2,
                                                             version_end(v, side), version_end(v, !side)));
    v->moving = false;
}

static void version_jump(Versions *v, int by) {
    if (!v->count) return;
    v->index = (v->index + v->count + (size_t)by) % v->count;
    g_autofree char *words = g_strdup_printf("Difference %zu of %zu", v->index + 1, v->count);
    gtk_label_set_text(GTK_LABEL(v->position), words);
    v->moving = true;
    for (int side = 0; side < 2; side++) {
        GtkTextBuffer *buf = gtk_text_view_get_buffer(v->views[side]);
        char name[40];
        snprintf(name, sizeof name, "%zu.0", v->index);
        GtkTextIter at;
        gtk_text_buffer_get_iter_at_mark(buf, &at, gtk_text_buffer_get_mark(buf, name));
        gtk_text_buffer_place_cursor(buf, &at);
        // GTK's own scroll to a mark glides, and the other side would follow the glide.
        gtk_adjustment_set_value(v->bars[side], version_y(v, side, v->index, 0) - gtk_adjustment_get_page_size(v->bars[side]) * .15);
    }
    v->moving = false;
}

static void version_back(GtkButton *button, gpointer data) { (void)button; version_jump(data, -1); }
static void version_next(GtkButton *button, gpointer data) { (void)button; version_jump(data, 1); }

static gboolean version_first(gpointer data) {
    Versions *v = data;
    v->first = 0;
    version_jump(v, 0);
    return G_SOURCE_REMOVE;
}

static GtkWidget *versions_dialog(Versions *v, const uint8_t *mine, size_t n, const uint8_t *disk, size_t m,
                                  uint32_t flags, GtkWindow *owner, int width) {
    bool narrow = width <= 600;
    v->dialog = gtk_dialog_new_with_buttons(versions_title(flags), owner, GTK_DIALOG_MODAL,
                                            "Save As…", 53, "Cancel", 0, "Use Disk Version", 61, NULL);
    if (flags & VERSIONS_KEEP) gtk_dialog_add_button(GTK_DIALOG(v->dialog), "Save My Version", 60);
    GtkWidget *area = gtk_dialog_get_content_area(GTK_DIALOG(v->dialog));
    // The title bar can cut a long sentence, and some window managers draw none.
    GtkWidget *title = gtk_label_new(versions_title(flags));
    gtk_widget_set_halign(title, GTK_ALIGN_START);
    gtk_label_set_line_wrap(GTK_LABEL(title), TRUE);
    gtk_container_set_border_width(GTK_CONTAINER(area), 12);
    gtk_box_set_spacing(GTK_BOX(area), 12);
    gtk_box_pack_start(GTK_BOX(area), title, FALSE, FALSE, 0);
    GtkWidget *both = gtk_box_new(narrow ? GTK_ORIENTATION_VERTICAL : GTK_ORIENTATION_HORIZONTAL, 12);
    gtk_box_set_homogeneous(GTK_BOX(both), TRUE);
    version_text(v, 0, both, "Your version", mine, n);
    version_text(v, 1, both, "On disk", disk, m);
    gtk_box_pack_start(GTK_BOX(area), both, TRUE, TRUE, 0);
    GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8);
    v->position = gtk_label_new("");
    gtk_box_pack_start(GTK_BOX(row), v->position, FALSE, FALSE, 0);
    if (v->count > 1) {
        GtkWidget *back = gtk_button_new_with_mnemonic("_Previous"), *next = gtk_button_new_with_mnemonic("_Next");
        g_signal_connect(back, "clicked", G_CALLBACK(version_back), v);
        g_signal_connect(next, "clicked", G_CALLBACK(version_next), v);
        gtk_box_pack_start(GTK_BOX(row), back, FALSE, FALSE, 0);
        gtk_box_pack_start(GTK_BOX(row), next, FALSE, FALSE, 0);
    }
    gtk_box_pack_start(GTK_BOX(area), row, FALSE, FALSE, 0);
    for (int side = 0; side < 2; side++) {
        version_places(v, side);
        g_signal_connect(v->bars[side], "value-changed", G_CALLBACK(version_scrolled), v);
    }
    gtk_window_set_default_size(GTK_WINDOW(v->dialog), narrow ? (width > 440 ? width - 40 : 400) : width < 800 ? width - 40 : 760,
                                narrow ? 520 : 460);
    gtk_dialog_set_default_response(GTK_DIALOG(v->dialog), 53);
    gtk_widget_show_all(v->dialog);
    version_jump(v, 0);
    // Places are only right once both texts have their width.
    v->first = g_idle_add(version_first, v);
    return v->dialog;
}

void sm_frame(uint64_t host, float *out, size_t n);

int32_t sm_compare(uint64_t host, const uint8_t *draft, size_t n, const uint8_t *file, size_t m,
                   const uint64_t *pairs, size_t count, uint32_t flags) {
    if (!dialogs()) return 0;
    float frame[4] = {0, 0, 800, 600};
    sm_frame(host, frame, 4);
    Versions v = {.pairs = pairs, .count = count / 4};
    GtkWidget *dialog = versions_dialog(&v, draft, n, file, m, flags, NULL, (int)frame[2]);
    int res = gtk_dialog_run(GTK_DIALOG(dialog));
    if (v.first) g_source_remove(v.first);
    gtk_widget_destroy(dialog);
    return res == 53 || res == 61 || (res == 60 && flags & VERSIONS_KEEP) ? res : 0;
}
