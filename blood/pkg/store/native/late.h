// A program can go on writing into a version that a save has replaced, through a file it opened
// earlier. When the save has waited long enough, that version is kept open here, without a name, and
// looked at again. The table is in session/SAVES.md. late.blood puts the words into the note.
enum { LATE_MOST = 16 };
static const int64_t LATE_SOON = 250000000, LATE_STILL = 1000000000, LATE_SLOW = 30000000000;
static const size_t LATE_NOTE = 67108864, LATE_BYTES = 268435456;

typedef struct Late {
    struct Late *next;
    int fd, busy, last;
    int at;                            // the note itself, open as the last save left it
    int64_t size, modified;            // the old version when it was looked at last
    int64_t kept, due, fresh, moved;   // fresh: since when it has words that are not in the note, or 0
    size_t old_len, now_len, put_len;
    char *old, *now, *put;             // the text that is in the note, the one that is not yet, and the one in a file beside it
    char note[PATH_MAX];
} Late;

static pthread_mutex_t late_lock = PTHREAD_MUTEX_INITIALIZER;
static Late *late_list;
static int late_asked;

#ifdef __APPLE__
static int64_t late_time(const struct stat *st) { return ns(st->st_mtimespec); }
#else
static int64_t late_time(const struct stat *st) { return ns(st->st_mtim); }
#endif
static int64_t mono_ns(void);
static int on_share(int fd);
// Whether another program has this file open for writing.
static int written(int fd);

// The names of the two files a save just exchanged. A save stays on one thread.
static _Thread_local struct { char aside[PATH_MAX], note[PATH_MAX]; } exchanged[2];

static int spare(const char *p) {
    const char *name = strrchr(p, '/');
    name = name ? name + 1 : p;
    return !strncmp(name, "simplemd-old-", 13) || !strncmp(name, "simplemd-conflict-", 18);
}

static void late_at(Late *e) {
    if (e->at >= 0) close(e->at);
    e->at = open(e->note, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
}

static void late_published(const char *from, const char *to, int swap) {
    int away = !swap && spare(to), stepping = !away && spare(from);
    if (away || stepping) {
        const char *aside = away ? to : from, *note = away ? from : to;
        if (strcmp(exchanged[0].aside, aside)) exchanged[1] = exchanged[0];
        strcpy(exchanged[0].aside, aside);
        strcpy(exchanged[0].note, note);
        // The note only steps aside for a moment.
        if (away) return;
    }
    // Saved again, or moved. Its old versions go along.
    pthread_mutex_lock(&late_lock);
    for (Late *e = late_list; e; e = e->next) {
        if (strcmp(e->note, from) && (!stepping || strcmp(e->note, to))) continue;
        if (strcmp(e->note, to)) strcpy(e->note, to);
        late_at(e);
    }
    pthread_mutex_unlock(&late_lock);
}

static void late_free(Late *e) {
    if (!e) return;
    if (e->fd >= 0) close(e->fd);
    if (e->at >= 0) close(e->at);
    free(e->old);
    free(e->now);
    free(e->put);
    free(e);
}

// Its text and how the file was right after reading it. NULL if it changed meanwhile.
static char *late_read(int fd, struct stat *st) {
    struct stat before;
    if (fstat(fd, &before) || before.st_size < 0 || (uint64_t)before.st_size > LATE_NOTE) return NULL;
    char *data = malloc(before.st_size + 1);
    off_t got = 0;
    while (data && got < before.st_size) {
        ssize_t n = pread(fd, data + got, before.st_size - got, got);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) break;
        got += n;
    }
    if (data && got == before.st_size && !fstat(fd, st) && st->st_size == before.st_size &&
        late_time(st) == late_time(&before)) return data;
    free(data);
    return NULL;
}

// `p` is the name the old version had beside the note. The caller compares the file once more after this.
static Late *late_open(int dir, const char *name, const char *p) {
    int i = !strcmp(exchanged[0].aside, p) ? 0 : !strcmp(exchanged[1].aside, p) ? 1 : -1;
    Late *e = i < 0 || on_share(dir) ? NULL : calloc(1, sizeof *e);
    if (!e) return NULL;
    struct stat st;
    strcpy(e->note, exchanged[i].note);
    e->at = -1;
    e->fd = openat(dir, name, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    e->old = e->fd < 0 ? NULL : late_read(e->fd, &st);
    if (!e->old) { late_free(e); return NULL; }
    e->old_len = e->size = st.st_size;
    e->modified = late_time(&st);
    late_at(e);
    return e;
}

static int late_same(const Late *e, const struct stat *st) {
    return st->st_size == e->size && late_time(st) == e->modified;
}

static void late_keep(Late *e) {
    e->kept = mono_ns();
    e->due = e->kept + LATE_SOON;
    pthread_mutex_lock(&late_lock);
    for (;;) {
        size_t count = 1, bytes = e->old_len;
        Late **oldest = NULL;
        for (Late **at = &late_list; *at; at = &(*at)->next) {
            struct stat st;
            count++;
            bytes += (*at)->old_len;
            if (!(*at)->busy && !(*at)->fresh && !fstat((*at)->fd, &st) && late_same(*at, &st)) oldest = at;
        }
        if (count <= LATE_MOST && bytes <= LATE_BYTES) break;
        if (!oldest) { late_free(e); e = NULL; break; }
        Late *gone = *oldest;
        *oldest = gone->next;
        late_free(gone);
    }
    if (e) { e->next = late_list; late_list = e; }
    pthread_mutex_unlock(&late_lock);
}

// Milliseconds until the next look, 0 for now. That is said once. -1 if there is nothing to look at.
int64_t smd_late_due(void) {
    int64_t due = -1, now = mono_ns();
    pthread_mutex_lock(&late_lock);
    for (Late *e = late_list; e && !late_asked; e = e->next) {
        if (e->busy) continue;
        int64_t left = e->due > now ? (e->due - now + 999999) / 1000000 : 0;
        if (due < 0 || left < due) due = left;
    }
    if (!due) late_asked = 1;
    pthread_mutex_unlock(&late_lock);
    return due;
}

static int64_t late_pause(const Late *e, int64_t now) {
    int64_t rest = (now - e->kept) / 4;
    return now + (rest < LATE_SOON ? LATE_SOON : rest > LATE_SLOW ? LATE_SLOW : rest);
}

static int late_is(const Late *e, const char *text, size_t len) { return e->now_len == len && !memcmp(e->now, text, len); }

// 1 if there are new words, 2 if they may be only half of a new version, 0 to look again later,
// -1 if it can go.
static int late_look(Late *e, int last) {
    // First the program, then the file. The other way round its last words could come in between.
    int open = written(e->fd);
    int64_t now = mono_ns();
    struct stat st;
    if (fstat(e->fd, &st)) return -1;
    if (!late_same(e, &st)) {
        e->size = st.st_size;
        e->modified = late_time(&st);
        e->moved = now;
        if (!e->fresh) e->fresh = now;
    }
    int less = (size_t)st.st_size < e->old_len;
    int still = e->fresh && (now - e->moved >= (less ? LATE_SLOW : LATE_STILL) || (!less && now - e->fresh >= 10 * LATE_STILL));
    // A program that goes on after that gets one more file, when it is done, and not one for each look.
    if (open && !last && (!still || e->put)) {
        e->due = e->fresh && !e->put ? now + LATE_SOON : late_pause(e, now);
        return 0;
    }
    free(e->now);
    e->now = late_read(e->fd, &st);
    // It can change just now. At the end there is no later look.
    for (int i = 0; last && !e->now && i < 50; i++) { usleep(5000); e->now = late_read(e->fd, &st); }
    if (!e->now) {
        int large = st.st_size > (int64_t)LATE_NOTE;
        e->due = now + (large ? LATE_SLOW : LATE_SOON);
        return last || (!open && large) ? -1 : 0;
    }
    e->now_len = st.st_size;
    e->last = last;
    if (e->now_len && !late_is(e, e->old, e->old_len) && !(e->put && late_is(e, e->put, e->put_len))) return open && e->now_len < e->old_len ? 2 : 1;
    if (!open || last) return -1;
    e->fresh = 0;
    e->due = late_pause(e, now);
    return 0;
}

// The next old version with new words, or 0. It is the caller's until smd_late_done. `sizes`: both
// texts, and 1 if the program may be halfway through a new version.
uint64_t smd_late_next(int last, char *note, size_t cap, uint64_t *sizes, size_t n) {
    if (cap < PATH_MAX || n < 3) return 0;
    for (int tries = 0;;) {
        int64_t now = mono_ns();
        int busy = 0;
        pthread_mutex_lock(&late_lock);
        Late *e = late_list;
        while (e && (e->busy || (!last && e->due > now))) { busy |= e->busy; e = e->next; }
        if (e) e->busy = 1; else late_asked = 0;
        pthread_mutex_unlock(&late_lock);
        // Another thread can still have one in hand when the app ends.
        if (!e && last && busy && tries++ < 400) { usleep(5000); continue; }
        if (!e) return 0;
        int found = late_look(e, last);
        pthread_mutex_lock(&late_lock);
        if (found > 0) strcpy(note, e->note);
        else if (!found) e->busy = 0;
        else {
            Late **p = &late_list;
            while (*p != e) p = &(*p)->next;
            *p = e->next;
            late_free(e);
        }
        pthread_mutex_unlock(&late_lock);
        if (found <= 0) continue;
        sizes[0] = e->old_len;
        sizes[1] = e->now_len;
        sizes[2] = found > 1;
        return (uint64_t)(uintptr_t)e;
    }
}

void smd_late_take(uint64_t which, char *old, size_t old_len, char *now, size_t now_len) {
    Late *e = (Late *)(uintptr_t)which;
    if (old_len == e->old_len) memcpy(old, e->old, old_len);
    if (now_len == e->now_len) memcpy(now, e->now, now_len);
}

// Whether this file is the one that the app's last save left under the note's name.
int smd_late_home(uint64_t which, uint64_t device, uint64_t inode) {
    Late *e = (Late *)(uintptr_t)which;
    struct stat st;
    pthread_mutex_lock(&late_lock);
    int home = e->at >= 0 && !fstat(e->at, &st) && (uint64_t)st.st_dev == device && (uint64_t)st.st_ino == inode;
    pthread_mutex_unlock(&late_lock);
    return home;
}

// `taken`: the words are on the disk, in the note (1) or in a file beside it (2).
void smd_late_done(uint64_t which, int taken) {
    Late *e = (Late *)(uintptr_t)which;
    int64_t now = mono_ns();
    pthread_mutex_lock(&late_lock);
    if (e->last) {
        Late **p = &late_list;
        while (*p != e) p = &(*p)->next;
        *p = e->next;
        late_free(e);
    } else {
        if (taken) {
            // What went beside the note is not in it. The next words are still compared with what is.
            char **to = taken == 2 ? &e->put : &e->old;
            free(*to);
            *to = e->now;
            *(taken == 2 ? &e->put_len : &e->old_len) = e->now_len;
            e->now = NULL;
            e->fresh = 0;
            e->kept = now;
        }
        e->due = now + (taken ? LATE_SOON : 4 * LATE_STILL);
        e->busy = 0;
    }
    pthread_mutex_unlock(&late_lock);
}
