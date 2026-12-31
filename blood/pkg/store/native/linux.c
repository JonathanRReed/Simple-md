#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/vfs.h>
#include <sys/xattr.h>
#include <sys/ioctl.h>
#include <sys/file.h>
#include <sys/random.h>
#include <sys/sysmacros.h>
#include <linux/fs.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
#include <stdlib.h>
#include <stdio.h>
#include <dirent.h>
#include <pthread.h>
#include <time.h>
#include <signal.h>

typedef struct {
    int fd;
    uint64_t device, inode;
    int follow;
} TrackedFd;

static pthread_mutex_t track_lock = PTHREAD_MUTEX_INITIALIZER;
static TrackedFd *tracked_fds;
static size_t tracked_count;
static size_t tracked_cap;

static void track_add(int fd, uint64_t device, uint64_t inode, int follow) {
    pthread_mutex_lock(&track_lock);
    for (size_t i = 0; i < tracked_count; i++) {
        if (tracked_fds[i].fd == fd) {
            tracked_fds[i].device = device;
            tracked_fds[i].inode = inode;
            tracked_fds[i].follow = follow;
            pthread_mutex_unlock(&track_lock);
            return;
        }
    }
    if (tracked_count == tracked_cap) {
        size_t next = tracked_cap ? tracked_cap * 2 : 128;
        TrackedFd *grown = realloc(tracked_fds, next * sizeof *grown);
        if (!grown) {
            pthread_mutex_unlock(&track_lock);
            return;
        }
        tracked_fds = grown;
        tracked_cap = next;
    }
    tracked_fds[tracked_count++] = (TrackedFd){fd, device, inode, follow};
    pthread_mutex_unlock(&track_lock);
}

static int track_follow(int fd) {
    int follow = 1;
    pthread_mutex_lock(&track_lock);
    for (size_t i = 0; i < tracked_count; i++) {
        if (tracked_fds[i].fd == fd) {
            follow = tracked_fds[i].follow;
            break;
        }
    }
    pthread_mutex_unlock(&track_lock);
    return follow;
}

static void track_del(int fd) {
    pthread_mutex_lock(&track_lock);
    for (size_t i = 0; i < tracked_count; i++) {
        if (tracked_fds[i].fd == fd) {
            tracked_fds[i] = tracked_fds[--tracked_count];
            break;
        }
    }
    pthread_mutex_unlock(&track_lock);
}

typedef struct {
    uint64_t device, inode, size;
    int64_t modified, changed, created;
    uint64_t mode, links, writable;
} Identity;

static _Thread_local int last_error;

static int error(void) {
    last_error = errno;
    switch (errno) {
        case ENOENT: case ENOTDIR: return -1;
        case EROFS: case EPERM: case EACCES: return -2;
        case EDQUOT: case ENOSPC: return -3;
        case EEXIST: return -4;
        case EXDEV: return -10;
        case ENOTSUP: case ENOSYS: return -5;
        case EWOULDBLOCK: case ELOOP: return -6;
        case ENAMETOOLONG: return -8;
        default: return -9;
    }
}

static int path(char *dst, const char *s, size_t n) {
    if (!n || n >= PATH_MAX || memchr(s, 0, n)) return 0;
    memcpy(dst, s, n);
    dst[n] = 0;
    return 1;
}

static int64_t ns(struct timespec t) { return (int64_t)t.tv_sec * 1000000000LL + (int64_t)t.tv_nsec; }

static int64_t birthtime_fd(int fd, int *has_btime) {
    struct statx sx;
    if (statx(fd, "", AT_EMPTY_PATH, STATX_BTIME, &sx) == 0 && (sx.stx_mask & STATX_BTIME)) {
        if (has_btime) *has_btime = 1;
        return (int64_t)sx.stx_btime.tv_sec * 1000000000LL + (int64_t)sx.stx_btime.tv_nsec;
    }
    if (has_btime) *has_btime = 0;
    return 0;
}

static Identity identity(struct stat s, int64_t created) {
    return (Identity){
        (uint64_t)s.st_dev, (uint64_t)s.st_ino, (uint64_t)s.st_size,
        ns(s.st_mtim), ns(s.st_ctim), created,
        (uint64_t)(s.st_mode & 07777), (uint64_t)s.st_nlink, 0
    };
}

// A Samba share. For one unchanged file it can report two times in turn for as long as somebody
// has the file open: the moment this computer wrote it, and the moment the server did.
#define SHARE 0x20000

static int share_type(struct statfs fs) { return (uint32_t)fs.f_type == 0xFE534D42u || (uint32_t)fs.f_type == 0xFF534D42u || fs.f_type == 0x517B; }
static int on_share(int fd) { struct statfs fs; return !fstatfs(fd, &fs) && share_type(fs); }
static int share_at(const char *p) { struct statfs fs; return !statfs(p, &fs) && share_type(fs); }

static int same(Identity a, Identity b) {
    // An empty file has no stable inode on exFAT and FAT.
    return a.device == b.device && (a.inode == b.inode || !a.size) && a.size == b.size &&
        a.modified == b.modified && a.changed == b.changed && a.links == b.links && (a.mode & 07777) == (b.mode & 07777);
}

// Whether the disk itself refuses writing. A drive that is away gives another error.
static int refused(const char *p, int how) { return access(p, how) && (errno == EACCES || errno == EPERM || errno == EROFS || errno == ETXTBSY); }

static int is_immutable(int fd) {
    int flags = 0;
    if (ioctl(fd, FS_IOC_GETFLAGS, &flags) == 0)
        return (flags & (FS_IMMUTABLE_FL | FS_APPEND_FL)) != 0;
    return 0;
}

static int fd_path(int fd, const struct stat *st, char *out, size_t cap) {
    if (cap < 2) return -8;
    size_t limit = cap < PATH_MAX ? cap : PATH_MAX;
    char link[64];
    snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
    ssize_t len = readlink(link, out, limit);
    if (len < 0) return error();
    if (len == 0 || (size_t)len >= limit) return -8;
    out[len] = 0;
    struct stat named;
    if (lstat(out, &named)) return errno == ENOENT ? -1 : error();
    if (named.st_dev != st->st_dev || named.st_ino != st->st_ino) return -6;
    return 0;
}

#include "answers.h"
#include "leftovers.h"
#include "late.h"

// While a file on a share is open, this computer goes on answering from memory and through that
// open file, long after somebody else wrote into the note or put another file in its place. Only an
// open with a flag that no other one has asks the server by name. So a direct one is never kept:
// giving back a lock that nobody holds makes the kernel really close it.
static void ask_server(int fd) {
    struct statx now;
    if (on_share(fd)) statx(fd, "", AT_EMPTY_PATH | AT_STATX_FORCE_SYNC, STATX_BASIC_STATS, &now);
}

// A share keeps a file open for a while after its last close, and then it can't really be removed.
// Giving back a lock that nobody holds makes the kernel close it at once.
static int close_now(int fd) {
    struct flock none = {.l_type = F_UNLCK};
    if (on_share(fd)) fcntl(fd, F_SETLK, &none);
    return close(fd);
}

static int open_on_server(const char *p, int flags) {
    int fd = open_note(p, flags | O_DIRECT);
    if (fd < 0 && errno == EINVAL) fd = open_note(p, flags);
    if (fd < 0) return fd;
    struct flock none = {.l_type = F_UNLCK};
    fcntl(fd, F_SETLK, &none);
    ask_server(fd);
    // For a share that knows no direct reading.
    posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
    return fd;
}

// Whether this drive tells nobody here what another computer does on it: SMB, NFS, 9P, AFS, Ceph,
// shared folders of a virtual machine, and FUSE unless a disk of this computer is behind it.
static int silent_type(struct statfs fs, dev_t device) {
    switch ((uint32_t)fs.f_type) {
        case 0x6969: case 0x01021997: case 0x5346414F: case 0x73757245: case 0x00C36400: case 0x786F4256: case 0xBACBACBC: return 1;
        case 0x65735546: return !major(device);
    }
    return share_type(fs);
}
// A note on a network drive is only read for now. store.save has the other half. NFS, Coda, AFS, Ceph, SMB.
#define NETWORK 0x40000
static int network_type(struct statfs fs) {
    switch ((uint32_t)fs.f_type) { case 0x6969: case 0x73757245: case 0x5346414F: case 0x00C36400: return 1; }
    return share_type(fs);
}
int smd_network(const char *s, size_t n) {
    char p[PATH_MAX];
    struct statfs fs;
    return path(p, s, n) && !statfs(p, &fs) && network_type(fs);
}
int smd_silent(const char *s, size_t n) {
    char p[PATH_MAX];
    struct statfs fs;
    struct stat st;
    if (!path(p, s, n)) return 0;
    if (!statfs(p, &fs) && !stat(p, &st)) return silent_type(fs, st.st_dev);
    char *last = strrchr(p, '/');
    if (!last) return 0;
    last[last == p] = 0;
    return !statfs(p, &fs) && !stat(p, &st) && silent_type(fs, st.st_dev);
}

// The note as the drive has it now, all zeros if it is not there. 0 if the drive does not say.
// Opening asks an SMB or NFS server. Anywhere else an open could fetch the text of a note from the cloud.
static int look_at(const char *p, Identity *now) {
    struct statfs fs;
    struct stat st;
    struct statx fresh;
    int known = !statfs(p, &fs), share = known && share_type(fs), failed;
    if (share || (known && fs.f_type == 0x6969)) {
        int flags = O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOCTTY, fd = share ? open_on_server(p, flags) : open_note(p, flags);
        failed = fd < 0 || fstat(fd, &st);
        int e = errno;
        if (fd >= 0) close(fd);
        errno = e;
    } else {
        statx(AT_FDCWD, p, AT_STATX_FORCE_SYNC, STATX_BASIC_STATS, &fresh);
        failed = stat(p, &st);
    }
    if (failed) return errno == ENOENT || errno == ENOTDIR;
    if (S_ISREG(st.st_mode)) *now = identity(st, 0);
    return 1;
}
#include "looks.h"

#define FOLLOW_NAME 2

int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p, s, n) || cap < 2) return -8;
    if (window_thread() && !smd_answers(s, n, 1)) return -13;
    // A link loop on open cannot be resolved by waiting for a writer.
    if ((follow ? stat(p, &st) : lstat(p, &st))) return follow == 1 && errno == ELOOP ? -8 : error();
    if (!S_ISREG(st.st_mode)) return -7;
    int flags = O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOCTTY | (follow ? 0 : O_NOFOLLOW);
    int fd = share_at(p) ? open_on_server(p, flags) : open_note(p, flags);
    if (fd < 0) return error();
    if (fstat(fd, &st)) {
        int e = error(); close(fd); return e;
    }
    if (!S_ISREG(st.st_mode)) { close(fd); return -7; }
    int prc = fd_path(fd, &st, target, cap);
    if (prc < 0) { close(fd); return prc; }
    *id = identity(st, birthtime_fd(fd, NULL));
    if (on_share(fd)) id->mode |= SHARE;
    struct statvfs vfs;
    int rofs = fstatvfs(fd, &vfs) == 0 && (vfs.f_flag & ST_RDONLY);
    id->writable = !rofs && !is_immutable(fd) && !refused(p, W_OK);
    if (id->writable && geteuid() == 0 && !(st.st_mode & 0222)) id->writable = 0;
    char parent[PATH_MAX];
    strcpy(parent, target);
    char *last = strrchr(parent, '/');
    if (last) {
        last[last == parent] = 0;
        if (refused(parent, W_OK | X_OK)) id->writable = 0;
        else if (geteuid() == 0) {
            struct stat pst;
            if (stat(parent, &pst) || !(pst.st_mode & 0222)) id->writable = 0;
        }
    }
    struct statfs fs;
    if (!fstatfs(fd, &fs) && network_type(fs)) { id->mode |= NETWORK; id->writable = 0; }
    // The window keeps this one for as long as the note is open, only to ask for its name. A real
    // open file on a share would make every later read answer from memory.
    if (follow == FOLLOW_NAME && on_share(fd)) {
        char link[64];
        snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
        int name = open(link, O_PATH | O_CLOEXEC), failed = name < 0 ? error() : 0;
        close(fd);
        if (failed) return failed;
        fd = name;
    }
    track_add(fd, id->device, id->inode, follow);
    only_read(fd);
    return fd;
}

int smd_load(int fd, const char *s, size_t n, const Identity *id, char *out, size_t len) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p, s, n)) return -8;
    int follow = track_follow(fd);
    while (len) {
        ssize_t nr = read(fd, out, len);
        if (nr < 0 && errno == EINTR) continue;
        if (nr < 0) return error();
        if (!nr) return -6;
        out += nr; len -= (size_t)nr;
    }
    ask_server(fd);
    if (fstat(fd, &st) || !same(*id, identity(st, 0)) ||
        (follow ? stat(p, &st) : lstat(p, &st)) || !S_ISREG(st.st_mode) ||
        !same(*id, identity(st, 0))) return -6;
    return 0;
}

int smd_close(int fd) {
    track_del(fd);
    staged_fd(NULL, fd, -1);
    return close_apart(fd);
}

int smd_last_error(void) { int e = last_error; last_error = 0; return e; }

uint64_t smd_nonce(void) {
    uint64_t n = 0;
    size_t got = 0;
    while (got < sizeof n) {
        ssize_t r = getrandom(((char *)&n) + got, sizeof n - got, 0);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) abort();
        got += (size_t)r;
    }
    return n;
}

static int strip_acl(int fd, mode_t mode) {
    ssize_t acl_len = fgetxattr(fd, "system.posix_acl_access", NULL, 0);
    if (acl_len >= 0) {
        if (fremovexattr(fd, "system.posix_acl_access") && errno != ENODATA) return -2;
        if (fchmod(fd, mode)) return -2;
        struct stat st;
        if (fstat(fd, &st) || (st.st_mode & 0777) != mode) return -2;
        if (fgetxattr(fd, "system.posix_acl_access", NULL, 0) >= 0) return -2;
    } else if (errno != ENODATA && errno != ENOTSUP) {
        return error();
    }
    ssize_t def_len = fgetxattr(fd, "system.posix_acl_default", NULL, 0);
    if (def_len >= 0) {
        if (fremovexattr(fd, "system.posix_acl_default") && errno != ENODATA) return -2;
        if (fgetxattr(fd, "system.posix_acl_default", NULL, 0) >= 0) return -2;
    } else if (errno != ENODATA && errno != ENOTSUP && errno != EACCES) {
        return error();
    }
    return 0;
}

int smd_create(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p, s, n)) return -8;
    staged_new(p);
    int fd = open(p, O_CREAT | O_EXCL | O_CLOEXEC | O_WRONLY | O_NOFOLLOW | O_NONBLOCK, 0600);
    if (fd < 0) return staged_end(p, errno == EEXIST ? (staged_drop(p), -4) : error());
    staged_fd(p, -1, fd);
    if (flock(fd, LOCK_EX | LOCK_NB)) {
        int e = error(); close(fd); staged_end(p, unlink(p) ? error() : 0); return e;
    }
    // A parent default POSIX ACL can grant access even with mode 0600. Strip it before the first byte.
    int arc = strip_acl(fd, 0600);
    if (arc < 0) { close(fd); staged_end(p, unlink(p) ? error() : 0); return arc; }
    return fd;
}

// Only Windows encrypts single files itself. Nothing asks for it here.
int smd_encrypt(int fd, const char *s, size_t n) { (void)fd; (void)s; (void)n; return -12; }

int smd_write(int fd, const char *data, size_t len) {
    staged_write(fd, data, len);
    while (len) {
        ssize_t written = write(fd, data, len);
        if (written < 0 && errno == EINTR) continue;
        if (written <= 0) return error();
        data += written; len -= (size_t)written;
    }
    return 0;
}

int smd_flush(int fd) { return fsync(fd) ? error() : 0; }

enum { OWNER = 1, GROUP = 2, MODE = 4, ACL = 8, BIRTH = 16, ATTR_LIST = 32 };

// Compact failed names into the front of the list, keeping the trailing NULs.
static int attributes(int src, int dst, char *names, size_t cap) {
    ssize_t len = flistxattr(src, names, cap);
    size_t used = 0;
    if (len < 0 || (size_t)len > cap) { names[0] = 0; return ATTR_LIST; }
    for (size_t i = 0; i < (size_t)len;) {
        char *key = names + i;
        size_t n = strnlen(key, (size_t)len - i) + 1;
        if (n > (size_t)len - i) { names[used] = 0; return ATTR_LIST; }
        // POSIX ACL xattrs are handled under the ACL bit with owner/group safety rules.
        if (!strcmp(key, "system.posix_acl_access") || !strcmp(key, "system.posix_acl_default")) {
            i += n;
            continue;
        }
        ssize_t size = fgetxattr(src, key, NULL, 0);
        void *data = size >= 0 && size <= 64 * 1024 * 1024 ? malloc(size ? (size_t)size : 1) : NULL;
        if (!data || fgetxattr(src, key, data, (size_t)size) != size ||
            fsetxattr(dst, key, data, (size_t)size, 0)) {
            memmove(names + used, key, n);
            used += n;
        }
        free(data);
        i += n;
    }
    if (used < cap) names[used] = 0;
    return 0;
}

int smd_metadata(int fd, const char *s, size_t n, const Identity *expected, char *names, size_t cap) {
    char p[PATH_MAX];
    struct stat st, dest;
    if (!path(p, s, n) || !cap) return -8;
    int src = open_note(p, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC | O_NOCTTY);
    if (src < 0) return error();
    int rc = -6;
    if (fstat(src, &st)) goto done;
    if (!S_ISREG(st.st_mode)) { rc = -7; goto done; }
    if (is_immutable(src) || refused(p, W_OK) || (geteuid() == 0 && !(st.st_mode & 0222))) {
        rc = -2; goto done;
    }
    Identity now = identity(st, 0), known = *expected;
    if (known.mode & SHARE) { known.modified = now.modified; known.changed = now.changed; }
    if (!same(known, now)) goto done;
    rc = attributes(src, fd, names, cap);
    // Linux has no syscall to set file birth time (stx_btime). Report loss honestly when present and changed.
    int src_has_bt = 0, dst_has_bt = 0;
    int64_t src_bt = birthtime_fd(src, &src_has_bt);
    int64_t dst_bt = birthtime_fd(fd, &dst_has_bt);
    if (src_has_bt && (!dst_has_bt || src_bt != dst_bt)) rc |= BIRTH;
    if (fstat(fd, &dest)) { rc = error(); goto done; }
    if (dest.st_uid != st.st_uid && fchown(fd, st.st_uid, -1)) rc |= OWNER;
    if (dest.st_gid != st.st_gid && fchown(fd, -1, st.st_gid)) rc |= GROUP;
    // Losing an ACL or changing owner/group can make the original mode unsafe.
    ssize_t acl_len = fgetxattr(src, "system.posix_acl_access", NULL, 0);
    if (acl_len > 0) {
        if (rc & (OWNER | GROUP)) {
            rc |= ACL;
        } else {
            void *acl_buf = acl_len <= 65536 ? malloc((size_t)acl_len) : NULL;
            if (!acl_buf || fgetxattr(src, "system.posix_acl_access", acl_buf, (size_t)acl_len) != acl_len ||
                fsetxattr(fd, "system.posix_acl_access", acl_buf, (size_t)acl_len, 0)) {
                rc |= ACL;
            }
            free(acl_buf);
        }
    } else if (acl_len < 0 && errno != ENODATA && errno != ENOTSUP) {
        rc |= ACL;
    }
    if (fstat(fd, &dest)) { rc = error(); goto done; }
    mode_t mode = st.st_mode & 0777;
    // The owner or group is someone else now, so both get only what group and others shared.
    mode_t shared = mode & (mode >> 3) & 7;
    if (rc & (OWNER | GROUP)) mode = (mode & 0700) | (shared << 3) | shared;
    if (rc & ACL) mode &= 0700;
    if (mode != (dest.st_mode & 0777) && fchmod(fd, mode)) rc |= MODE;
    if (fstat(fd, &dest)) { rc = error(); goto done; }
    if (dest.st_mode & 07777 & ~mode) { rc = -2; goto done; }
    if ((dest.st_mode & 07777) != (st.st_mode & 07777)) rc |= MODE;
done:
    if (close_now(src) && rc >= 0) return error();
    return rc;
}

// A name that only we use: nobody else puts a file there or takes it away.
static int ours(const char *p) {
    const char *name = strrchr(p, '/');
    name = name ? name + 1 : p;
    return !strncmp(name, "simplemd-old-", 13) || !strncmp(name, "simplemd-conflict-", 18) || !strncmp(name, ".simplemd-", 10);
}

void smd_pause(uint32_t ms) { usleep(ms * 1000); }

// Whether this name has the same file now, 1 or 0, and -1 if the server does not say.
// `now` is what it has. A name that was free a moment ago is still free in this computer's memory
// for an open, but lstat asks the server again.
static int is_there(const char *p, const struct stat *file, struct stat *now) {
    for (int i = 0; i < 10; i++) {
        if (i) smd_pause(100);
        if (lstat(p, now)) { if (errno == ENOENT) return 0; continue; }
        int fd = open_on_server(p, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0) { if (errno == ELOOP || errno == EACCES || errno == EPERM) return 0; continue; }
        int known = !fstat(fd, now), same = known && now->st_dev == file->st_dev && now->st_ino == file->st_ino;
        close_now(fd);
        if (known) return same;
    }
    return -1;
}

static int drop(const char *p) {
    for (int i = 0; i < 3; i++) {
        // The second try finds nothing if only the answer to the first one got lost.
        if (!unlink(p) || errno == ENOENT) return 0;
        smd_pause(100);
    }
    return error();
}

static int publish_on_share(const char *x, const char *y);

// Our own empty file goes away again. The server can still be carrying out the rename that brings the
// note to this name, so the file steps aside first and is deleted only once it is surely the empty one.
static void drop_empty(const char *y, const struct stat *mine) {
    char aside[PATH_MAX];
    struct stat now;
    const char *slash = strrchr(y, '/');
    int len = slash ? (int)(slash - y + 1) : 0;
    if (snprintf(aside, sizeof aside, "%.*s.simplemd-%016llx", len, y, (unsigned long long)smd_nonce()) >= (int)sizeof aside) return;
    int moved = !rename(y, aside);
    int empty = is_there(aside, mine, &now);
    if (empty == 1 && !now.st_size) { drop(aside); return; }
    // The note, or something that somebody else has just put there.
    if (moved || !empty) publish_on_share(aside, y);
}

// On a share RENAME_NOREPLACE looks only into this computer's memory, and the server then replaces
// a file that somebody else has just put there. A link never replaces one.
// The server can also do the work while its answer gets lost. So after an error it is asked what is there.
static int publish_on_share(const char *x, const char *y) {
    struct stat note, mine, now;
    if (lstat(x, &note)) return error();
    if (ours(y)) return rename(x, y) ? error() : 0;
    if (ours(x)) {
        int failed = linkat(AT_FDCWD, x, AT_FDCWD, y, 0) ? errno : 0, rc = failed ? error() : 0;
        if (failed && is_there(y, &note, &now) == 1) failed = 0;
        if (!failed) return drop(x);
        if (failed != ENOTSUP && failed != ENOSYS && failed != EPERM && failed != EINVAL) return rc;
    }
    // A share without links, or a move: the server keeps the old name of a linked note for as long as
    // it is open here. An empty file of our own takes the new name first, and only that is replaced.
    int free_name = lstat(y, &now) && errno == ENOENT;
    int fd = open(y, O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0600);
    int new = fd >= 0;
    if (new) {
        if (fstat(fd, &mine)) mine.st_ino = 0;
        close(fd);
    } else if (errno == EEXIST) {
        // The same note under a name with other capitals.
        if (is_there(y, &note, &now) != 1 || note.st_nlink != 1) return -4;
    } else {
        // An empty file under a name that was free just now is ours, and only the answer got lost.
        int rc = error();
        smd_pause(100);
        if (!free_name || lstat(y, &mine) || !S_ISREG(mine.st_mode) || mine.st_size || mine.st_nlink != 1) return rc;
        new = 1;
    }
    if (!rename(x, y)) return 0;
    int rc = error();
    if (!new) return rc;
    if (is_there(y, &note, &now) == 1) return 0;
    // Only while the note is surely still under its old name.
    if (mine.st_ino && is_there(x, &note, &now) == 1 && is_there(y, &mine, &now) == 1 && !now.st_size) drop_empty(y, &mine);
    return rc;
}

int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) {
    char x[PATH_MAX], y[PATH_MAX];
    if (!path(x, a, an) || !path(y, b, bn)) return -8;
    if (!op) {
        // A share that doesn't say so now is no ordinary disk: there the rename below could replace a file.
        // lstat first: only that asks the server again for a name that was free a moment ago.
        struct statfs fs;
        struct stat st;
        if (lstat(x, &st) || statfs(x, &fs)) return error();
        if (share_type(fs)) {
            int rc = publish_on_share(x, y);
            if (!rc) { staged_drop(x); late_published(x, y, 0); }
            return rc;
        }
    }
    if (op == 2) return linkat(AT_FDCWD, x, AT_FDCWD, y, 0) ? error() : 0;
    unsigned flags = op ? RENAME_EXCHANGE : RENAME_NOREPLACE;
    if (!renameat2(AT_FDCWD, x, AT_FDCWD, y, flags)) { if (!op) staged_drop(x); late_published(x, y, op); return 0; }
    return (errno == EINVAL || errno == ENOSYS || errno == ENOTSUP) ? -5 : error();
}

int smd_remove(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p, s, n)) return -8;
    return staged_end(p, unlink(p) ? error() : 0);
}

int smd_sync(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p, s, n)) return -8;
    int fd = open(p, O_DIRECTORY | O_RDONLY | O_CLOEXEC);
    if (fd < 0) return error();
    int rc = fsync(fd) ? error() : 0;
    close(fd);
    return rc;
}

int smd_private(const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p, s, n) || p[0] != '/') return -8;
    if (mkdir(p, 0700) && errno != EEXIST) return error();
    int fd = open(p, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return errno == ENOTDIR || errno == ELOOP ? -2 : error();
    if (fstat(fd, &st)) { int e = error(); close(fd); return e; }
    if (!S_ISDIR(st.st_mode) || st.st_uid != geteuid()) { close(fd); return -2; }
    // A restore, copy or parent default ACL can open our own folder to others. Close it again.
    int arc = strip_acl(fd, 0700);
    if (arc < 0) { close(fd); return arc; }
    if (fstat(fd, &st)) { int e = error(); close(fd); return e; }
    if (st.st_mode & 077) {
        if (fchmod(fd, 0700) || fstat(fd, &st)) { int e = error(); close(fd); return e; }
    }
    close(fd);
    return S_ISDIR(st.st_mode) && st.st_uid == geteuid() && !(st.st_mode & 077) ? 0 : -2;
}

int smd_claim(const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p, s, n)) return -8;
    int fd = open(p, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK | O_NOCTTY);
    if (fd < 0) return error();
    if (flock(fd, LOCK_EX | LOCK_NB)) {
        int e = error(); close(fd); return e;
    }
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_uid != geteuid() ||
        st.st_nlink != 1 || (st.st_mode & 077)) {
        close(fd);
        return -2;
    }
    if (fgetxattr(fd, "system.posix_acl_access", NULL, 0) >= 0) {
        close(fd);
        return -2;
    } else if (errno != ENODATA && errno != EOPNOTSUPP && errno != ENOSYS) {
        int e = error();
        close(fd);
        return e;
    }
    return fd;
}

int smd_locate(int fd, char *out, size_t cap) {
    struct stat st;
    if (cap < 2 || fstat(fd, &st)) return -9;
    if (!st.st_nlink) return -1;
    return fd_path(fd, &st, out, cap);
}

// Linux has no unprivileged open-by-inode (open_by_handle_at needs CAP_DAC_READ_SEARCH).
// If we hold an open descriptor for (device, inode), fstat tells us with certainty
// whether any directory entry still points to it (st_nlink > 0). Otherwise answer 1
// just like a Mac volume without fsgetpath: the editor asks instead of merging.
int smd_elsewhere(const char *s, size_t n, const Identity *id) {
    (void)s; (void)n;
    int fd = -1;
    pthread_mutex_lock(&track_lock);
    for (size_t i = 0; i < tracked_count && fd < 0; i++)
        if (tracked_fds[i].device == id->device && tracked_fds[i].inode == id->inode)
            fd = fcntl(tracked_fds[i].fd, F_DUPFD_CLOEXEC, 0);
    pthread_mutex_unlock(&track_lock);
    if (fd < 0) return 1;
    // Its drive may be silent, and whoever closes another note must not wait for that.
    struct stat st;
    int known = !fstat(fd, &st) && (uint64_t)st.st_dev == id->device && (uint64_t)st.st_ino == id->inode;
    close(fd);
    return !known || st.st_nlink > 0;
}

int smd_verify_name(int fd, const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat held, named;
    if (!path(p, s, n)) return -8;
    if (fstat(fd, &held) || lstat(p, &named)) return error();
    return held.st_nlink == 1 && held.st_dev == named.st_dev && held.st_ino == named.st_ino ? 0 : -6;
}

static void put_back_exclusive(int dir, const char *p) {
    if (on_share(dir)) {
        if (!linkat(dir, "old", AT_FDCWD, p, 0)) { unlinkat(dir, "old", 0); return; }
        if (errno == EEXIST) return;
    }
    if (renameat2(dir, "old", AT_FDCWD, p, RENAME_NOREPLACE) == 0) return;
    if (errno == EINVAL || errno == ENOSYS || errno == ENOTSUP) {
        if (linkat(dir, "old", AT_FDCWD, p, 0) == 0) unlinkat(dir, "old", 0);
    }
}

// Another program can still be writing to this version through a file it opened earlier. Its last
// words would go into a file without a name. Give it a moment to finish, so the comparison after
// this sees them. 1 if it is still there after that.
static int wait_for_writer(int dir, const char *name) {
    int fd = openat(dir, name, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return 0;
    int left = 50;
    while (left && written(fd)) {
        nanosleep(&(struct timespec){.tv_nsec = 5000000}, NULL);
        left--;
    }
    close_now(fd);
    return !left;
}

// Linux refuses a read lease while anyone has the file open for writing.
static int written(int fd) {
    // The signal for a lost lease would end the app. This one is ignored.
    fcntl(fd, F_SETSIG, SIGURG);
    if (!fcntl(fd, F_SETLEASE, F_RDLCK)) { fcntl(fd, F_SETLEASE, F_UNLCK); return 0; }
    // Anything else: not our file, or a disk without leases. Nothing to go by.
    return errno == EAGAIN;
}

// Detach the public name before checking it. Unlink only inside a private
// directory. If a new file won the race, put it back without replacing one.
int smd_remove_version(const char *s, size_t n, const Identity *expected) {
    char p[PATH_MAX], tmp[PATH_MAX];
    if (!path(p, s, n)) return -8;
    const char *slash = strrchr(p, '/');
    int len = slash ? (int)(slash - p + 1) : 0;
    if (snprintf(tmp, sizeof tmp, "%.*s.simplemd-XXXXXX", len, p) >= (int)sizeof tmp) return -8;
    // On a share the time that counts is the one from just before the file steps aside.
    struct stat st;
    int64_t modified = expected->modified;
    if ((expected->mode & SHARE) && !lstat(p, &st)) modified = ns(st.st_mtim);
    if (!mkdtemp(tmp)) return staged_end(p, error());
    int dir = open(tmp, O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    int rc = 0;
    if (dir < 0) {
        rc = error();
    } else {
        int moved = renameat2(AT_FDCWD, p, dir, "old", RENAME_NOREPLACE);
        if (moved && (errno == EINVAL || errno == ENOSYS || errno == ENOTSUP)) {
            // Destination is a fresh private 0700 directory that cannot contain "old".
            moved = renameat(AT_FDCWD, p, dir, "old");
        }
        Late *late_old = !moved && wait_for_writer(dir, "old") ? late_open(dir, "old", p) : NULL;
        int known = 1;
        if (!moved && (expected->mode & SHARE)) {
            char old[PATH_MAX];
            int fd = snprintf(old, sizeof old, "%s/old", tmp) < (int)sizeof old ? open_on_server(old, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC) : -1;
            known = fd >= 0;
            if (known) close(fd);
        }
        if (moved) {
            rc = error();
        } else if (!known || fstatat(dir, "old", &st, AT_SYMLINK_NOFOLLOW) || !S_ISREG(st.st_mode) ||
                   (uint64_t)st.st_dev != expected->device ||
                   (uint64_t)st.st_ino != expected->inode ||
                   (uint64_t)st.st_size != expected->size ||
                   (ns(st.st_mtim) != expected->modified && ns(st.st_mtim) != modified) ||
                   (uint64_t)(st.st_mode & 07777) != (expected->mode & 07777) || (uint64_t)st.st_nlink != expected->links ||
                   unlinkat(dir, "old", 0)) {
            put_back_exclusive(dir, p);
            rc = -6;
            late_free(late_old);
        } else if (late_old) late_keep(late_old);
    }
    if (dir >= 0) close(dir);
    remove_folder(tmp);
    return staged_end(p, rc);
}

// The new empty file is already visible. Count its data once. A successor
// replaces the locked inode, never another draft that happens to share a name.
int smd_reserve(const char *s, size_t n, uint64_t bytes, int replacing) {
    char pathbuf[PATH_MAX];
    if (!path(pathbuf, s, n)) return -8;
    if (bytes > 536870912ULL) return -11;
    int fd = open(pathbuf, O_DIRECTORY | O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return error();
    struct stat prior, item;
    int status = -9;
    if (flock(fd, LOCK_EX) || (replacing >= 0 && fstat(replacing, &prior))) goto fail;
    int list = dup(fd);
    if (list < 0) goto fail;
    DIR *dir = fdopendir(list);
    if (!dir) { close(list); goto fail; }
    unsigned count = 0;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) { status = errno ? error() : 0; break; }
        const char *name = entry->d_name;
        size_t namelen = strlen(name);
        if (namelen < 10 || strncmp(name, "draft-", 6) || strcmp(name + namelen - 4, ".smd")) continue;
        if (fstatat(fd, name, &item, AT_SYMLINK_NOFOLLOW)) {
            if (errno == ENOENT) continue;
            status = error();
            break;
        }
        if (!S_ISREG(item.st_mode)) continue;
        if (replacing >= 0 && item.st_dev == prior.st_dev && item.st_ino == prior.st_ino) continue;
        uint64_t sz = item.st_size > 0 ? (uint64_t)item.st_size : 0;
        if (++count > 64 || sz > 536870912ULL || bytes > 536870912ULL - sz) { status = -11; break; }
        bytes += sz;
    }
    closedir(dir);
    if (!status) return fd;
fail:
    close(fd);
    return status;
}

static int64_t mono_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000000000LL + t.tv_nsec;
}

// Advisory per-folder lock on the directory descriptor itself. No lock file on disk.
int smd_lock_dir(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p, s, n)) return -8;
    int fd;
    do { fd = open(p, O_DIRECTORY | O_RDONLY | O_CLOEXEC); } while (fd < 0 && errno == EINTR);
    if (fd < 0) return error();
    int64_t deadline = mono_ns() + 500000000LL;
    int64_t step_ns = 1000000LL;
    for (;;) {
        if (!flock(fd, LOCK_EX | LOCK_NB)) return fd;
        if (errno == EINTR) continue;
        if (errno != EWOULDBLOCK) {
            int e = error();
            close(fd);
            return e;
        }
        int64_t rem = deadline - mono_ns();
        if (rem <= 0) {
            close(fd);
            return -6;
        }
        int64_t wait_ns = rem < step_ns ? rem : step_ns;
        struct timespec ts = { 0, (long)wait_ns };
        nanosleep(&ts, NULL);
        if (step_ns < 5000000LL) {
            step_ns *= 2;
            if (step_ns > 5000000LL) step_ns = 5000000LL;
        }
    }
}

int smd_unlock_dir(int fd) {
    if (fd < 0) return 0;
    flock(fd, LOCK_UN);
    return close(fd) ? error() : 0;
}
