#pragma once
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define UNICODE
#include <windows.h>
#include <stdint.h>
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
