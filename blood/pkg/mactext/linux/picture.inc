#include <gdk-pixbuf/gdk-pixbuf.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <linux/openat2.h>
#include <unistd.h>

extern uint64_t sm_project(const uint8_t *, size_t, uint8_t *, size_t) __attribute__((weak));
uint64_t smt_picture_root(const uint8_t *folder, uint64_t n, uint8_t *out, uint64_t cap) {
    if (!sm_project) return 0;
    uint64_t got = sm_project(folder, n, out, cap);
    if (got > 1 && !out[0]) {
        // A package manifest alone is not a grant to embed sibling files.
        if (got - 1 + 6 >= PATH_MAX) return 0;
        char git[PATH_MAX];
        memcpy(git, out + 1, got - 1);
        memcpy(git + got - 1, "/.git", 6);
        struct stat st;
        if (lstat(git, &st) || !(S_ISDIR(st.st_mode) || S_ISREG(st.st_mode))) return 0;
    }
    return got;
}
uint64_t smt_real_folder(const uint8_t *folder, uint64_t len, uint8_t *out, uint64_t cap) {
    char name[PATH_MAX], real[PATH_MAX];
    if (len >= sizeof name || memchr(folder, 0, len)) return 0;
    memcpy(name, folder, len);
    name[len] = 0;
    if (!realpath(name, real) || strlen(real) > cap) return 0;
    memcpy(out, real, strlen(real));
    return strlen(real);
}
// Decode only bounded local streams. Give the decoder no filename or
// base URI, so an embedded reference cannot read other files.
static void dimensions(GdkPixbufLoader *loader, int w, int h, gpointer data) {
    float *out = data;
    if (w > 0 && h > 0 && (int64_t)w * h <= 150000000) {
        out[0] = w;
        out[1] = h;
    } else
        out[0] = out[1] = 0;
    gdk_pixbuf_loader_set_size(loader, 1, 1);
}
extern int sm_picture_fd(uint64_t) __attribute__((weak));
// The size that was checked is the most that is read: the file can grow meanwhile.
// Returns whether all of it arrived.
int smt_feed_picture(GdkPixbufLoader *loader, int fd, GByteArray *copy, const float *stop) {
    struct stat st;
    if (fstat(fd, &st) || st.st_size <= 0 || st.st_size > 25 * 1024 * 1024) return 0;
    size_t left = st.st_size;
    uint8_t buf[16384];
    while (left && !(stop && *stop)) {
        ssize_t got = read(fd, buf, MIN(sizeof buf, left));
        if (got <= 0 || !gdk_pixbuf_loader_write(loader, buf, got, NULL)) return 0;
        if (copy) g_byte_array_append(copy, buf, got);
        left -= got;
    }
    return !left;
}
static int picture(const uint8_t *path, size_t n, float *size) {
    size[0] = size[1] = 0;
    int web = n>4 && !memcmp(path, "web:", 4) && sm_picture_fd;
    if (!n || (!web && *path != '/') || n >= PATH_MAX || memchr(path, 0, n)) return -1;
    g_autofree char *name = g_strndup((char *)path, n);
    struct open_how how = {.flags = O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOCTTY, .resolve = RESOLVE_NO_SYMLINKS};
    int fd = web ? sm_picture_fd(g_ascii_strtoull(name+4,NULL,10)) : syscall(SYS_openat2, AT_FDCWD, name, &how, sizeof how);
    if (fd < 0) {
        if (errno != ENOENT && errno != ENOTDIR) size[0] = -1;
        return -1;
    }
    struct stat st;
    bool svg = n >= 4 && !g_ascii_strncasecmp(name + n - 4, ".svg", 4);
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size <= 0 || st.st_size > 25 * 1024 * 1024 ||
        (svg && st.st_size >= 8 * 1024 * 1024)) {
        size[0] = -1;
        close(fd);
        return -1;
    }
    GdkPixbufLoader *loader = gdk_pixbuf_loader_new();
    g_signal_connect(loader, "size-prepared", G_CALLBACK(dimensions), size);
    smt_feed_picture(loader, fd, NULL, size);
    gdk_pixbuf_loader_close(loader, NULL);
    GdkPixbuf *image = gdk_pixbuf_loader_get_pixbuf(loader);
    const char *orientation = image ? gdk_pixbuf_get_option(image, "orientation") : NULL;
    if (orientation && atoi(orientation) >= 5) {
        float w = size[0];
        size[0] = size[1];
        size[1] = w;
    }
    g_object_unref(loader);
    if (size[0] <= 0 || lseek(fd, 0, SEEK_SET) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}
uint32_t smt_picture_size(const uint8_t *path, uint64_t n, float *out) {
    int fd = picture(path, n, out);
    if (fd < 0) return 0;
    close(fd);
    return 1;
}
uint32_t smt_picture_pixels(const uint8_t *path, uint64_t n, uint32_t w, uint32_t h, uint8_t *out, uint64_t cap) {
    if (!w || !h || w > 16384 || h > 16384 || cap < 4ULL * w * h) return 0;
    float size[2];
    int fd = picture(path, n, size);
    if (fd < 0) return 0;
    GdkPixbufLoader *loader = gdk_pixbuf_loader_new();
    gdk_pixbuf_loader_set_size(loader, w, h);
    int whole = smt_feed_picture(loader, fd, NULL, NULL);
    close(fd);
    int ok = gdk_pixbuf_loader_close(loader, NULL) && whole;
    GdkPixbuf *source = ok ? gdk_pixbuf_loader_get_pixbuf(loader) : NULL;
    GdkPixbuf *image = source ? gdk_pixbuf_apply_embedded_orientation(source) : NULL;
    g_object_unref(loader);
    if (!image) return 0;
    if (gdk_pixbuf_get_width(image) != (int)w || gdk_pixbuf_get_height(image) != (int)h) {
        GdkPixbuf *scaled = gdk_pixbuf_scale_simple(image, w, h, GDK_INTERP_BILINEAR);
        g_object_unref(image);
        image = scaled;
        if (!image) return 0;
    }
    int channels = gdk_pixbuf_get_n_channels(image);
    for (unsigned y = 0; y < h; y++) {
        const uint8_t *p = gdk_pixbuf_read_pixels(image) + y * gdk_pixbuf_get_rowstride(image);
        for (unsigned x = 0; x < w; x++, p += channels, out += 4) {
            out[3] = channels == 4 ? p[3] : 255;
            for (int k = 0; k < 3; k++) out[k] = (p[k] * out[3] + 127) / 255;
        }
    }
    g_object_unref(image);
    return 1;
}
