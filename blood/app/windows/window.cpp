#include "common.h"
#include "frame.h"
#define _Static_assert static_assert
#define _Alignof alignof
#include "../../pkg/ui/ui_host_abi.h"
#include <deque>
#include <mutex>
#include <cstdio>

#include "../shared/controls.h"
#include "find_panel.h"
struct Voice {
    A11yNode node;
    wstring label;
};
struct Surface {
    FindPanel find;
    SettingsPanel sheet{};
    int first=0, mode=0;
    bool settings=false, picking=false, writable=false;
    int toolbar=0,tip=0;
    u32 accent=0x2468ce;
    u32 back=0xf8f6f0,ink=0x272726;
    int w, h;
    float scale;
    FramePixels pixels;
    bool initial_show = false;
    bool visible = false, zen = false, menu_dirty = false, sidebar = false;
    HWND hwnd = nullptr;
    float minw = 0, minh = 0;
    u32 high = 0;
    wstring labels;
    vector<Voice> voices;
    u64 focus = 0;
    bool polling = false, painted = false;
    u64 input = 0, submitted = 0;
    u32 kind = 0;
    std::deque<HostEvent> events;
    struct Tab { u64 id; wstring title; u32 flags=0; };
    vector<Tab> tabs;
    u64 focused=0;
    u64 blurred_at=0;
    u64 selected = 0;
};
static std::map<u64, Surface> windows;
static Surface *surface(u64 id) {
    auto it = windows.find(id);
    return it == windows.end() ? nullptr : &it->second;
}
static u64 active;
static u64 answering; // The window whose check last gave Blood something to do.
static bool handed;
struct Order {
    u32 kind;
    int tag;
    u64 host, len;
};
static std::deque<std::pair<Order, string>> orders;
static std::recursive_mutex orders_lock;
static bool pending() {
    std::lock_guard<std::recursive_mutex> guard(orders_lock);
    return !orders.empty();
}
// Clipboard history, remote desktops and other programs hold the clipboard for a moment.
static bool open_clipboard(HWND hwnd) {
    for (int tries=0; !OpenClipboard(hwnd); Sleep(10))
        if (++tries==10) return false;
    return true;
}
extern "C" void unavailable(const char *);
#include "desktop.inc"
#include "folders.inc"
#include "services.inc"
#include "status.inc"
#include "share.inc"
#include "saving.inc"
#include "versions.inc"

// Only activation and New Window cross this boundary. File arguments stay
// in the process that parsed them. Keep disposable profiles independent.
static constexpr wchar_t reopen_class[]=L"SimpleMDBlood.Reopen";
static constexpr UINT reopen_message=WM_APP+1;
static wstring reopen_profile() {
    return environment_path(L"SIMPLEMD_BLOOD_HOME");
}
static LRESULT CALLBACK activation(HWND hwnd,UINT msg,WPARAM action,LPARAM data) {
    if (msg==reopen_message && (action==1 || action==2)) {
        post(4,int(action),0);
        return 1;
    }
    return DefWindowProcW(hwnd,msg,action,data);
}
static void register_activation() {
    WNDCLASSW cls{};
    cls.lpfnWndProc=activation;
    cls.hInstance=GetModuleHandleW(nullptr);
    cls.lpszClassName=reopen_class;
    if (!RegisterClassW(&cls) && GetLastError()!=ERROR_CLASS_ALREADY_EXISTS) return;
    CreateWindowExW(0,reopen_class,reopen_profile().c_str(),0,0,0,0,0,HWND_MESSAGE,nullptr,cls.hInstance,nullptr);
}
extern "C" {
u32 sm_window_request(u32 action) {
    auto receiver=FindWindowExW(HWND_MESSAGE,nullptr,reopen_class,reopen_profile().c_str());
    if (!receiver || !action || action>2) return 0;
    DWORD_PTR sent=0;
    return SendMessageTimeoutW(receiver,reopen_message,action,0,SMTO_ABORTIFHUNG,2000,&sent) && sent==1;
}
void unavailable(const char *what) {
    fprintf(stderr, "%s isn't available on Windows yet.\n", what);
    fflush(stderr);
}
void sm_start(u32 testing) {
    timing = getenv("SIMPLEMD_WINE_TIMING") != nullptr;
    trace = getenv("SIMPLEMD_WINE_TRACE") != nullptr;
    offscreen = testing == 2;
    if (!testing) register_activation();
    if (user_desktop()) SetCurrentProcessExplicitAppUserModelID(app_id);
}
bool sm_private_pictures() { return offscreen || getenv("SIMPLEMD_BLOOD_HOME") || getenv("SIMPLEMD_BLOOD_EDIT_ONLY"); }
void sm_wake() { SetEvent(bell); }
void sm_pump(double seconds) {
    if (!offscreen) {
        // No visible window polls the queue while the app is in the background.
        if (!pending() && seconds>0)
            MsgWaitForMultipleObjectsEx(1,&bell,DWORD(std::min(seconds*1000,86400000.)),QS_ALLINPUT,MWMO_INPUTAVAILABLE);
        MSG msg;
        while (PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        return;
    }
    if (seconds <= 0) return;
    // On Windows Sleep(1) and Sleep(10) can both take a full 15.6 ms tick.
    // Keep the offscreen driver's requested waits without changing system resolution.
    if (offscreen) {
        static HANDLE timer = CreateWaitableTimerExW(nullptr,nullptr,0x2 /* HIGH_RESOLUTION */,TIMER_ALL_ACCESS);
        LARGE_INTEGER due;
        due.QuadPart = -LONGLONG(seconds * 10000000);
        if (timer && SetWaitableTimer(timer,&due,0,nullptr,nullptr,FALSE)) {
            WaitForSingleObject(timer,INFINITE);
            return;
        }
    }
    Sleep(seconds * 1000);
}
u64 sm_key() { return active; }

static string next_open;
void sm_test_open(const u8 *a, size_t n, const u8 *b, size_t m) {
    if (!offscreen || !n)
        return;
    post(2, 0, 0, string((const char *)a, n));
    if (m)
        next_open.assign((const char *)b, m);
}
u32 sm_take(Order *out, u8 *text, u64 cap) {
    std::lock_guard<std::recursive_mutex> guard(orders_lock);
    if (orders.empty())
        return 0;
    *out = orders.front().first;
    if (out->len && out->len <= cap)
        memcpy(text, orders.front().second.data(), out->len);
    else
        out->len = 0;
    if (out->kind == 2 && !next_open.empty()) {
        post(2, 0, 0, std::move(next_open));
        next_open.clear();
    }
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
    bool headless = kind & UI_WINDOW_HEADLESS_DAEMON;
    float z = kind & UI_WINDOW_SCALE_1X ? 1 : 2;
    if (!headless) {
        HDC dc = GetDC(nullptr);
        z = GetDeviceCaps(dc, LOGPIXELSX) / 96.f;
        ReleaseDC(nullptr, dc);
        const char *scale = getenv("SIMPLEMD_BLOOD_SCALE");
        if (scale && !strcmp(scale,"1.5")) z = 1.5f;
        else if (scale && (!strcmp(scale,"1") || !strcmp(scale,"2"))) z = scale[0] - '0';
    }
    if (!w || !h || w > 16384 / z || h > 16384 / z || w * h * z * z > 64000000)
        return 0;
    static u64 serial;
    auto &s = windows[++serial];
    s.w = w * z;
    s.h = h * z;
    s.scale = z;
    s.visible = !(kind & UI_WINDOW_START_HIDDEN);
    s.initial_show = s.visible;
    if (!headless && !create_window(s, serial)) {
        windows.erase(serial);
        return 0;
    }
    active = serial;
    return serial;
}
u64 blood_ui_close(u64 id) {
    if (services.activeHost==id) services.detach();
    blood_ui_editor_attach(id, 0, nullptr, 0, nullptr);
    if (active == id)
        active = 0;
    if (answering == id)
        answering = 0;
    if (auto s = surface(id); s && s->hwnd) {
        sharing::requests.erase(s->hwnd);
        DestroyWindow(s->hwnd);
    }
    return windows.erase(id);
}
u8 *frame(u64 id, int *w, int *h, float *scale) {
    auto s = surface(id);
    if (!s)
        return nullptr;
    *w = s->w;
    *h = s->h;
    *scale = s->scale;
    s->pixels.resize(s->w,s->h);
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
void present(u64 host) {
    auto s = surface(host);
    if (timing && s) s->submitted = blood_ui_now_ns();
    if (s && s->hwnd) {
        InvalidateRect(s->hwnd, nullptr, FALSE);
        if (s->initial_show && !s->pixels.empty()) {
            s->initial_show = false;
            ShowWindow(s->hwnd, SW_SHOW);
            UpdateWindow(s->hwnd);
        }
    }
}
u64 blood_ui_set_visible(u64 id, u64 visible) {
    auto s = surface(id);
    if (!s)
        return 0;
    s->initial_show = false;
    if (s->hwnd)
        ShowWindow(s->hwnd, visible ? SW_SHOW : SW_HIDE);
    s->visible = visible;
    return 1;
}
void sm_picker(u64 host, u32 open) {
    if (auto s = surface(host)) s->picking = open;
}
u32 sm_visible(u64 host) { return surface(host) && surface(host)->visible; }
u64 blood_ui_poll_live(u64 host, u64 wait, HostEvent *out, u64 cap, UiLiveEventFn, u64) {
    auto s = surface(host);
    if (!s || !s->hwnd)
        return 0;
    if (s->menu_dirty) {
        update_menu(*s);
        s->menu_dirty = false;
    }
    // Blood checks each window once a round and then runs letters before commands.
    // Hand out nothing more, in any window, until it has answered what it has.
    if (answering == host) answering = 0;
    const auto busy = [&] { return answering || handed || !s->events.empty() || pending(); };
    if (wait && !busy())
        MsgWaitForMultipleObjectsEx(1, &bell, std::min<u64>(wait, INT_MAX), QS_ALLINPUT, MWMO_INPUTAVAILABLE);
    MSG msg;
    s->polling = true;
    if (GetFocus()==s->hwnd) services.focus(host);
    position_editor(*s,host);
    for (int i = 0; i < 128 && !busy() && PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE); i++) {
        if (services.filter(msg)) continue;
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    if (!answering && busy()) answering = host;
    handed = false;
    s->polling = false;
    u64 n = 0;
    while (n < cap && !s->events.empty()) {
        out[n++] = s->events.front();
        s->events.pop_front();
    }
    if (!s->events.empty()) handed = true;
    return n;
}
u64 blood_ui_set_theme(u64 host, u64 light) {
    auto s = surface(host);
    if (s && s->hwnd) title_theme(s->hwnd, !light);
    return s != nullptr;
}
u64 blood_ui_set_min_size(u64 host, float w, float h) {
    auto s = surface(host);
    if (!s)
        return 0;
    s->minw = w;
    s->minh = h;
    return 1;
}
u64 blood_ui_set_cursor(u64 host, u32 kind) {
    if (!surface(host) || !surface(host)->hwnd)
        return 0;
    SetCursor(LoadCursorW(nullptr, kind == 1   ? IDC_HAND
                                   : kind == 2 ? IDC_IBEAM
                                   : kind == 3 ? IDC_SIZEWE
                                               : IDC_ARROW));
    return 1;
}
u64 blood_ui_clipboard_read(u64 host, u8 *out, u64 cap) {
    static string snapshot;
    auto s = surface(host);
    if (!s || !s->hwnd)
        return 0;
    if (!cap || snapshot.empty()) {
        snapshot.clear();
        if (!open_clipboard(s->hwnd))
            return 0;
        HANDLE handle = GetClipboardData(CF_UNICODETEXT);
        if (handle) {
            size_t limit = GlobalSize(handle) / sizeof(wchar_t);
            auto p = (wchar_t *)GlobalLock(handle);
            if (p) {
                size_t len = wcsnlen(p, limit);
                if (len < limit)
                    snapshot = utf8(p, len);
                GlobalUnlock(handle);
            }
        }
        CloseClipboard();
    }
    if (!cap)
        return snapshot.size();
    auto bytes = std::move(snapshot);
    snapshot.clear();
    if (cap < bytes.size())
        return 0;
    memcpy(out, bytes.data(), bytes.size());
    return bytes.size();
}
u64 blood_ui_clipboard_write(u64 host, const u8 *data, u64 n) {
    auto s = surface(host);
    auto value = wide(data, n);
    if (!s || !s->hwnd || value.empty() || value.find(L'\0') != wstring::npos)
        return 0;
    size_t size = (1 + value.size()) * sizeof(wchar_t);
    HGLOBAL handle = GlobalAlloc(GMEM_MOVEABLE, size);
    if (!handle)
        return 0;
    void *dest = GlobalLock(handle);
    if (!dest) {
        GlobalFree(handle);
        return 0;
    }
    memcpy(dest, value.c_str(), size);
    GlobalUnlock(handle);
    bool ok = false;
    if (open_clipboard(s->hwnd)) {
        ok = EmptyClipboard() && SetClipboardData(CF_UNICODETEXT, handle);
        CloseClipboard();
    }
    if (!ok)
        GlobalFree(handle);
    return ok;
}
void sm_front(u64 host) {
    auto s = surface(host);
    if (!s)
        return;
    active = host;
    blood_ui_set_visible(host, 1);
    if (s->hwnd)
        SetForegroundWindow(s->hwnd);
}
void sm_show_follow(u64 host) {
    auto s=surface(host);
    if (offscreen) fprintf(stderr,"follow: show without activation\n");
    else if (s && s->hwnd) ShowWindow(s->hwnd,SW_SHOWNOACTIVATE);
}
void sm_frame(u64 host, float *out, size_t n) {
    auto s = surface(host);
    RECT r;
    if (s && s->hwnd && n >= 4 && GetWindowRect(s->hwnd, &r)) {
        out[0] = r.left / s->scale;
        out[1] = r.top / s->scale;
        out[2] = s->w / s->scale;
        out[3] = s->h / s->scale;
    }
}
void sm_place(u64 host, const float *p, size_t n) {
    auto s = surface(host);
    if (s && s->hwnd && n >= 4)
        SetWindowPos(s->hwnd, nullptr, p[0] * s->scale, p[1] * s->scale, 0, 0, SWP_NOSIZE | SWP_NOZORDER);
}
void sm_title(u64 host, const u8 *title, size_t n, const u8 *, size_t) {
    auto s = surface(host);
    if (s && s->hwnd)
        SetWindowTextW(s->hwnd, (wide(title, n) + L" | SimpleMD").c_str());
}

void sm_attach(u64 host) {}
u32 sm_rich(const u8 *text, size_t n, const u8 *article, size_t len, u32 testing) {
    if (testing || !blood_ui_clipboard_write(active, text, n))
        return 0;
    // CF_HTML offsets count bytes from the beginning of the header.
    auto s = surface(active);
    if (!s || !len || len > 16000000)
        return 1;
    const string start = "<html><body><!--StartFragment-->", end = "<!--EndFragment--></body></html>";
    const char *fields =
        "Version:1.0\r\nStartHTML:%010u\r\nEndHTML:%010u\r\nStartFragment:%010u\r\nEndFragment:%010u\r\n";
    char header[160];
    unsigned h = snprintf(header, sizeof header, fields, 0u, 0u, 0u, 0u);
    unsigned a = h + start.size(), b = a + len;
    snprintf(header, sizeof header, fields, h, unsigned(b + end.size()), a, b);
    auto bytes = header + start + string((const char *)article, len) + end;
    UINT format = RegisterClipboardFormatW(L"HTML Format");
    if (!format || !open_clipboard(s->hwnd))
        return 1;
    if (GetClipboardOwner() == s->hwnd) {
        auto handle = GlobalAlloc(GMEM_MOVEABLE, bytes.size() + 1);
        if (handle) {
            auto p = GlobalLock(handle);
            if (p) {
                memcpy(p, bytes.c_str(), bytes.size() + 1);
                GlobalUnlock(handle);
            }
            if (!p || !SetClipboardData(format, handle))
                GlobalFree(handle);
        }
    }
    CloseClipboard();
    return 1;
}
void sm_zen(u64 host, u32 enabled) {
    if (auto s = surface(host))
        s->zen = enabled;
}
float sm_top(u64 host) {
    auto s = surface(host);
    return s && s->hwnd && !s->zen ? 32 : 0;
}
void sm_tabs(u64 host, u64 count, u64 selected, u32 back, u32 ink, u32 sidebar) {
    if (auto s = surface(host)) {
        s->selected = selected;
        s->sidebar = sidebar & 1;
        s->back=back;
        s->ink=ink;
        s->tabs.clear();
    }
}
void sm_tab(u64 host, u64 id, const u8 *path, size_t n, u32 flags, const u8 *name, size_t len) {
    auto s = surface(host);
    if (!s || !s->hwnd)
        return;
    auto title = len ? wide(name, len) : wide(path, n);
    if (!len) title = title.substr(title.find_last_of(L"/\\") + 1);
    if (trace)
        fprintf(stderr, "tab %llu %llu\n", id, s->selected);
    s->tabs.push_back({id,title.empty()?L"Untitled":std::move(title),flags});
    present(host);
}
void sm_tab_focus(u64 host,u64 id) {
    if (auto s=surface(host); s && s->focused!=id) {
        s->focused=id;
        present(host);
    }
}
void sm_select_tab(u64 host, u64 id) {
    if (auto s = surface(host))
        s->selected = id;
    present(host);
}
void sm_menu(const u8 *title, size_t n, int, u32) {
    if (offscreen && (n!=11 || memcmp(title,"Open Recent",11))) return;
    auto label = wide(title, n);
    for (size_t i = 0; i < menus.size(); i++)
        if (menus[i].label == label) {
            building = i;
            return;
        }
    building = menus.size();
    menus.push_back({label, {}});
}
void sm_menu_again(const u8 *title, size_t n) { sm_menu(title, n, 0, 0); }
void sm_item(int tag, const u8 *title, size_t n, const u8 *key, size_t m, u32 mods) {
    if (building == -1) return;
    if (tag==310 && !offscreen && !sharing::factory()) return;
    for (auto &[id, s] : windows)
        s.menu_dirty = true;
    auto code = wide(key, m);
    (building == -2 ? popup : menus[building]).items.push_back(
        {tag, code.empty() ? 0 : desktop_key(towlower(code[0]), mods), mods, wide(title, n), !(mods & 32), false});
}
void sm_state(int tag, u32 enabled, u32 on) {
    if (tag <= 0)
        return;
    for (auto &section : menus)
        for (auto &item : section.items) {
            if (item.tag == tag) {
                // Win32 copied the labels when it built each window's menu.
                if (item.hidden != (enabled == 2) ||
                    ((tag == 194 || tag == 44 || tag == 39) && item.checked != bool(on)))
                    for (auto &[id, s] : windows) s.menu_dirty = true;
                if (tag == 194) item.title = on ? L"Hide Tab Sidebar" : L"Show Tab Sidebar";
                if (tag == 44) item.title = on ? L"Unlock Tab" : L"Lock for Review";
                if (tag == 39) item.title = on ? L"Unpin Tab" : L"Pin Tab";
                item.hidden = enabled == 2;
                item.enabled = enabled == 1;
                item.checked = on;
            }
            if (tag == 194 && item.tag == 185)
                item.title = on ? L"Close Tabs Below" : L"Close Tabs to the Right";
        }
    for (auto &[id, s] : windows)
        if (s.hwnd) {
            auto bar = GetMenu(s.hwnd);
            EnableMenuItem(bar, tag, MF_BYCOMMAND | (enabled == 1 ? MF_ENABLED : MF_GRAYED));
            CheckMenuItem(bar, tag, MF_BYCOMMAND | (on ? MF_CHECKED : MF_UNCHECKED));
        }
}
void sm_recent(const u8 *paths,size_t n,const u8 *labels,size_t count,int clear) {
    int last=building;
    sm_menu((const u8 *)"Open Recent",11,0,0);
    recent_section=building;
    menus[building].items.clear();
    recent.clear();
    std::istringstream files(string((const char *)paths,n)),titles(string((const char *)labels,count));
    string path,title;
    while (recent.size()<12 && std::getline(files,path) && std::getline(titles,title)) {
        if (!local(wide(path.data(),path.size()))) continue;
        sm_item(firstRecent+int(recent.size()),(const u8 *)title.data(),title.size(),nullptr,0,0);
        recent.push_back(path);
    }
    if (recent.empty()) sm_item(0,(const u8 *)"No Recent Files",15,nullptr,0,32);
    sm_item(clear,(const u8 *)"Clear Recent",12,nullptr,0,recent.empty()?32:0);
    building=last;
}
// The desk also sends this update before the settings menu first opens.
void sm_status_menu(u32 enabled,u32 mode,u32 theme,u32 login) {
    static u32 handler;
    if (login_state!=login || handler!=default_state) {
        handler=default_state;
        login_state=login;
        auto s=surface(active);
        if (s && s->settings) InvalidateRect(s->hwnd,nullptr,FALSE);
    }
    preferences[0]=theme;
    preferences[8]=mode;
    update_status(enabled!=0);
}
u32 sm_menu_proof(u32 which,u32 index,const u8 *title,size_t n,int tag,u32 enabled) {
    if (!offscreen) return 0;
    if (which==7 && index<popup.items.size()) {
        const auto &row=popup.items[index];
        return enabled==1 && row.enabled && row.tag==tag && row.title==wide(title,n);
    }
    if (status_enabled && which==2 && index<ARRAYSIZE(status_actions))
        return status_actions[index].tag==tag && wide(title,n)==status_actions[index].label;
    if (status_enabled && which==3 && index<3 && tag==8)
        return preferences[8]==index && wide(title,n)==label(mode_labels[index+1]);
    if (which==4 && index<3 && tag==0)
        return preferences[0]==index && wide(title,n)==themes[index];
    if (which!=0 || recent_section<0 || index>=menus[recent_section].items.size()) return 0;
    const auto &item=menus[recent_section].items[index];
    return item.enabled==bool(enabled) && item.title==wide(title,n) &&
           (!enabled || (tag==0 && item.tag==firstRecent+int(index) && index<recent.size()));
}
void sm_popup() {
    building = -2;
    popup.items.clear();
}
u32 sm_context_item(int tag) {
    for (auto &item : popup.items)
        if (item.tag == tag)
            return item.enabled;
    return 0;
}
void sm_popup_show(u64 host, float x, float y) {
    auto s=surface(host);
    if (!s || !s->hwnd || offscreen) return;
    HMENU menu=CreatePopupMenu();
    for (auto &item:popup.items) {
        UINT flags=item.title.empty()?MF_SEPARATOR:MF_STRING;
        if (!item.enabled || item.tag<=0) flags|=MF_GRAYED;
        AppendMenuW(menu,flags,item.tag,item.title.c_str());
    }
    POINT point{LONG(x*s->scale),LONG(y*s->scale)};
    ClientToScreen(s->hwnd,&point);
    int selected=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTBUTTON,point.x,point.y,0,s->hwnd,nullptr);
    DestroyMenu(menu);
    if (selected>0) post(1,selected,host);
}
void sm_preferences(u32 open, const u32 *values, size_t count, const u32 *, size_t, const u8 *issue, size_t length,
                    const u8 *names, size_t n, const u8 *, size_t, u32 section, u32 motion) {
    set_settings_issue(issue,length);
    std::copy_n(values,std::min<size_t>(count,30),preferences);
    std::istringstream fonts(n?string((const char *)names,n):string());
    for (auto &name:font_names) { name.clear(); std::getline(fonts,name); }
    auto s=surface(active);
    for (auto &entry:windows) {
        auto &other=entry.second;
        if (&other!=s && other.hwnd && other.settings) InvalidateRect(other.hwnd,nullptr,FALSE);
    }
    if (!s || !s->hwnd) return;
    s->sheet.motion=sm_reduce_motion()?0:motion;
    if (open) {
        s->settings=true;
        s->sheet.cursor=0;
        s->sheet.section=section<4?section:0;
        s->sheet.previous=0;
    }
    if (s->settings) InvalidateRect(s->hwnd,nullptr,FALSE);
}
void sm_toolbar(u64 host,u32 mode,u32 writable,u32 ready) {
    if (auto s=surface(host)) {
        s->mode=mode;
        s->writable=writable;
        s->toolbar=ready&15;
        s->accent=ready>>8;
    }
}
}

static string find_text;
extern "C" u32 sm_find_write(const u8 *data, size_t n) {
    if (!n || n > 3 * 65536)
        return 0;
    auto value = wide(data, n);
    if (value.empty() || value.size() > 65536)
        return 0;
    find_text.assign((const char *)data, n);
    return 1;
}
extern "C" u64 sm_find_read(u8 *out, size_t cap) { return copy_bytes(find_text, out, cap); }
extern "C" void sm_probe_pin(u64 host, int index, const u8 *data, size_t n) {
    auto file = wide(data, n);
    HANDLE h = local(file) ? CreateFileW(file.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                                         FILE_FLAG_OPEN_REPARSE_POINT, nullptr) : INVALID_HANDLE_VALUE;
    BY_HANDLE_FILE_INFORMATION a;
    bool ok = h != INVALID_HANDLE_VALUE && GetFileType(h) == FILE_TYPE_DISK && GetFileInformationByHandle(h, &a) &&
              !(a.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) &&
              !a.nFileSizeHigh && a.nFileSizeLow <= 64 * 1024 * 1024;
    if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
    post(16, index, host, ok ? string((const char *)data, n) : "");
}

#include "../shared/update.h"
