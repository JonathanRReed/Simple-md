#include "common.h"

// Keep offsets in UTF-16. Parked tabs have no live window handle.
struct Editor {
    u64 box;
    wstring text;
    Request callback;
};
static std::map<u64, Editor> editors;
static Editor *editor(u64 host) {
    auto i = editors.find(host);
    return i == editors.end() ? nullptr : &i->second;
}
extern "C" {
// Windows composes dead keys and input methods before a note is open for writing.
u64 blood_ui_editor_replay(u64) { return 0; }
u64 blood_ui_editor_boundary(u64 host, u64 at) {
    auto e = editor(host);
    if (!e || at > e->text.size())
        return 0;
    if (!at || at == e->text.size())
        return 1;
    return !IS_LOW_SURROGATE(e->text[at]) && !(e->text[at] == '\n' && e->text[at - 1] == '\r');
}
u64 blood_ui_editor_splice(u64 host, u64 at, u64 len, const void *bytes, u64 n) {
    auto e = editor(host);
    if (!e || at > e->text.size() || len > e->text.size() - at)
        return 0;
    auto s = wide(bytes, n);
    if (n && s.empty())
        return 0;
    e->text.replace(at, len, s);
    return 1;
}
u64 blood_ui_editor_attach(u64 host, u64 box, const void *bytes, u64 n, Request callback) {
    if (!box) {
        editors.erase(host);
        return 1;
    }
    if (editor(host))
        return 0;
    auto text = wide(bytes, n);
    if (n && text.empty())
        return 0;
    editors.emplace(host, Editor{box, std::move(text), callback});
    return 1;
}
u64 blood_ui_editor_read(u64 host, u64 at, u64 len, void *out, u64 cap) {
    auto e = editor(host);
    if (!len)
        return 0;
    if (!e || at > e->text.size() || len > e->text.size() - at)
        return UINT64_MAX;
    auto s = utf8(e->text.data() + at, len);
    if (s.empty() || s.size() > cap)
        return UINT64_MAX;
    memcpy(out, s.data(), s.size());
    return s.size();
}
u64 blood_ui_editor_notify(u64, u64) { return 0; }
u64 blood_ui_editor_line(u64 host, u64 at) {
    auto e = editor(host);
    if (e)
        for (; at < e->text.size(); at++) {
            auto c = e->text[at];
            if (c == '\n' || c == 0x2028 || c == 0x2029)
                return at + 1;
            if (c == '\r')
                return at + 1 + (at + 1 < e->text.size() && e->text[at + 1] == '\n');
        }
    return INT64_MAX;
}
u64 blood_ui_editor_activate(u64 host, u64 box) {
    auto e = editor(host);
    if (!e || (box && e->box))
        return 0;
    e->box = box;
    return 1;
}
u64 sm_park(u64 host) {
    static u64 serial;
    if (!editor(host))
        return 0;
    u64 key = ++serial << 32;
    editors[key] = std::move(editors.at(host));
    editors.erase(host);
    return key;
}
void sm_resume(u64 host, u64 key, u64 box) {
    if (!editor(key))
        return;
    if (host) {
        editors[host] = std::move(editors.at(key));
        editors[host].box = box;
    }
    editors.erase(key);
}
}

extern "C" u64 editor_op(u64 host, u64 op, u64 at, u64 len, const wchar_t *value, size_t units, float *out) {
    auto e = editor(host);
    if (!e || !e->box || !e->callback) return INT64_MAX;
    auto bytes = utf8(value, units);
    if (units && bytes.empty()) return INT64_MAX;
    return e->callback(e->box, op, at, len, units, 0, units, bytes.data(), bytes.size(), nullptr, 0, out, out ? 4 : 0);
}
const wstring *editor_text(u64 host) {
    auto e = editor(host);
    return e && e->box ? &e->text : nullptr;
}
u64 editor_document(u64 host) {
    auto e = editor(host);
    return e ? e->box : 0;
}
