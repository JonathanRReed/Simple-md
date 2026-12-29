// Only GENERIC_READ handles can reach the filesystem. Like the Linux
// adapter, reserve a separate, volatile stream for the session protocol.
#include "common.h"
#include <io.h>
#include <fcntl.h>
#include <mutex>
#include <bcrypt.h>

struct Identity {
    u64 device, inode, size;
    int64_t modified, changed, created;
    u64 mode, links, writable;
};
static u64 stamp(FILETIME t) { return (u64(t.dwHighDateTime) << 32) | t.dwLowDateTime; }
static bool identify(HANDLE h, Identity *id) {
    BY_HANDLE_FILE_INFORMATION info;
    if (GetFileType(h) != FILE_TYPE_DISK || !GetFileInformationByHandle(h, &info) ||
        info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT))
        return false;
    *id = {info.dwVolumeSerialNumber,
           (u64(info.nFileIndexHigh) << 32) | info.nFileIndexLow,
           (u64(info.nFileSizeHigh) << 32) | info.nFileSizeLow,
           int64_t(stamp(info.ftLastWriteTime)),
           0,
           int64_t(stamp(info.ftCreationTime)),
           u64((info.dwFileAttributes & FILE_ATTRIBUTE_READONLY) ? 0444 : 0644),
           info.nNumberOfLinks,
           u64(!(info.dwFileAttributes & FILE_ATTRIBUTE_READONLY))};
    return true;
}
static HANDLE reader(const char *p, size_t n, bool follow = false) {
    if (!n || n > 32767 || memchr(p, 0, n))
        return INVALID_HANDLE_VALUE;
    auto path = wide(p, n);
    std::replace(path.begin(), path.end(), L'\\', L'/');
    // The app uses slash paths. Accept local files on the current drive.
    if (path.size() >= 3 && path[1] == ':' && path[2] == '/' && iswalpha(path[0])) {
        wchar_t cwd[32768];
        DWORD cn = GetCurrentDirectoryW(32768, cwd);
        if (cn < 3 || cn >= 32768 || towupper(path[0]) != towupper(cwd[0]))
            return INVALID_HANDLE_VALUE;
        path.erase(0, 2);
    }
    if (path.empty() || path.find(L':') != wstring::npos || path.find(L"//") == 0)
        return INVALID_HANDLE_VALUE;
    DWORD attrs = GetFileAttributesW(path.c_str());
    if (attrs != INVALID_FILE_ATTRIBUTES && (attrs & FILE_ATTRIBUTE_DIRECTORY)) {
        SetLastError(ERROR_DIRECTORY);
        return INVALID_HANDLE_VALUE;
    }
    return CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                       follow ? 0 : FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
}
static std::mutex lock;
static std::map<int, vector<u8>> memory;
static int next_id = INT_MAX;
static bool folder(const string &s) {
    return (s.size() >= 7 && s.substr(s.size() - 7) == "/drafts") ||
           (s.size() >= 8 && s.substr(s.size() - 8) == "/.drafts");
}
static bool stream(const string &s) {
    auto pos = s.rfind('/');
    if (pos == string::npos || !folder(s.substr(0, pos)) || s.size() - pos < 12 ||
        s.compare(pos, 7, "/draft-") || s.compare(s.size() - 4, 4, ".smd"))
        return false;
    return s.find_first_not_of("0123456789", pos + 7) == s.size() - 4;
}
static int allocate() {
    std::lock_guard<std::mutex> guard(lock);
    if (next_id < INT_MAX / 2)
        return -9;
    memory.emplace(next_id, vector<u8>{});
    return next_id--;
}
extern "C" {
int smd_reader(const char *p, size_t n, int follow, Identity *id, char *out, size_t cap) {
    if (n >= cap)
        return -8;
    HANDLE h = reader(p, n, follow);
    if (h == INVALID_HANDLE_VALUE) {
        DWORD err = GetLastError();
        if (err == ERROR_DIRECTORY) return -7;
        return err == ERROR_FILE_NOT_FOUND || err == ERROR_PATH_NOT_FOUND ? -1 : -2;
    }
    if (!identify(h, id)) {
        CloseHandle(h);
        return -7;
    }
    // The display name can be an alias. Resolve the opened handle so
    // image insertion and local-link checks use its actual directory.
    auto real = final_path(h);
    wchar_t current[32768];
    auto cwd = GetCurrentDirectoryW(32768, current);
    if (real.size() < 4 || cwd < 3 || cwd >= 32768 || towupper(real[0]) != towupper(current[0])) {
        CloseHandle(h);
        return -7;
    }
    auto resolved = utf8(real.data()+2, real.size()-2);
    if (resolved.empty() || resolved.size() >= cap) {
        CloseHandle(h);
        return -8;
    }
    int fd = _open_osfhandle((intptr_t)h, _O_RDONLY | _O_BINARY);
    if (fd < 0) {
        CloseHandle(h);
        return -9;
    }
    memcpy(out, resolved.c_str(), resolved.size()+1);
    return fd;
}
int smd_load(int fd, const char *p, size_t n, const Identity *id, char *out, size_t len) {
    if (len > id->size)
        return -8;
    HANDLE h = (HANDLE)_get_osfhandle(fd);
    while (len) {
        DWORD got;
        if (!ReadFile(h, out, std::min<size_t>(len, 1 << 20), &got, nullptr) || !got)
            return -6;
        out += got;
        len -= got;
    }
    HANDLE named = reader(p, n, true);
    if (named == INVALID_HANDLE_VALUE)
        return -6;
    Identity a, b;
    bool ok =
        identify(h, &a) && identify(named, &b) && !memcmp(&a, id, sizeof a) && !memcmp(&b, id, sizeof b);
    CloseHandle(named);
    return ok ? 0 : -6;
}
int smd_close(int fd) {
    if (fd < INT_MAX / 2)
        return _close(fd);
    std::lock_guard<std::mutex> guard(lock);
    return memory.erase(fd) ? 0 : -5;
}
u64 smd_nonce() {
    u64 value = 0;
    BCryptGenRandom(nullptr, (u8 *)&value, sizeof value, BCRYPT_USE_SYSTEM_PREFERRED_RNG);
    return value;
}
int smd_create(const char *s, size_t n) { return stream(string(s, n)) ? allocate() : -5; }
int smd_write(int fd, const u8 *p, size_t n) {
    std::lock_guard<std::mutex> guard(lock);
    auto i = memory.find(fd);
    if (i == memory.end())
        return -5;
    if (n > (64ULL << 20) - i->second.size())
        return -11;
    if (n)
        i->second.insert(i->second.end(), p, p + n);
    return 0;
}
int smd_flush(int fd) { return smd_write(fd, nullptr, 0); }
int smd_verify_name(int fd, const char *s, size_t n) { return stream(string(s, n)) ? smd_flush(fd) : -5; }
int smd_private(const char *s, size_t n) { return folder(string(s, n)) ? 0 : -5; }
int smd_sync(const char *s, size_t n) { return smd_private(s, n); }
int smd_reserve(const char *s, size_t n, u64, int) { return folder(string(s, n)) ? allocate() : -5; }
int smd_remove(const char *s, size_t n) { return stream(string(s, n)) ? 0 : -5; }
int smd_metadata(int, const char *, size_t, const Identity *, char *, size_t) { return -5; }
int smd_publish(const char *, size_t, const char *, size_t, int) { return -5; }
int smd_claim(const char *, size_t) { return -5; }
int smd_elsewhere(const char *, size_t, const Identity *) { return 1; }
int smd_remove_version(const char *, size_t, const Identity *) { return -5; }
u64 sm_cwd(u8 *out, size_t cap) {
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
}

extern "C" int sm_config_watch(const u8 *path, size_t n) {
    HANDLE h = reader((const char *)path, n);
    if (h == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        return e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND ? 0 : -1;
    }
    Identity info;
    bool ok = identify(h, &info) && info.links == 1 && info.size < 1000000;
    CloseHandle(h);
    return ok ? 1 : -1;
}
extern "C" u64 sm_config_target(const u8 *path, size_t n, u8 *out, size_t cap) {
    if (!n || n > cap) return 0;
    auto name = wide(path,n);
    auto attrs = GetFileAttributesW(name.c_str());
    if (attrs != INVALID_FILE_ATTRIBUTES && (attrs & FILE_ATTRIBUTE_REPARSE_POINT)) {
        HANDLE h = reader((const char *)path,n,true);
        if (h == INVALID_HANDLE_VALUE) return 0;
        Identity info;
        bool ok = identify(h,&info) && info.links == 1 && info.size < 1000000;
        auto real = same_volume(final_path(h));
        CloseHandle(h);
        if (!ok || real.empty()) return 0;
        auto home = env_local(L"HOME");
        if (home.empty()) home = env_local(L"USERPROFILE");
        auto legacy = home + L"/.config/simplemd/";
        if (!home.empty() && !_wcsnicmp(real.c_str(),legacy.c_str(),legacy.size())) return 0;
        return copy_bytes(utf8(real.data(),real.size()),out,cap);
    }
    return sm_config_watch(path,n) < 0 ? 0 : copy_bytes(string((const char *)path,n),out,cap);
}
