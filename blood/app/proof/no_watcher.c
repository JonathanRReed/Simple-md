// Watchers that cannot start or never tell anything, for unseen_changes.py. Loaded into the app with
// DYLD_INSERT_LIBRARIES or LD_PRELOAD. UNSEEN is a folder of ours: with a file `refuse` in it no
// watcher starts, with a file `silent` (macOS) the disk with the folder `notes` looks like another computer's and tells nothing.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int asked(const char *what) {
    char p[4096];
    int before = errno;
    snprintf(p, sizeof p, "%s/%s", getenv("UNSEEN") ? getenv("UNSEEN") : "", what);
    int yes = !access(p, F_OK);
    errno = before;
    return yes;
}

#ifdef __APPLE__
#include <sys/mount.h>
static int watch_open(const char *p, int flags, ...) {
    char nothing[4096];
    va_list more;
    va_start(more, flags);
    int mode = flags & O_CREAT ? va_arg(more, int) : 0;
    va_end(more);
    if (flags & O_EVTONLY) {
        if (asked("refuse")) { errno = EMFILE; return -1; }
        // Nothing ever happens to that file.
        if (strstr(p, "/notes") && asked("silent")) { snprintf(nothing, sizeof nothing, "%s/silent", getenv("UNSEEN")); p = nothing; }
    }
    return open(p, flags, mode);
}
static int away_statfs(const char *p, struct statfs *fs) {
    int rc = statfs(p, fs);
    if (!rc && strstr(p, "/notes") && asked("silent")) fs->f_flags &= ~(uint32_t)MNT_LOCAL;
    return rc;
}
__attribute__((used, section("__DATA,__interpose"))) static const struct { const void *with, *old; } swaps[] = {
    {(const void *)watch_open, (const void *)open},
    {(const void *)away_statfs, (const void *)statfs},
};
#else
#include <dlfcn.h>
#include <stdint.h>
int inotify_init1(int flags) {
    if (asked("refuse")) { errno = EMFILE; return -1; }
    return ((int (*)(int))dlsym(RTLD_NEXT, "inotify_init1"))(flags);
}
int inotify_add_watch(int fd, const char *p, uint32_t mask) {
    if (asked("refuse")) { errno = ENOSPC; return -1; }
    return ((int (*)(int, const char *, uint32_t))dlsym(RTLD_NEXT, "inotify_add_watch"))(fd, p, mask);
}
#endif
