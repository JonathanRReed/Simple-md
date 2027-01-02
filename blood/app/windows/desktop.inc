// Windows sends physical coordinates. The desk expects points in sixteenths.
#include <windowsx.h>
#include <cwctype>
struct Item {
    int tag, key;
    u32 mods;
    wstring title;
    bool enabled, checked, hidden = false;
};
struct Menu {
    wstring label;
    vector<Item> items;
};
static vector<Menu> menus;
static Menu popup;
static int recent_section=-1;
static vector<string> recent;
constexpr int firstRecent=31000;
static int building = -1;
static bool offscreen;
static HANDLE bell = CreateEventW(nullptr, FALSE, FALSE, nullptr);
static void hand_over() {
    handed = true;
    SetEvent(bell);
}
static bool trace, timing;
static u32 preferences[30];
static string font_names[3];

static void post(u32 kind, int tag, u64 id, string text = {}) {
    std::lock_guard<std::recursive_mutex> guard(orders_lock);
    if (trace)
        fprintf(stderr, "order %u %d %llu\n", kind, tag, id);
    orders.push_back({{kind, tag, id, text.size()}, std::move(text)});
    SetEvent(bell);
}
#include <shlwapi.h>
#include "shell.inc"
#include "line.inc"
static void command(u64 host, int tag) {
    if (tag>=firstRecent && size_t(tag-firstRecent)<recent.size()) post(2,0,host,recent[tag-firstRecent]);
    else if (tag>0) post(1,tag,host);
}
static const wchar_t *menu_title(const wstring &name) {
    if (name==L"Open Recent") return L"Recent";
    return name.c_str();
}
static wstring menu_label(const Item &item) {
    if (item.tag==15) return item.title+L"\tF3";
    if (item.key<32 || item.key>=127 || (item.mods&9)==9 || !(item.mods&9)) return item.title;
    auto title=item.title+L"\tCtrl+";
    if (item.mods&4) title+=L"Alt+";
    if (item.mods&2) title+=L"Shift+";
    return title+wchar_t(towupper(item.key));
}
static HMENU section_menu(const Menu &section) {
    HMENU popup = CreatePopupMenu();
    bool hasItem = false, gap = false;
    for (const auto &item : section.items) {
        if (item.hidden || shortcut_only(item.tag,item.mods,item.key)) continue;
        if (item.title.empty()) { gap = hasItem; continue; }
        if (gap) AppendMenuW(popup, MF_SEPARATOR, 0, nullptr);
        gap = false;
        hasItem = true;
        UINT flags = MF_STRING;
        if (!item.enabled || item.tag <= 0) flags |= MF_GRAYED;
        if (item.checked) flags |= MF_CHECKED;
        AppendMenuW(popup, flags, item.tag, menu_label(item).c_str());
    }
    return popup;
}
static void update_menu(Surface &s) {
    if (!s.hwnd)
        return;
    HMENU bar = CreateMenu();
    for (auto &section : menus) {
        HMENU popup = section_menu(section);
        AppendMenuW(bar, MF_POPUP, (UINT_PTR)popup, menu_title(section.label));
    }
    HMENU old = GetMenu(s.hwnd);
    SetMenu(s.hwnd, bar);
    if (old)
        DestroyMenu(old);
}
static const wchar_t *themes[] = {L"System", L"Light", L"Dark"};
extern "C" {
static void request_default() { post(23, 1, 0); }
#include "../shared/default.inc"
}
#include "controls.inc"
#include "find.inc"
static void event(Surface &s, u32 kind, u32 mods = 0, int a = 0, int b = 0) {
    HostEvent e{kind, mods, a, b, blood_ui_now_ns()};
    if (timing && (kind == 6 || kind == 8)) {
        s.input = e.t_ns;
        s.kind = kind;
    }
    if (kind == 3 && !s.events.empty() && s.events.back().kind == 3)
        s.events.back() = e;
    else
        s.events.push_back(e);
    handed = true;
}
#include "access.inc"
#include "tsf.inc"
static int keycode(int key) {
    switch (key) {
    case VK_LEFT:
        return UI_KEY_LEFT;
    case VK_RIGHT:
        return UI_KEY_RIGHT;
    case VK_DOWN:
        return UI_KEY_DOWN;
    case VK_UP:
        return UI_KEY_UP;
    case VK_HOME:
        return 0xf729;
    case VK_END:
        return 0xf72b;
    case VK_PRIOR:
        return 0xf72c;
    case VK_NEXT:
        return 0xf72d;
    case VK_DELETE:
        return 0xf728;
    case VK_ESCAPE:
    case VK_TAB:
    case VK_RETURN:
        return key;
    case VK_BACK:
        return 127;
    }
    if (key >= VK_F1 && key <= VK_F12)
        return 0xf704 + key - VK_F1;
    return 0;
}
static int mods() {
    return (GetKeyState(VK_CONTROL) < 0 ? 1 : 0) | (GetKeyState(VK_SHIFT) < 0 ? 2 : 0) |
           (GetKeyState(VK_MENU) < 0 ? 4 : 0);
}
// While the app is busy, Windows can put repeats of a held key in one message.
static int presses(LPARAM lp) { return std::max(1, int(LOWORD(lp))); }
static void paint(Surface &s, HDC dc) {
    // A menu or resize can change the client dimensions between submission
    // and WM_PAINT. Keep the completed frame visible until its replacement.
    if (s.pixels.empty()) return;
    int width=s.pixels.width,height=s.pixels.height;
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), width, -height, 1, 32, BI_RGB};
    auto page = [&](HDC to) {
        return SetDIBitsToDevice(to, 0, 0, width, height, 0, 0, 0, height, s.pixels.data(), &info, DIB_RGB_COLORS);
    };
    // The toolbar, Find and settings lie over the page. Join them out of sight, or every repaint
    // shows the bare page for a moment.
    int points = (s.zen ? 0 : 32) + (s.find.open ? 64 : 0);
    if (s.tip) points+=28;
    int cover = s.settings ? std::max(height, s.h) : int(points * s.scale), rows = 0;
    int saved = SaveDC(dc);
    if (cover) {
        int across = std::max(width, s.w);
        HDC joined = CreateCompatibleDC(dc);
        HBITMAP bitmap = CreateCompatibleBitmap(dc, across, cover);
        auto before = SelectObject(joined, bitmap);
        rows = page(joined);
        {
            Canvas canvas(s, joined);
            if (!s.zen) toolbar(s,0,&canvas,0);
            if (s.find.open) search_bar(s,0,&canvas,0,0);
            if (s.tip && !s.zen) {
                int left=s.tip==97?int(s.w/s.scale)-84:4;
                int width=s.tip==97?80:150;
                panel_box(&canvas,left,32,width,26,4,s.ink);
                canvas.text(left,32,width,26,s.tip==97?L"Settings":L"Files in This Folder",canvas.back,true);
            }
            if (s.settings) settings(s,0,&canvas,0,0);
        }
        BitBlt(dc, 0, 0, across, cover, joined, 0, 0, SRCCOPY);
        SelectObject(joined, before);
        DeleteObject(bitmap);
        DeleteDC(joined);
        ExcludeClipRect(dc, 0, 0, across, cover);
    }
    if (cover < height) rows = page(dc);
    RestoreDC(dc, saved);
    if (timing && rows == s.h && s.submitted) {
        if (!s.painted) fprintf(stderr, "first frame\n");
        if (s.input && s.submitted >= s.input) {
            fprintf(stderr, "%s %llu\n", s.kind == 6 ? "wheel" : "typing", blood_ui_now_ns()-s.input);
            s.input = 0;
        }
        s.painted = true;
        fflush(stderr);
    }
    if (trace && rows == s.h) {
        u64 hash = 0;
        for (size_t i = 0; i < s.pixels.size(); i += 4)
            hash = hash * 31 + s.pixels[i];
        fprintf(stderr, "paint %d %d %.2f %llu\n", s.w, s.h, s.scale, hash);
    }
}
static LRESULT CALLBACK procedure(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_NCCREATE)
        SetWindowLongPtrW(hwnd, GWLP_USERDATA, (LONG_PTR)((CREATESTRUCTW *)lp)->lpCreateParams);
    u64 host = GetWindowLongPtrW(hwnd, GWLP_USERDATA);
    auto ptr = surface(host);
    if (!ptr)
        return DefWindowProcW(hwnd, msg, wp, lp);
    auto &s = *ptr;
    auto point = [&](int x) { return int(x * 16 / s.scale); };
    switch (msg) {
    case WM_GETOBJECT:
        if (LONG(lp) == -25) return accessible(s, host, wp, lp);
        break;
    case WM_IME_STARTCOMPOSITION:
        if (s.polling) position_editor(s,host);
        break;
    case WM_IME_COMPOSITION:
        if (services.store && services.store->host==host && services.store->marked) return 0;
        if (composition(hwnd, host, lp)) return 0;
        break;
    case WM_IME_ENDCOMPOSITION:
        if (editor_op(host, 8, 0, 0, nullptr, 0, nullptr) != INT64_MAX)
            editor_op(host, 3, INT64_MAX, 0, nullptr, 0, nullptr);
        break;
    case WM_DROPFILES:
        dropped((HDROP)wp, host);
        return 0;
    case WM_SETTINGCHANGE:
        reduced=-1;
        [[fallthrough]];
    case WM_THEMECHANGED:
        post(3, 0, host);
        break;
    case WM_TIMER:
        if (wp==902) {
            if (!s.settings || !s.sheet.previous) KillTimer(hwnd,902);
            InvalidateRect(hwnd,nullptr,FALSE);
            return 0;
        }
        break;
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        paint(s, dc);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_ERASEBKGND:
        return 1;
    case WM_SIZE:
        if (wp != SIZE_MINIMIZED && LOWORD(lp) && HIWORD(lp) && u64(LOWORD(lp)) * HIWORD(lp) <= 64000000) {
            s.w = LOWORD(lp);
            s.h = HIWORD(lp);
            event(s, 2, 0, point(s.w), point(s.h));
        }
        return 0;
    case WM_DPICHANGED: {
        s.scale = HIWORD(wp) / 96.f;
        auto r = (RECT *)lp;
        SetWindowPos(hwnd, nullptr, r->left, r->top, r->right - r->left, r->bottom - r->top,
                     SWP_NOZORDER | SWP_NOACTIVATE);
        return 0;
    }
    case WM_GETMINMAXINFO:
        ((MINMAXINFO *)lp)->ptMinTrackSize = {LONG(s.minw * s.scale), LONG(s.minh * s.scale)};
        return 0;
    case WM_SETFOCUS:
        active = host;
        event(s, UI_EV_FOCUS);
        return 0;
    case WM_KILLFOCUS:
        s.blurred_at=GetTickCount64();
        event(s, UI_EV_BLUR);
        return 0;
    case WM_CLOSE:
        command(host, 7);
        return 0;
    case WM_COMMAND:
        command(host, LOWORD(wp));
        return 0;
    case WM_KEYDOWN:
    case WM_SYSKEYDOWN: {
        int m = mods(), key = keycode(wp);
        if (s.settings) {
            settings_key(s,host,wp,m);
            InvalidateRect(hwnd,nullptr,FALSE);
            return 0;
        }
        if (wp==VK_F3 && !m) {
            command(host,s.find.open?80:15);
            return 0;
        }
        if (s.find.open && find_key(s,host,wp,m)) return 0;
        if ((m & 1) && GetKeyState(VK_RMENU) >= 0) {
            if (!key)
                key = towlower(MapVirtualKeyW(wp, MAPVK_VK_TO_CHAR) & 0xffff);
            if (key == 'w' && m == 1) {
                command(host,101);
                return 0;
            }
            if (key == 's' && m == 1) {
                command(host, 52);
                return 0;
            }
            if (key == 9)
                m = (m & 2) | 8;
            for (auto &section : menus)
                for (auto &item : section.items)
                    if (key && key == item.key && u32(m) == (item.mods & 15)) {
                        if (item.hidden) return 0;
                        if (!item.enabled) continue;
                        command(host, item.tag);
                        return 0;
                    }
        }
        // The shared editor uses Command+Up/Down for document edges.
        if ((m & 1) && editor_document(host)) {
            if (key == UI_KEY_HOME) key = UI_KEY_UP;
            if (key == UI_KEY_END) key = UI_KEY_DOWN;
        }
        if (key) {
            for (int i = 0; i < presses(lp); i++) event(s, 7, m, key);
            return 0;
        }
        break;
    }
    case WM_CHAR: {
        u32 ch = wp;
        if (ch < 32 || ch == 127)
            return 0;
        if (IS_HIGH_SURROGATE(ch)) {
            s.high = ch;
            return 0;
        }
        if (IS_LOW_SURROGATE(ch)) {
            if (!s.high)
                return 0;
            ch = 0x10000 + ((s.high - 0xd800) << 10) + (ch - 0xdc00);
        }
        s.high = 0;
        if (s.settings) return 0;
        for (int i = 0; i < presses(lp); i++) {
            if (s.find.open) find_character(s,host,ch);
            else event(s, 8, mods() & 2, 0, ch);
        }
        return 0;
    }
    case WM_MOUSELEAVE:
        if (s.tip) { s.tip=0; InvalidateRect(hwnd,nullptr,FALSE); }
        break;
    case WM_RBUTTONDOWN:
        event(s,4,1<<16,point(GET_X_LPARAM(lp)),point(GET_Y_LPARAM(lp)));
        return 0;
    case WM_LBUTTONDOWN:
    case WM_LBUTTONDBLCLK:
    case WM_LBUTTONUP:
    case WM_MOUSEMOVE: {
        int x = GET_X_LPARAM(lp), y = GET_Y_LPARAM(lp);
        bool down = msg == WM_LBUTTONDOWN || msg == WM_LBUTTONDBLCLK;
        int px=int(x/s.scale),py=int(y/s.scale),top=s.zen?0:32;
        int tip=0;
        if (!s.settings && msg==WM_MOUSEMOVE && py>=0 && py<top) {
            auto l=strip(s);
            tip=px>=l.gear?97:px<l.left?37:0;
        }
        if (s.tip!=tip) {
            s.tip=tip;
            TRACKMOUSEEVENT leave{sizeof(TRACKMOUSEEVENT),TME_LEAVE,hwnd,0};
            TrackMouseEvent(&leave);
            InvalidateRect(hwnd,nullptr,FALSE);
        }
        if (s.settings || (down && py<top+(s.find.open?64:0))) {
            if (down) {
                SetFocus(hwnd);
                if (s.settings) settings(s,host,nullptr,px,py);
                else if (py<top) toolbar(s,host,nullptr,px);
                else search_bar(s,host,nullptr,px,py);
                InvalidateRect(hwnd,nullptr,FALSE);
            }
            return 0;
        }
        if (down)
            SetCapture(hwnd);
        if (msg == WM_LBUTTONUP)
            ReleaseCapture();
        int m = mods() | (down ? (msg == WM_LBUTTONDBLCLK ? 2 : 1) << 18 : 0);
        event(s, down ? 4 : msg == WM_LBUTTONUP ? 5 : 3, m, point(x), point(y));
        return 0;
    }
    case WM_MOUSEWHEEL:
    case WM_MOUSEHWHEEL: {
        POINT pt{GET_X_LPARAM(lp), GET_Y_LPARAM(lp)};
        ScreenToClient(hwnd, &pt);
        event(s, 3, mods(), point(pt.x), point(pt.y));
        int d = GET_WHEEL_DELTA_WPARAM(wp) * 88 * 16 / WHEEL_DELTA;
        bool horizontal = msg == WM_MOUSEHWHEEL || (mods() & 2);
        UINT lines = 0;
        bool pages = !horizontal && SystemParametersInfoW(SPI_GETWHEELSCROLLLINES, 0, &lines, 0)
                     && lines == WHEEL_PAGESCROLL;
        event(s, 6, mods() | (pages ? 0x00800000 : 0), horizontal ? d : 0, horizontal ? 0 : d);
        return 0;
    }
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}
static bool create_window(Surface &s, u64 host) {
    WNDCLASSW cls{};
    cls.lpfnWndProc = procedure;
    cls.style = CS_DBLCLKS;
    cls.hInstance = GetModuleHandleW(nullptr);
    cls.hIcon = LoadIconW(cls.hInstance, MAKEINTRESOURCEW(101));
    cls.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    cls.lpszClassName = L"SimpleMDBlood";
    if (!RegisterClassW(&cls) && GetLastError() != ERROR_CLASS_ALREADY_EXISTS)
        return false;
    RECT r{0, 0, s.w, s.h};
    AdjustWindowRectEx(&r, WS_OVERLAPPEDWINDOW, TRUE, 0);
    s.hwnd = CreateWindowW(cls.lpszClassName, L"SimpleMD", WS_OVERLAPPEDWINDOW,
                           CW_USEDEFAULT, CW_USEDEFAULT, r.right - r.left, r.bottom - r.top, nullptr, nullptr,
                           cls.hInstance, (void *)host);
    if (!s.hwnd)
        return false;
    DragAcceptFiles(s.hwnd, TRUE);
    update_menu(s);
    return true;
}
