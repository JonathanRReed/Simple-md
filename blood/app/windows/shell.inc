#include <commdlg.h>
#include <dwmapi.h>
#include <shellapi.h>
#include <imm.h>
static const wchar_t pictures[] = L"Images\0*.png;*.jpg;*.jpeg;*.gif;*.webp;*.svg;*.avif\0";
static const wchar_t documents[] = L"Markdown and text\0*.md;*.mdx;*.markdown;*.mdown;*.mkd;*.txt\0All files\0*.*\0";
// The Blood desk uses slash paths on the current volume. Never drop the
// letter from a different drive or allow a path to turn into a UNC name.
static string slash(wstring path) {
    wchar_t cwd[32768];
    auto n = GetCurrentDirectoryW(32768, cwd);
    if (n < 3 || n >= 32768 || path.size() <= 3 || path[1] != ':' || path[2] != '\\' ||
        towupper(path[0]) != towupper(cwd[0])) return {};
    std::replace(path.begin(), path.end(), L'\\', L'/');
    path.erase(0, 2);
    if (!local(path)) return {};
    auto text = utf8(path.data(), path.size());
    return text.size() <= 8192 ? text : "";
}
static string choose_file(const wchar_t *filter, const wchar_t *ext = nullptr) {
    if (offscreen) return {};
    vector<wchar_t> name(32768);
    OPENFILENAMEW picker{sizeof(OPENFILENAMEW)};
    picker.hwndOwner = surface(active) ? surface(active)->hwnd : nullptr;
    picker.lpstrFile = name.data();
    picker.nMaxFile = name.size();
    picker.lpstrFilter = filter;
    picker.lpstrDefExt = ext;
    picker.Flags = OFN_NOCHANGEDIR | OFN_PATHMUSTEXIST | OFN_EXPLORER | (ext ? OFN_NOREADONLYRETURN : OFN_FILEMUSTEXIST);
    if (!(ext ? GetSaveFileNameW(&picker) : GetOpenFileNameW(&picker))) return {};
    auto path = slash(name.data());
    if (path.empty())
        MessageBoxW(picker.hwndOwner, L"Choose a file on the drive where you started SimpleMD Blood.", L"SimpleMD Blood", MB_OK);
    return path;
}
static void dropped(HDROP drop, u64 host) {
    auto count = std::min(DragQueryFileW(drop, UINT_MAX, nullptr, 0), 128u);
    vector<wchar_t> path(32768);
    for (UINT i = 0; i < count; ++i) {
        if (!DragQueryFileW(drop, i, path.data(), path.size())) continue;
        auto name = slash(path.data());
        DWORD flags = GetFileAttributesW(path.data());
        if (name.empty() || flags == INVALID_FILE_ATTRIBUTES || flags & FILE_ATTRIBUTE_REPARSE_POINT) continue;
        int kind = flags & FILE_ATTRIBUTE_DIRECTORY ? 1 :
            PathMatchSpecW(path.data(), pictures + 7) ? 2 : 0;
        post(8, kind, host, name);
    }
    DragFinish(drop);
}
extern "C" u32 sm_increase_contrast() {
    HIGHCONTRASTW settings{sizeof(HIGHCONTRASTW)};
    if (offscreen && getenv("SIMPLEMD_BLOOD_TEST_CONTRAST")) return 1;
    return SystemParametersInfoW(SPI_GETHIGHCONTRAST, sizeof settings, &settings, 0) && (settings.dwFlags & HCF_HIGHCONTRASTON);
}
extern "C" u32 sm_dark() {
    DWORD light = 1, size = sizeof light;
    if (sm_increase_contrast()) return GetRValue(GetSysColor(COLOR_WINDOW)) < 128;
    RegGetValueW(HKEY_CURRENT_USER, L"Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",
                 L"AppsUseLightTheme", RRF_RT_REG_DWORD, nullptr, &light, &size);
    return !light;
}
static void title_theme(HWND hwnd, BOOL dark) {
    if (sm_increase_contrast()) dark = FALSE;
    if (FAILED(DwmSetWindowAttribute(hwnd, 20, &dark, sizeof dark)))
        DwmSetWindowAttribute(hwnd, 19, &dark, sizeof dark);
}
extern "C" u32 sm_launch() {
    int count = 0;
    auto argv = CommandLineToArgvW(GetCommandLineW(), &count);
    if (argv) LocalFree(argv);
    return count == 1 && !getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && !getenv("SIMPLEMD_WINE_CLI");
}
extern "C" void sm_open_panel() {
    auto host = active;
    auto path = choose_file(documents);
    if (!path.empty()) post(2, 0, host, path);
}
static string panel;
extern "C" u64 sm_image_path(const u8 *, size_t, u8 *out, size_t cap) {
    auto path = offscreen ? std::move(panel) : choose_file(pictures);
    panel.clear();
    return copy_bytes(path, out, cap);
}
extern "C" u32 sm_insert_filter(const u8 *p, size_t n) {
    return offscreen && string((const char *)p, n) == "png jpg jpeg gif webp svg avif";
}
extern "C" u64 sm_table_html(u8 *out, size_t cap) {
    if (offscreen || !OpenClipboard(nullptr)) return 0;
    HANDLE data = GetClipboardData(RegisterClipboardFormatW(L"HTML Format"));
    size_t len = data ? GlobalSize(data) : 0;
    string value;
    if (len && len <= 16 * 1024 * 1024) {
        if (auto ptr = (const char *)GlobalLock(data)) {
            value.assign(ptr, strnlen(ptr, len));
            GlobalUnlock(data);
        }
    }
    CloseClipboard();
    auto start = value.find("<!--StartFragment-->"), end = value.find("<!--EndFragment-->");
    if (start == string::npos || end == string::npos || start + 20 > end) return 0;
    auto fragment = value.substr(start + 20, end - start - 20);
    return cap ? copy_bytes(fragment, out, cap) : fragment.size();
}
extern "C" u64 editor_op(u64, u64, u64, u64, const wchar_t *, size_t, float *);
static bool composition(HWND hwnd, u64 host, LPARAM flags) {
    HIMC context = ImmGetContext(hwnd);
    if (!context) return false;
    bool handled = false;
    for (DWORD kind : {GCS_RESULTSTR, GCS_COMPSTR}) {
        if (!(flags & kind)) continue;
        LONG size = ImmGetCompositionStringW(context, kind, nullptr, 0);
        if (size < 0 || size > 131072 || size % 2) continue;
        wstring value(size / 2, 0);
        if (size && ImmGetCompositionStringW(context, kind, value.data(), size) != size) continue;
        handled |= editor_op(host, kind == GCS_RESULTSTR ? 1 : 2, INT64_MAX, 0, value.data(), value.size(), nullptr) == 1;
    }
    ImmReleaseContext(hwnd, context);
    if (handled) SetEvent(bell);
    return handled;
}
extern "C" u64 blood_ui_set_ime_cursor(u64 host, const UiImeCursor *cursor, u64 n) {
    auto s = surface(host);
    if (!s || !s->hwnd || !n || !cursor->active) return 0;
    HIMC context = ImmGetContext(s->hwnd);
    if (!context) return 0;
    COMPOSITIONFORM pos{CFS_POINT, {LONG(cursor->x * s->scale), LONG((cursor->y + cursor->h) * s->scale)}};
    BOOL ok = ImmSetCompositionWindow(context, &pos);
    ImmReleaseContext(s->hwnd, context);
    return ok;
}

static string board_file;
extern "C" u32 sm_allowed(const u8 *, size_t, const u8 *, size_t);
extern "C" u32 sm_test_image(const u8 *p, size_t n, u32 dialog) {
    auto guard = getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    if (!offscreen || !guard || !sm_allowed((const u8 *)guard, strlen(guard), p, n)) return 0;
    (dialog ? panel : board_file).assign((const char *)p, n);
    return 1;
}
extern "C" u64 sm_board_image(u8 *out, size_t cap) {
    if (offscreen) {
        if (board_file.empty()) return 0;
        auto path = wide(board_file.data(), board_file.size());
        HANDLE h = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                               FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
        if (h == INVALID_HANDLE_VALUE) return 0;
        DWORD got, size = GetFileSize(h, nullptr);
        if (cap && (cap != size || !ReadFile(h, out, size, &got, nullptr) || got != size)) size = 0;
        CloseHandle(h);
        return size;
    }
    if (!OpenClipboard(nullptr)) return 0;
    HANDLE data = IsClipboardFormatAvailable(CF_UNICODETEXT) ||
        IsClipboardFormatAvailable(RegisterClipboardFormatW(L"HTML Format")) ? nullptr :
        GetClipboardData(RegisterClipboardFormatW(L"PNG"));
    size_t len = data ? GlobalSize(data) : 0;
    if (cap) {
        auto bytes = data && len == cap && len <= 25 << 20 ? GlobalLock(data) : nullptr;
        if (bytes) {
            memcpy(out, bytes, len);
            GlobalUnlock(data);
        } else len = 0;
    }
    CloseClipboard();
    return len;
}
