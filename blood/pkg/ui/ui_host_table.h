// Shared 16-slot generation-tagged, borrow-counted window handle table for native UI shells.
// Handles pack ((gen << 32) | (slot + 1)) with gen != 0 so 0 is always invalid/full and stale
// handles cannot alias reopened windows (ABA-safe). Every cross-thread entry point acquires a
// scoped borrow; closing marks the slot closing (rejecting further borrows and duplicate closes),
// optionally wakes active borrowers without holding `mu`, and either drains all active borrows
// before invoking teardown or—when called on a thread that currently holds a borrow on the same
// slot (e.g. inside a live-resize or post-pass callback)—defers teardown until that thread ends
// its outermost borrow, preventing self-deadlock while keeping teardown on the closer thread.
#pragma once
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <pthread.h>
#endif
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#ifndef UI_MAX_WINDOWS
#define UI_MAX_WINDOWS 65535u
#endif

#ifndef UI_HOST_INLINE_BORROWERS
#define UI_HOST_INLINE_BORROWERS 8u
#endif

_Static_assert(UI_MAX_WINDOWS >= 1u && UI_MAX_WINDOWS <= 0xFFFFu, "UI_MAX_WINDOWS out of range");
_Static_assert(UI_HOST_INLINE_BORROWERS >= 1u, "UI_HOST_INLINE_BORROWERS must be >= 1");

typedef void (*UiHostWakeFn)(void *ptr);
typedef void (*UiHostCloseFn)(void *ptr);
typedef bool (*UiHostMatchFn)(void *ptr, void *ctx);

#ifdef _WIN32
typedef DWORD UiHostThreadId;

static inline UiHostThreadId ui_host_table_self_thread(void) {
    return GetCurrentThreadId();
}

static inline bool ui_host_table_thread_equal(UiHostThreadId a, UiHostThreadId b) {
    return a == b;
}
#else
typedef pthread_t UiHostThreadId;

static inline UiHostThreadId ui_host_table_self_thread(void) {
    return pthread_self();
}

static inline bool ui_host_table_thread_equal(UiHostThreadId a, UiHostThreadId b) {
    return pthread_equal(a, b) != 0;
}
#endif

typedef struct UiHostBorrower {
    UiHostThreadId tid;
    uint32_t       depth;
} UiHostBorrower;

typedef struct UiHostBorrowerNode {
    UiHostThreadId             tid;
    uint32_t                   depth;
    struct UiHostBorrowerNode *next;
} UiHostBorrowerNode;

typedef struct UiHostSlot {
    void               *slots;
    uint64_t            handles;
    uint32_t            in_flight;
    bool                closing;
    bool                deferred;
    UiHostCloseFn       deferred_close;
    UiHostThreadId      closer;
    uint32_t            borrower_count;
    UiHostBorrower      borrowers[UI_HOST_INLINE_BORROWERS];
    UiHostBorrowerNode *extra_borrowers;
} UiHostSlot;

typedef struct UiHostTable {
#ifdef _WIN32
    SRWLOCK             mu;
    CONDITION_VARIABLE  cv;
#else
    pthread_mutex_t     mu;
    pthread_cond_t      cv;
#endif
    UiHostSlot *rows;
    uint32_t capacity;
    uint32_t live;
    uint32_t            next_gen;
} UiHostTable;

#ifdef _WIN32
#define UI_HOST_TABLE_INIT {       \
    .mu = SRWLOCK_INIT,            \
    .cv = CONDITION_VARIABLE_INIT, \
    .next_gen = 1u,                \
}
#else
#define UI_HOST_TABLE_INIT {           \
    .mu = PTHREAD_MUTEX_INITIALIZER,   \
    .cv = PTHREAD_COND_INITIALIZER,    \
    .next_gen = 1u,                    \
}
#endif

static inline void ui_host_table_lock(UiHostTable *t) {
#ifdef _WIN32
    AcquireSRWLockExclusive(&t->mu);
#else
    pthread_mutex_lock(&t->mu);
#endif
}

static inline void ui_host_table_unlock(UiHostTable *t) {
#ifdef _WIN32
    ReleaseSRWLockExclusive(&t->mu);
#else
    pthread_mutex_unlock(&t->mu);
#endif
}

static inline void ui_host_table_wait(UiHostTable *t) {
#ifdef _WIN32
    (void)SleepConditionVariableSRW(&t->cv, &t->mu, INFINITE, 0);
#else
    pthread_cond_wait(&t->cv, &t->mu);
#endif
}

static inline void ui_host_table_wake_all(UiHostTable *t) {
#ifdef _WIN32
    WakeAllConditionVariable(&t->cv);
#else
    pthread_cond_broadcast(&t->cv);
#endif
}

static inline bool ui_host_table_decode(uint64_t handle, uint32_t *slot_out) {
    uint32_t gen = (uint32_t)(handle >> 32);
    uint32_t low = (uint32_t)(handle & 0xFFFFFFFFuLL);
    if (gen == 0u || low == 0u || low > UI_MAX_WINDOWS) return false;
    if (slot_out) *slot_out = low - 1u;
    return true;
}

static inline bool ui_host_borrower_inc_locked(UiHostTable *t, uint32_t slot, UiHostThreadId self) {
    uint32_t n = t->rows[slot].borrower_count;
    for (uint32_t i = 0u; i < n; i++) {
        if (ui_host_table_thread_equal(t->rows[slot].borrowers[i].tid, self)) {
            if (t->rows[slot].borrowers[i].depth == UINT32_MAX) return false;
            t->rows[slot].borrowers[i].depth++;
            return true;
        }
    }
    for (UiHostBorrowerNode *node = t->rows[slot].extra_borrowers; node != NULL; node = node->next) {
        if (ui_host_table_thread_equal(node->tid, self)) {
            if (node->depth == UINT32_MAX) return false;
            node->depth++;
            return true;
        }
    }
    if (n < UI_HOST_INLINE_BORROWERS) {
        t->rows[slot].borrowers[n].tid = self;
        t->rows[slot].borrowers[n].depth = 1u;
        t->rows[slot].borrower_count = n + 1u;
        return true;
    }
    UiHostBorrowerNode *node = (UiHostBorrowerNode *)malloc(sizeof(UiHostBorrowerNode));
    if (!node) return false;
    node->tid = self;
    node->depth = 1u;
    node->next = t->rows[slot].extra_borrowers;
    t->rows[slot].extra_borrowers = node;
    return true;
}

static inline bool ui_host_borrower_dec_locked(
    UiHostTable *t,
    uint32_t slot,
    UiHostThreadId self,
    uint32_t *remaining_out,
    UiHostBorrowerNode **free_out
) {
    *remaining_out = 0u;
    *free_out = NULL;
    uint32_t n = t->rows[slot].borrower_count;
    for (uint32_t i = 0u; i < n; i++) {
        if (ui_host_table_thread_equal(t->rows[slot].borrowers[i].tid, self)) {
            if (t->rows[slot].borrowers[i].depth > 1u) {
                t->rows[slot].borrowers[i].depth--;
                *remaining_out = t->rows[slot].borrowers[i].depth;
                return true;
            }
            if (i + 1u < n) {
                t->rows[slot].borrowers[i] = t->rows[slot].borrowers[n - 1u];
            }
            t->rows[slot].borrower_count = n - 1u;
            return true;
        }
    }
    UiHostBorrowerNode **pp = &t->rows[slot].extra_borrowers;
    while (*pp != NULL) {
        UiHostBorrowerNode *node = *pp;
        if (ui_host_table_thread_equal(node->tid, self)) {
            if (node->depth > 1u) {
                node->depth--;
                *remaining_out = node->depth;
                return true;
            }
            *pp = node->next;
            *free_out = node;
            return true;
        }
        pp = &node->next;
    }
    return false;
}

static inline uint32_t ui_host_borrower_depth_locked(const UiHostTable *t, uint32_t slot, UiHostThreadId self) {
    uint32_t n = t->rows[slot].borrower_count;
    for (uint32_t i = 0u; i < n; i++) {
        if (ui_host_table_thread_equal(t->rows[slot].borrowers[i].tid, self)) {
            return t->rows[slot].borrowers[i].depth;
        }
    }
    for (const UiHostBorrowerNode *node = t->rows[slot].extra_borrowers; node != NULL; node = node->next) {
        if (ui_host_table_thread_equal(node->tid, self)) {
            return node->depth;
        }
    }
    return 0u;
}

static inline void *ui_host_table_borrow_slot_locked(UiHostTable *t, uint32_t slot) {
    if (t->rows[slot].in_flight >= UINT32_MAX) return NULL;
    if (!ui_host_borrower_inc_locked(t, slot, ui_host_table_self_thread())) return NULL;
    t->rows[slot].in_flight++;
    return t->rows[slot].slots;
}

static inline void ui_host_table_clear_slot_locked(UiHostTable *t, uint32_t slot) {
    t->rows[slot].slots = NULL;
    t->rows[slot].handles = 0uLL;
    t->rows[slot].closing = false;
    t->rows[slot].deferred = false;
    t->rows[slot].deferred_close = NULL;
    if (--t->live == 0) {
        free(t->rows);
        t->rows = NULL;
        t->capacity = 0;
    }
}

static inline uint64_t ui_host_table_alloc(UiHostTable *t, void *ptr) {
    if (!t || !ptr) return 0uLL;
    uint64_t handle = 0uLL;
    ui_host_table_lock(t);
    // Only indices survive a wait or callback. Grow under the table lock.
    if (t->live == t->capacity && t->capacity < UI_MAX_WINDOWS) {
        uint32_t n = t->capacity ? t->capacity * 2 : 16;
        if (n > UI_MAX_WINDOWS) n = UI_MAX_WINDOWS;
        UiHostSlot *rows = realloc(t->rows, n * sizeof(*rows));
        if (!rows) { ui_host_table_unlock(t); return 0; }
        for (uint32_t i = t->capacity; i < n; i++) rows[i] = (UiHostSlot){0};
        t->rows = rows;
        t->capacity = n;
    }
    for (uint32_t i = 0u; i < t->capacity; i++) {
        if (!t->rows[i].slots && !t->rows[i].closing && !t->rows[i].deferred && t->rows[i].in_flight == 0u) {
            uint32_t gen = t->next_gen++;
            if (gen == 0u) gen = t->next_gen++;
            handle = ((uint64_t)gen << 32) | (uint64_t)(i + 1u);
            t->live++;
            t->rows[i].slots = ptr;
            t->rows[i].handles = handle;
            t->rows[i].in_flight = 0u;
            t->rows[i].closing = false;
            t->rows[i].deferred = false;
            t->rows[i].deferred_close = NULL;
            t->rows[i].borrower_count = 0u;
            t->rows[i].extra_borrowers = NULL;
            break;
        }
    }
    ui_host_table_unlock(t);
    return handle;
}

// Acquires a scoped borrow on `handle` for the calling thread. Returns NULL if invalid, stale,
// or already marked closing (including while a re-entrant close is deferred).
static inline void *ui_host_table_borrow(UiHostTable *t, uint64_t handle) {
    uint32_t slot = 0u;
    if (!t || !ui_host_table_decode(handle, &slot)) return NULL;
    ui_host_table_lock(t);
    void *ptr = NULL;
    if (slot < t->capacity && t->rows[slot].slots && t->rows[slot].handles == handle && !t->rows[slot].closing) {
        ptr = ui_host_table_borrow_slot_locked(t, slot);
    }
    ui_host_table_unlock(t);
    return ptr;
}

// Visits live (non-closing) entries while holding `t->mu`, stopping early when `visit_fn`
// returns true. `visit_fn` must not re-enter `t`.
static inline bool ui_host_table_for_each(UiHostTable *t, UiHostMatchFn visit_fn, void *ctx) {
    if (!t || !visit_fn) return false;
    bool stopped = false;
    ui_host_table_lock(t);
    for (uint32_t i = 0u; i < t->capacity; i++) {
        void *cand = t->rows[i].slots;
        if (cand && !t->rows[i].closing && visit_fn(cand, ctx)) {
            stopped = true;
            break;
        }
    }
    ui_host_table_unlock(t);
    return stopped;
}

// Borrows the first live (non-closing) entry for which `match_fn` returns true and writes its
// handle to `handle_out` when non-NULL. `match_fn` runs under `t->mu` and must not re-enter `t`.
static inline void *ui_host_table_borrow_matching(
    UiHostTable *t, UiHostMatchFn match_fn, void *ctx, uint64_t *handle_out
) {
    if (handle_out) *handle_out = 0uLL;
    if (!t || !match_fn) return NULL;
    void *found = NULL;
    ui_host_table_lock(t);
    for (uint32_t i = 0u; i < t->capacity; i++) {
        void *cand = t->rows[i].slots;
        if (cand && !t->rows[i].closing && match_fn(cand, ctx)) {
            found = ui_host_table_borrow_slot_locked(t, i);
            if (found && handle_out) *handle_out = t->rows[i].handles;
            break;
        }
    }
    ui_host_table_unlock(t);
    return found;
}

static inline void *ui_host_table_end_borrow_inner(
    UiHostTable *t, uint64_t handle, UiHostCloseFn *close_out
) {
    if (close_out) *close_out = NULL;
    uint32_t slot = 0u;
    if (!t || !ui_host_table_decode(handle, &slot)) return NULL;
    UiHostThreadId self = ui_host_table_self_thread();
    UiHostBorrowerNode *to_free = NULL;
    void *deferred_ptr = NULL;
    ui_host_table_lock(t);
    if (slot < t->capacity && t->rows[slot].handles == handle && t->rows[slot].in_flight > 0u) {
        uint32_t my_remaining = 0u;
        bool was_mine = ui_host_borrower_dec_locked(t, slot, self, &my_remaining, &to_free);
        if (was_mine) {
            t->rows[slot].in_flight--;
            if (t->rows[slot].in_flight == 0u && t->rows[slot].closing) {
                ui_host_table_wake_all(t);
            }
            if (t->rows[slot].deferred && my_remaining == 0u &&
                ui_host_table_thread_equal(self, t->rows[slot].closer)) {
                while (t->rows[slot].in_flight > 0u) {
                    ui_host_table_wait(t);
                }
                deferred_ptr = t->rows[slot].slots;
                if (close_out) *close_out = t->rows[slot].deferred_close;
                ui_host_table_clear_slot_locked(t, slot);
            }
        }
    }
    ui_host_table_unlock(t);
    if (to_free) free(to_free);
    return deferred_ptr;
}

// Ends a borrow acquired by the calling thread. If this is the closer thread's outermost borrow
// after a deferred `ui_host_table_close`, drains any remaining remote borrows, clears the slot,
// unlocks `t->mu`, and invokes the stored `close_fn` once.
static inline void ui_host_table_end_borrow(UiHostTable *t, uint64_t handle) {
    UiHostCloseFn close_fn = NULL;
    void *deferred_ptr = ui_host_table_end_borrow_inner(t, handle, &close_fn);
    if (deferred_ptr && close_fn) close_fn(deferred_ptr);
}

static inline void *ui_host_table_release_inner(
    UiHostTable *t,
    uint64_t handle,
    UiHostWakeFn wake_fn,
    UiHostCloseFn close_fn,
    bool *deferred_out
) {
    if (deferred_out) *deferred_out = false;
    uint32_t slot = 0u;
    if (!t || !ui_host_table_decode(handle, &slot)) return NULL;
    UiHostThreadId self = ui_host_table_self_thread();
    ui_host_table_lock(t);
    void *ptr = slot < t->capacity ? t->rows[slot].slots : NULL;
    if (!ptr || t->rows[slot].handles != handle || t->rows[slot].closing) {
        ui_host_table_unlock(t);
        return NULL;
    }
    t->rows[slot].closing = true;
    if (ui_host_borrower_depth_locked(t, slot, self) > 0u) {
        t->rows[slot].deferred = true;
        t->rows[slot].deferred_close = close_fn;
        t->rows[slot].closer = self;
        if (deferred_out) *deferred_out = true;
        ui_host_table_unlock(t);
        if (wake_fn) wake_fn(ptr);
        return NULL;
    }
    if (wake_fn && t->rows[slot].in_flight > 0u) {
        ui_host_table_unlock(t);
        wake_fn(ptr);
        ui_host_table_lock(t);
    }
    while (t->rows[slot].in_flight > 0u) {
        ui_host_table_wait(t);
    }
    ui_host_table_clear_slot_locked(t, slot);
    ui_host_table_unlock(t);
    return ptr;
}

// Atomically marks `handle` closing, invokes optional `wake_fn(ptr)` without holding `t->mu`
// when any borrow is active, waits for all active borrows to drain, clears the slot, and returns
// the owned pointer once. Concurrent or repeat releases return NULL. Callers that may close
// re-entrantly while holding a borrow on the same thread must use `ui_host_table_close`.
static inline void *ui_host_table_release(UiHostTable *t, uint64_t handle, UiHostWakeFn wake_fn) {
    bool deferred = false;
    return ui_host_table_release_inner(t, handle, wake_fn, NULL, &deferred);
}

// Re-entrancy-safe close with teardown callback. Marks `handle` closing (idempotent: repeat or
// concurrent calls return false without calling `wake_fn` or `close_fn` again), invokes optional
// `wake_fn(ptr)` unlocked when any borrow is active, and runs `close_fn(ptr)` unlocked exactly
// once—either immediately after draining remote borrows, or when the calling thread exits its
// outermost borrow on `handle` if it currently holds one.
static inline bool ui_host_table_close(
    UiHostTable *t, uint64_t handle, UiHostWakeFn wake_fn, UiHostCloseFn close_fn
) {
    bool deferred = false;
    void *ptr = ui_host_table_release_inner(t, handle, wake_fn, close_fn, &deferred);
    if (ptr && close_fn) close_fn(ptr);
    return ptr != NULL || deferred;
}

typedef struct UiHostBorrow {
    UiHostTable *table;
    uint64_t     handle;
    void        *ptr;
} UiHostBorrow;

static inline void ui_host_borrow_end(UiHostBorrow *b) {
    if (b && b->ptr && b->table) {
        UiHostTable *tbl = b->table;
        uint64_t h = b->handle;
        b->ptr = NULL;
        b->handle = 0uLL;
        ui_host_table_end_borrow(tbl, h);
    }
}

#define UI_HOST_BORROW(Type, var, table_ptr, host_handle)                       \
    UiHostBorrow var##_borrow_ __attribute__((cleanup(ui_host_borrow_end))) = { \
        .table = (table_ptr),                                                   \
        .handle = (host_handle),                                                \
        .ptr = ui_host_table_borrow((table_ptr), (host_handle)),                \
    };                                                                          \
    Type *var = (Type *)var##_borrow_.ptr

#define UI_HOST_END_BORROW(var)             \
    do {                                    \
        ui_host_borrow_end(&var##_borrow_); \
        var = NULL;                         \
    } while (0)
