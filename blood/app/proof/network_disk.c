// Makes one folder look like a network drive to the app, for network_notes.py on a Mac without one.
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/param.h>

static int mark(const char *p, struct statfs *fs, int r) {
    const char *drive = getenv("NETWORK_FOLDER");
    size_t n = drive ? strlen(drive) : 0;
    if (!r && n && !strncmp(p, drive, n) && (!p[n] || p[n] == '/')) {
        fs->f_flags &= ~(uint32_t)MNT_LOCAL;
        strcpy(fs->f_fstypename, "smbfs");
    }
    return r;
}
static int far_statfs(const char *p, struct statfs *fs) { return mark(p, fs, statfs(p, fs)); }
static int far_fstatfs(int fd, struct statfs *fs) {
    char p[PATH_MAX] = "";
    int r = fstatfs(fd, fs);
    if (fcntl(fd, F_GETPATH, p)) p[0] = 0;
    return mark(p, fs, r);
}

#define INSTEAD(mine, theirs) __attribute__((used, section("__DATA,__interpose"))) static struct { const void *a, *b; } i_##mine = {(const void *)mine, (const void *)theirs}
INSTEAD(far_statfs, statfs); INSTEAD(far_fstatfs, fstatfs);
