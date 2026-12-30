// A network drive sends no notice when another computer changes a note, and a watcher can fail to
// start. Then the app asks for the note's size, times and number now and then, never for its text.
// One question at a time for each drive, on a thread of its own. After silence it asks less often.
enum { LOOK = 4000, LOOK_RARELY = 30000 };

typedef struct Look {
    struct Look *next;
    int32_t id;
    int gone, wait;
    uint64_t device;
    int64_t since;  // When the question went out that has no answer yet, in milliseconds, else 0.
    Identity told;
} Look;
typedef struct { Look *look; int32_t id; void (*changed)(int32_t); Identity known; char path[4096]; } Question;

#define NOTHING_TOLD ((Identity){.size = UINT64_MAX})
static Look *looks;
static void look(Question *q);

#ifdef _WIN32
static SRWLOCK looks_lock = SRWLOCK_INIT;
static void hold_looks(void) { AcquireSRWLockExclusive(&looks_lock); }
static void free_looks(void) { ReleaseSRWLockExclusive(&looks_lock); }
static int64_t looks_now(void) { return (int64_t)GetTickCount64() + 1; }
static DWORD WINAPI look_apart(LPVOID q) { look(q); return 0; }
static int start_look(Question *q) {
    HANDLE thread = CreateThread(NULL, 0, look_apart, q, 0, NULL);
    return thread && CloseHandle(thread);
}
#else
static pthread_mutex_t looks_lock = PTHREAD_MUTEX_INITIALIZER;
static void hold_looks(void) { pthread_mutex_lock(&looks_lock); }
static void free_looks(void) { pthread_mutex_unlock(&looks_lock); }
static int64_t looks_now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000 + 1;
}
static void *look_apart(void *q) { look(q); return NULL; }
static int start_look(Question *q) {
    pthread_t thread;
    return !pthread_create(&thread, NULL, look_apart, q) && !pthread_detach(thread);
}
#endif

// With the looks held.
static Look **look_of(int32_t id) {
    Look **at = &looks;
    while (*at && ((*at)->id != id || (*at)->gone)) at = &(*at)->next;
    return at;
}

static void look(Question *q) {
    Look *l = q->look;
    Identity now = {0};
    int answer = look_at(q->path, &now);
    hold_looks();
    // A share can give one unchanged note two times in turn, so what was told once is not told again.
    int tell = answer && !l->gone && !same(now, q->known) && !same(now, l->told);
    if (tell) l->told = now;
    else if (answer && !l->told.links && same(now, q->known)) l->told = NOTHING_TOLD;
    l->wait = answer ? LOOK : l->wait * 2 < LOOK_RARELY ? l->wait * 2 : LOOK_RARELY;
    l->since = 0;
    if (l->gone) {
        Look **at = &looks;
        while (*at != l) at = &(*at)->next;
        *at = l->next;
        free(l);
    }
    free_looks();
    if (tell) q->changed(q->id);
    free(q);
}

// Ask whether the note is still the one that the page shows. `changed` is called from another thread if not.
// The answer is after how many milliseconds to ask again.
uint64_t smd_look(int32_t id, const char *s, size_t n, const Identity *known, void (*changed)(int32_t)) {
    Question *q = malloc(sizeof *q);
    if (!q || !n || n >= sizeof q->path) { free(q); return LOOK_RARELY; }
    memcpy(q->path, s, n);
    q->path[n] = 0;
    hold_looks();
    Look *l = *look_of(id);
    uint64_t wait = LOOK;
    if (!l) {
        if (!(l = calloc(1, sizeof *l))) goto done;
        *l = (Look){.next = looks, .id = id, .wait = LOOK, .told = NOTHING_TOLD};
        looks = l;
    }
    if (known->links) l->device = known->device;
    int64_t now = looks_now();
    for (Look *other = looks; other; other = other->next) {
        if (!other->since || other->device != l->device) continue;
        // Another note's question is only on its way, or the drive is silent.
        if (now - other->since < PATIENCE) { wait = 100; goto done; }
        l->wait = l->wait * 2 < LOOK_RARELY ? l->wait * 2 : LOOK_RARELY;
        wait = l->wait;
        goto done;
    }
    q->look = l; q->id = id; q->changed = changed; q->known = *known;
    l->since = now;
    wait = l->wait;
    if (start_look(q)) q = NULL;
    else l->since = 0;
done:
    free_looks();
    free(q);
    return wait;
}

// Nobody looks at this note any more.
void smd_look_away(int32_t id) {
    hold_looks();
    Look **at = look_of(id), *l = *at;
    if (l && l->since) l->gone = 1;
    else if (l) { *at = l->next; free(l); }
    free_looks();
}
