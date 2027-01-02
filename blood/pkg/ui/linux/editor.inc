// Blood owns edits. This UTF-16 mirror supports native range requests,
// including on tabs that are parked while another tab shares their window.
typedef struct {
    uint64_t box;
    GArray *text;
    UiEditorRequest callback;
    unsigned notify;
} Editor;
static GHashTable *editors;
static Editor *editor(uint64_t host) {
    return editors ? g_hash_table_lookup(editors, (void *)host) : NULL;
}
static void release_editor(void *ptr) {
    Editor *e = ptr;
    g_array_unref(e->text);
    g_free(e);
}
// GTK composes dead keys and input methods before a note is open for writing.
uint64_t blood_ui_editor_replay(uint64_t host) { (void)host; return 0; }
uint64_t blood_ui_editor_boundary(uint64_t host, uint64_t at) {
    Editor *e = editor(host);
    if (!e || at > e->text->len)
        return 0;
    if (!at || at == e->text->len)
        return 1;
    gunichar2 *s = (gunichar2 *)e->text->data;
    return !(s[at] >= 0xdc00 && s[at] <= 0xdfff) && !(s[at] == '\n' && s[at - 1] == '\r');
}
uint64_t blood_ui_editor_splice(uint64_t host, uint64_t at, uint64_t len, const void *bytes, uint64_t n) {
    Editor *e = editor(host);
    if (!e || at > e->text->len || len > e->text->len - at)
        return 0;
    glong units = 0;
    gunichar2 *s = n ? g_utf8_to_utf16(bytes, n, NULL, &units, NULL) : NULL;
    if (n && !s)
        return 0;
    if (len)
        g_array_remove_range(e->text, at, len);
    if (units)
        g_array_insert_vals(e->text, at, s, units);
    g_free(s);
    return 1;
}
uint64_t blood_ui_editor_attach(uint64_t host, uint64_t box, const void *bytes, uint64_t n,
                                UiEditorRequest callback) {
    if (!editors)
        editors = g_hash_table_new_full(NULL, NULL, NULL, release_editor);
    if (!box) {
        g_hash_table_remove(editors, (void *)host);
        return 1;
    }
    if (editor(host))
        return 0;
    Editor *e = g_new0(Editor, 1);
    *e = (Editor){box, g_array_new(FALSE, FALSE, sizeof(gunichar2)), callback, 3};
    g_hash_table_insert(editors, (void *)host, e);
    if (blood_ui_editor_splice(host, 0, 0, bytes, n))
        return 1;
    g_hash_table_remove(editors, (void *)host);
    return 0;
}
uint64_t blood_ui_editor_read(uint64_t host, uint64_t at, uint64_t len, void *out, uint64_t cap) {
    Editor *e = editor(host);
    if (!len)
        return 0;
    if (!e || at > e->text->len || len > e->text->len - at)
        return UINT64_MAX;
    glong n;
    char *s = g_utf16_to_utf8((gunichar2 *)e->text->data + at, len, NULL, &n, NULL);
    if (!s || (size_t)n > cap) {
        g_free(s);
        return UINT64_MAX;
    }
    memcpy(out, s, n);
    g_free(s);
    return n;
}
uint64_t blood_ui_editor_notify(uint64_t host, uint64_t flags) {
    Editor *e = editor(host);
    if (e)
        e->notify |= flags;
    return 1;
}
uint64_t blood_ui_editor_line(uint64_t host, uint64_t at) {
    Editor *e = editor(host);
    if (e)
        for (; at < e->text->len; at++) {
            gunichar2 c = g_array_index(e->text, gunichar2, at);
            if (c == '\n' || c == 0x2028 || c == 0x2029)
                return at + 1;
            if (c == '\r')
                return at + 1 + (at + 1 < e->text->len && g_array_index(e->text, gunichar2, at + 1) == '\n');
        }
    return INT64_MAX;
}
uint64_t blood_ui_editor_activate(uint64_t host, uint64_t box) {
    Editor *e = editor(host);
    if (!e || (box && e->box))
        return 0;
    e->box = box;
    return 1;
}
uint64_t sm_park(uint64_t host) {
    static uint64_t serial;
    Editor *e = editor(host);
    if (!e)
        return 0;
    uint64_t key = (++serial << 32);
    g_hash_table_steal(editors, (void *)host);
    g_hash_table_insert(editors, (void *)key, e);
    return key;
}
void sm_resume(uint64_t host, uint64_t key, uint64_t box) {
    Editor *e = editor(key);
    if (!e)
        return;
    if (!host) {
        g_hash_table_remove(editors, (void *)key);
        return;
    }
    g_hash_table_steal(editors, (void *)key);
    e->box = box;
    g_hash_table_insert(editors, (void *)host, e);
}
