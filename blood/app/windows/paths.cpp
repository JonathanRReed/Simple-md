#include "common.h"
#include <atomic>

extern "C" u32 sm_allowed(const u8 *root, size_t n, const u8 *name, size_t m) {
    auto file = same_volume(wide(name, m));
    auto pos = file.rfind('/');
    if (file.empty() || !pos || pos + 1 == file.size() || file.substr(pos) == L"/." || file.substr(pos) == L"/..")
        return 0;
    auto base = directory(same_volume(wide(root, n))), parent = directory(file.substr(0, pos));
    return base.size() > 3 && (parent == base || parent.find(base + L"/") == 0);
}
extern "C" u64 smt_real_folder(const u8 *folder, u64 n, u8 *out, u64 cap) {
    auto path = wide(folder, n);
    if (!local(path)) return 0;
    HANDLE h = CreateFileW(path.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
    if (h == INVALID_HANDLE_VALUE) return 0;
    auto dir = final_path(h);
    CloseHandle(h);
    return dir.empty() ? 0 : copy_bytes(utf8(dir.data() + 2, dir.size() - 2), out, cap);
}
// Open only regular files below the folder chosen by the reader. A missing
// link is distinct from a target the app deliberately skipped.
static int64_t target(wstring base, wstring relative, u8 *out, size_t cap, bool context) {
    auto dir = directory(base);
    if (dir.empty() || relative.empty() || !local(L"/" + relative))
        return -2;
    size_t at = 0;
    while (at < relative.size()) {
        auto slash = relative.find('/', at);
        auto part = relative.substr(at, slash - at);
        if (part.empty() || part == L".." || part.back() == ' ')
            return -2;
        if (part != L".") {
            if (part.back() == '.') return -2;
            base += L"/" + part;
            DWORD flags = GetFileAttributesW(base.c_str());
            if (flags == INVALID_FILE_ATTRIBUTES) {
                auto e = GetLastError();
                return e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND ? -1 : -2;
            }
            if (flags & FILE_ATTRIBUTE_REPARSE_POINT)
                return -2;
            if (slash != wstring::npos && !(flags & FILE_ATTRIBUTE_DIRECTORY))
                return -2;
            if (slash == wstring::npos && (flags & FILE_ATTRIBUTE_DIRECTORY))
                return context && directory(base).find(dir + L"/") == 0 ? 2 : -2;
        }
        if (slash == wstring::npos) break;
        at = slash + 1;
    }
    HANDLE h = CreateFileW(base.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (h == INVALID_HANDLE_VALUE)
        return -2;
    BY_HANDLE_FILE_INFORMATION info;
    int64_t result = -2;
    if (GetFileType(h) == FILE_TYPE_DISK && GetFileInformationByHandle(h, &info) &&
        !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) &&
        final_path(h).find(dir + L"/") == 0) {
        DWORD bytes;
        if (!cap) result = context ? 1 : 0;
        else if (info.nNumberOfLinks == 1 && !info.nFileSizeHigh && info.nFileSizeLow < cap &&
                 ReadFile(h, out, info.nFileSizeLow, &bytes, nullptr) && bytes == info.nFileSizeLow)
            result = bytes;
    }
    CloseHandle(h);
    return result;
}
extern "C" int64_t sm_local_target(const u8 *base, size_t n, const u8 *path, size_t m, u8 *out, size_t cap) {
    return target(wide(base, n), wide(path, m), out, cap, false);
}
extern "C" u32 sm_context_target(const u8 *base, size_t n, const u8 *path, size_t m) {
    auto result = target(wide(base, n), wide(path, m), nullptr, 0, true);
    return result > 0 ? result : 0;
}
// Some redirected Win32 streams do not implement PeekNamedPipe. Keep
// one bounded read outstanding and never wait for the writer on the UI thread.
extern "C" void sm_wake();
static u8 input[32768];
static std::atomic<int> available{0};
static DWORD WINAPI read_pipe(void *handle) {
    DWORD n;
    BOOL ok = ReadFile(handle, input, sizeof input, &n, nullptr);
    available = ok ? (n ? int(n) : -1) : GetLastError() == ERROR_BROKEN_PIPE ? -1 : -2;
    sm_wake();
    return 0;
}
extern "C" int32_t sm_stdin_chunk(u8 *out, size_t cap) {
    HANDLE h = GetStdHandle(STD_INPUT_HANDLE);
    if (GetFileType(h) == FILE_TYPE_DISK) {
        DWORD got;
        if (!ReadFile(h,out,std::min<size_t>(cap,sizeof input),&got,nullptr)) return -2;
        return got ? int(got) : -1;
    }
    int n = available.load();
    if (n == 0) {
        available = -3;
        if (!QueueUserWorkItem(read_pipe,h,WT_EXECUTELONGFUNCTION)) return -2;
        return 0;
    }
    if (n == -3) return 0;
    if (n < 0) return n;
    if (size_t(n) > cap) return -2;
    memcpy(out,input,n);
    available = 0;
    return n;
}
extern "C" u64 sm_relative(const u8 *path, size_t n, u8 *out, size_t cap) {
    auto file = wide(path, n);
    if (!local(file)) return 0;
    auto limit = env_local(L"SIMPLEMD_BLOOD_EDIT_ONLY");
    for (auto pos = file.rfind('/'); pos; pos = file.rfind('/', pos - 1)) {
        auto folder = file.substr(0, pos);
        DWORD a = GetFileAttributesW((folder + L"/.git").c_str());
        if (a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_REPARSE_POINT))
            return copy_bytes(utf8(file.data() + pos + 1, file.size() - pos - 1), out, cap);
        if (folder == limit) break;
    }
    return 0;
}
extern "C" u64 sm_file_url(const u8 *data, size_t n, u8 *out, size_t cap) {
    if (!local(wide(data,n))) return 0;
    wchar_t cwd[32768];
    auto len = GetCurrentDirectoryW(32768,cwd);
    if (len<3 || len>=32768 || cwd[1]!=L':') return 0;
    string url = "file:///" + utf8(cwd,2);
    static const char digits[] = "0123456789ABCDEF";
    for (size_t i = 0; i < n; ++i) {
        int c = data[i];
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || strchr("/-._~", c))
            url += char(c);
        else {
            url += '%';
            url += digits[c >> 4];
            url += digits[c & 15];
        }
    }
    return copy_bytes(url, out, cap);
}
