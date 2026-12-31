// A file server that does the work and loses its answer, and one that gives a free file number out
// again. The real store code runs on a folder that says it is a share. Built by share_answers.py.
#ifdef __linux__
#define _GNU_SOURCE
#endif
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __linux__
#include <sys/statfs.h>
#else
#include <sys/mount.h>
#include <sys/param.h>
#endif

static int lose_rename, lose_link, no_links;
// How many of the next questions about a file get no answer, or create it and lose the answer. A name that
// was free a moment ago stays free in this computer's memory until lstat asks. A rename that comes too late.
static int deaf, lose_create, stale, late;
static const char *late_from, *late_to;
static unsigned long long gone, reused;
static int as_share(struct statfs *f, int r) {
    if (r) return r;
#ifdef __linux__
    f->f_type = 0xFE534D42;
#else
    strcpy(f->f_fstypename, "smbfs");
    f->f_flags &= ~MNT_LOCAL;
#endif
    return 0;
}
static int t_statfs(const char *p, struct statfs *f) {
    if (stale) { errno = ENOENT; return -1; }
    return as_share(f, statfs(p, f));
}
static int t_open(const char *p, int flags, ...) {
    va_list l;
    va_start(l, flags);
    int mode = flags & O_CREAT ? va_arg(l, int) : 0;
    va_end(l);
    if (deaf && !(flags & O_CREAT)) { deaf--; errno = EIO; return -1; }
    int fd = open(p, flags, mode);
    if (fd >= 0 && lose_create && flags & O_CREAT) { close(fd); errno = EIO; return -1; }
    return fd;
}
static int t_fstatfs(int d, struct statfs *f) { return as_share(f, fstatfs(d, f)); }
static int t_rename(const char *a, const char *b) {
    if (late == 1) { late = 2; late_from = a; late_to = b; errno = EIO; return -1; }
    if (late == 2) { late = 0; rename(late_from, late_to); }
    int r = rename(a, b);
    if (!r && lose_rename) { errno = lose_rename; return -1; }
    return r;
}
static int t_linkat(int a, const char *x, int b, const char *y, int f) {
    if (no_links) { errno = ENOTSUP; return -1; }
    int r = linkat(a, x, b, y, f);
    if (!r && lose_link) { errno = EIO; return -1; }
    return r;
}
static int t_lstat(const char *p, struct stat *s) {
    stale = 0;
    int r = lstat(p, s);
    if (!r && reused && s->st_ino == reused) s->st_ino = gone;
    return r;
}
static struct dirent *t_readdir(DIR *d) {
    struct dirent *e = readdir(d);
    if (e && reused && e->d_ino == reused) e->d_ino = gone;
    return e;
}
#define statfs(a, b) t_statfs(a, b)
#define fstatfs(a, b) t_fstatfs(a, b)
#define rename(a, b) t_rename(a, b)
#define open(...) t_open(__VA_ARGS__)
#define linkat(a, b, c, d, e) t_linkat(a, b, c, d, e)
#define lstat(a, b) t_lstat(a, b)
#define readdir(a) t_readdir(a)
#ifdef __linux__
#include "../../pkg/store/native/linux.c"
#else
#include "../../pkg/store/native/files.c"
#endif

static char root[PATH_MAX - 64], a[PATH_MAX], b[PATH_MAX], c[PATH_MAX];
static int failed;
static void put(const char *p, const char *s) {
    int f = open(p, O_CREAT | O_TRUNC | O_WRONLY, 0644);
    if (f < 0 || write(f, s, strlen(s)) != (ssize_t)strlen(s) || close(f)) _exit(9);
}
// Whether the file has these words and one name. "" means that there is no file.
static int has(const char *p, const char *want) {
    char got[99] = {0};
    struct stat s;
    int f = open(p, O_RDONLY);
    if (f < 0) return !*want;
    int ok = *want && read(f, got, 98) >= 0 && !strcmp(got, want) && !fstat(f, &s) && s.st_nlink == 1;
    close(f);
    return ok;
}
static void check(const char *what, int ok) {
    printf("%s %s\n", ok ? "PASS" : "FAIL", what);
    failed |= !ok;
}
static int publish(const char *x, const char *y) { return smd_publish(x, strlen(x), y, strlen(y), 0); }

int main(int argc, char **argv) {
    if (argc != 2 || !realpath(argv[1], a) || strlen(a) >= sizeof root) return 9;
    strcpy(root, a);
    snprintf(a, sizeof a, "%s/note.md", root);
    snprintf(b, sizeof b, "%s/moved.md", root);
    snprintf(c, sizeof c, "%s/simplemd-conflict-1", root);
#ifdef __linux__
    int lost[] = {EIO, ENOENT};
    for (int i = 0; i < 2; i++) {
        lose_rename = lost[i];
        put(a, "the only copy");
        publish(a, b);
        check(i ? "a move whose answer says the file is missing" : "a move whose answer is lost", has(a, "") && has(b, "the only copy"));
        unlink(b);
    }
    lose_rename = 0;
    lose_link = 1;
    put(c, "new words");
    check("a finished save whose answer is lost", !publish(c, a) && has(a, "new words") && has(c, ""));
    lose_link = 0;
    put(c, "newer words");
    check("a name that is taken", publish(c, a) == -4 && has(a, "new words") && has(c, "newer words"));
    unlink(a);
    no_links = 1;
    check("a server without links", !publish(c, a) && has(a, "newer words") && has(c, ""));
    // Nothing is known any more: the note is gone and only the empty file is there.
    unlink(a);
    check("a move of a note that is gone leaves no empty file", publish(a, b) == -1 && has(b, ""));
    no_links = 0;
    lose_link = 1;
    deaf = 1;
    put(c, "new words");
    check("a finished save whose answer is lost, and the next one too", !publish(c, a) && has(a, "new words") && has(c, ""));
    lose_link = 0;
    unlink(a);
    put(c, "the note, aside");
    stale = 1;
    check("a note aside that this computer still thinks is gone", !publish(c, a) && has(a, "the note, aside") && has(c, ""));
    unlink(a);
    put(c, "the note, aside");
    no_links = lose_create = 1;
    check("a server without links that loses the answer to the empty file", !publish(c, a) && has(a, "the note, aside") && has(c, ""));
    lose_create = 0;
    late = 1;
    check("a move that the server carries out after it was given up", publish(a, b) && (has(a, "the note, aside") || has(b, "the note, aside")));
    late = 0;
#else
    put(a, "mine");
    Identity id;
    char target[PATH_MAX], out[PATH_MAX] = "";
    int fd = smd_reader(a, strlen(a), 1, &id, target, sizeof target);
    smd_close(fd);
    struct stat s;
    unlink(a);
    usleep(20000);
    put(b, "another document");
    if (lstat(b, &s)) return 9;
    gone = id.inode;
    reused = s.st_ino;
    check("another file with the number of a deleted note", fd >= 0 && smd_renamed(a, id.inode, id.created, out) != 0);
    reused = 0;
    unlink(b);
    put(a, "mine");
    fd = smd_reader(a, strlen(a), 1, &id, target, sizeof target);
    smd_close(fd);
    if (rename(a, b)) return 9;
    check("the renamed note itself", !smd_renamed(a, id.inode, id.created, out) && !strcmp(strrchr(out, '/'), "/moved.md"));
#endif
    return failed;
}
