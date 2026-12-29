#include <sys/syscall.h>
#include <linux/openat2.h>
#include <gdk-pixbuf/gdk-pixbuf.h>

static int local_open(const char *path, int flags) {
    struct open_how how = {.flags = flags | O_NONBLOCK | O_CLOEXEC | O_NOCTTY,
                           .resolve = RESOLVE_NO_SYMLINKS};
    return syscall(SYS_openat2, AT_FDCWD, path, &how, sizeof how);
}
static const char insert_types[] = "png jpg jpeg gif webp svg avif";
uint32_t sm_insert_filter(const uint8_t *types, size_t n) {
    return offscreen && n == strlen(insert_types) && !memcmp(types, insert_types, n);
}
static char *panel_path;
static GBytes *private_png;
extern uint32_t sm_allowed(const uint8_t *, size_t, const uint8_t *, size_t);
uint32_t sm_test_image(const uint8_t *path, size_t n, uint32_t panel) {
    const char *root = getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    if (!offscreen || !root || !sm_allowed((uint8_t *)root, strlen(root), path, n))
        return 0;
    g_autofree char *file = g_strndup((char *)path, n);
    if (panel) {
        g_free(panel_path);
        panel_path = g_steal_pointer(&file);
        return 1;
    }
    int fd = local_open(file, O_RDONLY);
    if (fd < 0)
        return 0;
    struct stat info;
    GMappedFile *mapped = NULL;
    if (!fstat(fd, &info) && S_ISREG(info.st_mode) && info.st_size <= 26 * 1024 * 1024)
        mapped = g_mapped_file_new_from_fd(fd, FALSE, NULL);
    close(fd);
    if (!mapped)
        return 0;
    g_clear_pointer(&private_png, g_bytes_unref);
    private_png = g_mapped_file_get_bytes(mapped);
    g_mapped_file_unref(mapped);
    return 1;
}
uint64_t sm_board_image(uint8_t *out, size_t cap) {
    extern uint64_t sml_board_image(uint8_t *, size_t);
    if (!offscreen)
        return sml_board_image(out, cap);
    if (!private_png)
        return 0;
    size_t n;
    const void *data = g_bytes_get_data(private_png, &n);
    if (!cap)
        return n;
    if (n != cap)
        return 0;
    memcpy(out, data, n);
    return n;
}
uint64_t sm_image_path(const uint8_t *folder, size_t n, uint8_t *out, size_t cap) {
    g_autofree char *path = g_steal_pointer(&panel_path);
    if (!offscreen) {
        g_autofree char *dir = n ? g_strndup((char *)folder, n) : NULL;
        path = choose_file(dir, NULL, insert_types, true);
    }
    if (!path || strlen(path) > cap)
        return 0;
    memcpy(out, path, strlen(path));
    return strlen(path);
}

// Create one new attachment. Never open an existing file for writing,
// and keep each parent pinned while opening the next directory.
uint32_t sm_asset(const uint8_t *root, size_t n, const uint8_t *relative, size_t len, const uint8_t *bytes,
                  size_t size) {
    if (!n || root[0] != '/' || !len || !size || size > 25 * 1024 * 1024 || memchr(root, 0, n) ||
        memchr(relative, 0, len))
        return 0;
    g_autofree char *folder = g_strndup((char *)root, n);
    g_autofree char *name = g_strndup((char *)relative, len);
    g_auto(GStrv) parts = g_strsplit(name, "/", -1);
    if (!parts[0] || !parts[1])
        return 0;
    for (unsigned i = 0; parts[i]; ++i)
        if (!*parts[i] || !strcmp(parts[i], ".") || !strcmp(parts[i], ".."))
            return 0;
    int dir = local_open(folder, O_DIRECTORY | O_RDONLY);
    if (dir < 0)
        return 0;
    unsigned i = 0;
    for (; parts[i + 1]; i++) {
        bool made = !mkdirat(dir, parts[i], 0755);
        if (!made && errno != EEXIST) {
            close(dir);
            return 0;
        }
        if (made) fsync(dir);
        int next = openat(dir, parts[i], O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC | O_RDONLY);
        close(dir);
        if (next < 0)
            return 0;
        dir = next;
    }
    int fd = openat(dir, parts[i], O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0) {
        close(dir);
        return 0;
    }
    while (size) {
        ssize_t wrote = write(fd, bytes, size);
        if (wrote < 0 && errno == EINTR)
            continue;
        if (wrote <= 0)
            break;
        bytes += wrote;
        size -= wrote;
    }
    // The note that links to this picture is flushed when it is saved, so the picture goes first.
    bool whole = !size && !fsync(fd);
    whole = !close(fd) && whole;
    // The file is ours: O_EXCL made it above.
    if (!whole)
        unlinkat(dir, parts[i], 0);
    fsync(dir);
    close(dir);
    return whole;
}
