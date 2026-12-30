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
inline bool relative_name(const wstring &s) {
    return !s.empty() && s[0] != '/' && s.size() <= 32767 &&
           s.find_first_of(L"\\:*?\"<>|") == wstring::npos && s.find(L'\0') == wstring::npos;
}
// Blood always passes a drive and forward slashes. Convert separators only
// where a path enters through Win32 (dialogs, environment or a file handle).
inline bool local(const wstring &s) {
    return s.size() >= 3 && s.size() <= 32767 && s[0] >= 'A' && s[0] <= 'Z' &&
           s[1] == ':' && s[2] == '/' && s.find_first_of(L"\\:*?\"<>|", 3) == wstring::npos &&
           s.find(L'\0') == wstring::npos;
}
inline wstring drive_name(wstring path) {
    std::replace(path.begin(),path.end(),L'\\',L'/');
    if (!path.empty()) path[0]=towupper(path[0]);
    return local(path) ? path : wstring{};
}
inline wstring environment_path(const wchar_t *name) {
    auto raw = _wgetenv(name);
    return raw && *raw ? drive_name(raw) : wstring{};
}
inline wstring parent_of(const wstring &file) {
    auto pos = file.rfind('/');
    return file.substr(0,pos == 2 ? 3 : pos);
}
inline wstring child_prefix(const wstring &folder) {
    return folder.back() == '/' ? folder : folder + L"/";
}
inline wstring win_open_path(wstring s) {
    std::replace(s.begin(), s.end(), L'/', L'\\');
    if (s.size() >= 240 && s.rfind(L"\\\\?\\", 0) != 0) s = L"\\\\?\\" + s;
    return s;
}
inline wstring final_path(HANDLE h, const wstring &opened) {
    vector<wchar_t> path(32768);
    DWORD n = GetFinalPathNameByHandleW(h, path.data(), path.size(), FILE_NAME_NORMALIZED);
    wstring real;
    if (n >= 7 && n < path.size() && path[5] == ':' && path[6] == '\\') {
        real = drive_name(wstring(path.data() + 4, n - 4));
    } else if (local(opened)) {
        union {
            FILE_NAME_INFO info;
            char raw[65536];
        } fni;
        if (GetFileInformationByHandleEx(h, FileNameInfo, &fni, sizeof fni)) {
            size_t chars = fni.info.FileNameLength / sizeof(wchar_t);
            if (chars && fni.info.FileName[0] == L'\\') {
                wstring rel(fni.info.FileName, chars);
                real = drive_name(opened.substr(0, 2) + rel);
            }
        }
    }
    if (real.empty() || !local(opened) || real[0] == opened[0]) return real;
    // A SUBST handle can report the backing directory. Retain the alias
    // only when the resolved file is actually below that drive's root.
    auto drive = opened.substr(0,2);
    if (QueryDosDeviceW(drive.c_str(),path.data(),path.size()) && !wcsncmp(path.data(),L"\\??\\",4)) {
        auto base = drive_name(path.data()+4);
        if (!base.empty() && !_wcsnicmp(real.c_str(),base.c_str(),base.size())) {
            if (real.size()==base.size()) return drive + L"/";
            if (real[base.size()]=='/') return drive + real.substr(base.size());
        }
    }
    return real;
}
inline wstring directory(const wstring &s) {
    if (!local(s))
        return {};
    auto open_p = win_open_path(s);
    HANDLE h = CreateFileW(open_p.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
    if (h == INVALID_HANDLE_VALUE)
        return {};
    BY_HANDLE_FILE_INFORMATION info;
    bool ok = GetFileInformationByHandle(h, &info) && (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
    auto dir = ok ? final_path(h,s) : wstring{};
    CloseHandle(h);
    return dir;
}

using Request = u64 (*)(u64, u64, u64, u64, u64, u64, u64, const void *, size_t, const void *, size_t,
                        float *, size_t);
extern "C" u64 blood_ui_editor_attach(u64, u64, const void *, u64, Request);
// For Open and Save As.
static const wchar_t documents[] = L"Markdown and text\0*.md;*.mdx;*.markdown;*.mdown;*.mkd;*.txt\0All files\0*.*\0";
