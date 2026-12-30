// A folder shown again as a drive that delays, fails or lies at a chosen step. Only for drives.py.
//   drive BACKING CONTROL MOUNTPOINT
// CONTROL is a folder outside the drive. `log` gets one line for each step: number, thread, step,
// path, result, milliseconds. `rules` is read before every step, one rule a line:
//   STEP PART-OF-PATH FIRST COUNT ACTION [VALUE]
// STEP and PART can be `*`. FIRST counts the steps this rule matches, from 1.
//   err N    fail with this error, nothing done       after N   do it, then fail with this error
//   delay N  wait so many milliseconds first          lie       say it worked, nothing done
//   unlisted N  fail with this error until a folder is listed
//   hold NAME  create CONTROL/NAME.reached and wait until CONTROL/NAME.go exists
// `traits` is read once: noflags noswap nolink nofsync noflock noxattr times2 newino ownino
#define FUSE_USE_VERSION 31
#define _GNU_SOURCE
#include <fuse.h>
#include <dirent.h>
#include <errno.h>
#include <stdatomic.h>
#include <fcntl.h>
#include <limits.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <sys/xattr.h>
#include <time.h>
#include <unistd.h>

static char back[PATH_MAX], ctl[PATH_MAX], traits[256];
static int log_fd;
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static long counts[64], number;
static char known[64][256];
static atomic_int listed;
static int has(const char *t) { return strstr(traits, t) != NULL; }
// A file that was deleted while open has no path any more.
#define NAMED(p) if (!(p)) (p) = "/gone"
static void at(char *out, const char *dir, const char *p) { snprintf(out, PATH_MAX, "%s%s%s", dir, *p == '/' ? "" : "/", p); }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec*1e3+t.tv_nsec/1e6; }
static void nap(long ms) { nanosleep(&(struct timespec){ms/1000, ms%1000*1000000}, NULL); }

// 0: go on. Below 0: fail. 1: say it worked. `later` gets an error for after the step.
static int rule(const char *step, const char *p, int *later) {
    char name[PATH_MAX], line[512];
    at(name, ctl, "rules");
    FILE *f = fopen(name, "r");
    if (!f) return 0;
    int out = 0;
    for (int i = 0; i < 64 && fgets(line, sizeof line, f); i++) {
        char s[32], part[256], action[16], value[64] = "0";
        long first, count;
        if (sscanf(line, "%31s %255s %ld %ld %15s %63s", s, part, &first, &count, action, value) < 5) continue;
        if ((strcmp(s, "*") && strcmp(s, step)) || (strcmp(part, "*") && !strstr(p, part))) continue;
        pthread_mutex_lock(&mu);
        // A new set of rules counts from the start.
        if (strcmp(known[i], line)) { snprintf(known[i], sizeof known[i], "%.255s", line); counts[i] = 0; listed = 0; }
        long n = ++counts[i];
        pthread_mutex_unlock(&mu);
        if (n < first || n >= first+count) continue;
        if (!strcmp(action, "err")) out = -atoi(value);
        else if (!strcmp(action, "unlisted")) out = listed ? 0 : -atoi(value);
        else if (!strcmp(action, "after")) *later = -atoi(value);
        else if (!strcmp(action, "lie")) out = 1;
        else if (!strcmp(action, "delay")) nap(atol(value));
        else if (!strcmp(action, "hold")) {
            char reached[PATH_MAX+80], go[PATH_MAX+80];
            snprintf(reached, sizeof reached, "%s/%s.reached", ctl, value);
            snprintf(go, sizeof go, "%s/%s.go", ctl, value);
            close(open(reached, O_CREAT|O_WRONLY, 0600));
            for (int k = 0; k < 60000 && access(go, F_OK); k++) nap(1);
        }
        if (out) break;
    }
    fclose(f);
    return out;
}
static int note(const char *step, const char *p, int rc, double t, int tid) {
    char line[PATH_MAX+128];
    pthread_mutex_lock(&mu);
    int n = snprintf(line, sizeof line, "%ld %d %s %s %d %.0f\n", ++number, tid, step, p, rc, now()-t);
    if (write(log_fd, line, n) < 0) {}
    pthread_mutex_unlock(&mu);
    return rc;
}
#define STEP(name, p, call) \
    NAMED(p); \
    char x[PATH_MAX]; at(x, back, p); (void)x; \
    double t0 = now(); int later = 0, tid = fuse_get_context()->pid; \
    int rc = rule(name, p, &later); \
    if (!rc) { rc = (call); if (rc < 0 && rc == -1) rc = -errno; } else if (rc == 1) rc = 0; \
    if (later && rc >= 0) rc = later; \
    return note(name, p, rc, t0, tid)

static void shown(struct stat *s) {
    if (has("times2")) {
        s->st_mtim.tv_sec &= ~1L; s->st_mtim.tv_nsec = 0;
        s->st_ctim = s->st_mtim;
    }
    // Some drives give a file another number each time they are asked.
    static atomic_long ino = 1000;
    if (has("newino")) s->st_ino = ++ino;
}
static int d_getattr(const char *p, struct stat *s, struct fuse_file_info *fi) {
    STEP(fi ? "fgetattr" : "getattr", p, ({ int r = fi ? fstat(fi->fh, s) : lstat(x, s); if (!r) shown(s); r; }));
}
static int d_readdir(const char *p, void *buf, fuse_fill_dir_t fill, off_t off, struct fuse_file_info *fi, enum fuse_readdir_flags fl) {
    (void)off; (void)fi; (void)fl;
    STEP("readdir", p, ({
        DIR *d = opendir(x); int r = d ? 0 : -1;
        listed = 1;
        if (d) { for (struct dirent *e; (e = readdir(d));) fill(buf, e->d_name, NULL, 0, 0); closedir(d); }
        r; }));
}
static int d_open(const char *p, struct fuse_file_info *fi) {
    STEP("open", p, ({ int fd = open(x, fi->flags & ~(O_NOFOLLOW|O_NONBLOCK)); fi->fh = fd; fi->direct_io = 1; fd < 0 ? -1 : 0; }));
}
static int d_create(const char *p, mode_t m, struct fuse_file_info *fi) {
    STEP("create", p, ({ int fd = open(x, fi->flags & ~O_NONBLOCK, m); fi->fh = fd; fi->direct_io = 1; fd < 0 ? -1 : 0; }));
}
static int d_read(const char *p, char *b, size_t n, off_t o, struct fuse_file_info *fi) { STEP("read", p, pread(fi->fh, b, n, o)); }
static int d_write(const char *p, const char *b, size_t n, off_t o, struct fuse_file_info *fi) {
    NAMED(p);
    char x[PATH_MAX]; at(x, back, p);
    double t0 = now(); int later = 0, tid = fuse_get_context()->pid;
    int rc = rule("write", p, &later);
    if (!rc) { rc = pwrite(fi->fh, b, n, o); if (rc < 0) rc = -errno; } else if (rc == 1) rc = n;
    if (later) rc = later;
    return note("write", p, rc, t0, tid);
}
// close() reports what this answers.
static int d_flush(const char *p, struct fuse_file_info *fi) { (void)fi; STEP("close", p, 0); }
static int d_release(const char *p, struct fuse_file_info *fi) { (void)p; close(fi->fh); return 0; }
static int d_fsync(const char *p, int data, struct fuse_file_info *fi) { (void)data; STEP("fsync", p, has("nofsync") ? -EINVAL : fsync(fi->fh)); }
static int d_fsyncdir(const char *p, int data, struct fuse_file_info *fi) { (void)data; (void)fi; STEP("fsyncdir", p, has("nofsync") ? -EINVAL : 0); }
static int d_unlink(const char *p) { STEP("unlink", p, unlink(x)); }
static int d_rmdir(const char *p) { STEP("rmdir", p, rmdir(x)); }
static int d_mkdir(const char *p, mode_t m) { STEP("mkdir", p, mkdir(x, m)); }
static int d_rename(const char *p, const char *q, unsigned f) {
    char y[PATH_MAX]; at(y, back, q);
    STEP(f == 2 ? "swap" : f == 1 ? "place" : "rename", p,
        (f && has("noflags")) || (f == 2 && has("noswap")) ? -EINVAL : (int)syscall(SYS_renameat2, AT_FDCWD, x, AT_FDCWD, y, f));
}
static int d_link(const char *p, const char *q) { char y[PATH_MAX]; at(y, back, q); STEP("link", p, has("nolink") ? -EOPNOTSUPP : link(x, y)); }
static int d_symlink(const char *to, const char *p) { STEP("symlink", p, symlink(to, x)); }
static int d_readlink(const char *p, char *b, size_t n) { STEP("readlink", p, ({ ssize_t k = readlink(x, b, n-1); if (k >= 0) b[k] = 0; k < 0 ? -1 : 0; })); }
static int d_chmod(const char *p, mode_t m, struct fuse_file_info *fi) { (void)fi; STEP("chmod", p, chmod(x, m)); }
static int d_chown(const char *p, uid_t u, gid_t g, struct fuse_file_info *fi) { (void)fi; STEP("chown", p, lchown(x, u, g)); }
static int d_truncate(const char *p, off_t n, struct fuse_file_info *fi) { STEP("truncate", p, fi ? ftruncate(fi->fh, n) : truncate(x, n)); }
static int d_utimens(const char *p, const struct timespec t[2], struct fuse_file_info *fi) { (void)fi; STEP("utimens", p, utimensat(AT_FDCWD, x, t, AT_SYMLINK_NOFOLLOW)); }
static int d_statfs(const char *p, struct statvfs *s) { STEP("statfs", p, statvfs(x, s)); }
static int d_flock(const char *p, struct fuse_file_info *fi, int op) { STEP("flock", p, has("noflock") ? -ENOTSUP : flock(fi->fh, op)); }
static int d_getxattr(const char *p, const char *k, char *b, size_t n) { STEP("getxattr", p, has("noxattr") ? -ENOTSUP : (int)lgetxattr(x, k, b, n)); }
static int d_setxattr(const char *p, const char *k, const char *b, size_t n, int f) { STEP("setxattr", p, has("noxattr") ? -ENOTSUP : lsetxattr(x, k, b, n, f)); }
static int d_listxattr(const char *p, char *b, size_t n) { STEP("listxattr", p, has("noxattr") ? -ENOTSUP : (int)llistxattr(x, b, n)); }
static int d_removexattr(const char *p, const char *k) { STEP("removexattr", p, has("noxattr") ? -ENOTSUP : lremovexattr(x, k)); }
static void *d_init(struct fuse_conn_info *c, struct fuse_config *cfg) {
    (void)c;
    cfg->use_ino = !has("ownino"); cfg->nullpath_ok = 0; cfg->hard_remove = 1;
    cfg->attr_timeout = cfg->entry_timeout = cfg->negative_timeout = 0;
    return NULL;
}
static const struct fuse_operations ops = {
    .init = d_init, .getattr = d_getattr, .readdir = d_readdir, .open = d_open, .create = d_create, .read = d_read,
    .write = d_write, .flush = d_flush, .release = d_release, .fsync = d_fsync, .fsyncdir = d_fsyncdir, .unlink = d_unlink,
    .rmdir = d_rmdir, .mkdir = d_mkdir, .rename = d_rename, .link = d_link, .symlink = d_symlink, .readlink = d_readlink,
    .chmod = d_chmod, .chown = d_chown, .truncate = d_truncate, .utimens = d_utimens, .statfs = d_statfs, .flock = d_flock,
    .getxattr = d_getxattr, .setxattr = d_setxattr, .listxattr = d_listxattr, .removexattr = d_removexattr,
};
int main(int argc, char **argv) {
    char name[PATH_MAX];
    if (argc != 4 || !realpath(argv[1], back) || !realpath(argv[2], ctl)) return 2;
    at(name, ctl, "log");
    log_fd = open(name, O_CREAT|O_APPEND|O_WRONLY|O_CLOEXEC, 0600);
    at(name, ctl, "traits");
    FILE *f = fopen(name, "r");
    if (f) { if (!fgets(traits, sizeof traits, f)) *traits = 0; fclose(f); }
    umask(0);
    char *args[] = {argv[0], "-f", "-o", "default_permissions", argv[3]};
    return fuse_main(5, args, &ops, NULL);
}
