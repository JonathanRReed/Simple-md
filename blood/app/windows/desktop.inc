// Windows sends physical coordinates. The desk expects points in sixteenths.
#include <windowsx.h>
#include <cwctype>
struct Item {
    int tag, key;
    u32 mods;
    wstring title;
    bool enabled, checked;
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
static bool trace, timing;
static u32 preferences[24];

static void post(u32 kind, int tag, u64 id, string text = {}) {
    std::lock_guard<std::recursive_mutex> guard(orders_lock);
    if (trace)
        fprintf(stderr, "order %u %d %llu\n", kind, tag, id);
    orders.push_back({{kind, tag, id, text.size()}, std::move(text)});
    SetEvent(bell);
}
#include <shlwapi.h>
#include "shell.inc"
static void command(u64 host, int tag) {
    if (tag>=firstRecent && size_t(tag-firstRecent)<recent.size()) post(2,0,host,recent[tag-firstRecent]);
    else if (tag>0) post(1,tag,host);
}
static void update_menu(Surface &s) {
    if (!s.hwnd)
        return;
    HMENU bar = CreateMenu();
    for (auto &section : menus) {
        HMENU popup = CreatePopupMenu();
        for (auto &item : section.items) {
            UINT flags = item.title.empty() ? MF_SEPARATOR : MF_STRING;
            if (!item.enabled || item.tag <= 0)
                flags |= MF_GRAYED;
            if (item.checked)
                flags |= MF_CHECKED;
            AppendMenuW(popup, flags, item.tag, item.title.c_str());
        }
        AppendMenuW(bar, MF_POPUP, (UINT_PTR)popup, section.label.c_str());
    }
    HMENU old = GetMenu(s.hwnd);
    SetMenu(s.hwnd, bar);
    if (old)
        DestroyMenu(old);
}
static const wchar_t *themes[] = {L"System", L"Light", L"Dark"};
static void settings(Surface &s) {
    HMENU menu = CreatePopupMenu();
    for (int i = 0; i < 3; i++)
        AppendMenuW(menu, preferences[0] == u32(i) ? MF_CHECKED : 0, 1 + i, themes[i]);
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(menu, 0, 4, L"Smaller reading text");
    AppendMenuW(menu, 0, 5, L"Larger reading text");
    AppendMenuW(menu, preferences[6] ? MF_CHECKED : 0, 6, L"Line numbers");
    POINT pt{16, 16};
    ClientToScreen(s.hwnd, &pt);
    int choice = TrackPopupMenu(menu, TPM_RETURNCMD, pt.x, pt.y, 0, s.hwnd, nullptr);
    DestroyMenu(menu);
    if (choice && choice <= 3)
        post(9, 0, choice - 1);
    if (choice == 4 || choice == 5)
        post(9, 4, std::clamp(int(preferences[4]) + (choice == 4 ? -1 : 1), 0, 30));
    if (choice == 6)
        post(9, 6, !preferences[6]);
}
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
static int tab_width(Surface &s) {
    return std::clamp(int(s.w / std::max<size_t>(s.tabs.size(), 1)), int(90 * s.scale), int(210 * s.scale));
}
static void paint(Surface &s, HDC dc) {
    if (s.pixels.size() != 4ULL * s.w * s.h)
        return;
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), s.w, -s.h, 1, 32, BI_RGB};
    int rows = SetDIBitsToDevice(dc, 0, 0, s.w, s.h, 0, 0, 0, s.h, s.pixels.data(), &info, DIB_RGB_COLORS);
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
    if (s.tabs.size() < 2 || s.zen || s.sidebar)
        return;
    int w = tab_width(s), x = 0;
    HFONT font = CreateFontW(int(-14 * s.scale), 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, 0, 0, 0, 0,
                             L"Segoe UI");
    auto old = SelectObject(dc, font);
    SetBkMode(dc, TRANSPARENT);
    for (auto &tab : s.tabs) {
        RECT r{x, 0, x + w - 1, LONG(32 * s.scale)};
        FillRect(dc, &r, GetSysColorBrush(tab.first == s.selected ? COLOR_WINDOW : COLOR_BTNFACE));
        r.left += int(10 * s.scale);
        DrawTextW(dc, tab.second.c_str(), -1, &r, DT_SINGLELINE | DT_VCENTER | DT_END_ELLIPSIS | DT_NOPREFIX);
        x += w;
    }
    SelectObject(dc, old);
    DeleteObject(font);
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
    case WM_THEMECHANGED:
        post(3, 0, host);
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
        if ((m & 1) && GetKeyState(VK_RMENU) >= 0) {
            if (!key)
                key = towlower(MapVirtualKeyW(wp, MAPVK_VK_TO_CHAR) & 0xffff);
            if (key == 's') {
                command(host, 52);
                return 0;
            }
            if (key == 9)
                m = (m & 2) | 8;
            for (auto &section : menus)
                for (auto &item : section.items)
                    if (item.enabled && key && key == item.key && u32(m) == (item.mods & 15)) {
                        command(host, item.tag);
                        return 0;
                    }
        }
        if (key) {
            event(s, 7, m, key);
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
        event(s, 8, mods() & 2, 0, ch);
        return 0;
    }
    case WM_RBUTTONDOWN:
        event(s,4,1<<16,point(GET_X_LPARAM(lp)),point(GET_Y_LPARAM(lp)));
        return 0;
    case WM_LBUTTONDOWN:
    case WM_LBUTTONDBLCLK:
    case WM_LBUTTONUP:
    case WM_MOUSEMOVE: {
        int x = GET_X_LPARAM(lp), y = GET_Y_LPARAM(lp);
        bool down = msg == WM_LBUTTONDOWN || msg == WM_LBUTTONDBLCLK;
        if (down && !s.sidebar && !s.zen && s.tabs.size() > 1 && y < 32 * s.scale && x >= 0) {
            size_t i = x / tab_width(s);
            if (i < s.tabs.size())
                post(10, s.tabs[i].first, host);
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
        event(s, 6, mods(), horizontal ? d : 0, horizontal ? 0 : d);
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
    s.hwnd = CreateWindowW(cls.lpszClassName, L"SimpleMD Blood | Can't save yet", WS_OVERLAPPEDWINDOW,
                           CW_USEDEFAULT, CW_USEDEFAULT, r.right - r.left, r.bottom - r.top, nullptr, nullptr,
                           cls.hInstance, (void *)host);
    if (!s.hwnd)
        return false;
    DragAcceptFiles(s.hwnd, TRUE);
    update_menu(s);
    if (s.visible)
        ShowWindow(s.hwnd, SW_SHOW);
    return true;
}
