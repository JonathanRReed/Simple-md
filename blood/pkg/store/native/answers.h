// A network or cloud drive can take minutes to answer, or never does. The window's own thread
// must not wait for that, so a helper goes first. It also reads the text once: one that was
// still in the cloud is here by the time the window reads it.
#include <dirent.h>
#include <poll.h>

static pthread_t window;
static int has_window;

// This thread has a window to keep alive. A command without one waits as long as it takes.
void smd_window(void) { window = pthread_self(); has_window = 1; }
static int window_thread(void) { return has_window && pthread_equal(window, pthread_self()); }

enum { PATIENCE = 800, SHORT = 50 };
typedef struct { int fd, tell, whole; char path[PATH_MAX]; } Errand;

// Files that smd_reader opened. Journals and locks are never let go of by a helper.
static _Atomic unsigned char read_only[65536];

static void only_read(int fd) { if (fd < (int)sizeof read_only) read_only[fd] = 1; }

// Folders that could not go yet: a file server keeps a deleted file until every program lets go of it.
static pthread_mutex_t left_lock = PTHREAD_MUTEX_INITIALIZER;
static char *left_folders[16];
static int left_count;

static void remove_folder(const char *p) {
    if (!rmdir(p) || (errno != ENOTEMPTY && errno != EEXIST && errno != EBUSY)) return;
    pthread_mutex_lock(&left_lock);
    if (left_count < 16 && (left_folders[left_count] = strdup(p))) left_count++;
    pthread_mutex_unlock(&left_lock);
}

static void remove_left(void) {
    char *all[16];
    pthread_mutex_lock(&left_lock);
    int n = left_count;
    memcpy(all, left_folders, sizeof all);
    left_count = 0;
    pthread_mutex_unlock(&left_lock);
    for (int i = 0; i < n; i++) { remove_folder(all[i]); free(all[i]); }
}

// After another computer replaced a note that is open here, an SMB or NFS client can refuse its name
// for as long as somebody holds the old one. Listing the folder makes it ask the server again.
static int open_note(const char *p, int flags) {
    int fd = open(p, flags);
    if (fd >= 0 || (errno != EINVAL && errno != ESTALE)) return fd;
    int e = errno;
    char folder[PATH_MAX];
    strcpy(folder, p);
    char *last = strrchr(folder, '/');
    if (!last) return -1;
    last[last == folder] = 0;
    DIR *d = opendir(folder);
    if (!d) { errno = e; return -1; }
    while (readdir(d)) {}
    closedir(d);
    return open(p, flags);
}

int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap);
int smd_close(int fd);

static void *errand(void *arg) {
    Errand *e = arg;
    if (e->fd >= 0) {
        close(e->fd);
        remove_left();
    } else {
        // The same calls as the window's own. A share answers some of them from memory and not others.
        Identity id;
        char target[PATH_MAX];
        int fd = smd_reader(e->path, strlen(e->path), 1, &id, target, sizeof target);
        if (fd >= 0) {
            char part[65536];
            while (e->whole && read(fd, part, sizeof part) > 0) {}
            smd_close(fd);
        }
    }
    close(e->tell);
    free(e);
    return NULL;
}

// The end of a pipe that closes when the helper is back, or -1 if there is no helper.
static int send_helper(int fd, const char *path, int whole) {
    int ends[2];
    pthread_t thread;
    Errand *e = malloc(sizeof *e);
    if (!e) return -1;
    if (pipe(ends)) { free(e); return -1; }
    fcntl(ends[0], F_SETFD, FD_CLOEXEC);
    fcntl(ends[1], F_SETFD, FD_CLOEXEC);
    *e = (Errand){.fd = fd, .tell = ends[1], .whole = whole};
    if (path) strcpy(e->path, path);
    if (pthread_create(&thread, NULL, errand, e)) {
        close(ends[0]); close(ends[1]); free(e);
        return -1;
    }
    pthread_detach(thread);
    return ends[0];
}

static int is_back(int end, int ms) {
    struct pollfd p = {.fd = end, .events = POLLIN};
    int r;
    while ((r = poll(&p, 1, ms)) < 0 && errno == EINTR) {}
    return r != 0;
}

// Whether the drive answers for this file, and with `whole` also has its text here. Only for the window's own thread.
int smd_answers(const char *s, size_t n, int whole) {
    static int late = -1;
    static char where[PATH_MAX];
    char p[PATH_MAX];
    if (!path(p, s, n)) return 1;
    const char *slash = strrchr(p, '/');
    size_t folder = slash ? (size_t)(slash - p) + 1 : 0;
    if (late >= 0) {
        int here = !strncmp(where, p, folder) && !strchr(where + folder, '/');
        if (here && !is_back(late, SHORT)) return 0;
        if (here || is_back(late, 0)) { close(late); late = -1; }
    }
    int end = send_helper(-1, p, whole);
    if (end < 0 || is_back(end, PATIENCE)) { if (end >= 0) close(end); return 1; }
    if (late >= 0) close(late);
    late = end;
    strcpy(where, p);
    return 0;
}

// Letting go of a file asks its drive too. The window goes on when that takes long.
static int close_apart(int fd) {
    int known = fd >= 0 && fd < (int)sizeof read_only && read_only[fd];
    if (known) read_only[fd] = 0;
    if (!known || !window_thread()) {
        int failed = close(fd) ? error() : 0;
        if (left_count) remove_left();
        return failed;
    }
    int end = send_helper(fd, NULL, 0);
    if (end < 0) return close(fd) ? error() : 0;
    is_back(end, SHORT);
    close(end);
    return 0;
}

// For a file that is only watched.
void smd_let_go(int fd) { only_read(fd); close_apart(fd); }
