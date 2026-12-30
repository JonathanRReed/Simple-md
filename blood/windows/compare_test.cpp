// The comparison dialog with no, one and many differences, wide and narrow.
#include "../app/windows/common.h"
#include <cassert>
#include <cstdio>
struct Surface { HWND hwnd = nullptr; int w = 800, h = 600; float scale = 1; u32 back = 0xf8f6f0, ink = 0x272726; };
static int offscreen = 0;
static u32 contrast = 0;
static Surface window;
static Surface *surface(u64) { return &window; }
extern "C" u32 sm_increase_contrast() { return contrast; }
static void title_theme(HWND, BOOL) {}
#include "../app/windows/versions.inc"
#include "../app/shared/versions_tests.h"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
static wstring words(HWND d, int id) {
    wchar_t text[200];
    GetDlgItemTextW(d, id, text, 200);
    return text;
}
static void settle(int ms = 80) {
    for (DWORD end = GetTickCount() + ms; GetTickCount() < end; Sleep(5)) {
        MSG m;
        while (PeekMessageW(&m, nullptr, 0, 0, PM_REMOVE)) DispatchMessageW(&m);
    }
}
static bool shown(HWND d, int id) { return GetWindowLongW(GetDlgItem(d, id), GWL_STYLE) & WS_VISIBLE; }
static RECT place_of(HWND d, int id) {
    RECT r;
    GetWindowRect(GetDlgItem(d, id), &r);
    MapWindowPoints(nullptr, d, (POINT *)&r, 2);
    return r;
}
static HWND open(Versions &v, const wstring &a, const wstring &b) {
    VersionTexts given{&v, &a, &b};
    HWND d = CreateDialogParamW(GetModuleHandleW(nullptr), MAKEINTRESOURCEW(105), nullptr, versions_proc, (LPARAM)&given);
    CHECK(d);
    ShowWindow(d, SW_SHOWNOACTIVATE);
    settle();
    return d;
}
static int press = 0;
static VOID CALLBACK choose(HWND, UINT, UINT_PTR id, DWORD) {
    HWND d = FindWindowW(nullptr, L"SimpleMD");
    if (!d) return;
    KillTimer(nullptr, id);
    PostMessageW(d, WM_COMMAND, press, 0);
}

int main() {
    check_versions();
    CHECK(LoadLibraryW(L"msftedit.dll"));
    // Ten changed lines, each after a moon that takes two UTF-16 units. The disk also has 60 lines more at line 110.
    wstring text[2];
    vector<u64> pairs;
    for (int line = 0; line < 400; line++) {
        u64 from[2] = {text[0].size(), text[1].size()};
        bool changed = line % 40 == 20;
        if (line == 110) for (int i = 0; i < 60; i++) text[1] += L"only here\n";
        else for (int side = 0; side < 2; side++) {
            wchar_t s[60];
            swprintf(s, 60, L"\xD83C\xDF19 line %03d %ls\n", line, changed ? side ? L"disk" : L"mine" : L"same");
            text[side] += s;
        }
        if (line == 110 || changed) pairs.insert(pairs.end(), {from[0], text[0].size(), from[1], text[1].size()});
    }
    size_t n = pairs.size() / 4;
    CHECK(n == 11);
    int widths[] = {600, 1000};
    float scales[] = {1, 1.5f};
    for (float scale : scales) for (int w = 0; w < 2; w++) {
        contrast = w && scale > 1;
        Versions v{pairs.data(), n};
        v.flags = w ? VERSIONS_KEEP : 0;
        v.width = widths[w];
        v.scale = scale;
        HWND d = open(v, text[0], text[1]);
        RECT client;
        GetClientRect(d, &client);
        CHECK(client.right <= widths[w] * scale);
        const int all[] = {110, 111, 112, 113, 114, 115, 116, 117, 53, IDCANCEL, 61, 60};
        for (int id : all) if (shown(d, id)) {
            RECT r = place_of(d, id);
            CHECK(r.left >= 0 && r.top >= 0 && r.right <= client.right && r.bottom <= client.bottom);
            for (int other : all) if (other > id && shown(d, other)) {
                RECT o = place_of(d, other), both;
                CHECK(!IntersectRect(&both, &r, &o));
            }
        }
        CHECK(shown(d, 60) == !!w);
        RECT one = place_of(d, 112), two = place_of(d, 114);
        CHECK(w ? one.top == two.top && one.right < two.left : one.left == two.left && one.bottom < two.top);
        for (int side = 0; side < 2; side++) {
            CHARRANGE range{LONG(pairs[side * 2]), LONG(pairs[side * 2 + 1])};
            SendMessageW(v.text[side], EM_EXSETSEL, 0, (LPARAM)&range);
            wchar_t got[64]{};
            SendMessageW(v.text[side], EM_GETSELTEXT, 0, (LPARAM)got);
            CHECK(wstring(got) == (side ? L"\xD83C\xDF19 line 020 disk\r" : L"\xD83C\xDF19 line 020 mine\r"));
            CHARFORMAT2W form{};
            form.cbSize = sizeof form;
            SendMessageW(v.text[side], EM_GETCHARFORMAT, SCF_SELECTION, (LPARAM)&form);
            if (contrast) CHECK(form.dwEffects & CFE_UNDERLINE);
            else CHECK(form.crBackColor == RGB(0xf5, 0xe3, 0xa1) && form.crTextColor == 0 && !(form.dwEffects & CFE_AUTOBACKCOLOR));
        }
        version_jump(d, v, 0); // Reading the marks above moved the text.
        for (size_t i = 0; i <= n; i++) {
            CHECK(words(d, 115) == L"Difference " + std::to_wstring(i % n + 1) + L" of 11");
            for (int side = 0; side < 2; side++) {
                RECT box;
                GetClientRect(v.text[side], &box);
                POINTL at{};
                SendMessageW(v.text[side], EM_POSFROMCHAR, (WPARAM)&at, LPARAM(pairs[i % n * 4 + side * 2]));
                CHECK(at.y >= 0 && at.y < box.bottom);
            }
            SendMessageW(d, WM_COMMAND, 117, 0);
            settle(40);
        }
        SendMessageW(d, WM_COMMAND, 116, 0);
        CHECK(words(d, 115) == L"Difference 1 of 11");
        settle();
        auto top = [&](int side) { return (long)SendMessageW(v.text[side], EM_GETFIRSTVISIBLELINE, 0, 0); };
        // Lines without a difference stay level from either side, also behind the 60 extra lines.
        for (int side = 0; side < 2; side++) for (size_t i = 0; i + 1 < n; i++) {
            SendMessageW(v.text[side], EM_LINESCROLL, 0, (long)v.places[side][i * 2 + 1] + 3 - top(side));
            settle();
            CHECK(labs(top(0) - (long)v.places[0][i * 2 + 1] - top(1) + (long)v.places[1][i * 2 + 1]) <= 1);
        }
        SendMessageW(v.text[0], EM_LINESCROLL, 0, version_end(v, 0) - top(0));
        settle();
        for (int side = 0; side < 2; side++) {
            RECT box;
            GetClientRect(v.text[side], &box);
            POINTL last{};
            SendMessageW(v.text[side], EM_POSFROMCHAR, (WPARAM)&last, LPARAM(text[side].size() - 2));
            CHECK(last.y >= 0 && last.y < box.bottom);
        }
        SendMessageW(v.text[1], EM_LINESCROLL, 0, -top(1));
        settle();
        CHECK(top(0) == 0 && top(1) == 0);
        DestroyWindow(d);
    }
    contrast = 0;
    // One difference has a count and nothing to step through. No difference has neither.
    u64 one[] = {4, 6, 4, 6};
    const wchar_t *titles[] = {L"The file changed on disk while you were editing.", L"The two versions are identical",
                               L"Only the line endings differ"};
    for (u32 kind = 0; kind < 3; kind++) {
        Versions v{one, size_t(!kind)};
        v.flags = kind;
        HWND d = open(v, L"one\nA\n", L"one\nB\n");
        CHECK(words(d, 110) == titles[kind]);
        CHECK(words(d, 115) == (kind ? L"" : L"Difference 1 of 1"));
        CHECK(!shown(d, 116) && !shown(d, 117));
        DestroyWindow(d);
    }
    // A note that looks like RTF is text, not commands.
    {
        Versions v{one, 0};
        wstring rtf = L"{\\rtf1 {\\b bold}}";
        HWND d = open(v, rtf, rtf);
        CHECK(words(d, 112) == rtf);
        DestroyWindow(d);
    }
    // Each button gives its own answer. Closing changes nothing, and a locked note can't be written over.
    const int answers[][3] = {{53, VERSIONS_KEEP, 53}, {61, VERSIONS_KEEP, 61}, {60, VERSIONS_KEEP, 60}, {IDCANCEL, VERSIONS_KEEP, 0}};
    window.hwnd = CreateWindowW(L"STATIC", L"owner", WS_OVERLAPPEDWINDOW, 0, 0, 800, 600, nullptr, nullptr, nullptr, nullptr);
    for (auto &a : answers) {
        press = a[0];
        SetTimer(nullptr, 0, 50, choose);
        CHECK(sm_compare(1, (const u8 *)"one\nA\n", 6, (const u8 *)"one\nB\n", 6, one, 4, u32(a[1])) == a[2]);
        CHECK(IsWindowEnabled(window.hwnd));
    }
    offscreen = 1;
    CHECK(sm_compare(1, (const u8 *)"a", 1, (const u8 *)"b", 1, one, 0, 0) == 0);
    puts("compare: ok");
}
