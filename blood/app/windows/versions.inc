// The two versions of a note next to each other. The dialog manager gives Tab, Enter and Escape.
#include <richedit.h>
#include "../shared/versions.h"

struct Versions {
    const u64 *pairs;
    size_t count, index = 0;
    u32 flags;
    u32 back = 0xf8f6f0, ink = 0x272726;
    float scale = 1;
    int width = 800;
    HWND owner = nullptr, text[2]{};
    long first[2]{};
    // The display line where each difference starts and ends, for both sides.
    vector<double> places[2];
    HFONT font = nullptr, mono = nullptr;
    ~Versions() { DeleteObject(font); DeleteObject(mono); }
};

static DWORD CALLBACK version_bytes(DWORD_PTR cookie, LPBYTE out, LONG cap, LONG *took) {
    auto &rest = *reinterpret_cast<std::pair<const wchar_t *, size_t> *>(cookie);
    size_t n = std::min(rest.second, size_t(cap) / 2);
    memcpy(out, rest.first, n * 2);
    rest.first += n;
    rest.second -= n;
    *took = LONG(n * 2);
    return 0;
}

// The first line of the last page. Emoji and other scripts make a line taller, so measure from the end.
static long version_end(Versions &v, int side) {
    HWND view = v.text[side];
    RECT box{};
    SendMessageW(view, EM_GETRECT, 0, (LPARAM)&box);
    TEXTMETRICW metric{};
    HDC dc = GetDC(view);
    auto old = SelectObject(dc, v.mono);
    GetTextMetricsW(dc, &metric);
    SelectObject(dc, old);
    ReleaseDC(view, dc);
    auto y = [&](long line) {
        POINTL at{};
        SendMessageW(view, EM_POSFROMCHAR, (WPARAM)&at, SendMessageW(view, EM_LINEINDEX, line, 0));
        return at.y;
    };
    long top = std::max<long>(0, (long)SendMessageW(view, EM_GETLINECOUNT, 0, 0) - 1);
    long highest = y(top) + metric.tmHeight + metric.tmExternalLeading - (box.bottom - box.top);
    while (top > 0 && y(top - 1) >= highest) top--;
    return top;
}
static void version_move(Versions &v, int side, double line) {
    long to = std::max<long>(0, std::min<long>(version_end(v, side), long(line + .5)));
    SendMessageW(v.text[side], EM_LINESCROLL, 0, to - (long)SendMessageW(v.text[side], EM_GETFIRSTVISIBLELINE, 0, 0));
    v.first[side] = (long)SendMessageW(v.text[side], EM_GETFIRSTVISIBLELINE, 0, 0);
}
// The wheel, the bar, the keys and assistive tools all move a side without one common message.
static void version_follow(Versions &v) {
    for (int side = 0; side < 2; side++) {
        long now = (long)SendMessageW(v.text[side], EM_GETFIRSTVISIBLELINE, 0, 0);
        if (now == v.first[side]) continue;
        v.first[side] = now;
        version_move(v, !side, versions_follow(now, v.places[side].data(), v.places[!side].data(), v.count * 2,
                                               version_end(v, side), version_end(v, !side)));
        return;
    }
}
static void version_jump(HWND dialog, Versions &v, int by) {
    if (!v.count) return;
    v.index = (v.index + v.count + size_t(by)) % v.count;
    auto words = L"Difference " + std::to_wstring(v.index + 1) + L" of " + std::to_wstring(v.count);
    SetDlgItemTextW(dialog, 115, words.c_str());
    for (int side = 0; side < 2; side++) {
        CHARRANGE at{LONG(v.pairs[v.index * 4 + side * 2]), LONG(v.pairs[v.index * 4 + side * 2])};
        SendMessageW(v.text[side], EM_EXSETSEL, 0, (LPARAM)&at);
        version_move(v, side, v.places[side][v.index * 2] - 2);
    }
}
static void version_text(Versions &v, int side, const wstring &text) {
    HWND view = v.text[side];
    bool contrast = sm_increase_contrast();
    auto rgb = [](u32 c) { return RGB(c >> 16, c >> 8, c); };
    SendMessageW(view, WM_SETREDRAW, FALSE, 0);
    SendMessageW(view, WM_SETFONT, (WPARAM)v.mono, FALSE);
    SendMessageW(view, EM_EXLIMITTEXT, 0, 0x7ffffffe);
    if (!contrast) SendMessageW(view, EM_SETBKGNDCOLOR, 0, rgb(v.back));
    // A stream of plain text. Setting the text would read a note that starts with {\rtf as commands.
    std::pair<const wchar_t *, size_t> rest{text.data(), text.size()};
    EDITSTREAM stream{(DWORD_PTR)&rest, 0, version_bytes};
    SendMessageW(view, EM_STREAMIN, SF_TEXT | SF_UNICODE, (LPARAM)&stream);
    CHARFORMAT2W form{};
    form.cbSize = sizeof form;
    form.dwMask = CFM_COLOR;
    form.crTextColor = rgb(v.ink);
    if (!contrast) SendMessageW(view, EM_SETCHARFORMAT, SCF_ALL, (LPARAM)&form);
    form.dwMask = contrast ? CFM_UNDERLINE | CFM_UNDERLINETYPE : CFM_COLOR | CFM_BACKCOLOR;
    form.dwEffects = contrast ? CFE_UNDERLINE : 0;
    form.bUnderlineType = CFU_UNDERLINEDOUBLE;
    form.crTextColor = 0;
    form.crBackColor = RGB(0xf5, 0xe3, 0xa1);
    v.places[side].clear();
    for (size_t i = 0; i < v.count; i++) {
        CHARRANGE range{LONG(v.pairs[i * 4 + side * 2]), LONG(v.pairs[i * 4 + side * 2 + 1])};
        SendMessageW(view, EM_EXSETSEL, 0, (LPARAM)&range);
        if (range.cpMax > range.cpMin) SendMessageW(view, EM_SETCHARFORMAT, SCF_SELECTION, (LPARAM)&form);
        v.places[side].push_back((double)SendMessageW(view, EM_EXLINEFROMCHAR, 0, range.cpMin));
        v.places[side].push_back((double)SendMessageW(view, EM_EXLINEFROMCHAR, 0, range.cpMax));
    }
    CHARRANGE start{0, 0};
    SendMessageW(view, EM_EXSETSEL, 0, (LPARAM)&start);
    SendMessageW(view, WM_SETREDRAW, TRUE, 0);
    InvalidateRect(view, nullptr, TRUE);
}
struct VersionTexts { Versions *v; const wstring *mine, *disk; };

static INT_PTR CALLBACK versions_proc(HWND dialog, UINT msg, WPARAM wp, LPARAM lp) {
    auto v = reinterpret_cast<Versions *>(GetWindowLongPtrW(dialog, DWLP_USER));
    if (msg == WM_INITDIALOG) {
        auto &given = *reinterpret_cast<VersionTexts *>(lp);
        v = given.v;
        SetWindowLongPtrW(dialog, DWLP_USER, (LONG_PTR)v);
        title_theme(dialog, (v->back & 255) < 140);
        auto px = [&](int n) { return int(n * v->scale + .5f); };
        v->font = CreateFontW(-px(14), 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, 0, 0, 0, 0, L"Segoe UI");
        v->mono = CreateFontW(-px(13), 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, 0, 0, 0, FIXED_PITCH, L"Consolas");
        auto place = [&](int id, int x, int y, int w, int h) {
            HWND child = GetDlgItem(dialog, id);
            SendMessageW(child, WM_SETFONT, (WPARAM)v->font, FALSE);
            MoveWindow(child, px(x), px(y), px(w), px(h), FALSE);
        };
        bool narrow = v->width <= 600;
        int w = narrow ? 480 : std::min(780, v->width - 20), inner = w - 32;
        int column = narrow ? inner : (inner - 12) / 2, tall = narrow ? 124 : 280, y = 14;
        SetDlgItemTextW(dialog, 110, wide((const u8 *)versions_title(v->flags), strlen(versions_title(v->flags))).c_str());
        place(110, 16, y, inner, 20);
        y += 30;
        place(111, 16, y, column, 20);
        place(112, 16, y + 20, column, tall);
        if (narrow) y += tall + 28;
        place(113, narrow ? 16 : 28 + column, y, column, 20);
        place(114, narrow ? 16 : 28 + column, y + 20, column, tall);
        y += tall + 30;
        place(115, 16, y + 5, 170, 20);
        place(116, 192, y, 84, 28);
        place(117, 284, y, 84, 28);
        for (int id = 116; id < 118; id++) ShowWindow(GetDlgItem(dialog, id), v->count > 1 ? SW_SHOW : SW_HIDE);
        y += 40;
        int x = w - 16;
        const int buttons[][2] = {{60, 128}, {61, 122}, {IDCANCEL, 74}, {53, 84}};
        ShowWindow(GetDlgItem(dialog, 60), v->flags & VERSIONS_KEEP ? SW_SHOW : SW_HIDE);
        for (auto &b : buttons) {
            if (b[0] == 60 && !(v->flags & VERSIONS_KEEP)) continue;
            place(b[0], x -= b[1], y, b[1], 30);
            x -= 8;
        }
        v->text[0] = GetDlgItem(dialog, 112);
        v->text[1] = GetDlgItem(dialog, 114);
        version_text(*v, 0, *given.mine);
        version_text(*v, 1, *given.disk);
        version_jump(dialog, *v, 0);
        SetTimer(dialog, 1, 30, nullptr);
        RECT r, client, parent{};
        GetWindowRect(dialog, &r);
        GetClientRect(dialog, &client);
        if (!v->owner || !GetWindowRect(v->owner, &parent)) SystemParametersInfoW(SPI_GETWORKAREA, 0, &parent, 0);
        int cx = px(w) + r.right - r.left - client.right, cy = px(y + 44) + r.bottom - r.top - client.bottom;
        SetWindowPos(dialog, nullptr, (parent.left + parent.right - cx) / 2, (parent.top + parent.bottom - cy) / 2, cx, cy,
                     SWP_NOZORDER);
        SendMessageW(dialog, DM_REPOSITION, 0, 0);
        SetFocus(GetDlgItem(dialog, 53));
        return FALSE;
    }
    if (!v) return FALSE;
    if (msg == WM_TIMER) {
        version_follow(*v);
        return TRUE;
    }
    if (msg == WM_COMMAND) {
        int id = LOWORD(wp);
        if (id == 116 || id == 117) version_jump(dialog, *v, id == 116 ? -1 : 1);
        else if (id == IDCANCEL || id == 53 || id == 61 || (id == 60 && v->flags & VERSIONS_KEEP)) {
            KillTimer(dialog, 1);
            EndDialog(dialog, id == IDCANCEL ? 0 : id);
        } else return FALSE;
        return TRUE;
    }
    if ((msg == WM_CTLCOLORDLG || msg == WM_CTLCOLORSTATIC) && !sm_increase_contrast()) {
        auto rgb = [](u32 c) { return RGB(c >> 16, c >> 8, c); };
        auto dc = HDC(wp);
        SetTextColor(dc, rgb(v->ink));
        SetBkColor(dc, rgb(v->back));
        SetDCBrushColor(dc, rgb(v->back));
        return (INT_PTR)GetStockObject(DC_BRUSH);
    }
    return FALSE;
}

extern "C" int32_t sm_compare(u64 host, const u8 *draft, size_t n, const u8 *file, size_t m,
                              const u64 *pairs, size_t count, u32 flags) {
    auto s = surface(host);
    static HMODULE rich = LoadLibraryW(L"msftedit.dll"); // Has the text control of the dialog.
    if (offscreen || !s || !s->hwnd || !rich) return 0;
    Versions v{pairs, count / 4};
    v.flags = flags;
    v.back = s->back;
    v.ink = s->ink;
    v.scale = s->scale;
    v.owner = s->hwnd;
    v.width = int(s->w / s->scale);
    auto mine = wide(draft, n), disk = wide(file, m);
    VersionTexts given{&v, &mine, &disk};
    auto answer = DialogBoxParamW(GetModuleHandleW(nullptr), MAKEINTRESOURCEW(105), s->hwnd, versions_proc, (LPARAM)&given);
    return answer > 0 ? int32_t(answer) : 0;
}
