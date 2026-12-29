// Find in Source and Live uses UTF-16 ranges. Edits and validation stay
// in Pane.find_source. ICU runs on the immutable chunks supplied by Blood.
void sm_search(uint64_t host, uint32_t open) {
    Controls *c = controls(host);
    if (!c) return;
    c->searching = open;
    c->all = true;
    c->replace = false;
    if (!open) {
        g_string_truncate(c->query, 0);
        g_string_truncate(c->replacement, 0);
        c->regex = c->exact = false;
        c->issue = NULL;
        c->match = 0;
        g_string_truncate(c->source, 0);
        g_array_set_size(c->hits, 0);
        c->ready = false;
    }
    sml_refresh(host);
}
void sm_find_seed(uint64_t host, const uint8_t *data, size_t n) {
    Controls *c = controls(host);
    if (!c) return;
    g_string_truncate(c->query, 0);
    if (n) {
        g_string_append_len(c->query, (char *)data, n);
        post(1, 76, host, NULL);
    }
}
uint32_t sm_begin_search(uint64_t host, uint64_t at, uint64_t len) {
    Controls *c = controls(host);
    if (!c) return 0;
    c->match = 0;
    c->ready = false;
    c->issue = NULL;
    g_string_truncate(c->source, 0);
    g_array_set_size(c->hits, 0);
    if (c->query->len > 2048) c->issue = "Too long";
    sml_refresh(host);
    return c->query->len && !c->issue;
}
uint32_t sm_search_chunk(uint64_t host, const uint8_t *data, size_t n, uint32_t last) {
    Controls *c = controls(host);
    if (!c) return 0;
    if (n) g_string_append_len(c->source, (char *)data, n);
    if (!last) return 1;
    UErrorCode err = U_ZERO_ERROR;
    g_autofree gunichar2 *query = g_utf8_to_utf16(c->query->str, -1, NULL, NULL, NULL);
    g_autofree gunichar2 *source = g_utf8_to_utf16(c->source->str, -1, NULL, NULL, NULL);
    int flags = (c->exact ? 0 : UREGEX_CASE_INSENSITIVE) | (c->regex ? 0 : UREGEX_LITERAL);
    URegularExpression *re = uregex_open(query, -1, flags, NULL, &err);
    if (U_SUCCESS(err)) {
        uregex_setText(re, source, -1, &err);
        uregex_setTimeLimit(re, 250, &err);
        gint64 until = g_get_monotonic_time() + 750000;
        while (uregex_findNext(re, &err)) {
            if (c->hits->len >= 200000 || g_get_monotonic_time() > until) {
                c->issue = "Limit reached";
                break;
            }
            uint64_t pair[] = {uregex_start(re, 0, &err), uregex_end(re, 0, &err)};
            if (pair[1] > pair[0]) g_array_append_vals(c->hits, pair, 2);
        }
    }
    if (re) uregex_close(re);
    if (U_FAILURE(err)) c->issue = "Search failed";
    if (c->issue) g_array_set_size(c->hits, 0);
    c->ready = true;
    sml_refresh(host);
    return 1;
}
uint64_t sm_matches(uint64_t host, uint64_t offset, uint64_t *out, size_t cap) {
    Controls *c = controls(host);
    if (!c) return 0;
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
static void search_bar(Controls *c, cairo_t *cr, int x, int y) {
    int top = bar(c), w = c->width - 240;
    if (!cr) {
        if (x < w) {
            c->replace = y >= top + 32;
            c->all = true;
        } else if (y >= top + 32) {
            if (x < w + 45) {
                c->exact = !c->exact;
                post(1, 76, c->host, NULL);
            } else if (x < w + 86) {
                c->regex = !c->regex;
                post(1, 76, c->host, NULL);
            } else
                post(1, x < w + 174 ? 77 : 78, c->host, NULL);
        } else
            post(1, x < w + 135 ? 81 : x < w + 178 ? 80 : 79, c->host, NULL);
        return;
    }
    box(cr, 0, top, c->width, 64, c->bar);
    for (int i = 0; i < 2; i++) {
        int row = top + 32 * i;
        box(cr, 12, row + 3, w - 18, 26, c->back);
        if (c->replace == i) box(cr, 12, row + 28, w - 18, 1, c->accent);
        GString *v = i ? c->replacement : c->query;
        caption(cr,
                v->len ? v->str
                : i    ? "Replace"
                       : "Find",
                20, row + 16, w - 36, 14, 400, v->len ? c->ink : c->muted);
    }
    char count[40];
    snprintf(count, sizeof count, "%d / %u", c->match, c->hits->len / 2);
    caption(cr, c->issue ? c->issue : count, w + 4, top + 16, 96, 12, 450, c->muted);
    caption(cr, "‹", w + 109, top + 16, 30, 20, 500, c->ink);
    caption(cr, "›", w + 150, top + 16, 30, 20, 500, c->ink);
    caption(cr, "Done", w + 186, top + 16, 50, 13, 550, c->accent);
    caption(cr, "Aa", w + 12, top + 48, 32, 14, 550, c->exact ? c->accent : c->muted);
    caption(cr, ".*", w + 56, top + 48, 32, 14, 550, c->regex ? c->accent : c->muted);
    caption(cr, "Replace", w + 98, top + 48, 76, 13, 500, c->ink);
    caption(cr, "All", w + 191, top + 48, 36, 13, 500, c->ink);
}
static int search_key(Controls *c, int key, int mods, const char *text, int n) {
    GString *v = c->replace ? c->replacement : c->query;
    if (key == 27)
        post(1, 79, c->host, NULL);
    else if (key == 13 || ((mods & 1) && key == 'g'))
        post(1, mods & 2 ? 81 : 80, c->host, NULL);
    else if (key == 9) {
        c->replace = !c->replace;
        c->all = true;
    } else if ((mods & 1) && key == 'a')
        c->all = true;
    else if ((mods & 1) && (key == 'c' || key == 'x')) {
        if (c->all && v->len && blood_ui_clipboard_write(c->host, (uint8_t *)v->str, v->len) && key == 'x') {
            g_string_truncate(v, 0);
            c->all = false;
            if (!c->replace) post(1, 76, c->host, NULL);
        }
    } else {
        uint8_t paste[4096];
        if ((mods & 1) && key == 'v') {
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
        if (!c->replace) post(1, 76, c->host, NULL);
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
