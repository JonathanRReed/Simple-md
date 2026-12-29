// Hardened read-only Git process and filesystem stamp helpers for Windows.
// Never uses a shell, never searches PATH, never searches cwd or the note's folder,
// never opens a console window, and enforces a strict timeout and output cap.
#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <wctype.h>

static int is_ascii_alpha(wchar_t c) {
    return (c >= L'A' && c <= L'Z') || (c >= L'a' && c <= L'z');
}

static int git_to_wide_path(const char *s, size_t n, wchar_t *out, size_t cap) {
    if (!s || !n || n >= 32760 || memchr(s, 0, n)) return 0;
    wchar_t raw[32768];
    int wlen = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s, (int)n, raw, 32767);
    if (wlen <= 0 || wlen >= 32767) return 0;
    raw[wlen] = 0;
    for (int i = 0; i < wlen; i++) {
        if (raw[i] == L'/') raw[i] = L'\\';
    }
    if (raw[0] == L'\\' && raw[1] == L'\\') return 0;
    wchar_t full[32768];
    DWORD flen = GetFullPathNameW(raw, 32760, full, NULL);
    if (!flen || flen >= 32760 || flen < 3 || !is_ascii_alpha(full[0]) || full[1] != L':' || full[2] != L'\\')
        return 0;
    full[0] = towupper(full[0]);
    wchar_t root[4] = {full[0], L':', L'\\', 0};
    if (GetDriveTypeW(root) == DRIVE_REMOTE) return 0;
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

static size_t git_final_wide(HANDLE h, wchar_t *out, size_t cap) {
    if (cap < 10) return 0;
    DWORD n = GetFinalPathNameByHandleW(h, out, (DWORD)cap, FILE_NAME_NORMALIZED);
    if (n >= 7 && n < cap && out[0] == L'\\' && out[1] == L'\\' && out[2] == L'?' && out[3] == L'\\' &&
        out[5] == L':' && out[6] == L'\\') {
        out[n] = 0;
        return (size_t)n;
    }
    return 0;
}

int64_t smd_realpath(const char *s, size_t n, char *out, size_t cap) {
    if (!out || !cap || cap > 0x7fffffffU) return -8;
    wchar_t *wpath = (wchar_t *)malloc(32768 * sizeof(wchar_t));
    if (!wpath) return -9;
    if (!git_to_wide_path(s, n, wpath, 32768)) { free(wpath); return -8; }
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    free(wpath);
    if (h == INVALID_HANDLE_VALUE) return -1;
    wchar_t *final_w = (wchar_t *)malloc(32768 * sizeof(wchar_t));
    if (!final_w) { CloseHandle(h); return -9; }
    size_t flen = git_final_wide(h, final_w, 32768);
    CloseHandle(h);
    if (flen < 7 || flen >= 32768) { free(final_w); return -1; }
    wchar_t *src = final_w + 4;
    size_t slen = flen - 4;
    src[0] = towupper(src[0]);
    for (size_t i = 0; i < slen; i++) {
        if (src[i] == L'\\') src[i] = L'/';
    }
    while (slen > 3 && src[slen - 1] == L'/') src[--slen] = 0;
    int ulen = WideCharToMultiByte(CP_UTF8, 0, src, (int)slen, out, (int)cap, NULL, NULL);
    free(final_w);
    if (ulen <= 0 || (size_t)ulen > cap) return -8;
    return (int64_t)ulen;
}

int64_t smd_stat_stamp(const char *s, size_t n, char *out, size_t cap) {
    if (!out || !cap) return -8;
    wchar_t *wpath = (wchar_t *)malloc(32768 * sizeof(wchar_t));
    if (!wpath) return -9;
    if (!git_to_wide_path(s, n, wpath, 32768)) { free(wpath); return -8; }
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    free(wpath);
    if (h == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        return (e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND) ? 0 : -1;
    }
    BY_HANDLE_FILE_INFORMATION fi;
    memset(&fi, 0, sizeof fi);
    BOOL ok = GetFileInformationByHandle(h, &fi);
    FILE_BASIC_INFO bi;
    memset(&bi, 0, sizeof bi);
    BOOL has_bi = GetFileInformationByHandleEx(h, FileBasicInfo, &bi, sizeof bi);
    CloseHandle(h);
    if (!ok) return -1;
    uint64_t ino = ((uint64_t)fi.nFileIndexHigh << 32) | fi.nFileIndexLow;
    uint64_t sz = ((uint64_t)fi.nFileSizeHigh << 32) | fi.nFileSizeLow;
    int64_t mtime = ((int64_t)fi.ftLastWriteTime.dwHighDateTime << 32) | fi.ftLastWriteTime.dwLowDateTime;
    int64_t ctime = has_bi ? (int64_t)bi.ChangeTime.QuadPart : mtime;
    int written = snprintf(out, cap, "%lu:%llu:%lu:%llu:%lld:%lld",
        (unsigned long)fi.dwVolumeSerialNumber, (unsigned long long)ino,
        (unsigned long)fi.dwFileAttributes, (unsigned long long)sz,
        (long long)mtime, (long long)ctime);
    if (written < 0 || (size_t)written >= cap) return -8;
    return (int64_t)written;
}

static int has_dot_comp(const wchar_t *p) {
    for (const wchar_t *q = p; *q; q++) {
        if ((q[0] == L'\\' || q[0] == L'/') && q[1] == L'.') {
            if (q[2] == 0 || q[2] == L'\\' || q[2] == L'/' ||
                (q[2] == L'.' && (q[3] == 0 || q[3] == L'\\' || q[3] == L'/')))
                return 1;
        }
    }
    return 0;
}

static int valid_installed_exe(const wchar_t *p) {
    if (!p || wcslen(p) < 7 || !is_ascii_alpha(p[0]) || p[1] != L':' || p[2] != L'\\') return 0;
    if (has_dot_comp(p)) return 0;
    wchar_t root[4] = {towupper(p[0]), L':', L'\\', 0};
    if (GetDriveTypeW(root) == DRIVE_REMOTE) return 0;
    DWORD attr = GetFileAttributesW(p);
    if (attr == INVALID_FILE_ATTRIBUTES) return 0;
    if (attr & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) return 0;
    return 1;
}

static int try_install_root(const wchar_t *install_dir, wchar_t *out, size_t cap) {
    if (!install_dir || !install_dir[0] || has_dot_comp(install_dir)) return 0;
    DWORD dattr = GetFileAttributesW(install_dir);
    if (dattr == INVALID_FILE_ATTRIBUTES || !(dattr & FILE_ATTRIBUTE_DIRECTORY) ||
        (dattr & FILE_ATTRIBUTE_REPARSE_POINT))
        return 0;
    static const wchar_t *const suffixes[] = { L"\\cmd\\git.exe", L"\\bin\\git.exe" };
    size_t dlen = wcslen(install_dir);
    while (dlen > 3 && (install_dir[dlen - 1] == L'\\' || install_dir[dlen - 1] == L'/')) dlen--;
    for (size_t i = 0; i < 2; i++) {
        size_t slen = wcslen(suffixes[i]);
        if (dlen + slen + 1 > cap) continue;
        memcpy(out, install_dir, dlen * sizeof(wchar_t));
        for (size_t j = 0; j < dlen; j++) if (out[j] == L'/') out[j] = L'\\';
        memcpy(out + dlen, suffixes[i], (slen + 1) * sizeof(wchar_t));
        if (valid_installed_exe(out)) return 1;
    }
    return 0;
}

// Resolve "git" strictly from Git for Windows installation folders (system HKLM + Program Files
// before user HKCU / LocalAppData). Never searches PATH, cwd, or the note's folder.
static int resolve_win_git_bin(const char *prog, size_t prog_n, wchar_t *out, size_t cap) {
    if (!prog || !prog_n || prog_n >= 32760 || memchr(prog, 0, prog_n)) return -8;
    if (prog_n >= 3 && ((prog[0] >= 'A' && prog[0] <= 'Z') || (prog[0] >= 'a' && prog[0] <= 'z')) &&
        prog[1] == ':' && (prog[2] == '/' || prog[2] == '\\')) {
        if (!git_to_wide_path(prog, prog_n, out, cap)) return -8;
        DWORD attr = GetFileAttributesW(out);
        if (attr == INVALID_FILE_ATTRIBUTES || (attr & FILE_ATTRIBUTE_DIRECTORY)) return -1;
        return 0;
    }
    if (prog_n != 3 || memcmp(prog, "git", 3) != 0) return -8;

    static const struct { HKEY hive; const wchar_t *subkey; } hklm_keys[] = {
        { HKEY_LOCAL_MACHINE, L"SOFTWARE\\GitForWindows" },
        { HKEY_LOCAL_MACHINE, L"SOFTWARE\\WOW6432Node\\GitForWindows" },
    };
    wchar_t val[4096];
    for (size_t i = 0; i < sizeof(hklm_keys) / sizeof(hklm_keys[0]); i++) {
        DWORD bytes = sizeof(val) - sizeof(wchar_t);
        if (RegGetValueW(hklm_keys[i].hive, hklm_keys[i].subkey, L"InstallPath",
                         RRF_RT_REG_SZ, NULL, val, &bytes) == ERROR_SUCCESS) {
            val[bytes / sizeof(wchar_t)] = 0;
            if (try_install_root(val, out, cap)) return 0;
        }
    }

    static const wchar_t *const fixed_dirs[] = {
        L"C:\\Program Files\\Git",
        L"C:\\Program Files (x86)\\Git",
    };
    for (size_t i = 0; i < sizeof(fixed_dirs) / sizeof(fixed_dirs[0]); i++) {
        if (try_install_root(fixed_dirs[i], out, cap)) return 0;
    }

    DWORD bytes = sizeof(val) - sizeof(wchar_t);
    if (RegGetValueW(HKEY_CURRENT_USER, L"SOFTWARE\\GitForWindows", L"InstallPath",
                     RRF_RT_REG_SZ, NULL, val, &bytes) == ERROR_SUCCESS) {
        val[bytes / sizeof(wchar_t)] = 0;
        if (try_install_root(val, out, cap)) return 0;
    }

    wchar_t local_app[4096];
    DWORD llen = GetEnvironmentVariableW(L"LOCALAPPDATA", local_app, 4000);
    if (llen >= 3 && llen < 4000 && is_ascii_alpha(local_app[0]) && local_app[1] == L':' && local_app[2] == L'\\') {
        wcscat(local_app, L"\\Programs\\Git");
        if (try_install_root(local_app, out, cap)) return 0;
    }
    return -1;
}

typedef struct {
    wchar_t *data;
    size_t len;
    size_t cap;
} WBuf;

static int wbuf_push(WBuf *b, const wchar_t *s, size_t n) {
    if (b->len + n + 2 > b->cap) {
        size_t next = b->cap ? b->cap * 2 : 1024;
        while (next < b->len + n + 2) next *= 2;
        wchar_t *grown = (wchar_t *)realloc(b->data, next * sizeof(wchar_t));
        if (!grown) return 0;
        b->data = grown;
        b->cap = next;
    }
    if (n) memcpy(b->data + b->len, s, n * sizeof(wchar_t));
    b->len += n;
    b->data[b->len] = 0;
    return 1;
}

static int wbuf_push_c(WBuf *b, wchar_t c) { return wbuf_push(b, &c, 1); }

// Quote one argv element using standard Win32 CommandLineToArgvW rules (no shell).
static int wbuf_push_arg(WBuf *b, const wchar_t *arg) {
    if (b->len > 0 && !wbuf_push_c(b, L' ')) return 0;
    if (!wbuf_push_c(b, L'"')) return 0;
    size_t bs = 0;
    for (const wchar_t *p = arg; *p; p++) {
        if (*p == L'\\') {
            bs++;
        } else if (*p == L'"') {
            for (size_t i = 0; i < bs * 2 + 1; i++) if (!wbuf_push_c(b, L'\\')) return 0;
            if (!wbuf_push_c(b, L'"')) return 0;
            bs = 0;
        } else {
            for (size_t i = 0; i < bs; i++) if (!wbuf_push_c(b, L'\\')) return 0;
            bs = 0;
            if (!wbuf_push_c(b, *p)) return 0;
        }
    }
    for (size_t i = 0; i < bs * 2; i++) if (!wbuf_push_c(b, L'\\')) return 0;
    return wbuf_push_c(b, L'"');
}

static int wbuf_push_env(WBuf *b, const wchar_t *kv) {
    size_t n = wcslen(kv);
    if (!wbuf_push(b, kv, n)) return 0;
    return wbuf_push_c(b, 0);
}

static int wbuf_copy_sys_env(WBuf *b, const wchar_t *name) {
    wchar_t val[32768];
    DWORD n = GetEnvironmentVariableW(name, val, 32760);
    if (!n || n >= 32760) return 1;
    size_t klen = wcslen(name);
    if (!wbuf_push(b, name, klen)) return 0;
    if (!wbuf_push_c(b, L'=')) return 0;
    if (!wbuf_push(b, val, n)) return 0;
    return wbuf_push_c(b, 0);
}

typedef struct {
    HANDLE pipe;
    char *buf;
    size_t cap;
    size_t max_bytes;
    size_t got;
    volatile LONG overflow;
    HANDLE overflow_ev;
} PipeReader;

static DWORD WINAPI pipe_reader_thread(void *param) {
    PipeReader *r = (PipeReader *)param;
    char discard[1024];
    for (;;) {
        char *dst;
        DWORD want;
        if (r->got < r->max_bytes) {
            size_t rem = r->max_bytes - r->got;
            dst = r->buf + r->got;
            want = rem > 65536 ? 65536 : (DWORD)rem;
        } else {
            dst = discard;
            want = (DWORD)sizeof(discard);
        }
        DWORD nr = 0;
        if (!ReadFile(r->pipe, dst, want, &nr, NULL) || nr == 0) break;
        if (dst == discard) {
            if (r->overflow_ev) {
                InterlockedExchange(&r->overflow, 1);
                SetEvent(r->overflow_ev);
                break;
            }
        } else {
            r->got += (size_t)nr;
        }
    }
    return 0;
}

static SRWLOCK git_spawn_lock = SRWLOCK_INIT;

int64_t smd_git_run(
    const char *prog, size_t prog_n,
    const char *cwd, size_t cwd_n,
    const char *args_nul, size_t args_len,
    uint64_t timeout_ms, uint64_t max_bytes,
    char *out, size_t out_cap,
    char *err_out, size_t err_cap, uint64_t *err_len_out
) {
    if (err_len_out) *err_len_out = 0;
    if ((!prog && prog_n) || (!cwd && cwd_n) || (!args_nul && args_len) ||
        (!out && out_cap) || (!err_out && err_cap))
        return -8;
    wchar_t *exec_w = (wchar_t *)malloc(32768 * sizeof(wchar_t));
    wchar_t *cwd_w = (wchar_t *)malloc(32768 * sizeof(wchar_t));
    if (!exec_w || !cwd_w) { free(exec_w); free(cwd_w); return -9; }
    int bin_rc = resolve_win_git_bin(prog, prog_n, exec_w, 32768);
    if (bin_rc < 0) { free(exec_w); free(cwd_w); return bin_rc; }
    if (!git_to_wide_path(cwd, cwd_n, cwd_w, 32768)) { free(exec_w); free(cwd_w); return -8; }
    if (max_bytes > out_cap) max_bytes = out_cap;

    // Strip \\?\ from cwd and exec for CreateProcessW when under MAX_PATH.
    const wchar_t *exec_use = exec_w;
    if (wcsncmp(exec_use, L"\\\\?\\", 4) == 0 && wcslen(exec_use + 4) < 250) exec_use += 4;
    const wchar_t *cwd_use = cwd_w;
    if (wcsncmp(cwd_use, L"\\\\?\\", 4) == 0 && wcslen(cwd_use + 4) < 250) cwd_use += 4;

    static const wchar_t *const fixed[] = {
        L"--no-pager",
        L"--no-lazy-fetch",
        L"-c", L"safe.bareRepository=explicit",
        L"-c", L"core.fsmonitor=false",
        L"-c", L"core.hooksPath=NUL",
        L"-c", L"protocol.allow=never",
        L"-c", L"core.attributesFile=NUL",
        L"-c", L"diff.external=",
        L"-c", L"core.pager=cat",
        L"-c", L"core.sshCommand=false",
        L"-c", L"core.gitProxy=none",
        L"-c", L"credential.helper=",
        L"-c", L"core.editor=false",
        L"-c", L"core.askPass=false",
        L"-c", L"gc.auto=0",
        L"-c", L"maintenance.auto=false",
    };

    WBuf cmd = {0};
    if (!wbuf_push_arg(&cmd, exec_use)) { free(cmd.data); free(exec_w); free(cwd_w); return -9; }
    for (size_t i = 0; i < sizeof(fixed) / sizeof(fixed[0]); i++) {
        if (!wbuf_push_arg(&cmd, fixed[i])) { free(cmd.data); free(exec_w); free(cwd_w); return -9; }
    }
    if (args_len > 0) {
        wchar_t *warg = (wchar_t *)malloc(32768 * sizeof(wchar_t));
        if (!warg) { free(cmd.data); free(exec_w); free(cwd_w); return -9; }
        size_t i = 0, extra_n = 0;
        while (i < args_len) {
            if (extra_n >= 32) { free(warg); free(cmd.data); free(exec_w); free(cwd_w); return -8; }
            size_t step = strnlen(args_nul + i, args_len - i);
            if (step >= 32767) { free(warg); free(cmd.data); free(exec_w); free(cwd_w); return -8; }
            if (step == 0) {
                warg[0] = 0;
            } else {
                int wl = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, args_nul + i, (int)step, warg, 32767);
                if (wl <= 0 || wl >= 32767) { free(warg); free(cmd.data); free(exec_w); free(cwd_w); return -8; }
                warg[wl] = 0;
            }
            if (!wbuf_push_arg(&cmd, warg)) { free(warg); free(cmd.data); free(exec_w); free(cwd_w); return -9; }
            extra_n++;
            i += step + 1;
        }
        free(warg);
    }
    if (cmd.len >= 32767) { free(cmd.data); free(exec_w); free(cwd_w); return -8; }

    // Build minimal sanitized UTF-16 environment block sorted alphabetically (case-insensitive)
    // as required by CreateProcessW with CREATE_UNICODE_ENVIRONMENT. Never inherit caller PATH/HOME.
    WBuf env = {0};
    wchar_t sysroot[4096];
    DWORD srlen = GetEnvironmentVariableW(L"SystemRoot", sysroot, 4000);
    if (!srlen || srlen >= 4000) wcscpy(sysroot, L"C:\\Windows");
    wchar_t safe_path[4096];
    swprintf(safe_path, 4096, L"PATH=%ls\\System32", sysroot);
    int env_ok = wbuf_push_env(&env, L"GIT_ALLOW_PROTOCOL=") &&
                 wbuf_push_env(&env, L"GIT_ATTR_NOSYSTEM=1") &&
                 wbuf_push_env(&env, L"GIT_CONFIG_GLOBAL=NUL") &&
                 wbuf_push_env(&env, L"GIT_CONFIG_NOSYSTEM=1") &&
                 wbuf_push_env(&env, L"GIT_NO_LAZY_FETCH=1") &&
                 wbuf_push_env(&env, L"GIT_NO_REPLACE_OBJECTS=1") &&
                 wbuf_push_env(&env, L"GIT_OPTIONAL_LOCKS=0") &&
                 wbuf_push_env(&env, L"GIT_TERMINAL_PROMPT=0") &&
                 wbuf_push_env(&env, L"HOME=NUL") &&
                 wbuf_push_env(&env, L"LC_ALL=C.UTF-8") &&
                 wbuf_push_env(&env, safe_path) &&
                 wbuf_copy_sys_env(&env, L"SystemDrive") &&
                 wbuf_copy_sys_env(&env, L"SystemRoot") &&
                 wbuf_copy_sys_env(&env, L"TEMP") &&
                 wbuf_copy_sys_env(&env, L"TMP") &&
                 wbuf_push_env(&env, L"USERPROFILE=NUL") &&
                 wbuf_copy_sys_env(&env, L"WINDIR") &&
                 wbuf_push_c(&env, 0);
    if (!env_ok) { free(cmd.data); free(env.data); free(exec_w); free(cwd_w); return -9; }

    // Serialize pipe creation + CreateProcessW and use PROC_THREAD_ATTRIBUTE_HANDLE_LIST so
    // the child can inherit ONLY {nul_in, out_wr, err_wr} and never another thread's handles.
    AcquireSRWLockExclusive(&git_spawn_lock);
    SECURITY_ATTRIBUTES sa = { sizeof(sa), NULL, TRUE };
    HANDLE out_rd = NULL, out_wr = NULL, err_rd = NULL, err_wr = NULL, nul_in = INVALID_HANDLE_VALUE;
    HANDLE job = NULL, ov_ev = NULL;
    if (!CreatePipe(&out_rd, &out_wr, &sa, 0) || !CreatePipe(&err_rd, &err_wr, &sa, 0)) {
        ReleaseSRWLockExclusive(&git_spawn_lock);
        if (out_rd) CloseHandle(out_rd);
        if (out_wr) CloseHandle(out_wr);
        if (err_rd) CloseHandle(err_rd);
        if (err_wr) CloseHandle(err_wr);
        free(cmd.data); free(env.data); free(exec_w); free(cwd_w);
        return -9;
    }
    SetHandleInformation(out_rd, HANDLE_FLAG_INHERIT, 0);
    SetHandleInformation(err_rd, HANDLE_FLAG_INHERIT, 0);
    nul_in = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, NULL);
    if (nul_in == INVALID_HANDLE_VALUE) {
        ReleaseSRWLockExclusive(&git_spawn_lock);
        CloseHandle(out_rd); CloseHandle(out_wr);
        CloseHandle(err_rd); CloseHandle(err_wr);
        free(cmd.data); free(env.data); free(exec_w); free(cwd_w);
        return -9;
    }

    STARTUPINFOEXW siex;
    memset(&siex, 0, sizeof siex);
    siex.StartupInfo.cb = sizeof siex;
    siex.StartupInfo.dwFlags = STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    siex.StartupInfo.wShowWindow = SW_HIDE;
    siex.StartupInfo.hStdInput = nul_in;
    siex.StartupInfo.hStdOutput = out_wr;
    siex.StartupInfo.hStdError = err_wr;

    HANDLE inherit_list[3] = { nul_in, out_wr, err_wr };
    LPPROC_THREAD_ATTRIBUTE_LIST attr_list = NULL;
    SIZE_T attr_size = 0;
    DWORD flags = CREATE_NO_WINDOW | CREATE_UNICODE_ENVIRONMENT | CREATE_SUSPENDED;
    InitializeProcThreadAttributeList(NULL, 1, 0, &attr_size);
    if (attr_size > 0) {
        attr_list = (LPPROC_THREAD_ATTRIBUTE_LIST)malloc(attr_size);
        if (attr_list &&
            InitializeProcThreadAttributeList(attr_list, 1, 0, &attr_size) &&
            UpdateProcThreadAttribute(attr_list, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                                      inherit_list, sizeof inherit_list, NULL, NULL)) {
            siex.lpAttributeList = attr_list;
            flags |= EXTENDED_STARTUPINFO_PRESENT;
        } else {
            if (attr_list) {
                DeleteProcThreadAttributeList(attr_list);
                free(attr_list);
                attr_list = NULL;
            }
            siex.StartupInfo.cb = sizeof(STARTUPINFOW);
        }
    } else {
        siex.StartupInfo.cb = sizeof(STARTUPINFOW);
    }

    PROCESS_INFORMATION pi;
    memset(&pi, 0, sizeof pi);
    BOOL started = CreateProcessW(exec_use, cmd.data, NULL, NULL, TRUE, flags, env.data, cwd_use, &siex.StartupInfo, &pi);
    DWORD start_err = started ? 0 : GetLastError();
    if (attr_list) {
        DeleteProcThreadAttributeList(attr_list);
        free(attr_list);
    }
    CloseHandle(out_wr);
    CloseHandle(err_wr);
    CloseHandle(nul_in);
    ReleaseSRWLockExclusive(&git_spawn_lock);

    free(cmd.data);
    free(env.data);
    free(exec_w);
    free(cwd_w);
    if (!started) {
        CloseHandle(out_rd);
        CloseHandle(err_rd);
        return (start_err == ERROR_FILE_NOT_FOUND || start_err == ERROR_PATH_NOT_FOUND) ? -1 : -9;
    }

    ov_ev = CreateEventW(NULL, TRUE, FALSE, NULL);
    job = CreateJobObjectW(NULL, NULL);
    if (job) {
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION jli;
        memset(&jli, 0, sizeof jli);
        jli.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        SetInformationJobObject(job, JobObjectExtendedLimitInformation, &jli, sizeof jli);
        AssignProcessToJobObject(job, pi.hProcess);
    }

    PipeReader out_r = { out_rd, out, out_cap, (size_t)max_bytes, 0, 0, ov_ev };
    PipeReader err_r = { err_rd, err_out, err_cap, err_cap, 0, 0, NULL };
    HANDLE t_out = CreateThread(NULL, 0, pipe_reader_thread, &out_r, 0, NULL);
    HANDLE t_err = CreateThread(NULL, 0, pipe_reader_thread, &err_r, 0, NULL);
    if (!t_out || !t_err) {
        if (job) TerminateJobObject(job, 1);
        TerminateProcess(pi.hProcess, 1);
        CloseHandle(pi.hThread);
        WaitForSingleObject(pi.hProcess, 5000);
        CloseHandle(pi.hProcess);
        CloseHandle(out_rd);
        CloseHandle(err_rd);
        if (t_out) { WaitForSingleObject(t_out, INFINITE); CloseHandle(t_out); }
        if (t_err) { WaitForSingleObject(t_err, INFINITE); CloseHandle(t_err); }
        if (ov_ev) CloseHandle(ov_ev);
        if (job) CloseHandle(job);
        return -9;
    }

    ResumeThread(pi.hThread);
    CloseHandle(pi.hThread);

    uint64_t eff_ms = timeout_ms ? timeout_ms : 2000ULL;
    if (eff_ms > 600000ULL) eff_ms = 600000ULL;
    DWORD wait_ms = (DWORD)eff_ms;
    HANDLE wait_handles[2] = { pi.hProcess, ov_ev };
    DWORD wr = WaitForMultipleObjects(ov_ev ? 2 : 1, wait_handles, FALSE, wait_ms);
    int timed_out = (wr == WAIT_TIMEOUT);
    int overflow = (wr == WAIT_OBJECT_0 + 1) || (InterlockedCompareExchange(&out_r.overflow, 0, 0) != 0);

    DWORD exit_code = 1;
    if (timed_out || overflow) {
        if (job) TerminateJobObject(job, 1);
        TerminateProcess(pi.hProcess, 1);
        WaitForSingleObject(pi.hProcess, 5000);
    } else {
        GetExitCodeProcess(pi.hProcess, &exit_code);
        // Terminate any surviving grandchild process holding pipe handles open.
        if (job) TerminateJobObject(job, 1);
    }
    // Wait until pipe reader threads finish before stack-local out_r/err_r go out of scope.
    WaitForSingleObject(t_out, 5000);
    WaitForSingleObject(t_err, 5000);
    if (WaitForSingleObject(t_out, 0) == WAIT_TIMEOUT) {
        CancelSynchronousIo(t_out);
        WaitForSingleObject(t_out, INFINITE);
    }
    if (WaitForSingleObject(t_err, 0) == WAIT_TIMEOUT) {
        CancelSynchronousIo(t_err);
        WaitForSingleObject(t_err, INFINITE);
    }
    CloseHandle(t_out);
    CloseHandle(t_err);

    CloseHandle(pi.hProcess);
    CloseHandle(out_rd);
    CloseHandle(err_rd);
    if (ov_ev) CloseHandle(ov_ev);
    if (job) CloseHandle(job);

    if (err_len_out) *err_len_out = (uint64_t)err_r.got;
    if (timed_out) return -6;
    if (overflow || InterlockedCompareExchange(&out_r.overflow, 0, 0)) return -12;
    if (exit_code == 0) return (int64_t)out_r.got;
    return -20;
}
