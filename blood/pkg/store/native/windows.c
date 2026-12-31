#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <winioctl.h>
#include <winefs.h>
#include <bcrypt.h>
#include <aclapi.h>
#include <sddl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <ctype.h>
#include <wchar.h>
#include <wctype.h>

typedef struct {
    uint64_t device, inode, size;
    int64_t modified, changed, created;
    uint64_t mode, links, writable;
} Identity;

// High byte-range offset for mandatory LockFileEx journal locks (beyond the 512 MiB draft cap)
// so ReadFile on real journal bytes (0..512 MiB) is never blocked by another handle's lock.
#define SMD_LOCK_OFFSET 0x40000000UL

static volatile LONG last_error;

// A deleted file that somebody still has open keeps its name, and Windows then says "access denied"
// for it. That passes by itself, a file without permission doesn't. Only the NT status tells them apart.
static int delete_pending(void) {
    HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    LONG (WINAPI *last_status)(void) = ntdll ? (LONG (WINAPI *)(void))(void *)GetProcAddress(ntdll, "RtlGetLastNtStatus") : NULL;
    return last_status && last_status() == (LONG)0xC0000056;
}

static int win_error(DWORD e) {
    InterlockedExchange(&last_error, (LONG)e);
    if (e == ERROR_ACCESS_DENIED && delete_pending()) return -6;
    switch (e) {
        case ERROR_FILE_NOT_FOUND:
        case ERROR_PATH_NOT_FOUND:
        case ERROR_INVALID_DRIVE:
        case ERROR_BAD_NETPATH:
            return -1;
        case ERROR_ACCESS_DENIED:
        case ERROR_WRITE_PROTECT:
        case ERROR_CURRENT_DIRECTORY:
            return -2;
        case ERROR_DISK_FULL:
        case ERROR_HANDLE_DISK_FULL:
            return -3;
        case ERROR_FILE_EXISTS:
        case ERROR_ALREADY_EXISTS:
            return -4;
        case ERROR_NOT_SUPPORTED:
        case ERROR_CALL_NOT_IMPLEMENTED:
        case ERROR_INVALID_FUNCTION:
            return -5;
        case ERROR_SHARING_VIOLATION:
        case ERROR_LOCK_VIOLATION:
        case ERROR_BUSY:
        case ERROR_CANT_RESOLVE_FILENAME:
            return -6;
        case ERROR_DIRECTORY:
        case ERROR_CANT_ACCESS_FILE:
            return -7;
        case ERROR_INVALID_NAME:
        case ERROR_FILENAME_EXCED_RANGE:
        case ERROR_BAD_PATHNAME:
            return -8;
        case ERROR_NOT_SAME_DEVICE:
            return -10;
        default:
            return -9;
    }
}

typedef struct {
    HANDLE h;
    uint64_t device, inode;
    int is_reader;
    int follow;
    int removed;
    wchar_t hint_drive;
    int is_dir_lock;
    DWORD lock_tid;
    uint64_t lock_h1, lock_h2;
} HandleSlot;

static SRWLOCK slot_lock = SRWLOCK_INIT;
static HandleSlot *slots;
static size_t slot_cap;

static int slot_alloc_ex(HANDLE h, uint64_t device, uint64_t inode, int is_reader, int follow, wchar_t hint_drive,
                         int is_dir_lock, DWORD lock_tid, uint64_t lock_h1, uint64_t lock_h2) {
    AcquireSRWLockExclusive(&slot_lock);
    for (size_t i = 1; i < slot_cap; i++) {
        if (!slots[i].h || slots[i].h == INVALID_HANDLE_VALUE) {
            slots[i] = (HandleSlot){h, device, inode, is_reader, follow, 0, hint_drive, is_dir_lock, lock_tid, lock_h1, lock_h2};
            ReleaseSRWLockExclusive(&slot_lock);
            return (int)i;
        }
    }
    size_t next = slot_cap ? slot_cap * 2 : 64;
    HandleSlot *grown = (HandleSlot *)realloc(slots, next * sizeof(HandleSlot));
    if (!grown) {
        ReleaseSRWLockExclusive(&slot_lock);
        return -9;
    }
    memset(grown + slot_cap, 0, (next - slot_cap) * sizeof(HandleSlot));
    size_t idx = slot_cap ? slot_cap : 1;
    slots = grown;
    slot_cap = next;
    slots[idx] = (HandleSlot){h, device, inode, is_reader, follow, 0, hint_drive, is_dir_lock, lock_tid, lock_h1, lock_h2};
    ReleaseSRWLockExclusive(&slot_lock);
    return (int)idx;
}

static int slot_alloc(HANDLE h, uint64_t device, uint64_t inode, int is_reader, int follow, wchar_t hint_drive) {
    return slot_alloc_ex(h, device, inode, is_reader, follow, hint_drive, 0, 0, 0, 0);
}

static int slot_thread_holds_dir_lock(DWORD tid, uint64_t h1, uint64_t h2) {
    AcquireSRWLockShared(&slot_lock);
    int held = 0;
    for (size_t i = 1; i < slot_cap; i++) {
        if (slots[i].h && slots[i].h != INVALID_HANDLE_VALUE &&
            slots[i].is_dir_lock && slots[i].lock_tid == tid &&
            slots[i].lock_h1 == h1 && slots[i].lock_h2 == h2) {
            held = 1;
            break;
        }
    }
    ReleaseSRWLockShared(&slot_lock);
    return held;
}

static int slot_follow(int fd) {
    if (fd <= 0) return 1;
    AcquireSRWLockShared(&slot_lock);
    int follow = (size_t)fd < slot_cap && slots[fd].h ? slots[fd].follow : 1;
    ReleaseSRWLockShared(&slot_lock);
    return follow;
}

static int slot_has_open(uint64_t device, uint64_t inode) {
    AcquireSRWLockShared(&slot_lock);
    int found = 0;
    for (size_t i = 1; i < slot_cap; i++) {
        if (slots[i].h && slots[i].h != INVALID_HANDLE_VALUE &&
            slots[i].device == device && slots[i].inode == inode) {
            found = 1;
            break;
        }
    }
    ReleaseSRWLockShared(&slot_lock);
    return found;
}

static void slot_mark_removed(uint64_t device, uint64_t inode) {
    AcquireSRWLockExclusive(&slot_lock);
    for (size_t i = 1; i < slot_cap; i++) {
        if (slots[i].h && slots[i].h != INVALID_HANDLE_VALUE &&
            slots[i].device == device && slots[i].inode == inode) {
            slots[i].removed = 1;
        }
    }
    ReleaseSRWLockExclusive(&slot_lock);
}

static HANDLE slot_get(int fd) {
    if (fd <= 0) return INVALID_HANDLE_VALUE;
    AcquireSRWLockShared(&slot_lock);
    HANDLE h = (size_t)fd < slot_cap && slots[fd].h ? slots[fd].h : INVALID_HANDLE_VALUE;
    ReleaseSRWLockShared(&slot_lock);
    return h;
}

static HANDLE slot_take(int fd) {
    if (fd <= 0) return INVALID_HANDLE_VALUE;
    AcquireSRWLockExclusive(&slot_lock);
    HANDLE h = INVALID_HANDLE_VALUE;
    if ((size_t)fd < slot_cap && slots[fd].h && !slots[fd].is_dir_lock) {
        h = slots[fd].h;
        slots[fd] = (HandleSlot){NULL, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    }
    ReleaseSRWLockExclusive(&slot_lock);
    return h;
}

static HANDLE slot_take_dir_lock(int fd) {
    if (fd <= 0) return INVALID_HANDLE_VALUE;
    AcquireSRWLockExclusive(&slot_lock);
    HANDLE h = INVALID_HANDLE_VALUE;
    if ((size_t)fd < slot_cap && slots[fd].h && slots[fd].is_dir_lock) {
        h = slots[fd].h;
        slots[fd] = (HandleSlot){NULL, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    }
    ReleaseSRWLockExclusive(&slot_lock);
    return h;
}

static uint64_t ft_u64(FILETIME t) {
    return ((uint64_t)t.dwHighDateTime << 32) | (uint64_t)t.dwLowDateTime;
}

static int same(Identity a, Identity b) {
    return a.device == b.device && (a.inode == b.inode || !a.size) && a.size == b.size &&
        a.modified == b.modified && a.changed == b.changed && a.links == b.links && a.mode == b.mode;
}

static int has_dot_segments(const wchar_t *p) {
    const wchar_t *q = p;
    while (*q) {
        if (q[0] == L'\\' && q[1] == L'.') {
            if (q[2] == 0 || q[2] == L'\\' || (q[2] == L'.' && (q[3] == 0 || q[3] == L'\\')))
                return 1;
        }
        q++;
    }
    return 0;
}

static int is_ascii_letter(wchar_t c) {
    return (c >= L'A' && c <= L'Z') || (c >= L'a' && c <= L'z');
}

static int is_reserved_device_component(const wchar_t *seg, size_t len) {
    // Strip extension (first dot) and trailing spaces before it to catch CON.md, NUL .md, etc.
    size_t stem = 0;
    while (stem < len && seg[stem] != L'.') stem++;
    while (stem > 0 && seg[stem - 1] == L' ') stem--;
    if (stem == 3) {
        if (!_wcsnicmp(seg, L"CON", 3) || !_wcsnicmp(seg, L"PRN", 3) ||
            !_wcsnicmp(seg, L"AUX", 3) || !_wcsnicmp(seg, L"NUL", 3))
            return 1;
    } else if (stem == 4) {
        if ((!_wcsnicmp(seg, L"COM", 3) || !_wcsnicmp(seg, L"LPT", 3)) &&
            seg[3] >= L'1' && seg[3] <= L'9')
            return 1;
    }
    return 0;
}

static int ensure_extended_path(wchar_t *p, size_t cap) {
    size_t len = wcslen(p);
    if (len < 240) return 1;
    if (len >= 4 && p[0] == L'\\' && p[1] == L'\\' && p[2] == L'?' && p[3] == L'\\') return 1;
    if (len + 5 > cap) return 0;
    memmove(p + 4, p, (len + 1) * sizeof(wchar_t));
    memcpy(p, L"\\\\?\\", 4 * sizeof(wchar_t));
    return 1;
}

static int valid_win_components(const wchar_t *p, int allow_dots) {
    const wchar_t *q = p;
    while (*q) {
        while (*q == L'\\') q++;
        if (!*q) break;
        const wchar_t *start = q;
        while (*q && *q != L'\\') q++;
        size_t len = (size_t)(q - start);
        int is_dot = (len == 1 && start[0] == L'.') || (len == 2 && start[0] == L'.' && start[1] == L'.');
        if (is_dot) {
            if (!allow_dots) return 0;
            continue;
        }
        // Win32 silently strips trailing dots and spaces without \\?\ and Explorer cannot manage them with \\?\.
        if (start[len - 1] == L'.' || start[len - 1] == L' ') return 0;
        if (is_reserved_device_component(start, len)) return 0;
    }
    return 1;
}

// Convert UTF-8 Windows path (drive-letter path X:/... or X:\..., or relative when
// !require_abs) into a Win32 wide path, using the \\?\ extended prefix for long paths (> 240 chars).
// Bare root-relative paths (/foo), UNC shares (//server/share), drive-relative names (D:foo),
// trailing dots/spaces, and reserved Win32 device names are rejected so a path can never
// silently alias another file, land on the wrong drive, or open a device.
static int to_wide_path(const char *s, size_t n, wchar_t *out, size_t cap, int require_abs) {
    if (!s || !n || n >= 32760 || memchr(s, 0, n)) return 0;
    wchar_t raw[32768];
    int wlen = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s, (int)n, raw, 32767);
    if (wlen <= 0 || wlen >= 32767) return 0;
    raw[wlen] = 0;
    int has_drive = wlen >= 3 && is_ascii_letter(raw[0]) && raw[1] == L':' && (raw[2] == L'/' || raw[2] == L'\\');
    for (int i = 0; i < wlen; i++) {
        wchar_t c = raw[i];
        if (c < 32 || c == L'*' || c == L'?' || c == L'"' || c == L'<' || c == L'>' || c == L'|') return 0;
        if (c == L':' && !(has_drive && i == 1)) return 0;
    }
    if (raw[0] == L'/' || raw[0] == L'\\') return 0;
    if (require_abs && !has_drive) return 0;
    if (has_drive) raw[0] = towupper(raw[0]);
    for (int i = 0; i < wlen; i++) {
        if (raw[i] == L'/') raw[i] = L'\\';
    }
    // Check components before GetFullPathNameW can strip trailing dots/spaces.
    if (!valid_win_components(has_drive ? raw + 2 : raw, 1)) return 0;

    wchar_t full[32768];
    size_t flen = 0;
    if (has_drive && !has_dot_segments(raw + 2)) {
        full[0] = raw[0]; full[1] = L':'; full[2] = L'\\';
        flen = 3;
        for (int i = 3; i < wlen; i++) {
            if (raw[i] == L'\\' && full[flen - 1] == L'\\') continue;
            if (flen + 8 >= cap) return 0;
            full[flen++] = raw[i];
        }
        full[flen] = 0;
    } else {
        DWORD got = GetFullPathNameW(raw, 32760, full, NULL);
        if (!got || got >= 32760 || got < 3 || !is_ascii_letter(full[0]) || full[1] != L':' || full[2] != L'\\') return 0;
        full[0] = towupper(full[0]);
        flen = got;
    }
    if (!valid_win_components(full + 2, 0)) return 0;
    // Refuse mapped network drives just like UNC shares.
    wchar_t drive_root[4] = {full[0], L':', L'\\', 0};
    if (GetDriveTypeW(drive_root) == DRIVE_REMOTE) return 0;
    // Strip trailing backslash except on drive root "X:\"
    while (flen > 3 && full[flen - 1] == L'\\') full[--flen] = 0;
    if (flen >= 240) {
        if (flen + 5 > cap) return 0;
        memcpy(out, L"\\\\?\\", 4 * sizeof(wchar_t));
        memcpy(out + 4, full, (flen + 1) * sizeof(wchar_t));
    } else {
        if (flen + 1 > cap) return 0;
        memcpy(out, full, (flen + 1) * sizeof(wchar_t));
    }
    return 1;
}

static size_t handle_final_wide_path(HANDLE h, wchar_t *out, size_t cap) {
    if (cap < 10) return 0;
    DWORD n = GetFinalPathNameByHandleW(h, out, (DWORD)cap, FILE_NAME_NORMALIZED);
    if (n >= 7 && n < cap && out[0] == L'\\' && out[1] == L'\\' && out[2] == L'?' && out[3] == L'\\' &&
        out[5] == L':' && out[6] == L'\\') {
        out[n] = 0;
        return (size_t)n;
    }
    // Fallback for long paths (> 260 chars) where Wine's GetFinalPathNameByHandleW returns ERROR_MORE_DATA.
    BY_HANDLE_FILE_INFORMATION fi;
    if (!GetFileInformationByHandle(h, &fi)) return 0;
    union {
        FILE_NAME_INFO info;
        char raw[65536];
    } fni;
    if (!GetFileInformationByHandleEx(h, FileNameInfo, &fni, sizeof fni)) return 0;
    size_t chars = fni.info.FileNameLength / sizeof(wchar_t);
    if (!chars || fni.info.FileName[0] != L'\\' || 6 + chars >= cap) return 0;

    wchar_t drive = 0;
    wchar_t cwd[32768];
    DWORD cwd_len = GetCurrentDirectoryW(32768, cwd);
    if (cwd_len >= 3 && cwd[1] == L':') {
        wchar_t root[4] = {cwd[0], L':', L'\\', 0};
        DWORD serial = 0;
        if (GetVolumeInformationW(root, NULL, 0, &serial, NULL, NULL, NULL, 0) && serial == fi.dwVolumeSerialNumber)
            drive = cwd[0];
    }
    if (!drive) {
        DWORD serial = 0;
        if (GetVolumeInformationW(L"C:\\", NULL, 0, &serial, NULL, NULL, NULL, 0) && serial == fi.dwVolumeSerialNumber)
            drive = L'C';
    }
    if (!drive) {
        wchar_t drives[512];
        DWORD dlen = GetLogicalDriveStringsW(512, drives);
        for (const wchar_t *p = drives; dlen && p < drives + dlen && *p; p += wcslen(p) + 1) {
            DWORD serial = 0;
            if (GetVolumeInformationW(p, NULL, 0, &serial, NULL, NULL, NULL, 0) && serial == fi.dwVolumeSerialNumber) {
                drive = p[0];
                break;
            }
        }
    }
    if (!drive) return 0;
    out[0] = L'\\'; out[1] = L'\\'; out[2] = L'?'; out[3] = L'\\';
    out[4] = drive; out[5] = L':';
    memcpy(out + 6, fni.info.FileName, chars * sizeof(wchar_t));
    out[6 + chars] = 0;
    return 6 + chars;
}

static int handle_to_utf8_path(HANDLE h, wchar_t hint_drive, char *out, size_t cap) {
    wchar_t buf[32768];
    size_t n = handle_final_wide_path(h, buf, 32768);
    if (n < 7 || n >= 32768)
        return -8;
    wchar_t norm[32768];
    size_t nlen = n - 4;
    memcpy(norm, buf + 4, (nlen + 1) * sizeof(wchar_t));
    norm[0] = towupper(norm[0]);
    for (size_t i = 0; i < nlen; i++) {
        if (norm[i] == L'\\') norm[i] = L'/';
    }
    while (nlen > 3 && norm[nlen - 1] == L'/') norm[--nlen] = 0;

    // A SUBST handle can report its backing directory. Retain the alias drive only
    // when the resolved path is actually below that drive's mapped root.
    if (hint_drive && towupper(hint_drive) != norm[0]) {
        wchar_t drive[3] = {towupper(hint_drive), L':', 0};
        wchar_t dos[32768];
        DWORD dlen = QueryDosDeviceW(drive, dos, 32768);
        if (dlen > 4 && !wcsncmp(dos, L"\\??\\", 4)) {
            wchar_t base[32768];
            size_t blen = wcslen(dos + 4);
            if (blen >= 3 && blen < 32768) {
                memcpy(base, dos + 4, (blen + 1) * sizeof(wchar_t));
                base[0] = towupper(base[0]);
                for (size_t i = 0; i < blen; i++) {
                    if (base[i] == L'\\') base[i] = L'/';
                }
                while (blen > 3 && base[blen - 1] == L'/') base[--blen] = 0;
                if (nlen >= blen && !_wcsnicmp(norm, base, blen)) {
                    wchar_t aliased[32768];
                    if (nlen == blen) {
                        aliased[0] = drive[0]; aliased[1] = L':'; aliased[2] = L'/'; aliased[3] = 0;
                        memcpy(norm, aliased, 4 * sizeof(wchar_t));
                        nlen = 3;
                    } else if (norm[blen] == L'/') {
                        size_t tail = nlen - blen;
                        if (2 + tail < 32768) {
                            aliased[0] = drive[0]; aliased[1] = L':';
                            memcpy(aliased + 2, norm + blen, (tail + 1) * sizeof(wchar_t));
                            memcpy(norm, aliased, (2 + tail + 1) * sizeof(wchar_t));
                            nlen = 2 + tail;
                        }
                    }
                }
            }
        }
    }

    int len = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, norm, (int)nlen, NULL, 0, NULL, NULL);
    if (len <= 0 || (size_t)len >= cap) return -8;
    int wrote = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, norm, (int)nlen, out, (int)cap - 1, NULL, NULL);
    if (wrote <= 0) return -8;
    out[wrote] = 0;
    return 0;
}

// Tells save.blood that Windows itself encrypts this file (EFS). Above every permission bit.
#define SMD_ENCRYPTED 0x10000

static int identify_handle(HANDLE h, Identity *id, DWORD *attrs_out) {
    BY_HANDLE_FILE_INFORMATION info;
    memset(&info, 0, sizeof info);
    if (GetFileType(h) != FILE_TYPE_DISK || !GetFileInformationByHandle(h, &info))
        return 0;
    if (info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT))
        return 0;
    int64_t changed = 0;
    FILE_BASIC_INFO basic;
    if (GetFileInformationByHandleEx(h, FileBasicInfo, &basic, sizeof basic))
        changed = (int64_t)basic.ChangeTime.QuadPart;
    id->device = (uint64_t)info.dwVolumeSerialNumber;
    id->inode = ((uint64_t)info.nFileIndexHigh << 32) | (uint64_t)info.nFileIndexLow;
    id->size = ((uint64_t)info.nFileSizeHigh << 32) | (uint64_t)info.nFileSizeLow;
    id->modified = (int64_t)ft_u64(info.ftLastWriteTime);
    id->changed = changed;
    id->created = (int64_t)ft_u64(info.ftCreationTime);
    id->mode = (info.dwFileAttributes & FILE_ATTRIBUTE_READONLY) ? 0444 : 0644;
    if (info.dwFileAttributes & FILE_ATTRIBUTE_ENCRYPTED) id->mode |= SMD_ENCRYPTED;
    id->links = (uint64_t)info.nNumberOfLinks;
    id->writable = 0;
    if (attrs_out) *attrs_out = info.dwFileAttributes;
    return 1;
}

static int check_writable(const wchar_t *wpath, const char *resolved_utf8, DWORD attrs) {
    if (attrs & FILE_ATTRIBUTE_READONLY) return 0;
    HANDLE wh = CreateFileW(wpath, FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, 0, NULL);
    if (wh == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        if (e == ERROR_ACCESS_DENIED || e == ERROR_WRITE_PROTECT) return 0;
    } else {
        CloseHandle(wh);
    }
    const char *slash = strrchr(resolved_utf8, '/');
    if (slash) {
        size_t plen = (slash == resolved_utf8 + 2 && resolved_utf8[1] == ':') ? 3 : (size_t)(slash - resolved_utf8);
        wchar_t parent[32768];
        if (to_wide_path(resolved_utf8, plen, parent, 32768, 0)) {
            HANDLE dh = CreateFileW(parent, FILE_ADD_FILE, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                    NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
            if (dh == INVALID_HANDLE_VALUE) {
                DWORD e = GetLastError();
                if (e == ERROR_ACCESS_DENIED || e == ERROR_WRITE_PROTECT) return 0;
            } else {
                CloseHandle(dh);
            }
        }
    }
    return 1;
}

static int make_private_sd(SECURITY_DESCRIPTOR *sd, PACL *dacl_out, int inherit) {
    *dacl_out = NULL;
    HANDLE tok = NULL;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &tok)) return 0;
    DWORD needed = 0;
    GetTokenInformation(tok, TokenUser, NULL, 0, &needed);
    if (!needed) { CloseHandle(tok); return 0; }
    TOKEN_USER *user = (TOKEN_USER *)malloc(needed);
    if (!user || !GetTokenInformation(tok, TokenUser, user, needed, &needed)) {
        free(user);
        CloseHandle(tok);
        return 0;
    }
    CloseHandle(tok);
    EXPLICIT_ACCESSW ea;
    memset(&ea, 0, sizeof ea);
    ea.grfAccessPermissions = GENERIC_ALL;
    ea.grfAccessMode = SET_ACCESS;
    ea.grfInheritance = inherit ? SUB_CONTAINERS_AND_OBJECTS_INHERIT : NO_INHERITANCE;
    ea.Trustee.TrusteeForm = TRUSTEE_IS_SID;
    ea.Trustee.TrusteeType = TRUSTEE_IS_USER;
    ea.Trustee.ptstrName = (LPWSTR)user->User.Sid;
    PACL dacl = NULL;
    DWORD rc = SetEntriesInAclW(1, &ea, NULL, &dacl);
    free(user);
    if (rc != ERROR_SUCCESS || !dacl) return 0;
    if (!InitializeSecurityDescriptor(sd, SECURITY_DESCRIPTOR_REVISION) ||
        !SetSecurityDescriptorDacl(sd, TRUE, dacl, FALSE) ||
        !SetSecurityDescriptorControl(sd, SE_DACL_PROTECTED, SE_DACL_PROTECTED)) {
        LocalFree(dacl);
        return 0;
    }
    *dacl_out = dacl;
    return 1;
}

static int lock_journal_handle(HANDLE h) {
    OVERLAPPED ov;
    memset(&ov, 0, sizeof ov);
    ov.Offset = SMD_LOCK_OFFSET;
    return LockFileEx(h, LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY, 0, 1, 0, &ov) ? 0 : win_error(GetLastError());
}

static int raw_has_dot_segments(const char *s, size_t n) {
    size_t i = 0;
    while (i < n) {
        while (i < n && (s[i] == '/' || s[i] == '\\')) i++;
        size_t start = i;
        while (i < n && s[i] != '/' && s[i] != '\\') i++;
        size_t len = i - start;
        if ((len == 1 && s[start] == '.') || (len == 2 && s[start] == '.' && s[start + 1] == '.'))
            return 1;
    }
    return 0;
}

static int is_direct_win_path(const char *s, size_t n, const wchar_t *wpath, const char *resolved) {
    if (n < 3 || !isalpha((unsigned char)s[0]) || s[1] != ':' || (s[2] != '/' && s[2] != '\\'))
        return 0;
    if (raw_has_dot_segments(s + 2, n - 2)) return 0;
    DWORD attr = GetFileAttributesW(wpath);
    if (attr == INVALID_FILE_ATTRIBUTES || (attr & FILE_ATTRIBUTE_REPARSE_POINT)) return 0;
    wchar_t lbuf[32768];
    DWORD llen = GetLongPathNameW(wpath, lbuf, 32768);
    if (!llen || llen >= 32768) return 0;
    const wchar_t *p = lbuf;
    size_t plen = (size_t)llen;
    if (plen >= 4 && p[0] == L'\\' && p[1] == L'\\' && p[2] == L'?' && p[3] == L'\\') {
        p += 4;
        plen -= 4;
    }
    if (plen < 3 || !is_ascii_letter(p[0]) || p[1] != L':') return 0;
    wchar_t norm[32768];
    memcpy(norm, p, (plen + 1) * sizeof(wchar_t));
    norm[0] = towupper(norm[0]);
    for (size_t i = 0; i < plen; i++) {
        if (norm[i] == L'\\') norm[i] = L'/';
    }
    while (plen > 3 && norm[plen - 1] == L'/') norm[--plen] = 0;
    wchar_t rbuf[32768];
    int rlen = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, resolved, -1, rbuf, 32768);
    if (rlen <= 0) return 0;
    return _wcsicmp(norm, rbuf) == 0;
}

// The same as answers.h. A note in OneDrive can be only a name until somebody reads it.
enum { PATIENCE = 800, BRIEF = 50 };
static DWORD window;

void smd_window(void) { window = GetCurrentThreadId(); }
static int window_thread(void) { return window && window == GetCurrentThreadId(); }

typedef struct { HANDLE done; int whole; wchar_t path[32768]; } Errand;

static DWORD WINAPI errand(LPVOID arg) {
    Errand *e = arg;
    HANDLE h = CreateFileW(e->path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, 0, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        char part[32768];
        DWORD got = 0;
        while (e->whole && GetFileType(h) == FILE_TYPE_DISK && ReadFile(h, part, sizeof part, &got, NULL) && got) {}
        CloseHandle(h);
    }
    SetEvent(e->done);
    CloseHandle(e->done);
    free(e);
    return 0;
}

int smd_answers(const char *s, size_t n, int whole) {
    static HANDLE late;
    static wchar_t where[32768];
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return 1;
    wchar_t *slash = wcsrchr(wpath, L'\\');
    size_t folder = slash ? (size_t)(slash - wpath) + 1 : 0;
    if (late) {
        int here = !wcsncmp(where, wpath, folder) && !wcschr(where + folder, L'\\');
        if (here && WaitForSingleObject(late, BRIEF) == WAIT_TIMEOUT) return 0;
        if (here || WaitForSingleObject(late, 0) != WAIT_TIMEOUT) { CloseHandle(late); late = NULL; }
    }
    Errand *e = malloc(sizeof *e);
    HANDLE done = e ? CreateEventW(NULL, TRUE, FALSE, NULL) : NULL;
    if (!done || !DuplicateHandle(GetCurrentProcess(), done, GetCurrentProcess(), &e->done, 0, FALSE, DUPLICATE_SAME_ACCESS)) {
        if (done) CloseHandle(done);
        free(e);
        return 1;
    }
    e->whole = whole;
    wcscpy(e->path, wpath);
    HANDLE thread = CreateThread(NULL, 0, errand, e, 0, NULL);
    if (!thread) { CloseHandle(e->done); CloseHandle(done); free(e); return 1; }
    CloseHandle(thread);
    if (WaitForSingleObject(done, PATIENCE) != WAIT_TIMEOUT) { CloseHandle(done); return 1; }
    if (late) CloseHandle(late);
    late = done;
    wcscpy(where, wpath);
    return 0;
}

// Notes on shares are refused, and every other drive tells what happens on it.
int smd_silent(const char *s, size_t n) { (void)s; (void)n; return 0; }
// Paths on a network drive are refused before this.
int smd_network(const char *s, size_t n) { (void)s; (void)n; return 0; }

// The note as the disk has it now, all zeros if it is not there. 0 if the disk does not say.
// Its attributes alone, so nothing is fetched from the cloud.
static int look_at(const char *p, Identity *now) {
    wchar_t wpath[4200];
    if (!to_wide_path(p, strlen(p), wpath, 4200, 0)) return 0;
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return GetLastError() == ERROR_FILE_NOT_FOUND || GetLastError() == ERROR_PATH_NOT_FOUND;
    if (!identify_handle(h, now, NULL)) memset(now, 0, sizeof *now);
    CloseHandle(h);
    return 1;
}
#include "looks.h"

int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0) || cap < 2) return -8;
    if (window_thread() && !smd_answers(s, n, 1)) return -13;
    DWORD flags = follow ? 0 : FILE_FLAG_OPEN_REPARSE_POINT;
    // Open with FILE_READ_ATTRIBUTES so a long-lived tracking/watch handle never
    // causes ERROR_SHARING_VIOLATION for external writers that open with share=0.
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, flags, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        if (e == ERROR_ACCESS_DENIED) {
            DWORD a = GetFileAttributesW(wpath);
            if (a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY))
                return -7;
        }
        return win_error(e);
    }
    DWORD attrs = 0;
    if (!identify_handle(h, id, &attrs)) {
        CloseHandle(h);
        return -7;
    }
    wchar_t hint_drive = (n >= 3 && isalpha((unsigned char)s[0]) && s[1] == ':' && (s[2] == '/' || s[2] == '\\'))
                             ? (wchar_t)towupper((unsigned char)s[0])
                             : 0;
    int prc = handle_to_utf8_path(h, hint_drive, target, cap);
    if (prc < 0) {
        CloseHandle(h);
        return prc;
    }
    size_t tlen = strlen(target);
    if (tlen + 2 <= cap)
        target[tlen + 1] = is_direct_win_path(s, n, wpath, target) ? 1 : 0;
    id->writable = (uint64_t)check_writable(wpath, target, attrs);
    int fd = slot_alloc(h, id->device, id->inode, 1, follow, hint_drive);
    if (fd < 0) {
        CloseHandle(h);
        return fd;
    }
    return fd;
}

int smd_load(int fd, const char *s, size_t n, const Identity *id, char *out, size_t len) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    HANDLE h = slot_get(fd);
    if (h == INVALID_HANDLE_VALUE) return -9;
    DWORD rflags = slot_follow(fd) ? 0 : FILE_FLAG_OPEN_REPARSE_POINT;
    HANDLE rd = ReOpenFile(h, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, 0);
    if (rd == INVALID_HANDLE_VALUE) {
        rd = CreateFileW(wpath, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                         NULL, OPEN_EXISTING, rflags, NULL);
        if (rd == INVALID_HANDLE_VALUE) return win_error(GetLastError());
    }
    Identity check;
    if (!identify_handle(rd, &check, NULL) || !same(*id, check)) {
        CloseHandle(rd);
        return -6;
    }
    while (len) {
        DWORD chunk = len > (1u << 20) ? (1u << 20) : (DWORD)len;
        DWORD got = 0;
        if (!ReadFile(rd, out, chunk, &got, NULL)) {
            DWORD e = GetLastError();
            CloseHandle(rd);
            return win_error(e);
        }
        if (!got) { CloseHandle(rd); return -6; }
        out += got;
        len -= got;
    }
    Identity a, b;
    int ok_rd = identify_handle(rd, &a, NULL) && same(*id, a);
    CloseHandle(rd);
    if (!ok_rd || !identify_handle(h, &a, NULL) || !same(*id, a)) return -6;
    HANDLE named = CreateFileW(wpath, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                               NULL, OPEN_EXISTING, rflags, NULL);
    if (named == INVALID_HANDLE_VALUE) return -6;
    int ok = identify_handle(named, &b, NULL) && same(*id, b);
    CloseHandle(named);
    return ok ? 0 : -6;
}

int smd_close(int fd) {
    HANDLE h = slot_take(fd);
    if (h == INVALID_HANDLE_VALUE) return -9;
    return CloseHandle(h) ? 0 : win_error(GetLastError());
}

int smd_last_error(void) { return (int)InterlockedExchange(&last_error, 0); }

uint64_t smd_nonce(void) {
    uint64_t v = 0;
    if (BCryptGenRandom(NULL, (PUCHAR)&v, sizeof v, BCRYPT_USE_SYSTEM_PREFERRED_RNG) != 0) abort();
    return v;
}

int smd_create(const char *s, size_t n) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    SECURITY_DESCRIPTOR sd;
    PACL dacl = NULL;
    SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, FALSE};
    if (!make_private_sd(&sd, &dacl, 0)) return -2;
    sa.lpSecurityDescriptor = &sd;
    HANDLE h = CreateFileW(wpath,
                           GENERIC_READ | GENERIC_WRITE | WRITE_DAC | FILE_READ_ATTRIBUTES | FILE_WRITE_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           &sa,
                           CREATE_NEW,
                           FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT,
                           NULL);
    DWORD create_err = h == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    if (dacl) LocalFree(dacl);
    if (h == INVALID_HANDLE_VALUE) return win_error(create_err);
    int lrc = lock_journal_handle(h);
    if (lrc < 0) {
        CloseHandle(h);
        DeleteFileW(wpath);
        return lrc;
    }
    BY_HANDLE_FILE_INFORMATION cfi;
    uint64_t cdev = 0, cino = 0;
    if (GetFileInformationByHandle(h, &cfi)) {
        cdev = (uint64_t)cfi.dwVolumeSerialNumber;
        cino = ((uint64_t)cfi.nFileIndexHigh << 32) | cfi.nFileIndexLow;
    }
    int fd = slot_alloc(h, cdev, cino, 0, 0, 0);
    if (fd < 0) {
        CloseHandle(h);
        DeleteFileW(wpath);
        return fd;
    }
    return fd;
}

int smd_write(int fd, const char *data, size_t len) {
    HANDLE h = slot_get(fd);
    if (h == INVALID_HANDLE_VALUE) return -9;
    while (len) {
        DWORD chunk = len > (1u << 20) ? (1u << 20) : (DWORD)len;
        DWORD wrote = 0;
        if (!WriteFile(h, data, chunk, &wrote, NULL)) return win_error(GetLastError());
        if (!wrote) return -9;
        data += wrote;
        len -= wrote;
    }
    return 0;
}

int smd_flush(int fd) {
    HANDLE h = slot_get(fd);
    if (h == INVALID_HANDLE_VALUE) return -9;
    return FlushFileBuffers(h) ? 0 : win_error(GetLastError());
}

enum { SMD_OWNER = 1, SMD_GROUP = 2, SMD_MODE = 4, SMD_ACL = 8, SMD_BIRTH = 16, SMD_ATTR_LIST = 32 };

static int copy_stream(const wchar_t *src_path, const wchar_t *dst_path, const wchar_t *stream) {
    size_t slen = wcslen(src_path), dlen = wcslen(dst_path), nlen = wcslen(stream);
    if (slen + nlen + 5 >= 32768 || dlen + nlen + 5 >= 32768) return 0;
    wchar_t sp[32768], dp[32768];
    memcpy(sp, src_path, slen * sizeof(wchar_t));
    memcpy(sp + slen, stream, (nlen + 1) * sizeof(wchar_t));
    memcpy(dp, dst_path, dlen * sizeof(wchar_t));
    memcpy(dp + dlen, stream, (nlen + 1) * sizeof(wchar_t));
    if (!ensure_extended_path(sp, 32768) || !ensure_extended_path(dp, 32768)) return 0;
    HANDLE in = CreateFileW(sp, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, 0, NULL);
    if (in == INVALID_HANDLE_VALUE) return 0;
    HANDLE out = CreateFileW(dp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (out == INVALID_HANDLE_VALUE) { CloseHandle(in); return 0; }
    char buf[65536];
    uint64_t total = 0;
    int ok = 1;
    for (;;) {
        DWORD got = 0;
        if (!ReadFile(in, buf, sizeof buf, &got, NULL)) { ok = 0; break; }
        if (!got) break;
        total += got;
        if (total > 64ULL * 1024 * 1024) { ok = 0; break; }
        DWORD off = 0;
        while (off < got) {
            DWORD wrote = 0;
            if (!WriteFile(out, buf + off, got - off, &wrote, NULL) || !wrote) { ok = 0; break; }
            off += wrote;
        }
        if (!ok) break;
    }
    if (ok && !FlushFileBuffers(out)) ok = 0;
    CloseHandle(out);
    CloseHandle(in);
    return ok;
}

static int copy_streams(const wchar_t *src_path, HANDLE dst_h, char *names, size_t cap) {
    wchar_t dst_path[32768];
    size_t dlen = handle_final_wide_path(dst_h, dst_path, 32768);
    if (!dlen || dlen >= 32768) { names[0] = 0; return SMD_ATTR_LIST; }
    WIN32_FIND_STREAM_DATA fdata;
    HANDLE find = FindFirstStreamW(src_path, FindStreamInfoStandard, &fdata, 0);
    if (find == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        names[0] = 0;
        if (e == ERROR_HANDLE_EOF) return 0;
        return SMD_ATTR_LIST;
    }
    size_t used = 0;
    int rc = 0;
    do {
        if (!wcscmp(fdata.cStreamName, L"::$DATA")) continue;
        if (!copy_stream(src_path, dst_path, fdata.cStreamName)) {
            int ulen = WideCharToMultiByte(CP_UTF8, 0, fdata.cStreamName, -1, NULL, 0, NULL, NULL);
            if (ulen > 0 && used + (size_t)ulen < cap) {
                WideCharToMultiByte(CP_UTF8, 0, fdata.cStreamName, -1, names + used, (int)(cap - used), NULL, NULL);
                used += (size_t)ulen;
            } else {
                rc |= SMD_ATTR_LIST;
            }
        }
    } while (FindNextStreamW(find, &fdata));
    if (GetLastError() != ERROR_HANDLE_EOF) rc |= SMD_ATTR_LIST;
    FindClose(find);
    if (used < cap) names[used] = 0;
    return rc;
}

static void slot_set(int fd, HANDLE h) {
    AcquireSRWLockExclusive(&slot_lock);
    slots[fd].h = h;
    ReleaseSRWLockExclusive(&slot_lock);
}

// Encrypt the still empty new file for everyone who can read the note. Windows does that only while
// nobody has the file open, so it is closed and opened again. In between, and after a failure, the
// slot holds an event: closing it works, writing text to it doesn't. With `own`, the file is encrypted
// for this user alone if the note's keys can't be copied. CopyFileEx does it in the same order.
static int encrypt_like(const wchar_t *src_path, int fd, HANDLE *dst_h, int own) {
    BY_HANDLE_FILE_INFORMATION was, now;
    wchar_t path[32768];
    if (!GetFileInformationByHandle(*dst_h, &was)) return win_error(GetLastError());
    if (was.dwFileAttributes & FILE_ATTRIBUTE_ENCRYPTED) return 0;
    if (was.nFileSizeHigh || was.nFileSizeLow) return -12;
    size_t len = handle_final_wide_path(*dst_h, path, 32768);
    if (!len) return -8;
    const wchar_t *dst_path = len - 4 < 240 ? path + 4 : path;
    HANDLE closed = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (!closed) return win_error(GetLastError());
    slot_set(fd, closed);
    CloseHandle(*dst_h);
    *dst_h = closed;
    DWORD e = DuplicateEncryptionInfoFile(src_path, dst_path, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (own && (e != ERROR_SUCCESS || !(GetFileAttributesW(dst_path) & FILE_ATTRIBUTE_ENCRYPTED)))
        e = EncryptFileW(dst_path) ? ERROR_SUCCESS : GetLastError();
    if (e != ERROR_SUCCESS) {
        int rc = win_error(e);
        return rc == -1 || rc == -3 || rc == -6 ? rc : -12;
    }
    HANDLE h = CreateFileW(dst_path,
                           GENERIC_READ | GENERIC_WRITE | WRITE_DAC | FILE_READ_ATTRIBUTES | FILE_WRITE_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (h == INVALID_HANDLE_VALUE) return win_error(GetLastError());
    int rc = lock_journal_handle(h);
    if (!rc && (!GetFileInformationByHandle(h, &now) || now.dwVolumeSerialNumber != was.dwVolumeSerialNumber ||
                now.nFileIndexHigh != was.nFileIndexHigh || now.nFileIndexLow != was.nFileIndexLow)) rc = -6;
    if (!rc && !(now.dwFileAttributes & FILE_ATTRIBUTE_ENCRYPTED)) rc = -12;
    if (rc) { CloseHandle(h); return rc; }
    slot_set(fd, h);
    CloseHandle(closed);
    *dst_h = h;
    return 0;
}

int smd_encrypt(int fd, const char *s, size_t n) {
    wchar_t like[32768];
    if (!to_wide_path(s, n, like, 32768, 0)) return -8;
    HANDLE h = slot_get(fd);
    return h == INVALID_HANDLE_VALUE ? -9 : encrypt_like(like, fd, &h, 1);
}

int smd_metadata(int fd, const char *s, size_t n, const Identity *expected, char *names, size_t cap) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0) || !cap) return -8;
    HANDLE dst_h = slot_get(fd);
    if (dst_h == INVALID_HANDLE_VALUE) return -9;
    HANDLE src = CreateFileW(wpath, GENERIC_READ | READ_CONTROL,
                             FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                             NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (src == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        if (e == ERROR_ACCESS_DENIED) {
            DWORD a = GetFileAttributesW(wpath);
            if (a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY))
                return -7;
        }
        return win_error(e);
    }
    int rc = -6;
    Identity st;
    DWORD src_attrs = 0;
    BY_HANDLE_FILE_INFORMATION src_info, dst_info;
    if (!GetFileInformationByHandle(src, &src_info)) goto done;
    if (src_info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) { rc = -7; goto done; }
    if (!identify_handle(src, &st, &src_attrs)) { rc = -7; goto done; }
    if (src_attrs & FILE_ATTRIBUTE_READONLY) { rc = -2; goto done; }
    {
        HANDLE wh = CreateFileW(wpath, FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES,
                                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
        if (wh == INVALID_HANDLE_VALUE) {
            DWORD we = GetLastError();
            if (we == ERROR_ACCESS_DENIED || we == ERROR_WRITE_PROTECT) { rc = -2; goto done; }
        } else {
            CloseHandle(wh);
        }
    }
    if (!same(*expected, st)) goto done;
    if (src_attrs & FILE_ATTRIBUTE_ENCRYPTED) {
        rc = encrypt_like(wpath, fd, &dst_h, 0);
        if (rc < 0) goto done;
    } else if (src_attrs & FILE_ATTRIBUTE_COMPRESSED) {
        // Only about space, so a refusal doesn't matter.
        USHORT format = COMPRESSION_FORMAT_DEFAULT;
        DWORD got = 0;
        DeviceIoControl(dst_h, FSCTL_SET_COMPRESSION, &format, sizeof format, NULL, 0, &got, NULL);
    }

    names[0] = 0;
    rc = copy_streams(wpath, dst_h, names, cap);

    // Copy creation time and verify it actually persisted on this volume.
    if (!SetFileTime(dst_h, &src_info.ftCreationTime, NULL, NULL) ||
        !GetFileInformationByHandle(dst_h, &dst_info) ||
        ft_u64(dst_info.ftCreationTime) != ft_u64(src_info.ftCreationTime)) {
        rc |= SMD_BIRTH;
    }

    // Copy ordinary file attributes (hidden/system/archive/not-content-indexed).
    DWORD keep_mask = FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM | FILE_ATTRIBUTE_ARCHIVE | FILE_ATTRIBUTE_NOT_CONTENT_INDEXED;
    DWORD want_attrs = src_attrs & keep_mask;
    if (want_attrs) {
        FILE_BASIC_INFO bi;
        memset(&bi, 0, sizeof bi);
        bi.FileAttributes = want_attrs;
        if (!SetFileInformationByHandle(dst_h, FileBasicInfo, &bi, sizeof bi)) rc |= SMD_MODE;
    }

    // Copy owner and DACL from source without breaking NTFS inheritance or widening permissions on failure.
    PSID src_owner = NULL, dst_owner = NULL;
    PACL src_dacl = NULL;
    PSECURITY_DESCRIPTOR src_sd = NULL, dst_sd = NULL;
    DWORD sec_rc = GetSecurityInfo(src, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
                                   &src_owner, NULL, &src_dacl, NULL, &src_sd);
    if (sec_rc == ERROR_SUCCESS) {
        if (src_owner &&
            GetSecurityInfo(dst_h, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION, &dst_owner, NULL, NULL, NULL, &dst_sd) == ERROR_SUCCESS &&
            dst_owner && !EqualSid(src_owner, dst_owner)) {
            if (SetSecurityInfo(dst_h, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION, src_owner, NULL, NULL, NULL) != ERROR_SUCCESS)
                rc |= SMD_OWNER;
        }
        if (rc & SMD_OWNER) {
            // Owner changed; keep the private DACL from smd_create rather than widening access.
            rc |= SMD_ACL;
        } else if (src_dacl) {
            SECURITY_DESCRIPTOR_CONTROL ctrl = 0;
            DWORD sd_rev = 0;
            int protected_dacl = !GetSecurityDescriptorControl(src_sd, &ctrl, &sd_rev) || (ctrl & SE_DACL_PROTECTED);
            if (protected_dacl) {
                if (SetSecurityInfo(dst_h, SE_FILE_OBJECT, DACL_SECURITY_INFORMATION | PROTECTED_DACL_SECURITY_INFORMATION,
                                    NULL, NULL, src_dacl, NULL) != ERROR_SUCCESS) {
                    rc |= SMD_ACL;
                }
            } else {
                // Source inherits permissions from its parent directory. Apply only explicit (non-inherited)
                // ACEs with UNPROTECTED_DACL_SECURITY_INFORMATION so NTFS preserves inheritance cleanly.
                ACL_SIZE_INFORMATION asi;
                ACL_REVISION_INFORMATION ari;
                DWORD acl_rev = ACL_REVISION;
                if (GetAclInformation(src_dacl, &ari, sizeof ari, AclRevisionInformation))
                    acl_rev = ari.AclRevision;
                if (!GetAclInformation(src_dacl, &asi, sizeof asi, AclSizeInformation)) {
                    rc |= SMD_ACL;
                } else {
                    DWORD exp_bytes = sizeof(ACL);
                    for (DWORD i = 0; i < asi.AceCount; i++) {
                        LPVOID ace = NULL;
                        if (GetAce(src_dacl, i, &ace)) {
                            ACE_HEADER *hdr = (ACE_HEADER *)ace;
                            if (!(hdr->AceFlags & INHERITED_ACE)) exp_bytes += hdr->AceSize;
                        }
                    }
                    PACL exp_acl = (PACL)malloc(exp_bytes);
                    if (!exp_acl || !InitializeAcl(exp_acl, exp_bytes, acl_rev)) {
                        rc |= SMD_ACL;
                    } else {
                        int add_ok = 1;
                        for (DWORD i = 0; i < asi.AceCount; i++) {
                            LPVOID ace = NULL;
                            if (GetAce(src_dacl, i, &ace)) {
                                ACE_HEADER *hdr = (ACE_HEADER *)ace;
                                if (!(hdr->AceFlags & INHERITED_ACE)) {
                                    if (!AddAce(exp_acl, acl_rev, MAXDWORD, ace, hdr->AceSize)) {
                                        add_ok = 0;
                                        break;
                                    }
                                }
                            }
                        }
                        if (!add_ok || SetSecurityInfo(dst_h, SE_FILE_OBJECT,
                                                       DACL_SECURITY_INFORMATION | UNPROTECTED_DACL_SECURITY_INFORMATION,
                                                       NULL, NULL, exp_acl, NULL) != ERROR_SUCCESS) {
                            rc |= SMD_ACL;
                        }
                    }
                    free(exp_acl);
                }
            }
        }
    } else if (sec_rc != ERROR_NOT_SUPPORTED && sec_rc != ERROR_CALL_NOT_IMPLEMENTED) {
        rc |= SMD_ACL;
    }
    if (dst_sd) LocalFree(dst_sd);
    if (src_sd) LocalFree(src_sd);

done:
    CloseHandle(src);
    return rc;
}

static int same_file_by_path(const wchar_t *a, const wchar_t *b) {
    HANDLE ha = CreateFileW(a, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (ha == INVALID_HANDLE_VALUE) return 0;
    HANDLE hb = CreateFileW(b, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (hb == INVALID_HANDLE_VALUE) { CloseHandle(ha); return 0; }
    BY_HANDLE_FILE_INFORMATION ia, ib;
    int eq = GetFileInformationByHandle(ha, &ia) && GetFileInformationByHandle(hb, &ib) &&
             ia.dwVolumeSerialNumber == ib.dwVolumeSerialNumber &&
             ia.nFileIndexHigh == ib.nFileIndexHigh && ia.nFileIndexLow == ib.nFileIndexLow &&
             ia.nNumberOfLinks == 1 && ib.nNumberOfLinks == 1;
    CloseHandle(hb);
    CloseHandle(ha);
    return eq;
}

static int parent_wide(const wchar_t *p, wchar_t *out, size_t cap) {
    const wchar_t *slash = wcsrchr(p, L'\\');
    if (!slash) return 0;
    size_t len = (slash > p && slash[-1] == L':') ? (size_t)(slash - p + 1) : (size_t)(slash - p);
    if (!len || len + 1 > cap) return 0;
    memcpy(out, p, len * sizeof(wchar_t));
    out[len] = 0;
    return 1;
}

static int same_parent_dir(const wchar_t *a, const wchar_t *b) {
    wchar_t pa[32768], pb[32768];
    if (!parent_wide(a, pa, 32768) || !parent_wide(b, pb, 32768)) return 0;
    HANDLE ha = CreateFileW(pa, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (ha == INVALID_HANDLE_VALUE) return 0;
    HANDLE hb = CreateFileW(pb, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (hb == INVALID_HANDLE_VALUE) { CloseHandle(ha); return 0; }
    BY_HANDLE_FILE_INFORMATION ia, ib;
    int eq = GetFileInformationByHandle(ha, &ia) && GetFileInformationByHandle(hb, &ib) &&
             (ia.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
             (ib.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
             ia.dwVolumeSerialNumber == ib.dwVolumeSerialNumber &&
             ia.nFileIndexHigh == ib.nFileIndexHigh && ia.nFileIndexLow == ib.nFileIndexLow;
    CloseHandle(hb);
    CloseHandle(ha);
    if (eq) return 1;
    return 0;
}

static int is_wine(void) {
    static int cached = -1;
    if (cached < 0) {
        HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
        cached = (ntdll && GetProcAddress(ntdll, "wine_get_version")) ? 1 : 0;
    }
    return cached;
}

// Windows has no atomic two-file exchange syscall (unlike macOS RENAME_SWAP and Linux RENAME_EXCHANGE).
// Returning -5 (Unsupported) for op==1 makes shared store.save take its step_in() path using
// exclusive renames, which never overwrite another writer.
// On real Windows (NTFS/exFAT/FAT32), MoveFileExW without MOVEFILE_REPLACE_EXISTING is a single
// atomic kernel FileRenameInformation(ReplaceIfExists=FALSE) operation that never overwrites
// an existing destination and never creates a temporary links==2 hard link state.
// Under Wine, MoveFileExW has a TOCTOU overwrite window over POSIX rename(), so Wine publishes
// closed files via atomic CreateHardLinkW + DeleteFileW and returns -5 (Unsupported) instead of
// falling back to non-atomic MoveFileExW if hard links are unsupported on the volume.
static int move_exclusive_atomic(const wchar_t *x, const wchar_t *y) {
    if (!is_wine()) {
        if (MoveFileExW(x, y, MOVEFILE_WRITE_THROUGH)) return 0;
        return win_error(GetLastError());
    }
    int try_link = 0;
    int held_open = 0;
    HANDLE xh = CreateFileW(x, FILE_READ_ATTRIBUTES | DELETE,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (xh == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        if (e == ERROR_SHARING_VIOLATION || e == ERROR_LOCK_VIOLATION ||
            e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND)
            return win_error(e);
    } else {
        BY_HANDLE_FILE_INFORMATION fi;
        if (GetFileInformationByHandle(xh, &fi)) {
            uint64_t dev = (uint64_t)fi.dwVolumeSerialNumber;
            uint64_t ino = ((uint64_t)fi.nFileIndexHigh << 32) | fi.nFileIndexLow;
            DWORD block = FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_READONLY;
            held_open = slot_has_open(dev, ino);
            if (!(fi.dwFileAttributes & block) && !held_open)
                try_link = 1;
        }
        CloseHandle(xh);
    }
    if (try_link) {
        if (CreateHardLinkW(y, x, NULL)) {
            if (DeleteFileW(x)) return 0;
            // Once y is linked, never retry or unlink y; report failure so caller preserves both.
            return win_error(GetLastError());
        }
        DWORD err = GetLastError();
        if (err == ERROR_NOT_SUPPORTED || err == ERROR_INVALID_FUNCTION)
            return -5;
        return win_error(err);
    }
    if (!held_open) return -5;
    if (MoveFileExW(x, y, MOVEFILE_WRITE_THROUGH)) return 0;
    return win_error(GetLastError());
}

void smd_pause(uint32_t ms) { Sleep(ms); }

int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) {
    wchar_t x[32768], y[32768];
    if (!to_wide_path(a, an, x, 32768, 0) || !to_wide_path(b, bn, y, 32768, 0)) return -8;
    if (op == 1) return -5;
    if (op == 2) return CreateHardLinkW(y, x, NULL) ? 0 : win_error(GetLastError());
    // Case-only rename on a case-insensitive volume: allow only when both paths are literally
    // the same single-linked file in the same directory (even if one path used an 8.3 short name).
    // Never pass MOVEFILE_REPLACE_EXISTING.
    const wchar_t *xb = wcsrchr(x, L'\\');
    const wchar_t *yb = wcsrchr(y, L'\\');
    if (xb && yb && !_wcsicmp(xb + 1, yb + 1) && wcscmp(xb + 1, yb + 1) &&
        same_parent_dir(x, y) && same_file_by_path(x, y)) {
        size_t plen = (size_t)(xb - x + 1);
        size_t yblen = wcslen(yb + 1);
        if (plen + yblen + 1 >= 32768) return -8;
        wchar_t y_same[32768];
        memcpy(y_same, x, plen * sizeof(wchar_t));
        memcpy(y_same + plen, yb + 1, (yblen + 1) * sizeof(wchar_t));
        if (!ensure_extended_path(y_same, 32768)) return -8;
        if (MoveFileExW(x, y_same, MOVEFILE_WRITE_THROUGH)) {
            HANDLE ch = CreateFileW(y_same, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                    NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
            int changed = 0;
            if (ch != INVALID_HANDLE_VALUE) {
                wchar_t final_path[32768];
                size_t fn = handle_final_wide_path(ch, final_path, 32768);
                const wchar_t *fb = fn ? wcsrchr(final_path, L'\\') : NULL;
                if (fb && !wcscmp(fb + 1, yb + 1)) changed = 1;
                CloseHandle(ch);
            }
            if (changed) return 0;
        } else {
            DWORD err = GetLastError();
            if (err != ERROR_ALREADY_EXISTS && err != ERROR_FILE_EXISTS)
                return win_error(err);
        }
        if (plen + 48 >= 32768) return -8;
        wchar_t mid[32768];
        memcpy(mid, x, plen * sizeof(wchar_t));
        swprintf(mid + plen, 48, L".simplemd-case-%016llx", (unsigned long long)smd_nonce());
        if (!ensure_extended_path(mid, 32768)) return -8;
        int mrc = move_exclusive_atomic(x, mid);
        if (mrc < 0) return mrc;
        int drc = move_exclusive_atomic(mid, y_same);
        if (drc == 0) return 0;
        move_exclusive_atomic(mid, x);
        return drc;
    }
    return move_exclusive_atomic(x, y);
}

int smd_remove(const char *s, size_t n) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES | DELETE,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        return win_error(GetLastError());
    }
    uint64_t dev = 0, ino = 0;
    int have_id = 0, held_by_us = 0;
    BY_HANDLE_FILE_INFORMATION fi;
    if (GetFileInformationByHandle(h, &fi)) {
        if (fi.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_READONLY)) {
            CloseHandle(h);
            return -2;
        }
        if (fi.nNumberOfLinks == 1) {
            dev = (uint64_t)fi.dwVolumeSerialNumber;
            ino = ((uint64_t)fi.nFileIndexHigh << 32) | fi.nFileIndexLow;
            have_id = 1;
            held_by_us = slot_has_open(dev, ino);
        }
    }
    // If our own process holds an open handle to this file (e.g. Watch or Journal),
    // Wine 9 defers POSIX unlink until handle close while leaving the name openable.
    // Detach via this open handle BEFORE marking delete-on-close so wpath is freed
    // atomically and we never touch wpath again after it becomes available.
    if (held_by_us) {
        wchar_t *slash = wcsrchr(wpath, L'\\');
        if (slash) {
            size_t plen = (size_t)(slash - wpath + 1);
            if (plen + 48 < 32768) {
                wchar_t gone[32768];
                memcpy(gone, wpath, plen * sizeof(wchar_t));
                swprintf(gone + plen, 48, L".simplemd-rm-%016llx", (unsigned long long)smd_nonce());
                if (ensure_extended_path(gone, 32768)) {
                    size_t glen = wcslen(gone);
                    size_t sz = sizeof(FILE_RENAME_INFO) + glen * sizeof(wchar_t);
                    FILE_RENAME_INFO *ri = (FILE_RENAME_INFO *)calloc(1, sz);
                    if (ri) {
                        ri->ReplaceIfExists = FALSE;
                        ri->RootDirectory = NULL;
                        ri->FileNameLength = (DWORD)(glen * sizeof(wchar_t));
                        memcpy(ri->FileName, gone, (glen + 1) * sizeof(wchar_t));
                        SetFileInformationByHandle(h, FileRenameInfo, ri, (DWORD)sz);
                        free(ri);
                    }
                }
            }
        }
    }
    FILE_DISPOSITION_INFO di = {TRUE};
    BOOL ok = SetFileInformationByHandle(h, FileDispositionInfo, &di, sizeof di);
    DWORD err = ok ? 0 : GetLastError();
    CloseHandle(h);
    if (!ok) return win_error(err);
    if (have_id) slot_mark_removed(dev, ino);
    return 0;
}

int smd_sync(const char *s, size_t n) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    HANDLE h = CreateFileW(wpath, FILE_LIST_DIRECTORY | FILE_ADD_FILE,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        if (e == ERROR_ACCESS_DENIED) {
            // Read-only verify that the directory exists.
            DWORD a = GetFileAttributesW(wpath);
            if (a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY)) return 0;
        }
        return win_error(e);
    }
    BY_HANDLE_FILE_INFORMATION dinfo;
    if (!GetFileInformationByHandle(h, &dinfo) || !(dinfo.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) {
        CloseHandle(h);
        return -1;
    }
    int rc = 0;
    if (!FlushFileBuffers(h)) {
        DWORD e = GetLastError();
        // Windows denies non-admin FlushFileBuffers on directory handles; MoveFileExW(MOVEFILE_WRITE_THROUGH)
        // flushes directory metadata updates to the NTFS journal.
        if (e != ERROR_ACCESS_DENIED && e != ERROR_INVALID_FUNCTION && e != ERROR_INVALID_HANDLE)
            rc = win_error(e);
    }
    CloseHandle(h);
    return rc;
}

int smd_private(const char *s, size_t n) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 1)) return -8;
    SECURITY_DESCRIPTOR sd;
    PACL dacl = NULL;
    SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, FALSE};
    if (!make_private_sd(&sd, &dacl, 1)) return -2;
    sa.lpSecurityDescriptor = &sd;
    BOOL created = CreateDirectoryW(wpath, &sa);
    DWORD err = created ? 0 : GetLastError();
    if (!created && err != ERROR_ALREADY_EXISTS) {
        LocalFree(dacl);
        return win_error(err);
    }
    DWORD attrs = GetFileAttributesW(wpath);
    if (attrs == INVALID_FILE_ATTRIBUTES || !(attrs & FILE_ATTRIBUTE_DIRECTORY) || (attrs & FILE_ATTRIBUTE_REPARSE_POINT)) {
        LocalFree(dacl);
        return -2;
    }
    if (!created) {
        DWORD sirc = SetNamedSecurityInfoW(wpath, SE_FILE_OBJECT, DACL_SECURITY_INFORMATION | PROTECTED_DACL_SECURITY_INFORMATION,
                                           NULL, NULL, dacl, NULL);
        if (sirc != ERROR_SUCCESS && sirc != ERROR_NOT_SUPPORTED && sirc != ERROR_CALL_NOT_IMPLEMENTED) {
            LocalFree(dacl);
            return -2;
        }
    }
    LocalFree(dacl);
    return 0;
}

int smd_claim(const char *s, size_t n) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    HANDLE h = CreateFileW(wpath, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (h == INVALID_HANDLE_VALUE) return win_error(GetLastError());
    int lrc = lock_journal_handle(h);
    if (lrc < 0) {
        CloseHandle(h);
        return lrc;
    }
    Identity id;
    if (!identify_handle(h, &id, NULL) || id.links != 1) {
        CloseHandle(h);
        return -2;
    }
    int fd = slot_alloc(h, id.device, id.inode, 0, 0, 0);
    if (fd < 0) {
        CloseHandle(h);
        return fd;
    }
    return fd;
}

static int is_removed_tombstone(HANDLE h) {
    wchar_t buf[32768];
    size_t n = handle_final_wide_path(h, buf, 32768);
    if (!n || n >= 32768) return 0;
    const wchar_t *slash = wcsrchr(buf, L'\\');
    return slash && wcsncmp(slash + 1, L".simplemd-rm-", 13) == 0;
}

int smd_locate(int fd, char *out, size_t cap) {
    if (fd <= 0 || cap < 2) return -9;
    AcquireSRWLockShared(&slot_lock);
    HANDLE h = (size_t)fd < slot_cap && slots[fd].h ? slots[fd].h : INVALID_HANDLE_VALUE;
    int removed = (size_t)fd < slot_cap ? slots[fd].removed : 0;
    wchar_t hint_drive = (size_t)fd < slot_cap ? slots[fd].hint_drive : 0;
    uint64_t orig_dev = (size_t)fd < slot_cap ? slots[fd].device : 0;
    uint64_t orig_ino = (size_t)fd < slot_cap ? slots[fd].inode : 0;
    ReleaseSRWLockShared(&slot_lock);
    if (h == INVALID_HANDLE_VALUE) return -9;
    if (removed) return -1;
    BY_HANDLE_FILE_INFORMATION info;
    memset(&info, 0, sizeof info);
    if (!GetFileInformationByHandle(h, &info)) return -9;
    if (!info.nNumberOfLinks || is_removed_tombstone(h)) return -1;
    FILE_STANDARD_INFO si;
    if (GetFileInformationByHandleEx(h, FileStandardInfo, &si, sizeof si) && si.DeletePending) return -1;

    uint64_t want_ino = orig_ino ? orig_ino : (((uint64_t)info.nFileIndexHigh << 32) | info.nFileIndexLow);
    uint64_t want_dev = orig_dev ? orig_dev : (uint64_t)info.dwVolumeSerialNumber;

    // Re-open by FileId via the volume root handle so renamed or moved files always
    // report their live path even when an older handle's cached path is stale (e.g. under Wine).
    HANDLE fresh = INVALID_HANDLE_VALUE;
    wchar_t hint_buf[32768];
    size_t hlen = handle_final_wide_path(h, hint_buf, 32768);
    if (hlen >= 7 && hint_buf[5] == L':') {
        wchar_t vol_root[4] = {hint_buf[4], L':', L'\\', 0};
        HANDLE vh = CreateFileW(vol_root, FILE_READ_ATTRIBUTES,
                                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
        if (vh != INVALID_HANDLE_VALUE) {
            FILE_ID_DESCRIPTOR fid;
            memset(&fid, 0, sizeof fid);
            fid.dwSize = sizeof fid;
            fid.Type = FileIdType;
            fid.FileId.LowPart = (DWORD)(want_ino & 0xFFFFFFFFULL);
            fid.FileId.HighPart = (LONG)(want_ino >> 32);
            fresh = OpenFileById(vh, &fid, FILE_READ_ATTRIBUTES,
                                 FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, 0);
            DWORD err = fresh == INVALID_HANDLE_VALUE ? GetLastError() : 0;
            CloseHandle(vh);
            if (fresh == INVALID_HANDLE_VALUE &&
                (err == ERROR_FILE_NOT_FOUND || err == ERROR_PATH_NOT_FOUND))
                return -1;
        }
    }
    HANDLE query_h = h;
    if (fresh != INVALID_HANDLE_VALUE) {
        if (is_removed_tombstone(fresh)) {
            CloseHandle(fresh);
            return -1;
        }
        query_h = fresh;
    }
    int rc = handle_to_utf8_path(query_h, hint_drive, out, cap);
    if (fresh != INVALID_HANDLE_VALUE) CloseHandle(fresh);
    if (rc < 0) return rc;
    wchar_t wpath[32768];
    if (!to_wide_path(out, strlen(out), wpath, 32768, 0)) return -1;
    HANDLE check = CreateFileW(wpath, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                               NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (check == INVALID_HANDLE_VALUE) return -1;
    BY_HANDLE_FILE_INFORMATION ci;
    memset(&ci, 0, sizeof ci);
    int ok = GetFileInformationByHandle(check, &ci) &&
             (uint64_t)ci.dwVolumeSerialNumber == want_dev &&
             (((uint64_t)ci.nFileIndexHigh << 32) | ci.nFileIndexLow) == want_ino;
    CloseHandle(check);
    return ok ? 0 : -1;
}

int smd_elsewhere(const char *s, size_t n, const Identity *id) {
    // First check any open reader handle (e.g. Disk.track / Watch) for exact nlink / DeletePending.
    AcquireSRWLockShared(&slot_lock);
    for (size_t i = 1; i < slot_cap; i++) {
        if (slots[i].is_reader && slots[i].h && slots[i].h != INVALID_HANDLE_VALUE &&
            slots[i].device == id->device && slots[i].inode == id->inode) {
            BY_HANDLE_FILE_INFORMATION info;
            memset(&info, 0, sizeof info);
            if (GetFileInformationByHandle(slots[i].h, &info) &&
                (((uint64_t)info.nFileIndexHigh << 32) | info.nFileIndexLow) == id->inode) {
                FILE_STANDARD_INFO si;
                int pending = GetFileInformationByHandleEx(slots[i].h, FileStandardInfo, &si, sizeof si) && si.DeletePending;
                int gone = slots[i].removed || info.nNumberOfLinks == 0 || pending || is_removed_tombstone(slots[i].h);
                ReleaseSRWLockShared(&slot_lock);
                return gone ? 0 : 1;
            }
        }
    }
    ReleaseSRWLockShared(&slot_lock);

    // Otherwise query the volume via OpenFileById using a directory handle hint (unprivileged on NTFS and Wine).
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return 1;
    wchar_t *slash = wcsrchr(wpath, L'\\');
    if (!slash) return 1;
    if (slash > wpath && slash[-1] == L':') slash[1] = 0;
    else *slash = 0;
    HANDLE dh = CreateFileW(wpath, FILE_READ_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (dh == INVALID_HANDLE_VALUE) return 1;
    BY_HANDLE_FILE_INFORMATION dinfo;
    if (!GetFileInformationByHandle(dh, &dinfo) || (uint64_t)dinfo.dwVolumeSerialNumber != id->device) {
        CloseHandle(dh);
        return 1;
    }
    DWORD fs_flags = 0;
    int supports_id = GetVolumeInformationByHandleW(dh, NULL, 0, NULL, NULL, &fs_flags, NULL, 0) &&
                      (fs_flags & FILE_SUPPORTS_OPEN_BY_FILE_ID);
    FILE_ID_DESCRIPTOR fid;
    memset(&fid, 0, sizeof fid);
    fid.dwSize = sizeof fid;
    fid.Type = FileIdType;
    fid.FileId.LowPart = (DWORD)(id->inode & 0xFFFFFFFFULL);
    fid.FileId.HighPart = (LONG)(id->inode >> 32);
    HANDLE h = OpenFileById(dh, &fid, FILE_READ_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, 0);
    DWORD err = h == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    CloseHandle(dh);
    if (h == INVALID_HANDLE_VALUE) {
        // Only answer 0 when the volume definitively reports the FileId does not exist.
        // ERROR_INVALID_PARAMETER means missing only on volumes that support OpenFileById (e.g. NTFS);
        // on FAT/exFAT or unsupported volumes it must answer 1 so the editor asks instead of merging.
        if (err == ERROR_FILE_NOT_FOUND || err == ERROR_PATH_NOT_FOUND) return 0;
        if (err == ERROR_INVALID_PARAMETER && supports_id) return 0;
        return 1;
    }
    BY_HANDLE_FILE_INFORMATION fi;
    FILE_STANDARD_INFO si;
    int exists = 1;
    if (GetFileInformationByHandle(h, &fi)) {
        int pending = GetFileInformationByHandleEx(h, FileStandardInfo, &si, sizeof si) && si.DeletePending;
        uint64_t f_ino = ((uint64_t)fi.nFileIndexHigh << 32) | fi.nFileIndexLow;
        exists = !pending && !is_removed_tombstone(h) && fi.nNumberOfLinks > 0 && f_ino == id->inode &&
                 (int64_t)ft_u64(fi.ftCreationTime) == id->created;
    }
    CloseHandle(h);
    return exists ? 1 : 0;
}

int smd_verify_name(int fd, const char *s, size_t n) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    HANDLE h = slot_get(fd);
    if (h == INVALID_HANDLE_VALUE) return -9;
    BY_HANDLE_FILE_INFORMATION held, named;
    if (!GetFileInformationByHandle(h, &held)) return win_error(GetLastError());
    FILE_STANDARD_INFO si;
    if (GetFileInformationByHandleEx(h, FileStandardInfo, &si, sizeof si) && si.DeletePending) return -6;
    HANDLE nh = CreateFileW(wpath, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (nh == INVALID_HANDLE_VALUE) return win_error(GetLastError());
    BOOL ok = GetFileInformationByHandle(nh, &named);
    CloseHandle(nh);
    if (!ok) return -6;
    return held.nNumberOfLinks == 1 &&
           held.dwVolumeSerialNumber == named.dwVolumeSerialNumber &&
           held.nFileIndexHigh == named.nFileIndexHigh &&
           held.nFileIndexLow == named.nFileIndexLow ? 0 : -6;
}

int smd_remove_version(const char *s, size_t n, const Identity *expected) {
    wchar_t wpath[32768];
    if (!to_wide_path(s, n, wpath, 32768, 0)) return -8;
    wchar_t *slash = wcsrchr(wpath, L'\\');
    if (!slash) return -8;
    size_t plen = (size_t)(slash - wpath + 1);
    wchar_t tmp_dir[32768], tmp_old[32768];
    SECURITY_DESCRIPTOR sd;
    PACL dacl = NULL;
    SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, FALSE};
    if (make_private_sd(&sd, &dacl, 1)) sa.lpSecurityDescriptor = &sd;
    int created = 0;
    for (int attempt = 0; attempt < 8; attempt++) {
        uint64_t nonce = smd_nonce();
        if (plen + 52 >= 32768) { if (dacl) LocalFree(dacl); return -8; }
        memcpy(tmp_dir, wpath, plen * sizeof(wchar_t));
        swprintf(tmp_dir + plen, 48, L".simplemd-%016llx", (unsigned long long)nonce);
        if (!ensure_extended_path(tmp_dir, 32768)) { if (dacl) LocalFree(dacl); return -8; }
        if (CreateDirectoryW(tmp_dir, sa.lpSecurityDescriptor ? &sa : NULL)) { created = 1; break; }
        if (GetLastError() != ERROR_ALREADY_EXISTS) {
            DWORD e = GetLastError();
            if (dacl) LocalFree(dacl);
            return win_error(e);
        }
    }
    if (dacl) LocalFree(dacl);
    if (!created) return -4;
    size_t dlen = wcslen(tmp_dir);
    if (dlen + 10 >= 32768) { RemoveDirectoryW(tmp_dir); return -8; }
    memcpy(tmp_old, tmp_dir, dlen * sizeof(wchar_t));
    memcpy(tmp_old + dlen, L"\\old", 5 * sizeof(wchar_t));
    if (!ensure_extended_path(tmp_old, 32768)) { RemoveDirectoryW(tmp_dir); return -8; }

    int rc = 0;
    if (!MoveFileExW(wpath, tmp_old, MOVEFILE_WRITE_THROUGH)) {
        rc = win_error(GetLastError());
    } else {
        HANDLE h = CreateFileW(tmp_old, FILE_READ_ATTRIBUTES | DELETE,
                               FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                               NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
        Identity st;
        int match = 0;
        if (h != INVALID_HANDLE_VALUE) {
            if (identify_handle(h, &st, NULL) &&
                st.device == expected->device &&
                st.inode == expected->inode &&
                st.size == expected->size &&
                st.modified == expected->modified &&
                st.mode == expected->mode &&
                st.links == expected->links) {
                match = 1;
            }
            CloseHandle(h);
        }
        if (match) {
            if (!DeleteFileW(tmp_old)) {
                move_exclusive_atomic(tmp_old, wpath);
                rc = -6;
            }
        } else {
            move_exclusive_atomic(tmp_old, wpath);
            rc = -6;
        }
    }
    RemoveDirectoryW(tmp_dir);
    return rc;
}

int smd_reserve(const char *s, size_t n, uint64_t bytes, int replacing) {
    wchar_t wdir[32768], lock_path[32768], pattern[32768];
    if (!to_wide_path(s, n, wdir, 32768, 0)) return -8;
    if (bytes > 536870912ULL) return -11;
    size_t dlen = wcslen(wdir);
    size_t prefix = (dlen > 0 && wdir[dlen - 1] == L'\\') ? dlen - 1 : dlen;
    if (prefix + 24 >= 32768) return -8;
    memcpy(lock_path, wdir, prefix * sizeof(wchar_t));
    memcpy(lock_path + prefix, L"\\.reserve.lock", 15 * sizeof(wchar_t));
    if (!ensure_extended_path(lock_path, 32768)) return -8;
    SECURITY_DESCRIPTOR lsd;
    PACL ldacl = NULL;
    SECURITY_ATTRIBUTES lsa = {sizeof lsa, NULL, FALSE};
    if (make_private_sd(&lsd, &ldacl, 0)) lsa.lpSecurityDescriptor = &lsd;
    HANDLE lh = CreateFileW(lock_path, GENERIC_READ | GENERIC_WRITE,
                            FILE_SHARE_READ | FILE_SHARE_WRITE,
                            lsa.lpSecurityDescriptor ? &lsa : NULL,
                            OPEN_ALWAYS, FILE_ATTRIBUTE_HIDDEN | FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    DWORD lerr = lh == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    if (ldacl) LocalFree(ldacl);
    if (lh == INVALID_HANDLE_VALUE) return win_error(lerr);
    BY_HANDLE_FILE_INFORMATION linfo;
    if (!GetFileInformationByHandle(lh, &linfo) ||
        (linfo.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT))) {
        CloseHandle(lh);
        return -2;
    }
    OVERLAPPED ov;
    memset(&ov, 0, sizeof ov);
    if (!LockFileEx(lh, LOCKFILE_EXCLUSIVE_LOCK, 0, 1, 0, &ov)) {
        DWORD e = GetLastError();
        CloseHandle(lh);
        return win_error(e);
    }
    BY_HANDLE_FILE_INFORMATION prior;
    int have_prior = 0;
    if (replacing >= 0) {
        HANDLE rh = slot_get(replacing);
        if (rh == INVALID_HANDLE_VALUE || !GetFileInformationByHandle(rh, &prior)) {
            CloseHandle(lh);
            return -9;
        }
        have_prior = 1;
    }
    memcpy(pattern, wdir, prefix * sizeof(wchar_t));
    memcpy(pattern + prefix, L"\\draft-*.smd", 13 * sizeof(wchar_t));
    if (!ensure_extended_path(pattern, 32768)) { CloseHandle(lh); return -8; }
    WIN32_FIND_DATAW fdata;
    HANDLE find = FindFirstFileW(pattern, &fdata);
    int status = 0;
    unsigned count = 0;
    if (find != INVALID_HANDLE_VALUE) {
        do {
            if (fdata.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) continue;
            size_t flen = wcslen(fdata.cFileName);
            if (flen < 10 || wcsncmp(fdata.cFileName, L"draft-", 6) || wcscmp(fdata.cFileName + flen - 4, L".smd")) continue;
            if (prefix + 1 + flen + 6 >= 32768) continue;
            wchar_t fpath[32768];
            memcpy(fpath, wdir, prefix * sizeof(wchar_t));
            fpath[prefix] = L'\\';
            memcpy(fpath + prefix + 1, fdata.cFileName, (flen + 1) * sizeof(wchar_t));
            if (!ensure_extended_path(fpath, 32768)) continue;
            HANDLE fh = CreateFileW(fpath, FILE_READ_ATTRIBUTES,
                                    FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                    NULL, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
            if (fh == INVALID_HANDLE_VALUE) {
                DWORD e = GetLastError();
                if (e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND) continue;
                status = win_error(e);
                break;
            }
            BY_HANDLE_FILE_INFORMATION item;
            BOOL ok = GetFileInformationByHandle(fh, &item);
            CloseHandle(fh);
            if (!ok) continue;
            if (item.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) continue;
            if (have_prior &&
                item.dwVolumeSerialNumber == prior.dwVolumeSerialNumber &&
                item.nFileIndexHigh == prior.nFileIndexHigh &&
                item.nFileIndexLow == prior.nFileIndexLow) continue;
            uint64_t sz = ((uint64_t)item.nFileSizeHigh << 32) | (uint64_t)item.nFileSizeLow;
            if (++count > 64 || sz > 536870912ULL || bytes > 536870912ULL - sz) { status = -11; break; }
            bytes += sz;
        } while (FindNextFileW(find, &fdata));
        FindClose(find);
    } else {
        DWORD e = GetLastError();
        if (e != ERROR_FILE_NOT_FOUND) status = win_error(e);
    }
    if (status < 0) {
        CloseHandle(lh);
        return status;
    }
    int fd = slot_alloc(lh, 0, 0, 0, 0, 0);
    if (fd < 0) {
        CloseHandle(lh);
        return fd;
    }
    return fd;
}

static uint32_t sha_rotr(uint32_t x, unsigned n) { return (x >> n) | (x << (32 - n)); }

static void sha256_block(uint32_t h[8], const uint8_t block[64]) {
    static const uint32_t k[64] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
    };
    uint32_t w[64];
    for (int i = 0; i < 16; i++) {
        const uint8_t *p = block + i * 4;
        w[i] = ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3];
    }
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = sha_rotr(w[i - 15], 7) ^ sha_rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = sha_rotr(w[i - 2], 17) ^ sha_rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
    for (int i = 0; i < 64; i++) {
        uint32_t S1 = sha_rotr(e, 6) ^ sha_rotr(e, 11) ^ sha_rotr(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = hh + S1 + ch + k[i] + w[i];
        uint32_t S0 = sha_rotr(a, 2) ^ sha_rotr(a, 13) ^ sha_rotr(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        hh = g; g = f; f = e; e = d + t1;
        d = c; c = b; b = a; a = t1 + t2;
    }
    h[0]+=a; h[1]+=b; h[2]+=c; h[3]+=d; h[4]+=e; h[5]+=f; h[6]+=g; h[7]+=hh;
}

static void sha256_bytes(const uint8_t *msg, size_t len, uint8_t out[32]) {
    uint32_t h[8] = {
        0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
        0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19
    };
    uint64_t bitlen = (uint64_t)len * 8ULL;
    size_t off = 0;
    while (len - off >= 64) {
        sha256_block(h, msg + off);
        off += 64;
    }
    uint8_t tail[128];
    memset(tail, 0, sizeof tail);
    size_t rem = len - off;
    if (rem) memcpy(tail, msg + off, rem);
    tail[rem] = 0x80;
    size_t final_len = (rem + 9 <= 64) ? 64 : 128;
    for (int i = 0; i < 8; i++) tail[final_len - 1 - i] = (uint8_t)(bitlen >> (8 * i));
    sha256_block(h, tail);
    if (final_len == 128) sha256_block(h, tail + 64);
    for (int i = 0; i < 8; i++) {
        out[i*4]   = (uint8_t)(h[i] >> 24);
        out[i*4+1] = (uint8_t)(h[i] >> 16);
        out[i*4+2] = (uint8_t)(h[i] >> 8);
        out[i*4+3] = (uint8_t)(h[i]);
    }
}

static HANDLE open_dir_mutex(const wchar_t *suffix) {
    wchar_t mname[96];
    // Try Global\ first so services (Session 0) and other sessions share the lock.
    // Grant Authenticated Users only SYNCHRONIZE | MUTEX_MODIFY_STATE (no WRITE_DAC/DELETE).
    swprintf(mname, 96, L"Global\\simplemd-dir-%ls", suffix);
    PSECURITY_DESCRIPTOR sd = NULL;
    SECURITY_ATTRIBUTES sa = { sizeof sa, NULL, FALSE };
    if (ConvertStringSecurityDescriptorToSecurityDescriptorW(
            L"D:(A;;0x00100001;;;AU)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;OW)",
            SDDL_REVISION_1, &sd, NULL)) {
        sa.lpSecurityDescriptor = sd;
    }
    HANDLE m = CreateMutexW(sd ? &sa : NULL, FALSE, mname);
    if (!m && GetLastError() == ERROR_ACCESS_DENIED) {
        m = OpenMutexW(SYNCHRONIZE | MUTEX_MODIFY_STATE, FALSE, mname);
    }
    if (sd) LocalFree(sd);
    if (m) return m;
    // Restricted sandboxes / AppContainers may refuse Global\; fall back to session-local.
    DWORD err = GetLastError();
    if (err == ERROR_ACCESS_DENIED) {
        swprintf(mname, 96, L"Local\\simplemd-dir-%ls", suffix);
        m = CreateMutexW(NULL, FALSE, mname);
        if (!m && GetLastError() == ERROR_ACCESS_DENIED)
            m = OpenMutexW(SYNCHRONIZE | MUTEX_MODIFY_STATE, FALSE, mname);
    }
    return m;
}

// Cross-session named mutex derived from SHA-256 of the directory's volume+inode identity
// (or normalized canonical UTF-16 path when file index is unavailable).
// No lock file on disk. Bounded 500 ms wait; WAIT_ABANDONED counts as obtained.
int smd_lock_dir(const char *s, size_t n) {
    wchar_t *wdir = (wchar_t *)malloc(32768 * sizeof(wchar_t));
    if (!wdir) return -9;
    if (!to_wide_path(s, n, wdir, 32768, 0)) { free(wdir); return -8; }
    HANDLE dh = CreateFileW(wdir, FILE_READ_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    free(wdir);
    if (dh == INVALID_HANDLE_VALUE) return win_error(GetLastError());
    BY_HANDLE_FILE_INFORMATION info;
    memset(&info, 0, sizeof info);
    if (!GetFileInformationByHandle(dh, &info)) {
        DWORD e = GetLastError();
        CloseHandle(dh);
        return win_error(e);
    }
    if (!(info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) {
        CloseHandle(dh);
        return -7;
    }
    uint8_t digest[32];
    if (info.nFileIndexHigh || info.nFileIndexLow) {
        CloseHandle(dh);
        uint8_t id_key[16];
        id_key[0] = 'I'; id_key[1] = 'D'; id_key[2] = '1'; id_key[3] = 0;
        memcpy(id_key + 4, &info.dwVolumeSerialNumber, 4);
        memcpy(id_key + 8, &info.nFileIndexHigh, 4);
        memcpy(id_key + 12, &info.nFileIndexLow, 4);
        sha256_bytes(id_key, sizeof id_key, digest);
    } else {
        wchar_t *final_w = (wchar_t *)malloc(32768 * sizeof(wchar_t));
        if (!final_w) { CloseHandle(dh); return -9; }
        size_t flen = handle_final_wide_path(dh, final_w, 32768);
        CloseHandle(dh);
        if (!flen || flen >= 32768) { free(final_w); return -8; }
        wchar_t *src = final_w;
        size_t slen = flen;
        if (slen >= 4 && src[0] == L'\\' && src[1] == L'\\' && src[2] == L'?' && src[3] == L'\\') {
            src += 4;
            slen -= 4;
        }
        for (size_t i = 0; i < slen; i++) {
            if (src[i] == L'\\') src[i] = L'/';
        }
        while (slen > 3 && src[slen - 1] == L'/') slen--;
        src[slen] = 0;
        CharUpperBuffW(src, (DWORD)slen);
        sha256_bytes((const uint8_t *)src, slen * sizeof(wchar_t), digest);
        free(final_w);
    }
    uint64_t h1 = 0, h2 = 0;
    for (int i = 0; i < 8; i++) {
        h1 = (h1 << 8) | digest[i];
        h2 = (h2 << 8) | digest[8 + i];
    }
    DWORD tid = GetCurrentThreadId();
    if (slot_thread_holds_dir_lock(tid, h1, h2)) {
        // Win32 mutexes are recursive on the same thread; match POSIX flock per-handle timeout semantics.
        Sleep(500);
        return -6;
    }
    static const wchar_t hex[] = L"0123456789abcdef";
    wchar_t suffix[33];
    for (int i = 0; i < 16; i++) {
        suffix[i * 2] = hex[(digest[i] >> 4) & 0xF];
        suffix[i * 2 + 1] = hex[digest[i] & 0xF];
    }
    suffix[32] = 0;

    HANDLE m = open_dir_mutex(suffix);
    if (!m) return win_error(GetLastError());
    DWORD wr = WaitForSingleObject(m, 500);
    if (wr == WAIT_OBJECT_0 || wr == WAIT_ABANDONED) {
        int fd = slot_alloc_ex(m, 0, 0, 0, 0, 0, 1, tid, h1, h2);
        if (fd < 0) {
            ReleaseMutex(m);
            CloseHandle(m);
            return fd;
        }
        return fd;
    }
    if (wr == WAIT_TIMEOUT) {
        CloseHandle(m);
        return -6;
    }
    DWORD e = GetLastError();
    CloseHandle(m);
    return win_error(e);
}

int smd_unlock_dir(int fd) {
    if (fd <= 0) return 0;
    HANDLE m = slot_take_dir_lock(fd);
    if (m == INVALID_HANDLE_VALUE) return 0;
    ReleaseMutex(m);
    return CloseHandle(m) ? 0 : win_error(GetLastError());
}

// No save waits for a program that still writes here, and no old version is kept. See session/SAVES.md.
int64_t smd_late_due(void) { return -1; }
uint64_t smd_late_next(int last, char *note, size_t cap, uint64_t *sizes, size_t n) {
    (void)last; (void)note; (void)cap; (void)sizes; (void)n;
    return 0;
}
void smd_late_take(uint64_t which, char *old, size_t old_len, char *now, size_t now_len) {
    (void)which; (void)old; (void)old_len; (void)now; (void)now_len;
}
int smd_late_home(uint64_t which, uint64_t device, uint64_t inode) { (void)which; (void)device; (void)inode; return 0; }
void smd_late_done(uint64_t which, int taken) { (void)which; (void)taken; }
