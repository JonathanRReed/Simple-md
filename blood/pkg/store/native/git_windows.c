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
    if (!n || n >= 32760 || memchr(s, 0, n)) return 0;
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
    if (n > 7 && n < cap && out[0] == L'\\' && out[1] == L'\\' && out[2] == L'?' && out[3] == L'\\' &&
        out[5] == L':' && out[6] == L'\\') {
        out[n] = 0;
        return (size_t)n;
    }
    return 0;
}

int64_t smd_realpath(const char *s, size_t n, char *out, size_t cap) {
    wchar_t wpath[32768];
    if (!git_to_wide_path(s, n, wpath, 32768)) return -8;
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (h == INVALID_HANDLE_VALUE) return -1;
    wchar_t final_w[32768];
    size_t flen = git_final_wide(h, final_w, 32768);
    CloseHandle(h);
    if (flen < 7 || flen >= 32768) return -1;
    const wchar_t *src = final_w + 4;
    size_t slen = flen - 4;
    wchar_t norm[32768];
    memcpy(norm, src, (slen + 1) * sizeof(wchar_t));
    norm[0] = towupper(norm[0]);
    for (size_t i = 0; i < slen; i++) {
        if (norm[i] == L'\\') norm[i] = L'/';
    }
    while (slen > 3 && norm[slen - 1] == L'/') norm[--slen] = 0;
    int ulen = WideCharToMultiByte(CP_UTF8, 0, norm, (int)slen, out, (int)cap, NULL, NULL);
    if (ulen <= 0 || (size_t)ulen > cap) return -8;
    return (int64_t)ulen;
}

int64_t smd_stat_stamp(const char *s, size_t n, char *out, size_t cap) {
    wchar_t wpath[32768];
    if (!git_to_wide_path(s, n, wpath, 32768)) return -8;
    HANDLE h = CreateFileW(wpath, FILE_READ_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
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

static int valid_installed_exe(const wchar_t *p) {
    if (!p || wcslen(p) < 7 || !is_ascii_alpha(p[0]) || p[1] != L':' || p[2] != L'\\') return 0;
    wchar_t root[4] = {towupper(p[0]), L':', L'\\', 0};
    if (GetDriveTypeW(root) == DRIVE_REMOTE) return 0;
    DWORD attr = GetFileAttributesW(p);
    if (attr == INVALID_FILE_ATTRIBUTES) return 0;
    if (attr & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) return 0;
    return 1;
}

static int try_install_root(const wchar_t *install_dir, wchar_t *out, size_t cap) {
    if (!install_dir || !install_dir[0]) return 0;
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

// Resolve "git" strictly from Git for Windows installation folders (registry + standard Program Files).
// Never searches PATH, cwd, or the note's folder. Explicit absolute drive paths are allowed for tests.
static int resolve_win_git_bin(const char *prog, size_t prog_n, wchar_t *out, size_t cap) {
    if (!prog_n || prog_n >= 32760 || memchr(prog, 0, prog_n)) return -8;
    if (prog_n >= 3 && ((prog[0] >= 'A' && prog[0] <= 'Z') || (prog[0] >= 'a' && prog[0] <= 'z')) &&
        prog[1] == ':' && (prog[2] == '/' || prog[2] == '\\')) {
        if (!git_to_wide_path(prog, prog_n, out, cap)) return -8;
        DWORD attr = GetFileAttributesW(out);
        if (attr == INVALID_FILE_ATTRIBUTES || (attr & FILE_ATTRIBUTE_DIRECTORY)) return -1;
        return 0;
    }
    if (prog_n != 3 || memcmp(prog, "git", 3) != 0) return -8;

    static const struct { HKEY hive; const wchar_t *subkey; } reg_keys[] = {
        { HKEY_LOCAL_MACHINE, L"SOFTWARE\\GitForWindows" },
        { HKEY_LOCAL_MACHINE, L"SOFTWARE\\WOW6432Node\\GitForWindows" },
        { HKEY_CURRENT_USER,  L"SOFTWARE\\GitForWindows" },
    };
    for (size_t i = 0; i < sizeof(reg_keys) / sizeof(reg_keys[0]); i++) {
        wchar_t val[32768];
        DWORD bytes = sizeof(val) - sizeof(wchar_t);
        if (RegGetValueW(reg_keys[i].hive, reg_keys[i].subkey, L"InstallPath",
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

    wchar_t local_app[32768];
    DWORD llen = GetEnvironmentVariableW(L"LOCALAPPDATA", local_app, 32760);
    if (llen >= 3 && llen < 32700 && is_ascii_alpha(local_app[0]) && local_app[1] == L':' && local_app[2] == L'\\') {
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
        char *dst = r->got < r->max_bytes ? r->buf + r->got : discard;
        DWORD want = r->got < r->max_bytes ? (DWORD)(r->max_bytes - r->got) : (DWORD)sizeof(discard);
        if (want > 65536) want = 65536;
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

int64_t smd_git_run(
    const char *prog, size_t prog_n,
    const char *cwd, size_t cwd_n,
    const char *args_nul, size_t args_len,
    uint64_t timeout_ms, uint64_t max_bytes,
    char *out, size_t out_cap,
    char *err_out, size_t err_cap, uint64_t *err_len_out
) {
    if (err_len_out) *err_len_out = 0;
    wchar_t exec_w[32768], cwd_w[32768];
    int bin_rc = resolve_win_git_bin(prog, prog_n, exec_w, 32768);
    if (bin_rc < 0) return bin_rc;
    if (!git_to_wide_path(cwd, cwd_n, cwd_w, 32768)) return -8;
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
    if (!wbuf_push_arg(&cmd, exec_use)) { free(cmd.data); return -9; }
    for (size_t i = 0; i < sizeof(fixed) / sizeof(fixed[0]); i++) {
        if (!wbuf_push_arg(&cmd, fixed[i])) { free(cmd.data); return -9; }
    }
    if (args_len > 0) {
        size_t i = 0, extra_n = 0;
        while (i < args_len && extra_n < 32) {
            size_t step = strnlen(args_nul + i, args_len - i);
            wchar_t warg[32768];
            if (step == 0) {
                warg[0] = 0;
            } else {
                int wl = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, args_nul + i, (int)step, warg, 32767);
                if (wl <= 0 || wl >= 32767) { free(cmd.data); return -8; }
                warg[wl] = 0;
            }
            if (!wbuf_push_arg(&cmd, warg)) { free(cmd.data); return -9; }
            extra_n++;
            i += step + 1;
        }
    }

    // Build minimal sanitized UTF-16 environment block. Never inherit caller PATH or HOME.
    WBuf env = {0};
    wchar_t sysroot[32768];
    DWORD srlen = GetEnvironmentVariableW(L"SystemRoot", sysroot, 32700);
    if (!srlen || srlen >= 32700) wcscpy(sysroot, L"C:\\Windows");
    wchar_t safe_path[32768];
    swprintf(safe_path, 32768, L"PATH=%ls\\System32", sysroot);
    int env_ok = wbuf_copy_sys_env(&env, L"SystemRoot") &&
                 wbuf_copy_sys_env(&env, L"WINDIR") &&
                 wbuf_copy_sys_env(&env, L"SystemDrive") &&
                 wbuf_copy_sys_env(&env, L"TEMP") &&
                 wbuf_copy_sys_env(&env, L"TMP") &&
                 wbuf_push_env(&env, safe_path) &&
                 wbuf_push_env(&env, L"HOME=NUL") &&
                 wbuf_push_env(&env, L"USERPROFILE=NUL") &&
                 wbuf_push_env(&env, L"LC_ALL=C.UTF-8") &&
                 wbuf_push_env(&env, L"GIT_NO_LAZY_FETCH=1") &&
                 wbuf_push_env(&env, L"GIT_ALLOW_PROTOCOL=") &&
                 wbuf_push_env(&env, L"GIT_NO_REPLACE_OBJECTS=1") &&
                 wbuf_push_env(&env, L"GIT_TERMINAL_PROMPT=0") &&
                 wbuf_push_env(&env, L"GIT_OPTIONAL_LOCKS=0") &&
                 wbuf_push_env(&env, L"GIT_CONFIG_NOSYSTEM=1") &&
                 wbuf_push_env(&env, L"GIT_CONFIG_GLOBAL=NUL") &&
                 wbuf_push_env(&env, L"GIT_ATTR_NOSYSTEM=1") &&
                 wbuf_push_c(&env, 0);
    if (!env_ok) { free(cmd.data); free(env.data); return -9; }

    SECURITY_ATTRIBUTES sa = { sizeof(sa), NULL, TRUE };
    HANDLE out_rd = NULL, out_wr = NULL, err_rd = NULL, err_wr = NULL, nul_in = INVALID_HANDLE_VALUE;
    HANDLE job = NULL, ov_ev = NULL;
    if (!CreatePipe(&out_rd, &out_wr, &sa, 0) || !CreatePipe(&err_rd, &err_wr, &sa, 0)) {
        if (out_rd) CloseHandle(out_rd);
        if (out_wr) CloseHandle(out_wr);
        if (err_rd) CloseHandle(err_rd);
        if (err_wr) CloseHandle(err_wr);
        free(cmd.data); free(env.data);
        return -9;
    }
    SetHandleInformation(out_rd, HANDLE_FLAG_INHERIT, 0);
    SetHandleInformation(err_rd, HANDLE_FLAG_INHERIT, 0);
    nul_in = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, NULL);
    ov_ev = CreateEventW(NULL, TRUE, FALSE, NULL);
    job = CreateJobObjectW(NULL, NULL);
    if (job) {
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION jli;
        memset(&jli, 0, sizeof jli);
        jli.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        SetInformationJobObject(job, JobObjectExtendedLimitInformation, &jli, sizeof jli);
    }

    STARTUPINFOW si;
    memset(&si, 0, sizeof si);
    si.cb = sizeof si;
    si.dwFlags = STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;
    si.hStdInput = nul_in != INVALID_HANDLE_VALUE ? nul_in : NULL;
    si.hStdOutput = out_wr;
    si.hStdError = err_wr;

    PROCESS_INFORMATION pi;
    memset(&pi, 0, sizeof pi);
    DWORD flags = CREATE_NO_WINDOW | CREATE_UNICODE_ENVIRONMENT | CREATE_SUSPENDED;
    BOOL started = CreateProcessW(exec_use, cmd.data, NULL, NULL, TRUE, flags, env.data, cwd_use, &si, &pi);
    DWORD start_err = started ? 0 : GetLastError();
    CloseHandle(out_wr);
    CloseHandle(err_wr);
    if (nul_in != INVALID_HANDLE_VALUE) CloseHandle(nul_in);
    free(cmd.data);
    free(env.data);
    if (!started) {
        CloseHandle(out_rd);
        CloseHandle(err_rd);
        if (ov_ev) CloseHandle(ov_ev);
        if (job) CloseHandle(job);
        return (start_err == ERROR_FILE_NOT_FOUND || start_err == ERROR_PATH_NOT_FOUND) ? -1 : -9;
    }

    if (job) AssignProcessToJobObject(job, pi.hProcess);
    ResumeThread(pi.hThread);
    CloseHandle(pi.hThread);

    PipeReader out_r = { out_rd, out, out_cap, (size_t)max_bytes, 0, 0, ov_ev };
    PipeReader err_r = { err_rd, err_out, err_cap, err_cap, 0, 0, NULL };
    HANDLE t_out = CreateThread(NULL, 0, pipe_reader_thread, &out_r, 0, NULL);
    HANDLE t_err = CreateThread(NULL, 0, pipe_reader_thread, &err_r, 0, NULL);

    DWORD wait_ms = (DWORD)(timeout_ms ? timeout_ms : 2000);
    HANDLE wait_handles[2] = { pi.hProcess, ov_ev };
    DWORD wr = WaitForMultipleObjects(ov_ev ? 2 : 1, wait_handles, FALSE, wait_ms);
    int timed_out = (wr == WAIT_TIMEOUT);
    int overflow = (wr == WAIT_OBJECT_0 + 1) || (InterlockedCompareExchange(&out_r.overflow, 0, 0) != 0);

    if (timed_out || overflow) {
        if (job) TerminateJobObject(job, 1);
        TerminateProcess(pi.hProcess, 1);
        WaitForSingleObject(pi.hProcess, 5000);
    }
    if (t_out) { WaitForSingleObject(t_out, 5000); CloseHandle(t_out); }
    if (t_err) { WaitForSingleObject(t_err, 5000); CloseHandle(t_err); }

    DWORD exit_code = 1;
    GetExitCodeProcess(pi.hProcess, &exit_code);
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
