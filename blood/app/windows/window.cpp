#include "common.h"
#define _Static_assert static_assert
#define _Alignof alignof
#include "../../pkg/ui/ui_host_abi.h"
#include <deque>
#include <cstdio>

struct Surface {
    int w, h;
    float scale;
    vector<u8> pixels;
    bool visible = false;
};
static std::map<u64, Surface> windows;
static Surface *surface(u64 id) {
    auto it = windows.find(id);
    return it == windows.end() ? nullptr : &it->second;
}
static u64 active;
struct Order {
    u32 kind;
    int tag;
    u64 host, len;
};
static std::deque<Order> orders;
extern "C" {
void unavailable(const char *what) { fprintf(stderr, "%s isn't available on Windows yet.\n", what); }
void sm_start(u32 testing) { fprintf(stderr, "SimpleMD Blood can't save on Windows yet.\n"); }
void sm_wake() {}
void sm_pump(double seconds) {
    if (seconds > 0)
        Sleep(seconds * 1000);
}
u64 sm_key() { return active; }
u32 sm_take(Order *out, u8 *, u64) {
    if (orders.empty())
        return 0;
    *out = orders.front();
    orders.pop_front();
    return 1;
}
u64 blood_ui_now_ns() {
    LARGE_INTEGER t, f;
    QueryPerformanceCounter(&t);
    QueryPerformanceFrequency(&f);
    return (t.QuadPart / f.QuadPart) * 1000000000ULL + (t.QuadPart % f.QuadPart) * 1000000000ULL / f.QuadPart;
}
u64 blood_ui_open(u64 w, u64 h, const u8 *, u64, u64 kind) {
    if (!(kind & UI_WINDOW_HEADLESS_DAEMON))
        return 0;
    unsigned z = kind & UI_WINDOW_SCALE_1X ? 1 : 2;
    if (!w || !h || w > 16384 / z || h > 16384 / z || w * h * z * z > 64000000)
        return 0;
    static u64 serial;
    auto &s = windows[++serial];
    s.w = w * z;
    s.h = h * z;
    s.scale = z;
    active = serial;
    return serial;
}
u64 blood_ui_editor_attach(u64, u64, const void *, u64, void *);
u64 blood_ui_close(u64 id) {
    blood_ui_editor_attach(id, 0, nullptr, 0, nullptr);
    if (active == id)
        active = 0;
    return windows.erase(id);
}
u8 *frame(u64 id, int *w, int *h, float *scale) {
    auto s = surface(id);
    if (!s)
        return nullptr;
    *w = s->w;
    *h = s->h;
    *scale = s->scale;
    s->pixels.resize(4ULL * s->w * s->h);
    return s->pixels.data();
}
u64 blood_ui_read_pixels(u64 id, u8 *out, u64 cap) {
    auto s = surface(id);
    if (!s)
        return 0;
    if (!cap)
        return (u64(s->w) << 32) | s->h;
    if (s->pixels.empty() || s->pixels.size() > cap)
        return 0;
    memcpy(out, s->pixels.data(), s->pixels.size());
    return s->pixels.size();
}
void present(u64) {}
u64 blood_ui_set_visible(u64 id, u64 visible) {
    auto s = surface(id);
    if (!s)
        return 0;
    s->visible = visible;
    return 1;
}
u32 sm_visible(u64 host) { return surface(host) && surface(host)->visible; }
u64 blood_ui_poll_live(u64, u64, HostEvent *, u64, UiLiveEventFn, u64) { return 0; }
u64 blood_ui_set_theme(u64 host, u64 light) { return surface(host) != nullptr; }
u64 blood_ui_set_min_size(u64, float, float) { return 0; }
u64 blood_ui_set_cursor(u64, u32) { return 0; }
u64 blood_ui_clipboard_read(u64, u8 *, u64) { return 0; }
u64 blood_ui_clipboard_write(u64, const u8 *, u64) { return 0; }
void sm_front(u64 host) { active = host; }
void sm_show_follow(u64 host) { sm_front(host); }
void sm_frame(u64, float *, size_t) {}
void sm_place(u64, const float *, size_t) {}
void sm_title(u64, const u8 *, size_t, const u8 *, size_t) {}
void sm_open_panel() { unavailable("File picker"); }
void sm_attach(u64) {}
u32 sm_rich(const u8 *, size_t, const u8 *, size_t, u32) { return 0; }
void sm_zen(u64, u32) {}
float sm_top(u64) { return 0; }
void sm_tabs(u64, u64, u64, u32, u32, u32) {}
void sm_tab(u64, u64, const u8 *, size_t, u32, const u8 *, size_t) {}
void sm_tab_focus(u64, u64) {}
void sm_select_tab(u64, u64) {}
void sm_menu(const u8 *, size_t, int, u32) {}
void sm_menu_again(const u8 *, size_t) {}
void sm_item(int, const u8 *, size_t, const u8 *, size_t, u32) {}
void sm_state(int, u32, u32) {}
void sm_recent(const u8 *, size_t, int) {}
void sm_popup() {}
void sm_popup_show(u64, float, float) {}
void sm_preferences(u32, const u32 *, size_t, const u32 *, size_t, const u8 *, size_t, const u8 *, size_t,
                    const u8 *, size_t, u32) {}
}
