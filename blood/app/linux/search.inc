#include "find_worker.inc"

static void reset_find(Controls *c) {
    cancel_find(c);
    c->match = 0;
    c->ready = false;
    c->issue = NULL;
    g_array_set_size(c->hits, 0);
}
static void find_changed(Controls *c) {
    reset_find(c);
    post(1, 76, c->host, NULL);
}
void sm_search(uint64_t host, uint32_t open) {
    Controls *c = controls(host);
    if (!c) return;
    c->searching = open;
    c->available = open == 2;
    if (!c->available) c->scoped = false;
    c->all = true;
    c->replace = false;
    if (!open) {
        g_string_truncate(c->query, 0);
        g_string_truncate(c->replacement, 0);
        c->regex = c->exact = c->words = false;
        reset_find(c);
    }
    sml_refresh(host);
}
void sm_find_seed(uint64_t host, const uint8_t *data, size_t n) {
    Controls *c = controls(host);
    if (!c) return;
    g_string_truncate(c->query, 0);
    if (n) {
        g_string_append_len(c->query, (char *)data, n);
        find_changed(c);
    }
}
void sm_cancel_search(uint64_t host) {
    Controls *c = controls(host);
    if (c) reset_find(c);
}
uint32_t sm_begin_search(uint64_t host, uint64_t at, uint64_t len) {
    Controls *c = controls(host);
    if (!c) return 0;
    reset_find(c);
    glong units = 0;
    g_autofree gunichar2 *query = g_utf8_to_utf16(c->query->str,-1,NULL,&units,NULL);
    if (!query || units>2048) c->issue = "Too long";
    else if (units) {
        FindJob *job = c->scan = g_atomic_rc_box_new0(FindJob);
        job->query = g_strdup(c->query->str);
        job->exact = c->exact;
        job->regex = c->regex;
        job->words = c->words;
        job->scoped = c->scoped;
        job->at = at;
        job->len = len;
        job->hits = g_array_new(FALSE, FALSE, sizeof(uint64_t));
    }
    sml_refresh(host);
    return c->scan != NULL;
}
uint32_t sm_search_chunk(uint64_t host, const uint8_t *data, size_t n, uint32_t last) {
    Controls *c = controls(host);
    if (!c || !c->scan) return 0;
    FindJob *job = c->scan;
    if (copy_input(&job->input,data,n,last)) {
        if (!last) return 1;
        GThread *worker = g_thread_try_new("find",run_find,g_atomic_rc_box_acquire(job),NULL);
        if (worker) { g_thread_unref(worker); return 1; }
        g_atomic_rc_box_release_full(job,free_find);
    }
    cancel_find(c);
    c->issue = "Search failed";
    sml_refresh(host);
    return 0;
}
uint64_t sm_matches(uint64_t host, uint64_t offset, uint64_t *out, size_t cap) {
    Controls *c = controls(host);
    if (!c) return 0;
    if (c->scan) {
        FindJob *job = c->scan;
        if (!g_atomic_int_get(&job->done)) return UINT64_MAX;
        c->scan = NULL;
        g_array_unref(c->hits);
        c->hits = g_steal_pointer(&job->hits);
        c->issue = job->issue;
        c->ready = true;
        g_atomic_rc_box_release_full(job,free_find);
        sml_refresh(host);
    }
    size_t count = c->hits->len / 2;
    if (offset < count)
        memcpy(out, (uint64_t *)c->hits->data + 2 * offset, MIN(cap, 2 * (count - offset)) * sizeof(uint64_t));
    return count;
}
uint32_t sm_search_ready(uint64_t host) {
    Controls *c = controls(host);
    return c && c->ready;
}
void sm_find_count(uint64_t host, uint64_t at, uint64_t len) {
    Controls *c = controls(host);
    if (!c) return;
    for (unsigned i = 0; i < c->hits->len; i += 2)
        if (g_array_index(c->hits, uint64_t, i) == at) {
            c->match = i / 2 + 1;
            break;
        }
    sml_refresh(host);
}
uint64_t sm_replacement(uint64_t host, uint64_t index, uint8_t *out, size_t cap) {
    Controls *c = controls(host);
    if (!c) return 0;
    if (cap >= c->replacement->len) memcpy(out, c->replacement->str, c->replacement->len);
    return c->replacement->len;
}
#include "../shared/find_bar.h"
// Mouse and accessibility actions share the field and option order in read_find.
static void find_action(Controls *c, int action) {
    if (action < 2) {
        c->replace = action == 1;
        c->all = true;
    } else if (action >= 3 && action <= 6) {
        if (action == 3 && !c->available) return;
        bool *options[] = {&c->scoped, &c->words, &c->exact, &c->regex};
        bool *option = options[action-3];
        *option = !*option;
        find_changed(c);
    } else post(1, action, c->host, NULL);
}
int sml_find_press(uint64_t host, int index) {
    Controls *c = controls(host);
    if (!c || !c->searching || c->menu || c->settings || host != sm_key()) return 0;
    static const int actions[] = {0,1,-1,3,4,5,6,81,80,77,78,79};
    if (index < 0 || index >= (int)G_N_ELEMENTS(actions) || actions[index] < 0) return 0;
    find_action(c, actions[index]);
    sml_refresh(host);
    return 1;
}
static void search_bar(Controls *c, cairo_t *cr, int x, int y) {
    int top = bar(c), w = c->width - FIND_TOOLS;
    if (!cr) {
        bool below = y >= top + 32;
        if (x < w - option_space(w)) find_action(c, below ? 1 : 0);
        else if (x < w) find_action(c, below ? 4 : 3);
        else if (below) find_action(c, x < w+45 ? 5 : x < w+86 ? 6 : x < w+174 ? 77 : 78);
        else {
            int tag = find_navigation(x-w);
            if (tag) find_action(c, tag);
        }
        return;
    }
    box(cr, 0, top, c->width, 64, c->bar);
    find_controls(cr,w,top,c->replace,c->back,c->ink,c->accent,c->muted,
                  c->available,c->scoped,c->words,c->exact,c->regex);
    for (int i = 0; i < 2; i++) {
        int row = top + 32 * i;
        GString *v = i ? c->replacement : c->query;
        caption(cr,
                v->len ? v->str
                : i    ? "Replace"
                       : "Find",
                20, row + 16, w - option_space(w) - 36, 13, 400, v->len ? c->ink : c->muted);
    }
    char count[40];
    snprintf(count, sizeof count, "%d of %u", c->match, c->hits->len / 2);
    find_status(cr,w,top,c->scan?"Searching":c->issue?c->issue:count,c->muted);
}
static int search_key(Controls *c, int key, int mods, const char *text, int n) {
    GString *v = c->replace ? c->replacement : c->query;
    if (key == 27)
        post(1, 79, c->host, NULL);
    else if (key == 13 || (key == 0xf706 && !mods) || (mods == 3 && key == 'g'))
        post(1, mods & 2 ? 81 : 80, c->host, NULL);
    else if (key == 9) {
        c->replace = !c->replace;
        c->all = true;
    } else if (mods == 1 && key == 'a')
        c->all = true;
    else if (mods == 1 && (key == 'c' || key == 'x')) {
        if (c->all && v->len && blood_ui_clipboard_write(c->host, (uint8_t *)v->str, v->len) && key == 'x') {
            g_string_truncate(v, 0);
            c->all = false;
            if (!c->replace) find_changed(c);
        }
    } else {
        uint8_t paste[4096];
        if ((mods == 1 || mods == 3) && key == 'v') {
            n = blood_ui_clipboard_read(c->host, paste, sizeof paste);
            text = (char *)paste;
            if (!n) return 1;
        } else if (mods & 1)
            return 0;
        else if (key != 127 && (key || !n))
            return 1;
        if (c->all) g_string_truncate(v, 0);
        c->all = false;
        if (key == 127) {
            if (v->len) g_string_truncate(v, g_utf8_prev_char(v->str + v->len) - v->str);
        } else if (v->len + n <= 4096)
            g_string_append_len(v, text, n);
        if (!c->replace) find_changed(c);
    }
    sml_refresh(c->host);
    return 1;
}

uint32_t sm_field_action(uint64_t host, int32_t action) {
    Controls *c = controls(host);
    if (!c || !c->searching) return 0;
    switch (action) {
    case 10: return search_key(c, 'c', 1, NULL, 0);
    case 12: return search_key(c, 'v', 1, NULL, 0);
    case 13: return search_key(c, 'a', 1, NULL, 0);
    case 57: return search_key(c, 'x', 1, NULL, 0);
    default: return 1;
    }
}
