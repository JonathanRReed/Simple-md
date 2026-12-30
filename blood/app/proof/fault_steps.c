// Preloaded into the app on Linux. Counts the file steps on names below FAULT_ROOT, and at step
// FAULT_AT kills the app (FAULT_KILL: before, after or half) or lets FAULT_FOR steps fail with FAULT_ERR.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <unistd.h>

static const char *root, *kill_at;
static size_t root_len;
static long at, span, code;
static int log_fd = -1;
static atomic_long steps;

__attribute__((constructor)) static void start(void) {
    root = getenv("FAULT_ROOT");
    root_len = root ? strlen(root) : 0;
    kill_at = getenv("FAULT_KILL");
    at = getenv("FAULT_AT") ? atol(getenv("FAULT_AT")) : 0;
    span = getenv("FAULT_FOR") ? atol(getenv("FAULT_FOR")) : 1;
    code = getenv("FAULT_ERR") ? atol(getenv("FAULT_ERR")) : EIO;
    const char *log = getenv("FAULT_LOG");
    if (log) log_fd = (int)syscall(SYS_openat, AT_FDCWD, log, O_WRONLY|O_CREAT|O_APPEND|O_CLOEXEC, 0600);
    unsetenv("LD_PRELOAD");
}
static int below(const char *p) { return root_len && p && !strncmp(p, root, root_len) && !strstr(p, ".writer-done"); }
static int fd_below(int fd) {
    char link[64], out[PATH_MAX];
    if (fd < 0 || fd == log_fd || !root_len) return 0;
    snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
    long n = syscall(SYS_readlinkat, AT_FDCWD, link, out, sizeof out - 1);
    if (n <= 0) return 0;
    out[n] = 0;
    return below(out);
}
static void die(void) { syscall(SYS_kill, syscall(SYS_getpid), SIGKILL); for (;;) syscall(SYS_pause); }
// 0: go on. 1: fail with errno set. 2: kill after the step. 3: half a write, then kill.
static int turn(const char *name) {
    long n = atomic_fetch_add(&steps, 1) + 1;
    int hit = at && n >= at && n < at + (kill_at ? 1 : span);
    if (log_fd >= 0) {
        char line[96];
        int len = snprintf(line, sizeof line, "%ld %s%s\n", n, name, hit ? " FAULT" : "");
        syscall(SYS_write, log_fd, line, len);
    }
    if (!hit) return 0;
    if (!kill_at) { errno = (int)code; return 1; }
    if (!strcmp(kill_at, "before")) die();
    return strcmp(kill_at, "half") ? 2 : 3;
}
#define REAL(ret, name, ...) static ret (*real)(__VA_ARGS__); if (!real) real = dlsym(RTLD_NEXT, name)
#define RUN(type, watched, name, bad, call) \
    int t = (watched) ? turn(name) : 0; \
    if (t == 1) return bad; \
    type r = call; \
    if (t) die(); \
    return r

int open(const char *p, int flags, ...) {
    va_list v; va_start(v, flags); mode_t mode = va_arg(v, mode_t); va_end(v);
    REAL(int, "open", const char *, int, ...);
    RUN(int, below(p), flags & O_CREAT ? "create" : flags & O_DIRECTORY ? "open-dir" : "open", -1, real(p, flags, mode));
}
int openat(int d, const char *p, int flags, ...) {
    va_list v; va_start(v, flags); mode_t mode = va_arg(v, mode_t); va_end(v);
    REAL(int, "openat", int, const char *, int, ...);
    RUN(int, below(p) || (p && *p != '/' && d >= 0 && fd_below(d)), "openat", -1, real(d, p, flags, mode));
}
ssize_t write(int fd, const void *b, size_t n) {
    REAL(ssize_t, "write", int, const void *, size_t);
    int t = fd > 2 && fd_below(fd) ? turn("write") : 0;
    if (t == 1) return -1;
    if (t == 3) { real(fd, b, n / 2); die(); }
    ssize_t r = real(fd, b, n);
    if (t) die();
    return r;
}
ssize_t read(int fd, void *b, size_t n) {
    REAL(ssize_t, "read", int, void *, size_t);
    RUN(ssize_t, fd > 2 && fd_below(fd), "read", -1, real(fd, b, n));
}
int fsync(int fd) { REAL(int, "fsync", int); RUN(int, fd_below(fd), "fsync", -1, real(fd)); }
int flock(int fd, int op) { REAL(int, "flock", int, int); RUN(int, fd_below(fd), "flock", -1, real(fd, op)); }
int fchmod(int fd, mode_t m) { REAL(int, "fchmod", int, mode_t); RUN(int, fd_below(fd), "fchmod", -1, real(fd, m)); }
int close(int fd) {
    REAL(int, "close", int);
    int t = fd > 2 && fd_below(fd) ? turn("close") : 0, e = errno;
    int r = real(fd);
    if (t == 1) { errno = e; return -1; }
    if (t) die();
    return r;
}
int fstat(int fd, struct stat *s) { REAL(int, "fstat", int, struct stat *); RUN(int, fd_below(fd), "fstat", -1, real(fd, s)); }
int stat(const char *p, struct stat *s) { REAL(int, "stat", const char *, struct stat *); RUN(int, below(p), "stat", -1, real(p, s)); }
int lstat(const char *p, struct stat *s) { REAL(int, "lstat", const char *, struct stat *); RUN(int, below(p), "lstat", -1, real(p, s)); }
int fstatat(int d, const char *p, struct stat *s, int f) {
    REAL(int, "fstatat", int, const char *, struct stat *, int);
    RUN(int, below(p) || (p && *p != '/' && fd_below(d)), "fstatat", -1, real(d, p, s, f));
}
ssize_t flistxattr(int fd, char *b, size_t n) { REAL(ssize_t, "flistxattr", int, char *, size_t); RUN(ssize_t, fd_below(fd), "flistxattr", -1, real(fd, b, n)); }
ssize_t fgetxattr(int fd, const char *k, void *b, size_t n) {
    REAL(ssize_t, "fgetxattr", int, const char *, void *, size_t);
    RUN(ssize_t, fd_below(fd), "fgetxattr", -1, real(fd, k, b, n));
}
int rename(const char *a, const char *b) { REAL(int, "rename", const char *, const char *); RUN(int, below(a) || below(b), "rename", -1, real(a, b)); }
int renameat(int d, const char *a, int e, const char *b) {
    REAL(int, "renameat", int, const char *, int, const char *);
    RUN(int, below(a) || below(b), "renameat", -1, real(d, a, e, b));
}
int renameat2(int d, const char *a, int e, const char *b, unsigned f) {
    REAL(int, "renameat2", int, const char *, int, const char *, unsigned);
    RUN(int, below(a) || below(b), "renameat2", -1, real(d, a, e, b, f));
}
int linkat(int d, const char *a, int e, const char *b, int f) {
    REAL(int, "linkat", int, const char *, int, const char *, int);
    RUN(int, below(a) || below(b), "linkat", -1, real(d, a, e, b, f));
}
int unlink(const char *p) { REAL(int, "unlink", const char *); RUN(int, below(p), "unlink", -1, real(p)); }
int unlinkat(int d, const char *p, int f) {
    REAL(int, "unlinkat", int, const char *, int);
    RUN(int, below(p) || (p && *p != '/' && fd_below(d)), "unlinkat", -1, real(d, p, f));
}
int mkdir(const char *p, mode_t m) { REAL(int, "mkdir", const char *, mode_t); RUN(int, below(p), "mkdir", -1, real(p, m)); }
int rmdir(const char *p) { REAL(int, "rmdir", const char *); RUN(int, below(p), "rmdir", -1, real(p)); }
char *mkdtemp(char *p) { REAL(char *, "mkdtemp", char *); RUN(char *, below(p), "mkdtemp", NULL, real(p)); }
int fsetxattr(int fd, const char *k, const void *b, size_t n, int f) {
    REAL(int, "fsetxattr", int, const char *, const void *, size_t, int);
    RUN(int, fd_below(fd), "fsetxattr", -1, real(fd, k, b, n, f));
}
int fremovexattr(int fd, const char *k) { REAL(int, "fremovexattr", int, const char *); RUN(int, fd_below(fd), "fremovexattr", -1, real(fd, k)); }
int fchown(int fd, uid_t u, gid_t g) { REAL(int, "fchown", int, uid_t, gid_t); RUN(int, fd_below(fd), "fchown", -1, real(fd, u, g)); }
int ftruncate(int fd, off_t n) { REAL(int, "ftruncate", int, off_t); RUN(int, fd_below(fd), "ftruncate", -1, real(fd, n)); }
int fdatasync(int fd) { REAL(int, "fdatasync", int); RUN(int, fd_below(fd), "fdatasync", -1, real(fd)); }
ssize_t pread(int fd, void *b, size_t n, off_t at) { REAL(ssize_t, "pread", int, void *, size_t, off_t); RUN(ssize_t, fd_below(fd), "pread", -1, real(fd, b, n, at)); }
int statx(int d, const char *p, int f, unsigned m, struct statx *s) {
    REAL(int, "statx", int, const char *, int, unsigned, struct statx *);
    RUN(int, below(p) || (p && !*p && fd_below(d)), "statx", -1, real(d, p, f, m, s));
}
