#pragma once
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define UNICODE
#include <windows.h>
#include <stdint.h>
#include <cstdlib>
#include <cwctype>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
using std::string;
using std::vector;
using std::wstring;
using u8 = uint8_t;
using u32 = uint32_t;
using u64 = uint64_t;

inline wstring wide(const void *bytes, size_t n) {
    if (!n || n > INT_MAX)
        return {};
    auto *p = static_cast<const char *>(bytes);
    int count = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, p, n, nullptr, 0);
    wstring s(count, 0);
    if (count)
        MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, p, n, s.data(), count);
    return s;
}
inline string utf8(const wchar_t *p, size_t n) {
    if (!n || n > INT_MAX)
        return {};
    int count = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, p, n, nullptr, 0, nullptr, nullptr);
    string s(count, 0);
    if (count)
        WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, p, n, s.data(), count, nullptr, nullptr);
    return s;
}

inline u64 copy_bytes(const string &s, u8 *out, u64 cap) {
    if (s.empty() || s.size() > cap)
        return 0;
    memcpy(out, s.data(), s.size());
    return s.size();
}
inline bool local(const wstring &s) {
    return s.size() > 1 && s.size() <= 32767 && s[0] == '/' && s[1] != '/' &&
           s.find_first_of(L"\\:*?\"<>|") == wstring::npos && s.find(L'\0') == wstring::npos;
}
inline wstring same_volume(wstring s) {
    std::replace(s.begin(), s.end(), L'\\', L'/');
    if (s.size() >= 3 && s[1] == ':' && s[2] == '/' && iswalpha(s[0])) {
        wchar_t cwd[32768];
        DWORD n = GetCurrentDirectoryW(32768, cwd);
        if (n < 3 || n >= 32768 || towupper(s[0]) != towupper(cwd[0]))
            return {};
        s.erase(0, 2);
    }
    return local(s) ? s : wstring{};
}
inline wstring env_local(const wchar_t *name) {
    auto raw = _wgetenv(name);
    return raw && *raw ? same_volume(raw) : wstring{};
}
inline wstring final_path(HANDLE h) {
    vector<wchar_t> path(32768);
    DWORD n = GetFinalPathNameByHandleW(h, path.data(), path.size(), FILE_NAME_NORMALIZED);
    if (n <= 7 || n >= path.size() || path[5] != ':' || path[6] != '\\')
        return {};
    std::replace(path.begin(), path.begin() + n, L'\\', L'/');
    return wstring(path.data() + 4, n - 4);
}
inline wstring directory(const wstring &s) {
    if (!local(s))
        return {};
    HANDLE h = CreateFileW(s.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
    if (h == INVALID_HANDLE_VALUE)
        return {};
    BY_HANDLE_FILE_INFORMATION info;
    bool ok = GetFileInformationByHandle(h, &info) && (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
    auto dir = ok ? final_path(h) : wstring{};
    CloseHandle(h);
    return dir;
}

using Request = u64 (*)(u64, u64, u64, u64, u64, u64, u64, const void *, size_t, const void *, size_t,
                        float *, size_t);
extern "C" u64 blood_ui_editor_attach(u64, u64, const void *, u64, Request);
