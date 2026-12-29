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
static int reduced=-1;
extern "C" u32 sm_reduce_motion() {
    if (offscreen) {
        auto test=getenv("SIMPLEMD_BLOOD_TEST_REDUCE");
        return test && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && !strcmp(test,"1");
    }
    if (reduced<0) {
        BOOL animate=TRUE;
        SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION,0,&animate,0);
        reduced=!animate;
    }
    return reduced;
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
    bool cli=argv && count && !_wcsicmp(PathFindFileNameW(argv[0]),L"simplemd-blood.exe");
    if (argv) LocalFree(argv);
    if (cli) return 0;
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
static bool position_ime(Surface &s,float x,float y,float w,float h) {
    if (!s.hwnd) return false;
    HIMC context=ImmGetContext(s.hwnd);
    if (!context) return false;
    RECT caret{LONG(x*s.scale),LONG(y*s.scale),LONG((x+w)*s.scale),LONG((y+h)*s.scale)};
    POINT below{caret.left,caret.bottom};
    COMPOSITIONFORM composition{CFS_POINT,below};
    CANDIDATEFORM candidate{0,CFS_EXCLUDE,below,caret};
    BOOL placed=ImmSetCompositionWindow(context,&composition);
    ImmSetCandidateWindow(context,&candidate);
    ImmReleaseContext(s.hwnd,context);
    return placed;
}
static void position_editor(Surface &s,u64 host) {
    if (!s.hwnd || GetFocus()!=s.hwnd) return;
    auto at=editor_op(host,6,0,0,nullptr,0,nullptr);
    float rect[4];
    if (at!=INT64_MAX && editor_op(host,12,at,0,nullptr,0,rect)!=INT64_MAX)
        position_ime(s,rect[0],rect[1],rect[2],rect[3]);
}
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
    return position_ime(*s,cursor->x,cursor->y,cursor->w,cursor->h);
}

static string board_file;
extern "C" u32 sm_allowed(const u8 *, size_t, const u8 *, size_t);
extern "C" u32 sm_test_image(const u8 *p, size_t n, u32 dialog) {
    auto wguard = env_local(L"SIMPLEMD_BLOOD_EDIT_ONLY");
    auto guard = utf8(wguard.data(), wguard.size());
    if (!offscreen || guard.empty() || !sm_allowed((const u8 *)guard.data(), guard.size(), p, n)) return 0;
    (dialog ? panel : board_file).assign((const char *)p, n);
    return 1;
}
extern vector<u8> encode_png(u8 *, UINT, UINT, bool);
// A device-independent bitmap can have a bottom-up row order and padding.
// Only the uncompressed 24- and 32-bit layouts have a fixed byte contract here.
static vector<u8> dib_png(const void *data, size_t size) {
    if (size < sizeof(BITMAPINFOHEADER)) return {};
    BITMAPINFOHEADER info;
    memcpy(&info,data,sizeof info);
    if (info.biSize != sizeof info || info.biCompression != BI_RGB || info.biPlanes != 1 ||
        info.biClrUsed || (info.biBitCount != 24 && info.biBitCount != 32) || info.biWidth <= 0 ||
        info.biWidth > 16384 || !info.biHeight || info.biHeight < -16384 || info.biHeight > 16384) return {};
    size_t w = info.biWidth, h = std::abs(info.biHeight), bpp = info.biBitCount / 8;
    size_t stride = (w*bpp + 3) & ~size_t(3);
    if (w*h > 16000000 || h*stride > size - sizeof info) return {};
    vector<u8> pixels(w*h*3);
    for (size_t y=0; y<h; ++y) {
        auto line = (const u8 *)data + sizeof info + stride*(info.biHeight<0 ? y : h-y-1);
        for (size_t x=0; x<w; ++x) memcpy(pixels.data()+3*(y*w+x),line+bpp*x,3);
    }
    return encode_png(pixels.data(),w,h,true);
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
    if (IsClipboardFormatAvailable(CF_UNICODETEXT) || IsClipboardFormatAvailable(RegisterClipboardFormatW(L"HTML Format"))) {
        CloseClipboard();
        return 0;
    }
    HANDLE data = GetClipboardData(RegisterClipboardFormatW(L"PNG"));
    if (!data) {
        HANDLE dib = GetClipboardData(CF_DIB);
        auto bytes = dib ? GlobalLock(dib) : nullptr;
        auto image = bytes ? dib_png(bytes,GlobalSize(dib)) : vector<u8>{};
        if (bytes) GlobalUnlock(dib);
        CloseClipboard();
        if (cap && cap != image.size()) return 0;
        if (cap) memcpy(out,image.data(),cap);
        return image.size();
    }
    size_t len = GlobalSize(data);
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

extern "C" {
static int64_t output_time() { return GetTickCount64()*1000; }
#include "../shared/progress.inc"
u32 sm_retry_export(const u8 *reason,size_t n) {
    auto text=wide(reason,n);
    if (offscreen) {
        static int retries;
        fprintf(stderr,"export error: %.*s\n",int(n),reason);
        return sm_output_proof() && !strcmp(getenv("SIMPLEMD_BLOOD_OUTPUT_TEST"),"retry") && !retries++;
    }
    return MessageBoxW(GetActiveWindow(),text.c_str(),L"SimpleMD Blood",MB_RETRYCANCEL|MB_ICONERROR)==IDRETRY;
}
}
static bool html_panel;
extern "C" u64 sm_prepare_drag(const u8 *, size_t, u32 html, u8 *out, size_t cap) {
    // Win32 only needs a filter for the Save dialog. Keep the prepared
    // bytes in Blood until the user chooses an unused file name.
    html_panel = html;
    if (sm_output_proof()) {
        static unsigned count;
        auto wfolder = env_local(L"SIMPLEMD_BLOOD_EDIT_ONLY");
        string folder = utf8(wfolder.data(), wfolder.size());
        return copy_bytes(folder+"/prepared"+std::to_string(GetCurrentProcessId())+"-"+std::to_string(++count)+(html?".html":".pdf"),out,cap);
    }
    return copy_bytes(html ? "Export.html" : "Export.pdf", out, cap);
}
extern "C" u64 sm_export_panel(const u8 *dir, size_t n, const u8 *file, size_t m, u8 *out, size_t cap) {
    if (sm_output_proof()) {
        static unsigned calls;
        fprintf(stderr,"prepared: %.*s in %.*s filter %s\n",int(m),file,int(n),dir,html_panel?"public.html":"com.adobe.pdf");
        auto wfolder = env_local(L"SIMPLEMD_BLOOD_EDIT_ONLY");
        string folder = utf8(wfolder.data(), wfolder.size());
        return copy_bytes(folder+"/result"+std::to_string(++calls)+(html_panel?".html":".pdf"),out,cap);
    }
    auto path = html_panel ? choose_file(L"HTML\0*.html\0", L"html") : choose_file(L"PDF\0*.pdf\0", L"pdf");
    return copy_bytes(path, out, cap);
}

extern "C" u32 sm_copy_chart(const u8 *svg, size_t n, const u8 *rgba, size_t len, u32 w, u32 h, u32 testing) {
    auto s = surface(active);
    if (testing || offscreen || !s || !s->hwnd) return 0;
    vector<u8> data;
    if (n) data.assign(svg, svg+n);
    else {
        if (!w || !h || w>4096 || h>4096 || len!=4ULL*w*h) return 0;
        vector<u8> pixels(rgba,rgba+len);
        for (size_t i=0; i<len; i+=4) {
            std::swap(pixels[i],pixels[i+2]);
            if (pixels[i+3]) for (int j=0; j<3; ++j) pixels[i+j] = std::min(255, pixels[i+j]*255/pixels[i+3]);
        }
        data = encode_png(pixels.data(),w,h,false);
    }
    if (data.empty()) return 0;
    auto format = RegisterClipboardFormatW(n ? L"image/svg+xml" : L"PNG");
    HGLOBAL block = GlobalAlloc(GMEM_MOVEABLE,data.size());
    if (!block) return 0;
    auto dest = GlobalLock(block);
    if (dest) {
        memcpy(dest,data.data(),data.size());
        GlobalUnlock(block);
    }
    bool ok = false;
    if (dest && format && OpenClipboard(s->hwnd)) {
        ok = EmptyClipboard() && SetClipboardData(format,block);
        CloseClipboard();
    }
    if (!ok) GlobalFree(block);
    return ok;
}
