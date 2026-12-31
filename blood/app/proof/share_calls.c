// What the app asked a Mac file share and what it heard, one line per call, for a case that failed.
// share_notes.py loads it into the app with SHARE_LAYER and prints the end of the list.
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/param.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static void tell(const char *call, const char *a, const char *b, int result, const struct stat *st) {
    int e = errno;
    static _Atomic int log;
    if (!log) log = open(getenv("SHARE_CALLS"), O_WRONLY|O_CREAT|O_APPEND|O_CLOEXEC, 0600);
    if (strstr(a, "note.md") || strstr(a, "simplemd-") || strstr(b, "note.md")) {
        const char *x = strrchr(a, '/'), *y = strrchr(b, '/');
        char line[700];
        int n = snprintf(line, sizeof line, "%llu %s %s %s = %d %s", clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1000000%1000000,
                         call, x ? x+1 : a, y ? y+1 : b, result, result < 0 ? strerror(e) : "");
        if (st && !result) n += snprintf(line+n, sizeof line-n, "file %llu size %lld written %ld.%09ld changed %ld.%09ld mode %o links %d", st->st_ino, st->st_size,
                                         st->st_mtimespec.tv_sec%100000, st->st_mtimespec.tv_nsec, st->st_ctimespec.tv_sec%100000, st->st_ctimespec.tv_nsec, st->st_mode, st->st_nlink);
        line[n++] = '\n';
        write(log, line, n);
    }
    errno = e;
}

static int t_open(const char *p, int flags, ...) {
    va_list l;
    va_start(l, flags);
    int mode = flags & O_CREAT ? va_arg(l, int) : 0;
    va_end(l);
    int r = open(p, flags, mode);
    tell(flags & O_CREAT ? "create" : "open", p, "", r, NULL);
    return r;
}
static int t_stat(const char *p, struct stat *st) { int r = stat(p, st); tell("stat", p, "", r, st); return r; }
static int t_lstat(const char *p, struct stat *st) { int r = lstat(p, st); tell("lstat", p, "", r, st); return r; }
static int t_fstat(int fd, struct stat *st) {
    char p[PATH_MAX] = "";
    int r = fstat(fd, st), e = errno;
    if (fcntl(fd, F_GETPATH, p)) p[0] = 0;
    errno = e;
    tell("fstat", p, "", r, st);
    return r;
}
static int t_fstatat(int dir, const char *p, struct stat *st, int how) { int r = fstatat(dir, p, st, how); tell("fstatat", p, "note.md", r, st); return r; }
static int t_renameat(int a, const char *p, int b, const char *q) { int r = renameat(a, p, b, q); tell("renameat", p, q, r, NULL); return r; }
static int t_renameatx(int a, const char *p, int b, const char *q, unsigned how) { int r = renameatx_np(a, p, b, q, how); tell("renameatx", p, q, r, NULL); return r; }
static int t_unlink(const char *p) { int r = unlink(p); tell("unlink", p, "", r, NULL); return r; }

#define INSTEAD(mine, theirs) __attribute__((used, section("__DATA,__interpose"))) static struct { const void *a, *b; } i_##mine = {(const void *)mine, (const void *)theirs}
INSTEAD(t_open, open); INSTEAD(t_stat, stat); INSTEAD(t_lstat, lstat); INSTEAD(t_fstat, fstat); INSTEAD(t_fstatat, fstatat);
INSTEAD(t_renameat, renameat); INSTEAD(t_renameatx, renameatx_np); INSTEAD(t_unlink, unlink);
