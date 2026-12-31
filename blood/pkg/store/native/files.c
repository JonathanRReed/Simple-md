#include <sys/stat.h>
#include <sys/mount.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
#include <pthread.h>
#include <stdlib.h>
#include <stdio.h>
#include <dirent.h>

static pthread_mutex_t smd_nf_mu = PTHREAD_MUTEX_INITIALIZER;
static uint8_t smd_nf_bits[8192];

static void smd_nf_set(int fd, int nofollow) {
    if (fd < 0 || (unsigned)fd >= sizeof(smd_nf_bits) * 8) return;
    pthread_mutex_lock(&smd_nf_mu);
    if (nofollow) smd_nf_bits[(unsigned)fd >> 3] |= (uint8_t)(1u << (fd & 7));
    else smd_nf_bits[(unsigned)fd >> 3] &= (uint8_t)~(1u << (fd & 7));
    pthread_mutex_unlock(&smd_nf_mu);
}

static int smd_nf_is(int fd) {
    if (fd < 0 || (unsigned)fd >= sizeof(smd_nf_bits) * 8) return 0;
    pthread_mutex_lock(&smd_nf_mu);
    int v = (smd_nf_bits[(unsigned)fd >> 3] >> (fd & 7)) & 1;
    pthread_mutex_unlock(&smd_nf_mu);
    return v;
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
static int64_t ns(struct timespec t) { return t.tv_sec * 1000000000LL + t.tv_nsec; }
static Identity identity(struct stat s) {
    return (Identity){s.st_dev, s.st_ino, s.st_size, ns(s.st_mtimespec),
        ns(s.st_ctimespec), ns(s.st_birthtimespec), s.st_mode & 07777, s.st_nlink, 0};
}
static int same(Identity a, Identity b) {
    // An empty file has no stable inode on exFAT and FAT.
    return a.device == b.device && (a.inode == b.inode || !a.size) && a.size == b.size &&
        a.modified == b.modified && a.changed == b.changed && a.links == b.links && (a.mode & 07777) == (b.mode & 07777);
}
#include "answers.h"
#include "leftovers.h"
#include "late.h"

// Whether the disk itself refuses writing. A drive that is away gives another error.
static int refused(const char *p, int how) { return access(p, how) && (errno == EACCES || errno == EPERM || errno == EROFS || errno == ETXTBSY); }

static int share_type(const struct statfs *fs) { return !strcmp(fs->f_fstypename, "smbfs"); }
int smd_share(const char *p) { struct statfs fs; return !statfs(p, &fs) && share_type(&fs); }
static int on_share(int fd) { struct statfs fs; return !fstatfs(fd, &fs) && share_type(&fs); }

// A share answers from memory for as long as a file is open here, and keeps one open for a while
// after its last close. A handle that doesn't cache is really closed, and the next open asks the server.
static int open_fresh(const char *p, int flags) {
    int fd = open_note(p, flags);
    if (fd < 0 || !on_share(fd)) return fd;
    fcntl(fd, F_NOCACHE, 1);
    close(fd);
    fd = open_note(p, flags);
    if (fd >= 0) fcntl(fd, F_NOCACHE, 1);
    return fd;
}

// The window follows its note for as long as that is open. On a share it holds the folder and the
// number of the file, because an open note would make every later read answer from memory.
enum { FOLLOW_NAME = 2 };
static _Atomic uint64_t followed[8192];

static int follow_name(const char *target, uint64_t inode) {
    char folder[PATH_MAX];
    strcpy(folder, target);
    char *last = strrchr(folder, '/');
    if (!last) return -8;
    last[last == folder] = 0;
    int fd = open(folder, O_DIRECTORY|O_RDONLY|O_CLOEXEC);
    if (fd < 0) return error();
    if (fd >= (int)(sizeof followed / sizeof *followed)) { close(fd); return -9; }
    followed[fd] = inode;
    return fd;
}

static int64_t mono_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000000000LL + t.tv_nsec;
}

// `created` is 0 if it isn't known. `until` is when to give up, 0 for never.
static int find_name(const char *folder, uint64_t inode, int64_t created, int64_t until, char *out) {
    DIR *dir = opendir(folder);
    if (!dir) return error();
    int rc = -1;
    struct dirent *entry;
    struct stat st;
    while (rc && (entry = readdir(dir))) {
        if (until && mono_ns() > until) break;
        if (entry->d_ino != inode || snprintf(out, PATH_MAX, "%s/%s", folder, entry->d_name) >= PATH_MAX) continue;
        if (!lstat(out, &st) && S_ISREG(st.st_mode) && st.st_ino == inode &&
            (!created || ns(st.st_birthtimespec) == created)) rc = 0;
    }
    closedir(dir);
    return rc;
}

// The new name of a note on a share, in the folder where it was. 0 if there is one.
// A server can give the number of a deleted note to the next new file, so the time it was made has
// to be the same too. The window waits for this: not for a silent server, and half a second at most.
int smd_renamed(const char *old, uint64_t inode, int64_t created, char *out) {
    char folder[PATH_MAX];
    if (strlen(old) >= sizeof folder) return -8;
    strcpy(folder, old);
    char *last = strrchr(folder, '/');
    if (!last) return -8;
    last[last == folder] = 0;
    if (!created || !smd_answers(old, strlen(old), 0) || !smd_share(folder)) return -5;
    return find_name(folder, inode, created, mono_ns() + 500000000, out);
}

// Whether this drive belongs to another computer and may tell nobody here what happens on it.
int smd_silent(const char *s, size_t n) {
    char p[PATH_MAX];
    struct statfs fs;
    if (!path(p,s,n)) return 0;
    if (!statfs(p,&fs)) return !(fs.f_flags & MNT_LOCAL);
    char *last = strrchr(p,'/');
    if (!last) return 0;
    last[last == p] = 0;
    return !statfs(p,&fs) && !(fs.f_flags & MNT_LOCAL);
}

// The note as the drive has it now, all zeros if it is not there. 0 if the drive does not say.
// Opening asks the server. Anywhere else, or for a note whose text is in the cloud, the name is enough.
static int look_at(const char *p, Identity *now) {
    struct statfs fs;
    struct stat st;
    int failed = stat(p,&st);
    if (!failed && !(st.st_flags & SF_DATALESS) && !statfs(p,&fs) && !(fs.f_flags & MNT_LOCAL)) {
        int fd = open_fresh(p, O_RDONLY|O_CLOEXEC|O_NONBLOCK|O_NOCTTY);
        failed = fd < 0 || fstat(fd,&st);
        int e = errno;
        if (fd >= 0) close(fd);
        errno = e;
    }
    if (failed) return errno == ENOENT || errno == ENOTDIR;
    if (S_ISREG(st.st_mode)) *now = identity(st);
    return 1;
}
#include "looks.h"

// A note on a network drive is only read for now. store.save has the other half.
#define NETWORK 0x40000
int smd_network(const char *s, size_t n) {
    char p[PATH_MAX];
    struct statfs fs;
    return path(p,s,n) && !statfs(p,&fs) && !(fs.f_flags & MNT_LOCAL);
}
int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n) || cap < PATH_MAX) return -8;
    if (window_thread() && !smd_answers(s, n, 1)) return -13;
    // A link loop on open cannot be resolved by waiting for a writer.
    if ((follow ? stat(p,&st) : lstat(p,&st))) return follow == 1 && errno == ELOOP ? -8 : error();
    if (!S_ISREG(st.st_mode)) return -7;
    int flags = O_RDONLY|O_CLOEXEC|O_NONBLOCK|O_NOCTTY|(follow ? 0 : O_NOFOLLOW);
    int fd = open_fresh(p, flags);
    if (fd < 0) return error();
    if (fstat(fd,&st) || fcntl(fd,F_GETPATH,target)) {
        int e = error(); close(fd); return e;
    }
    if (!S_ISREG(st.st_mode)) { close(fd); return -7; }
    *id = identity(st);
    id->writable = !(st.st_flags & (UF_IMMUTABLE|SF_IMMUTABLE)) && !refused(p,W_OK);
    char parent[PATH_MAX];
    strcpy(parent,target);
    char *last = strrchr(parent,'/');
    if (last) {
        last[last == parent] = 0;
        if (refused(parent,W_OK|X_OK)) id->writable = 0;
    }
    struct statfs fs;
    if (!fstatfs(fd,&fs) && !(fs.f_flags & MNT_LOCAL)) { id->mode |= NETWORK; id->writable = 0; }
    if (follow == FOLLOW_NAME && on_share(fd)) {
        close(fd);
        fd = follow_name(target, id->inode);
        if (fd < 0) return fd;
    }
    smd_nf_set(fd, !follow);
    only_read(fd);
    return fd;
}
int smd_load(int fd, const char *s, size_t n, const Identity *id, char *out, size_t len) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n)) return -8;
    while (len) {
        ssize_t nr = read(fd,out,len);
        if (nr < 0 && errno == EINTR) continue;
        if (nr < 0) return error();
        if (!nr) return -6;
        out += nr; len -= nr;
    }
    int nf = smd_nf_is(fd);
    if (fstat(fd,&st) || !same(*id,identity(st)) || (nf ? lstat(p,&st) : stat(p,&st)) ||
        !S_ISREG(st.st_mode) || !same(*id,identity(st))) return -6;
    return 0;
}
int smd_close(int fd) {
    smd_nf_set(fd, 0);
    if (fd >= 0 && fd < (int)(sizeof followed / sizeof *followed)) followed[fd] = 0;
    staged_fd(NULL, fd, -1);
    return close_apart(fd);
}

#include <sys/acl.h>
#include <sys/xattr.h>
#include <sys/attr.h>
#include <sys/fsgetpath.h>
#include <stdlib.h>
#include <stdio.h>
#include <sys/file.h>

int smd_last_error(void) { int e = last_error; last_error = 0; return e; }

uint64_t smd_nonce(void) {
    uint64_t n;
    arc4random_buf(&n,sizeof n);
    return n;
}
int smd_create(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p,s,n)) return -8;
    staged_new(p);
    int fd = open(p,O_CREAT|O_EXCL|O_CLOEXEC|O_WRONLY|O_NOFOLLOW|O_EXLOCK|O_NONBLOCK,0600);
    if (fd < 0) return staged_end(p, errno == EEXIST ? (staged_drop(p), -4) : error());
    staged_fd(p, -1, fd);
    // A parent ACL can grant access even with mode 0600. Strip it before the first byte.
    acl_t inherited = acl_get_fd(fd);
    if (inherited) {
        acl_free(inherited);
        acl_t empty = acl_init(0);
        int rc = !empty || acl_set_fd(fd,empty);
        if (empty) acl_free(empty);
        if (rc) { close(fd); staged_end(p, unlink(p) ? error() : 0); return -2; }
    } else if (errno != ENOENT && errno != ENOTSUP) {
        int e = error(); close(fd); staged_end(p, unlink(p) ? error() : 0); return e;
    }
    return fd;
}
// Only Windows encrypts single files itself. Nothing asks for it here.
int smd_encrypt(int fd, const char *s, size_t n) { (void)fd; (void)s; (void)n; return -12; }

int smd_write(int fd, const char *data, size_t len) {
    staged_write(fd, data, len);
    while (len) {
        ssize_t written = write(fd,data,len);
        if (written < 0 && errno == EINTR) continue;
        if (written <= 0) return error();
        data += written; len -= written;
    }
    return 0;
}
// Many file servers don't offer the full flush. There the plain one is all this Mac can ask for.
int smd_flush(int fd) {
    if (!fcntl(fd,F_FULLFSYNC)) return 0;
    return errno == ENOTSUP && on_share(fd) && !fsync(fd) ? 0 : error();
}
enum { OWNER=1, GROUP=2, MODE=4, ACL=8, BIRTH=16, ATTR_LIST=32 };

// Compact failed names into the front of the list, keeping the trailing NULs.
static int attributes(int src, int dst, char *names, size_t cap) {
    ssize_t len = flistxattr(src,names,cap,0);
    size_t used = 0;
    if (len < 0 || (size_t)len > cap) { names[0] = 0; return ATTR_LIST; }
    for (size_t i=0; i<(size_t)len;) {
        char *key = names+i;
        size_t n = strnlen(key,len-i)+1;
        if (n > (size_t)len-i) { names[used] = 0; return ATTR_LIST; }
        ssize_t size = fgetxattr(src,key,NULL,0,0,0);
        void *data = size >= 0 && size <= 64*1024*1024 ? malloc(size ? size : 1) : NULL;
        if (!data || fgetxattr(src,key,data,size,0,0) != size || fsetxattr(dst,key,data,size,0,0)) {
            memmove(names+used,key,n);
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
    if (!path(p,s,n) || !cap) return -8;
    int src = open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC|O_NOCTTY);
    if (src < 0) return error();
    int rc = -6;
    if (fstat(src,&st)) goto done;
    if (!S_ISREG(st.st_mode)) { rc = -7; goto done; }
    if ((st.st_flags & (UF_IMMUTABLE|SF_IMMUTABLE)) || refused(p,W_OK)) { rc = -2; goto done; }
    if (!same(*expected,identity(st))) goto done;
    rc = attributes(src,fd,names,cap);
    struct attrlist attrs = {.bitmapcount=ATTR_BIT_MAP_COUNT, .commonattr=ATTR_CMN_CRTIME};
    if (fsetattrlist(fd,&attrs,&st.st_birthtimespec,sizeof st.st_birthtimespec,0)) rc |= BIRTH;
    if (fstat(fd,&dest)) { rc = error(); goto done; }
    if (dest.st_uid != st.st_uid && fchown(fd,st.st_uid,-1)) rc |= OWNER;
    if (dest.st_gid != st.st_gid && fchown(fd,-1,st.st_gid)) rc |= GROUP;
    // Losing a deny entry or changing the group can make the original mode unsafe.
    acl_t acl = acl_get_fd(src);
    if (acl) {
        if ((rc & (OWNER|GROUP)) || acl_set_fd(fd,acl)) rc |= ACL;
        acl_free(acl);
    } else if (errno != ENOENT && errno != ENOTSUP) rc |= ACL;
    mode_t mode = st.st_mode & 0777;
    // The owner or group is someone else now, so both get only what group and others shared.
    mode_t shared = mode & (mode >> 3) & 7;
    if (rc & (OWNER|GROUP)) mode = (mode & 0700) | (shared << 3) | shared;
    if (rc & ACL) mode &= 0700;
    if (mode != (dest.st_mode & 0777) && fchmod(fd,mode)) rc |= MODE;
    if (fstat(fd,&dest)) { rc = error(); goto done; }
    if (dest.st_mode & 07777 & ~mode) { rc = -2; goto done; }
    if ((dest.st_mode & 07777) != (st.st_mode & 07777)) rc |= MODE;
done:
    if (close(src) && rc >= 0) return error();
    return rc;
}
// Ask before trying: macOS's FAT driver can hang forever in renamex_np while another program renames.
static int renames(const char *p, uint32_t flag) {
    struct statfs fs;
    struct attrlist ask = {.bitmapcount=ATTR_BIT_MAP_COUNT, .volattr=ATTR_VOL_INFO|ATTR_VOL_CAPABILITIES};
    struct { uint32_t len; vol_capabilities_attr_t caps; } __attribute__((packed,aligned(4))) out;
    if (statfs(p,&fs) || getattrlist(fs.f_mntonname,&ask,&out,sizeof out,0)) return 1;
    return (out.caps.valid[VOL_CAPABILITIES_INTERFACES] & out.caps.capabilities[VOL_CAPABILITIES_INTERFACES] & flag) != 0;
}
// A share has no rename that keeps an existing file. Its server refuses a name that is taken, but
// this Mac first removes a file it finds there. Asked for the strict rename it only looks, and
// asks the server, while a plain look can answer from memory that the name is free.
static int move_new(int share, int from, const char *x, int to, const char *y) {
    if (!renameatx_np(from,x,to,y,RENAME_EXCL)) return 0;
    if (!share) return -1;
    if (errno == EEXIST) {
        // The same note with other capitals is not in the way.
        struct stat old, there;
        if (fstatat(from,x,&old,AT_SYMLINK_NOFOLLOW) || fstatat(to,y,&there,AT_SYMLINK_NOFOLLOW)) return -1;
        if (old.st_dev != there.st_dev || old.st_ino != there.st_ino) { errno = EEXIST; return -1; }
    } else if (errno != ENOTSUP && errno != EINVAL) return -1;
    return renameat(from,x,to,y);
}
int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) {
    char x[PATH_MAX], y[PATH_MAX];
    if (!path(x,a,an) || !path(y,b,bn)) return -8;
    if (op == 2) return link(x,y) ? error() : 0;
    if (!op && smd_share(x)) {
        if (move_new(1,AT_FDCWD,x,AT_FDCWD,y)) return error();
        staged_drop(x);
        late_published(x,y,0);
        return 0;
    }
    if (!renames(x,op ? VOL_CAP_INT_RENAME_SWAP : VOL_CAP_INT_RENAME_EXCL)) return -5;
    if (!renamex_np(x,y,op ? RENAME_SWAP : RENAME_EXCL)) { if (!op) staged_drop(x); late_published(x,y,op); return 0; }
    return errno == EINVAL ? -5 : error();
}
void smd_pause(uint32_t ms) { usleep(ms * 1000); }
int smd_remove(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p,s,n)) return -8;
    return staged_end(p, unlink(p) ? error() : 0);
}
int smd_sync(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p,s,n)) return -8;
    int fd = open(p,O_DIRECTORY|O_RDONLY|O_CLOEXEC);
    if (fd < 0) return error();
    int rc = fsync(fd) ? error() : 0;
    close(fd);
    return rc;
}

// Advisory per-folder lock on the directory descriptor itself. No lock file on disk.
int smd_lock_dir(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p,s,n)) return -8;
    int fd;
    do { fd = open(p,O_DIRECTORY|O_RDONLY|O_CLOEXEC); } while (fd < 0 && errno == EINTR);
    if (fd < 0) return error();
    int64_t deadline = mono_ns() + 500000000LL;
    int64_t step_ns = 1000000LL;
    for (;;) {
        if (!flock(fd,LOCK_EX|LOCK_NB)) return fd;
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
    flock(fd,LOCK_UN);
    return close(fd) ? error() : 0;
}

int smd_private(const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n) || p[0] != '/') return -8;
    if (mkdir(p,0700) && errno != EEXIST) return error();
    int fd = open(p,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if (fd < 0) return error();
    int rc = 0;
    if (fstat(fd,&st) || !S_ISDIR(st.st_mode) || st.st_uid != geteuid()) { rc = -2; goto done; }
    // A restore, copy or parent ACL can open our own folder to others. Close it again.
    if ((st.st_mode & 077) && fchmod(fd,0700)) { rc = error(); goto done; }
    acl_t inherited = acl_get_fd(fd);
    if (inherited) {
        acl_free(inherited);
        acl_t empty = acl_init(0);
        int bad = !empty || acl_set_fd(fd,empty);
        if (empty) acl_free(empty);
        if (bad) { rc = -2; goto done; }
        acl_t check = acl_get_fd(fd);
        if (check) { acl_free(check); rc = -2; goto done; }
        if (errno != ENOENT && errno != ENOTSUP) { rc = error(); goto done; }
    } else if (errno != ENOENT && errno != ENOTSUP) {
        rc = error();
        goto done;
    }
    if (fstat(fd,&st) || !S_ISDIR(st.st_mode) || st.st_uid != geteuid() || (st.st_mode & 077)) rc = -2;
done:
    close(fd);
    return rc;
}
int smd_claim(const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n)) return -8;
    int fd = open(p,O_RDONLY|O_EXLOCK|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK|O_NOCTTY);
    if (fd < 0) return error();
    if (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid != geteuid() ||
        st.st_nlink != 1 || (st.st_mode & 077)) { close(fd); return -2; }
    acl_t acl = acl_get_fd(fd);
    if (acl) { acl_free(acl); close(fd); return -2; }
    if (errno != ENOENT && errno != ENOTSUP) { int e = error(); close(fd); return e; }
    return fd;
}

int smd_locate(int fd, char *out, size_t cap) {
    struct stat st;
    if (cap < PATH_MAX || fstat(fd,&st)) return -9;
    if (fd < (int)(sizeof followed / sizeof *followed) && followed[fd]) {
        char folder[PATH_MAX];
        return fcntl(fd,F_GETPATH,folder) ? error() : find_name(folder, followed[fd], 0, 0, out);
    }
    if (!st.st_nlink) return -1;
    return fcntl(fd,F_GETPATH,out) ? error() : 0;
}

// 1 when the file with this identity still has a name. A volume that cannot
// tell answers 1 too: then the editor asks instead of merging two documents.
int smd_elsewhere(const char *s, size_t n, const Identity *id) {
    char p[PATH_MAX], at[PATH_MAX];
    struct statfs fs;
    struct stat st;
    if (!path(p,s,n) || stat(p,&st) || (uint64_t)st.st_dev != id->device || statfs(p,&fs)) return 1;
    for (int i=0; i<3; ++i) {
        if (fsgetpath(at,sizeof at,&fs.f_fsid,id->inode) < 0) return errno != ENOENT;
        if (!lstat(at,&st)) return st.st_nlink && st.st_ino == id->inode && ns(st.st_birthtimespec) == id->created;
        if (errno != ENOENT) return 1;
    }
    return 1;
}

int smd_verify_name(int fd, const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat held, named;
    if (!path(p,s,n)) return -8;
    if (fstat(fd,&held) || lstat(p,&named)) return error();
    return held.st_nlink == 1 && held.st_dev == named.st_dev && held.st_ino == named.st_ino ? 0 : -6;
}

#include <libproc.h>

enum { WRITER_FILES = 16384, WRITER_PROCESSES = 8192 };

static int writes(pid_t pid, const struct stat *st, struct proc_fdinfo *fds) {
    int size = proc_pidinfo(pid,PROC_PIDLISTFDS,0,fds,WRITER_FILES*(int)sizeof *fds);
    for (int i = 0; i < size/(int)sizeof *fds; i++) {
        struct vnode_fdinfo info;
        if (fds[i].proc_fdtype != PROX_FDTYPE_VNODE ||
            proc_pidfdinfo(pid,fds[i].proc_fd,PROC_PIDFDVNODEINFO,&info,sizeof info) != (int)sizeof info) continue;
        if (info.pfi.fi_openflags & FWRITE && info.pvi.vi_stat.vst_ino == st->st_ino &&
            info.pvi.vi_stat.vst_dev == (uint32_t)st->st_dev) return 1;
    }
    return 0;
}

// Another program of this user that has the file open for writing, or 0. About 10 ms.
static pid_t writer(const struct stat *st, pid_t *pids, struct proc_fdinfo *fds) {
    int n = proc_listpids(PROC_UID_ONLY,geteuid(),pids,WRITER_PROCESSES*(int)sizeof *pids)/(int)sizeof *pids;
    for (int i = 0; i < n; i++)
        if (pids[i] > 0 && pids[i] != getpid() && writes(pids[i],st,fds)) return pids[i];
    return 0;
}

// Another program can still be writing to this version through a file it opened earlier. Its last
// words would go into a file without a name. Give it a moment to finish, so the comparison after
// this sees them. macOS keeps file leases to itself, so look at what each program has open.
// Whatever can't be read is left out. A save never fails over it.
// 1 if it is still there after that.
static int wait_for_writer(int dir, const char *name) {
    struct stat st;
    if (fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)) return 0;
    pid_t pid = 0;
    pid_t *pids = malloc(WRITER_PROCESSES*sizeof *pids);
    struct proc_fdinfo *fds = malloc(WRITER_FILES*sizeof *fds);
    if (pids && fds) {
        uint64_t end = clock_gettime_nsec_np(CLOCK_UPTIME_RAW)+250000000;
        pid = writer(&st,pids,fds);
        while (pid && clock_gettime_nsec_np(CLOCK_UPTIME_RAW) < end) {
            nanosleep(&(struct timespec){.tv_nsec = 5000000},NULL);
            if (!writes(pid,&st,fds)) pid = writer(&st,pids,fds);
        }
    }
    free(pids);
    free(fds);
    return pid != 0;
}

static int written(int fd) {
    struct stat st;
    if (fstat(fd,&st)) return 0;
    pid_t *pids = malloc(WRITER_PROCESSES*sizeof *pids);
    struct proc_fdinfo *fds = malloc(WRITER_FILES*sizeof *fds);
    int found = pids && fds && writer(&st,pids,fds);
    free(pids);
    free(fds);
    return found;
}

// Detach the public name before checking it. Unlink only inside a private
// directory. If a new file won the race, put it back without replacing one.
int smd_remove_version(const char *s, size_t n, const Identity *expected) {
    char p[PATH_MAX], tmp[PATH_MAX];
    if (!path(p,s,n)) return -8;
    const char *slash = strrchr(p,'/');
    int len = slash ? (int)(slash-p+1) : 0;
    if (snprintf(tmp,sizeof tmp,"%.*s.simplemd-XXXXXX",len,p) >= (int)sizeof tmp) return -8;
    if (!mkdtemp(tmp)) return staged_end(p, error());
    int dir = open(tmp,O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    int rc = 0;
    struct stat st;
    int share = dir >= 0 && on_share(dir);
    int moved = dir < 0 ? -1 : move_new(share,AT_FDCWD,p,dir,"old");
    Late *late_old = !moved && wait_for_writer(dir,"old") ? late_open(dir,"old",p) : NULL;
    if (moved) rc = error();
    else if (fstatat(dir,"old",&st,AT_SYMLINK_NOFOLLOW) || !S_ISREG(st.st_mode) ||
             st.st_dev != expected->device || st.st_ino != expected->inode ||
             st.st_size != expected->size || ns(st.st_mtimespec) != expected->modified ||
             (st.st_mode & 07777) != expected->mode || st.st_nlink != expected->links ||
             unlinkat(dir,"old",0)) {
        move_new(share,dir,"old",AT_FDCWD,p);
        rc = -6;
        late_free(late_old);
    } else if (late_old) late_keep(late_old);
    if (dir >= 0) close(dir);
    remove_folder(tmp);
    return staged_end(p, rc);
}

#include <dirent.h>

// The new empty file is already visible. Count its data once. A successor
// replaces the locked inode, never another draft that happens to share a name.
int smd_reserve(const char *s, size_t n, uint64_t bytes, int replacing) {
    char pathbuf[PATH_MAX];
    if (!path(pathbuf,s,n)) return -8;
    if (bytes > 536870912ULL) return -11;
    int fd = open(pathbuf,O_DIRECTORY|O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    if (fd < 0) return error();
    struct stat prior, item;
    int status = -9;
    if (flock(fd,LOCK_EX) || (replacing >= 0 && fstat(replacing,&prior))) goto fail;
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
        if (entry->d_namlen < 10 || strncmp(name,"draft-",6) || strcmp(name+entry->d_namlen-4,".smd")) continue;
        if (fstatat(fd,name,&item,AT_SYMLINK_NOFOLLOW)) {
            if (errno == ENOENT) continue;
            status = error();
            break;
        }
        if (!S_ISREG(item.st_mode)) continue;
        if (replacing >= 0 && item.st_dev == prior.st_dev && item.st_ino == prior.st_ino) continue;
        if (item.st_size < 0 || (uint64_t)item.st_size > 536870912ULL - bytes) { status = -11; break; }
        bytes += (uint64_t)item.st_size;
        if (++count > 64) { status = -11; break; }
    }
    closedir(dir);
    if (!status) return fd;
fail:
    close(fd);
    return status;
}
