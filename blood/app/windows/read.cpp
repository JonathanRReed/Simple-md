#include "common.h"

extern "C" int32_t sm_config_watch(const u8 *path, size_t n);

extern "C" u64 sm_cwd(u8 *out, size_t cap) {
    wchar_t path[32768];
    DWORD n = GetCurrentDirectoryW(32768, path);
    if (n < 3 || n >= 32768 || path[1] != ':')
        return 0;
    auto s = utf8(path, n);
    std::replace(s.begin(), s.end(), '\\', '/');
    if (s.size() > cap)
        return 0;
    memcpy(out, s.data(), s.size());
    return s.size();
}

extern "C" u64 sm_config_target(const u8 *path, size_t n, u8 *out, size_t cap) {
    if (!n || n > cap || sm_config_watch(path, n) < 0)
        return 0;
    memcpy(out, path, n);
    return n;
}
