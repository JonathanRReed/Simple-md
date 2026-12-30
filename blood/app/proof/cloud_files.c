// Notes whose text is still in the cloud, for cloud_notes.py. macOS only, loaded into the app with
// DYLD_INSERT_LIBRARIES. A file named "cloud..." is listed like any other. Its first read asks the
// rule: `go`, `wait MS` (then the text is here) or `err N`. CLOUD holds the rule, the log and one
// empty file `here-NAME` for each text that has arrived. The log has a line for each read:
// 1 for the window's own thread, milliseconds, name.
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/param.h>
#include <time.h>
#include <unistd.h>

static int asked(int fd) {
    char file[MAXPATHLEN], name[MAXPATHLEN], text[64] = "";
    int before = errno, fail = 0;
    const char *cloud = getenv("CLOUD"), *leaf;
    if (!cloud || fcntl(fd, F_GETPATH, file) || !(leaf = strrchr(file, '/')) || strncmp(++leaf, "cloud", 5)) { errno = before; return 0; }
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    snprintf(name, sizeof name, "%s/here-%s", cloud, leaf);
    if (access(name, F_OK)) {
        char rule[MAXPATHLEN];
        snprintf(rule, sizeof rule, "%s/rule", cloud);
        int r = open(rule, O_RDONLY);
        if (r >= 0) { if (read(r, text, sizeof text - 1) < 0) {} close(r); }
        long n = 0;
        if (sscanf(text, "err %ld", &n) == 1) fail = (int)n;
        else {
            if (sscanf(text, "wait %ld", &n) == 1) usleep((useconds_t)n * 1000);
            close(open(name, O_CREAT | O_WRONLY, 0600));
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &b);
    char line[MAXPATHLEN + 64];
    int size = snprintf(line, sizeof line, "%d %ld %s\n", pthread_main_np(), (b.tv_sec - a.tv_sec) * 1000 + (b.tv_nsec - a.tv_nsec) / 1000000, leaf);
    snprintf(name, sizeof name, "%s/log", cloud);
    int log = open(name, O_CREAT | O_WRONLY | O_APPEND, 0600);
    if (log >= 0) { if (write(log, line, (size_t)size) < 0) {} close(log); }
    errno = fail ? fail : before;
    return fail;
}

static ssize_t cloud_read(int fd, void *to, size_t n) { return asked(fd) ? -1 : read(fd, to, n); }
static ssize_t cloud_pread(int fd, void *to, size_t n, off_t at) { return asked(fd) ? -1 : pread(fd, to, n, at); }

__attribute__((used, section("__DATA,__interpose"))) static const struct { const void *with, *old; } swaps[] = {
    {(const void *)cloud_read, (const void *)read},
    {(const void *)cloud_pread, (const void *)pread},
};
