#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>

typedef struct {
    uint64_t device, inode, size;
    int64_t modified, changed, created;
    uint64_t mode, links, writable;
} Identity;

static int error(void) {
    switch (errno) {
        case ENOENT: case ENOTDIR: return -1;
        case EROFS: case EPERM: case EACCES: return -2;
        case EDQUOT: case ENOSPC: return -3;
        case EEXIST: return -4;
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
    return a.device == b.device && a.inode == b.inode && a.size == b.size &&
        a.modified == b.modified && a.changed == b.changed && a.links == b.links && a.mode == b.mode;
}
int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n) || cap < PATH_MAX) return -8;
    if ((follow ? stat(p,&st) : lstat(p,&st))) return error();
    if (!S_ISREG(st.st_mode)) return -7;
    int fd = open(p, O_RDONLY|O_CLOEXEC|O_NONBLOCK|O_NOCTTY|(follow ? 0 : O_NOFOLLOW));
    if (fd < 0) return error();
    if (fstat(fd,&st) || fcntl(fd,F_GETPATH,target)) {
        int e = error(); close(fd); return e;
    }
    if (!S_ISREG(st.st_mode)) { close(fd); return -7; }
    *id = identity(st);
    id->writable = !(st.st_flags & (UF_IMMUTABLE|SF_IMMUTABLE)) && !access(p,W_OK);
    char parent[PATH_MAX];
    strcpy(parent,target);
    char *last = strrchr(parent,'/');
    if (last) {
        last[last == parent] = 0;
        if (access(parent,W_OK|X_OK)) id->writable = 0;
    }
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
    if (fstat(fd,&st) || !same(*id,identity(st)) || stat(p,&st) || !same(*id,identity(st))) return -6;
    return 0;
}
int smd_close(int fd) { return close(fd) ? error() : 0; }

#include <copyfile.h>
#include <sys/attr.h>
#include <stdlib.h>
#include <stdio.h>
#include <sys/file.h>

uint64_t smd_nonce(void) {
    uint64_t n;
    arc4random_buf(&n,sizeof n);
    return n;
}
int smd_create(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p,s,n)) return -8;
    int fd = open(p,O_CREAT|O_EXCL|O_CLOEXEC|O_WRONLY|O_NOFOLLOW|O_EXLOCK|O_NONBLOCK,0600);
    return fd < 0 ? error() : fd;
}
int smd_write(int fd, const char *data, size_t len) {
    while (len) {
        ssize_t written = write(fd,data,len);
        if (written < 0 && errno == EINTR) continue;
        if (written <= 0) return error();
        data += written; len -= written;
    }
    return 0;
}
int smd_flush(int fd) { return fcntl(fd,F_FULLFSYNC) ? error() : 0; }
int smd_metadata(int fd, const char *s, size_t n, const Identity *expected) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n)) return -8;
    int src = open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC|O_NOCTTY);
    if (src < 0) return error();
    int rc = 0;
    struct attrlist attrs = {.bitmapcount=ATTR_BIT_MAP_COUNT, .commonattr=ATTR_CMN_CRTIME};
    if (fstat(src,&st) || !S_ISREG(st.st_mode) || !same(*expected,identity(st))) rc = -6;
    else if (fchown(fd,st.st_uid,st.st_gid) || fchmod(fd,st.st_mode & 0777) ||
             fcopyfile(src,fd,NULL,COPYFILE_XATTR|COPYFILE_ACL) ||
             fsetattrlist(fd,&attrs,&st.st_birthtimespec,sizeof st.st_birthtimespec,0)) rc = error();
    close(src);
    return rc;
}
int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) {
    char x[PATH_MAX], y[PATH_MAX];
    if (!path(x,a,an) || !path(y,b,bn)) return -8;
    if (op == 2) return link(x,y) ? error() : 0;
    if (!renamex_np(x,y,op ? RENAME_SWAP : RENAME_EXCL)) return 0;
    return errno == EINVAL ? -5 : error();
}
int smd_remove(const char *s, size_t n) {
    char p[PATH_MAX];
    if (!path(p,s,n)) return -8;
    return unlink(p) ? error() : 0;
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

int smd_private(const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n) || p[0] != '/') return -8;
    if (mkdir(p,0700) && errno != EEXIST) return error();
    if (lstat(p,&st)) return error();
    return S_ISDIR(st.st_mode) && st.st_uid == geteuid() && !(st.st_mode & 077) ? 0 : -2;
}
int smd_claim(const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n)) return -8;
    int fd = open(p,O_RDONLY|O_EXLOCK|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK|O_NOCTTY);
    if (fd < 0) return error();
    if (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid != geteuid() ||
        st.st_nlink != 1 || (st.st_mode & 077)) { close(fd); return -2; }
    return fd;
}

int smd_locate(int fd, char *out, size_t cap) {
    struct stat st;
    if (cap < PATH_MAX || fstat(fd,&st)) return -9;
    if (!st.st_nlink) return -1;
    return fcntl(fd,F_GETPATH,out) ? error() : 0;
}

int smd_verify_name(int fd, const char *s, size_t n) {
    char p[PATH_MAX];
    struct stat held, named;
    if (!path(p,s,n)) return -8;
    if (fstat(fd,&held) || lstat(p,&named)) return error();
    return held.st_nlink == 1 && held.st_dev == named.st_dev && held.st_ino == named.st_ino ? 0 : -6;
}
