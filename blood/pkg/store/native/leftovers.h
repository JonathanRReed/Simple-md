// A drive that goes away in the middle of a save leaves our new copy beside the note. The next save
// clears it up, but only while it still has exactly the words that were written into it, or none.
typedef struct Staged { struct Staged *next; int fd, stuck; uint64_t size, hash; char path[]; } Staged;
static pthread_mutex_t staged_lock = PTHREAD_MUTEX_INITIALIZER;
static Staged *staged;

int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap);
int smd_load(int fd, const char *s, size_t n, const Identity *id, char *out, size_t len);
int smd_close(int fd);
int smd_remove_version(const char *s, size_t n, const Identity *expected);

static uint64_t hashed(uint64_t h, const char *data, size_t len) {
    for (size_t i = 0; i < len; i++) h = (h ^ (unsigned char)data[i]) * 1099511628211ULL;
    return h;
}

static Staged **staged_at(const char *p) {
    Staged **at = &staged;
    while (*at && strcmp((*at)->path, p)) at = &(*at)->next;
    return at;
}

static void staged_drop(const char *p) {
    pthread_mutex_lock(&staged_lock);
    Staged **at = staged_at(p), *e = *at;
    if (e) { *at = e->next; free(e); }
    pthread_mutex_unlock(&staged_lock);
}

// 1 when nothing of ours is left there any more, 0 to try again at the next save.
static int clear_up(const char *p, uint64_t size, uint64_t hash) {
    Identity id;
    char *target = malloc(PATH_MAX), *data = NULL;
    int fd = target ? smd_reader(p, strlen(p), 0, &id, target, PATH_MAX) : -9;
    free(target);
    if (fd < 0) return fd == -1 || fd == -7;
    int rc = id.links != 1 || (id.size && id.size != size) || !(data = malloc(id.size + 1)) ? 1 : smd_load(fd, p, strlen(p), &id, data, id.size);
    smd_close(fd);
    if (!rc) rc = id.size && hashed(14695981039346656037ULL, data, id.size) != hash ? 1 : smd_remove_version(p, strlen(p), &id);
    free(data);
    return rc >= 0;
}

static void clear_leftovers(void) {
    for (int i = 0; i < 16; i++) {
        pthread_mutex_lock(&staged_lock);
        Staged **at = &staged;
        while (*at && !(*at)->stuck) at = &(*at)->next;
        Staged *e = *at;
        if (e) *at = e->next;
        pthread_mutex_unlock(&staged_lock);
        if (!e) return;
        if (clear_up(e->path, e->size, e->hash)) { free(e); continue; }
        pthread_mutex_lock(&staged_lock);
        e->next = staged;
        staged = e;
        pthread_mutex_unlock(&staged_lock);
        return;
    }
}

static void staged_new(const char *p) {
    const char *name = strrchr(p, '/');
    name = name ? name + 1 : p;
    if (strncmp(name, "simplemd-conflict-", 18) && strncmp(name, ".simplemd-", 10)) return;
    clear_leftovers();
    Staged *e = calloc(1, sizeof *e + strlen(p) + 1);
    if (!e) return;
    e->fd = -1;
    e->hash = 14695981039346656037ULL;
    strcpy(e->path, p);
    pthread_mutex_lock(&staged_lock);
    e->next = staged;
    staged = e;
    pthread_mutex_unlock(&staged_lock);
}

// The new file is open as fd, or with -1 closed again.
static void staged_fd(const char *p, int from, int to) {
    pthread_mutex_lock(&staged_lock);
    for (Staged *e = staged; e; e = e->next) if (p ? !strcmp(e->path, p) : e->fd == from) { e->fd = to; break; }
    pthread_mutex_unlock(&staged_lock);
}

static void staged_write(int fd, const char *data, size_t len) {
    pthread_mutex_lock(&staged_lock);
    for (Staged *e = staged; e; e = e->next) if (e->fd == fd) { e->size += len; e->hash = hashed(e->hash, data, len); break; }
    pthread_mutex_unlock(&staged_lock);
}

// Our copy should be gone. `failed` is what the disk said.
static int staged_end(const char *p, int failed) {
    if (!failed || failed == -1) { staged_drop(p); return failed; }
    pthread_mutex_lock(&staged_lock);
    Staged *e = *staged_at(p);
    if (e) { e->stuck = 1; e->fd = -1; }
    pthread_mutex_unlock(&staged_lock);
    return failed;
}
