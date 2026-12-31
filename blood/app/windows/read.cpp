#include "common.h"

extern "C" int32_t sm_config_status(const u8 *path, size_t n);

extern "C" u64 sm_cwd(u8 *out, size_t cap) {
    wchar_t path[32768];
    DWORD n = GetCurrentDirectoryW(32768, path);
    if (n < 3 || n >= 32768 || path[1] != ':')
        return 0;
    auto here = drive_name(wstring(path,n));
    auto s = utf8(here.data(),here.size());
    if (s.size() > cap)
        return 0;
    memcpy(out, s.data(), s.size());
    return s.size();
}

extern "C" u64 sm_config_target(const u8 *path, size_t n, u8 *out, size_t cap) {
    if (!n || n > cap) return 0;
    auto name = wide(path,n);
    if (!local(name)) return 0;
    auto attrs = GetFileAttributesW(name.c_str());
    if (attrs != INVALID_FILE_ATTRIBUTES && (attrs & FILE_ATTRIBUTE_REPARSE_POINT)) {
        HANDLE h = CreateFileW(name.c_str(), FILE_READ_ATTRIBUTES,
                               FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                               nullptr, OPEN_EXISTING, 0, nullptr);
        if (h == INVALID_HANDLE_VALUE) return 0;
        BY_HANDLE_FILE_INFORMATION info{};
        bool ok = GetFileType(h) == FILE_TYPE_DISK && GetFileInformationByHandle(h, &info) &&
                  !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) &&
                  info.nNumberOfLinks == 1 && !info.nFileSizeHigh && info.nFileSizeLow < 1000000;
        auto real = ok ? final_path(h,name) : wstring{};
        CloseHandle(h);
        if (!ok || real.empty()) return 0;
        auto home = environment_path(L"HOME");
        if (home.empty()) home = environment_path(L"USERPROFILE");
        auto legacy = home + L"/.config/simplemd/";
        if (!home.empty() && !_wcsnicmp(real.c_str(),legacy.c_str(),legacy.size())) return 0;
        return copy_bytes(utf8(real.data(),real.size()),out,cap);
    }
    return sm_config_status(path,n) < 0 ? 0 : copy_bytes(string((const char *)path,n),out,cap);
}
