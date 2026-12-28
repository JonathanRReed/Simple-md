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
static Identity identity(struct stat s) {
    return (Identity){s.st_dev, s.st_ino, s.st_size, ns(s.st_mtim),
        ns(s.st_ctim), 0, s.st_mode & 07777, s.st_nlink, 1};
}
static int path(char *p, const char *s, size_t n) {
    if (!n || n >= PATH_MAX || memchr(s,0,n)) return 0;
    memcpy(p,s,n);
    p[n]=0;
    return 1;
}

int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {
    char p[PATH_MAX], link[64];
    struct stat st;
    if (!path(p,s,n)) return -8;
    if ((follow ? stat(p,&st) : lstat(p,&st))) return errno==ENOENT || errno==ENOTDIR ? -1 : -9;
    if (!S_ISREG(st.st_mode)) return -7;
    int fd=open(p,O_RDONLY|O_CLOEXEC|O_NONBLOCK|O_NOCTTY|(follow ? 0 : O_NOFOLLOW));
    if (fd<0) return -9;
    snprintf(link,sizeof link,"/proc/self/fd/%d",fd);
    ssize_t len=readlink(link,target,cap);
    if (len<1 || (size_t)len>=cap || fstat(fd,&st) || !S_ISREG(st.st_mode)) {
        close(fd);
        return -8;
    }
    target[len]=0;
    *id=identity(st);
    return fd;
}

int smd_load(int fd, const char *s, size_t n, const Identity *id, char *out, size_t len) {
    char p[PATH_MAX];
    struct stat st;
    if (!path(p,s,n) || len>id->size) return -8;
    while (len) {
        ssize_t got=read(fd,out,len);
        if (got<0 && errno==EINTR) continue;
        if (got<=0) return -6;
        out+=got; len-=got;
    }
    if (fstat(fd,&st)) return -6;
    Identity file=identity(st);
    if (stat(p,&st)) return -6;
    Identity name=identity(st);
    return memcmp(&file,id,sizeof file) || memcmp(&name,id,sizeof name) ? -6 : 0;
}
int smd_close(int fd) { return close(fd); }
uint64_t smd_nonce(void) { return ((uint64_t)arc4random()<<32)|arc4random(); }

// No write or recovery service. Return store.Problem.Unsupported.
int smd_create(const char *s, size_t n) { return -5; }
int smd_write(int fd, const char *data, size_t len) { return -5; }
int smd_flush(int fd) { return -5; }
int smd_metadata(int fd, const char *s, size_t n, const Identity *expected, char *names, size_t cap) { return -5; }
int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) { return -5; }
int smd_remove(const char *s, size_t n) { return -5; }
int smd_sync(const char *s, size_t n) { return -5; }
int smd_private(const char *s, size_t n) { return -5; }
int smd_claim(const char *s, size_t n) { return -5; }
int smd_elsewhere(const char *s, size_t n, const Identity *id) { return 1; }
int smd_verify_name(int fd, const char *s, size_t n) { return -5; }
int smd_remove_version(const char *s, size_t n, const Identity *expected) { return -5; }
int smd_reserve(const char *s, size_t n, uint64_t bytes, int replacing) { return -5; }
