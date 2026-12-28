#define _GNU_SOURCE
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>

typedef struct {
    uint64_t device, inode, size;
    int64_t modified, changed, created;
    uint64_t mode, links, writable;
} Identity;

#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
#include <string.h>
#include <limits.h>

static int64_t ns(struct timespec t) { return t.tv_sec * 1000000000LL + t.tv_nsec; }
static Identity identity(struct stat s, const char *path) {
    return (Identity){s.st_dev,          s.st_ino,   s.st_size, ns(s.st_mtim), ns(s.st_ctim), 0,
                      s.st_mode & 07777, s.st_nlink, (s.st_mode & 0222) && !access(path, W_OK)};
}
static int path(char *p, const char *s, size_t n) {
    if (!n || n >= PATH_MAX || memchr(s, 0, n)) return 0;
    memcpy(p, s, n);
    p[n] = 0;
    return 1;
}

int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {
    char p[PATH_MAX], link[64];
    struct stat st;
    if (!path(p, s, n)) return -8;
    if ((follow ? stat(p, &st) : lstat(p, &st)))
        return errno == ENOENT || errno == ENOTDIR ? -1 : errno == EACCES ? -2 : -9;
    if (!S_ISREG(st.st_mode)) return -7;
    int fd = open(p, O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOCTTY | (follow ? 0 : O_NOFOLLOW));
    if (fd < 0) return errno == EACCES ? -2 : -9;
    snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
    ssize_t len = readlink(link, target, cap);
    if (len < 1 || (size_t)len >= cap || fstat(fd, &st) || !S_ISREG(st.st_mode)) {
        close(fd);
        return -8;
    }
    target[len] = 0;
    *id = identity(st, p);
    return fd;
}

int smd_load(int fd, const char *s, size_t n, const Identity *id, char *out, size_t len) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p, s, n) || len > id->size) return -8;
    while (len) {
        ssize_t got = read(fd, out, len);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) return -6;
        out += got;
        len -= got;
    }
    if (fstat(fd, &st)) return -6;
    Identity file = identity(st, p);
    if (stat(p, &st)) return -6;
    Identity name = identity(st, p);
    return memcmp(&file, id, sizeof file) || memcmp(&name, id, sizeof name) ? -6 : 0;
}
int smd_close(int fd) { return close(fd); }
uint64_t smd_nonce(void) { return ((uint64_t)arc4random() << 32) | arc4random(); }

// No write or recovery service. Return store.Problem.Unsupported.
// session.open requires an initial record before it will accept input.
// Only that private stream can exist, in anonymous memory until close.
// No directory creation, publication, rename, unlink or recovery on Linux.
#include <sys/mman.h>
#include <sys/syscall.h>
#include <linux/openat2.h>
static int draft_dir(const char *s, size_t n) {
    return (n >= 7 && !memcmp(s + n - 7, "/drafts", 7)) || (n >= 8 && !memcmp(s + n - 8, "/.drafts", 8));
}
static int draft(const char *s, size_t n) {
    const char *p = memrchr(s, '/', n);
    if (!p || !draft_dir(s, p - s) || n - (p - s) < 12 || memcmp(p, "/draft-", 7)) return 0;
    for (p += 7; p < s + n - 4; p++)
        if (*p < '0' || *p > '9') return 0;
    return !memcmp(p, ".smd", 4);
}
static int memory_stream(int fd) { return fcntl(fd, F_GET_SEALS) >= 0; }
int smd_create(const char *s, size_t n) {
    if (!draft(s, n)) return -5;
    int fd = memfd_create("simplemd-volatile", MFD_CLOEXEC);
    return fd < 0 ? -9 : fd;
}
int smd_write(int fd, const char *data, size_t len) {
    if (!memory_stream(fd)) return -5;
    return write(fd, data, len) == (ssize_t)len ? 0 : -9;
}
int smd_flush(int fd) { return memory_stream(fd) ? 0 : -5; }
int smd_verify_name(int fd, const char *s, size_t n) { return draft(s, n) && memory_stream(fd) ? 0 : -5; }
int smd_private(const char *s, size_t n) { return draft_dir(s, n) ? 0 : -5; }
int smd_sync(const char *s, size_t n) { return draft_dir(s, n) ? 0 : -5; }
int smd_reserve(const char *s, size_t n, uint64_t bytes, int replacing) {
    if (!draft_dir(s, n)) return -5;
    int fd = memfd_create("simplemd-reservation", MFD_CLOEXEC);
    return fd < 0 ? -9 : fd;
}
int smd_remove(const char *s, size_t n) { return draft(s, n) ? 0 : -5; }
int smd_metadata(int fd, const char *s, size_t n, const Identity *id, char *names, size_t cap) { return -5; }
int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) { return -5; }
int smd_claim(const char *s, size_t n) { return -5; }
int smd_elsewhere(const char *s, size_t n, const Identity *id) { return 1; }
int smd_remove_version(const char *s, size_t n, const Identity *id) { return -5; }

uint32_t sm_allowed(const uint8_t *root, size_t n, const uint8_t *name, size_t m) {
    char a[PATH_MAX], b[PATH_MAX], base[PATH_MAX], file[PATH_MAX];
    if (!path(a, (char *)root, n) || !path(b, (char *)name, m) || !realpath(a, base)) return 0;
    char *leaf = strrchr(b, '/');
    if (!leaf || !strcmp(leaf, "/.") || !strcmp(leaf, "/..")) return 0;
    *leaf = 0;
    if (!realpath(b, file)) return 0;
    n = strlen(base);
    return n > 1 && !strncmp(base, file, n) && (!file[n] || file[n] == '/');
}
uint64_t sm_config_target(const uint8_t *name, size_t n, uint8_t *out, size_t cap) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p, (char *)name, n) || *p != '/' || n > cap) return 0;
    if (lstat(p, &st)) {
        if (errno != ENOENT) return 0;
    } else if (S_ISLNK(st.st_mode)) {
        char real[PATH_MAX];
        if (!realpath(p, real) || strlen(real) > cap || stat(real, &st) || !S_ISREG(st.st_mode)) return 0;
        const char *home = getenv("HOME");
        if (home && !strncmp(real, home, strlen(home)) && !strncmp(real + strlen(home), "/.config/simplemd/", 18))
            return 0;
        n = strlen(real);
        memcpy(p, real, n);
    } else if (!S_ISREG(st.st_mode))
        return 0;
    memcpy(out, p, n);
    return n;
}
// Return -1 only for a target that is not there, -2 for one we did not look at.
// Walk below the open document only. No symlink, device, FIFO or mount crossing below its folder.
// The folder itself may be a link: the user opened it, not the document.
int64_t sm_local_target(const uint8_t *base, size_t n, const uint8_t *path, size_t m, uint8_t *out, size_t cap) {
    if (n < 2 || n >= PATH_MAX || base[0] != '/' || !m || m >= PATH_MAX || path[0] == '/' || memchr(base, 0, n) ||
        memchr(path, 0, m))
        return -2;
    char root[PATH_MAX], name[PATH_MAX];
    memcpy(root, base, n);
    root[n] = 0;
    memcpy(name, path, m);
    name[m] = 0;
    int flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK;
    int fd = open(root, O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_DIRECTORY);
    if (fd < 0) return -2;
    int64_t result = -2;
    struct stat dir, st;
    if (fstat(fd, &dir)) goto done;
    char *tail = name, *part;
    while ((part = strsep(&tail, "/"))) {
        if (!*part || !strcmp(part, "..")) goto done;
        if (!strcmp(part, ".") && tail) continue;
        if (fstatat(fd, part, &st, AT_SYMLINK_NOFOLLOW)) {
            if (errno == ENOENT || errno == ENOTDIR) result = -1;
            goto done;
        }
        if (st.st_dev != dir.st_dev || (tail ? !S_ISDIR(st.st_mode) : !S_ISREG(st.st_mode))) goto done;
        if (!tail && !cap) {
            result = 0;
            goto done;
        }
        int next = openat(fd, part, flags | (tail ? O_DIRECTORY : 0));
        if (next < 0) goto done;
        close(fd);
        fd = next;
        struct stat current;
        if (fstat(fd, &current) || current.st_dev != dir.st_dev || current.st_ino != st.st_ino) goto done;
    }
    if (st.st_size < 0 || (uint64_t)st.st_size >= cap || st.st_nlink != 1) goto done;
    size_t used = 0;
    while (used < cap) {
        ssize_t got = read(fd, out + used, cap - used);
        if (got < 0) goto done;
        if (!got) {
            if ((off_t)used == st.st_size) result = (int64_t)used;
            break;
        }
        used += (size_t)got;
    }
done:
    close(fd);
    return result;
}
uint32_t sm_context_target(const uint8_t *root, size_t n, const uint8_t *relative, size_t m) {
    if (sm_local_target(root, n, relative, m, NULL, 0) == 0) return 1;
    char base[PATH_MAX], name[PATH_MAX];
    if (!path(base, (char *)root, n) || !path(name, (char *)relative, m) || base[0] != '/' || name[0] == '/')
        return 0;
    int fd = open(base, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) return 0;
    struct open_how how = {.flags = O_RDONLY | O_DIRECTORY | O_CLOEXEC,
                           .resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_XDEV};
    int dir = syscall(SYS_openat2, fd, name, &how, sizeof how);
    close(fd);
    if (dir < 0) return 0;
    close(dir);
    return 2;
}
