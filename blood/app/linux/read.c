#define _GNU_SOURCE
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
#include <string.h>
#include <limits.h>
#include <sys/syscall.h>
#include <linux/openat2.h>

static int path(char *p, const char *s, size_t n) {
    if (!n || n >= PATH_MAX || memchr(s, 0, n)) return 0;
    memcpy(p, s, n);
    p[n] = 0;
    return 1;
}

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
        st = current;
    }
    if (!S_ISREG(st.st_mode) || st.st_size < 0 || (uint64_t)st.st_size >= cap || st.st_nlink != 1) goto done;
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
