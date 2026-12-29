// Windows kill supervisor and plain-write comparison for store-bench.
// Spawns self with `win-child <root>` and an inherited stdout ack pipe, then terminates it hard.
#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <bcrypt.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <wchar.h>

static uint32_t uniform(uint32_t upper) {
    uint32_t v = 0;
    if (BCryptGenRandom(NULL, (PUCHAR)&v, sizeof v, BCRYPT_USE_SYSTEM_PREFERRED_RNG) != 0) abort();
    return v % upper;
}

static HANDLE ack_handle = INVALID_HANDLE_VALUE;

int proof_run(const char *root, size_t n) {
    if (!n || n >= 16384) abort();
    wchar_t exe[32768];
    DWORD elen = GetModuleFileNameW(NULL, exe, 32767);
    if (!elen || elen >= 32767) abort();
    wchar_t wroot[16384];
    int rlen = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, root, (int)n, wroot, 16383);
    if (rlen <= 0 || rlen >= 16383) abort();
    wroot[rlen] = 0;

    SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, TRUE};
    HANDLE rd = NULL, wr = NULL;
    if (!CreatePipe(&rd, &wr, &sa, 0)) abort();
    SetHandleInformation(rd, HANDLE_FLAG_INHERIT, 0);

    wchar_t cmd[32768];
    swprintf(cmd, 32768, L"\"%ls\" win-child \"%ls\"", exe, wroot);

    STARTUPINFOW si;
    memset(&si, 0, sizeof si);
    si.cb = sizeof si;
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    si.hStdOutput = wr;
    si.hStdError = GetStdHandle(STD_ERROR_HANDLE);

    PROCESS_INFORMATION pi;
    memset(&pi, 0, sizeof pi);
    if (!CreateProcessW(exe, cmd, NULL, NULL, TRUE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(rd);
        CloseHandle(wr);
        abort();
    }
    CloseHandle(wr);

    char b[128];
    int count = 0;
    unsigned stop = 1 + uniform(32);
    while (count < (int)stop) {
        DWORD got = 0;
        if (!ReadFile(rd, b, sizeof b, &got, NULL) || !got) abort();
        count += (int)got;
    }
    DWORD delay_ms = uniform(3);
    if (delay_ms) Sleep(delay_ms);
    if (!TerminateProcess(pi.hProcess, 9) || WaitForSingleObject(pi.hProcess, 30000) != WAIT_OBJECT_0) abort();
    DWORD got = 0;
    while (ReadFile(rd, b, sizeof b, &got, NULL) && got > 0) count += (int)got;
    CloseHandle(rd);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return count;
}

void proof_ack(void) {
    if (ack_handle == INVALID_HANDLE_VALUE) ack_handle = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD wrote = 0;
    if (!WriteFile(ack_handle, ".", 1, &wrote, NULL) || wrote != 1) ExitProcess(42);
}

void proof_done(void) {
    Sleep(INFINITE);
    ExitProcess(43);
}

int proof_plain(const char *a, size_t n, const char *b, size_t m, const char *data, size_t len) {
    wchar_t x[32768], y[32768];
    int xl = MultiByteToWideChar(CP_UTF8, 0, a, (int)n, x, 32767);
    int yl = MultiByteToWideChar(CP_UTF8, 0, b, (int)m, y, 32767);
    if (xl <= 0 || yl <= 0) return -1;
    x[xl] = 0; y[yl] = 0;
    HANDLE h = CreateFileW(x, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return -1;
    DWORD wrote = 0;
    BOOL ok = WriteFile(h, data, (DWORD)len, &wrote, NULL) && wrote == len && FlushFileBuffers(h);
    CloseHandle(h);
    if (!ok || !MoveFileExW(x, y, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) return -1;
    return 0;
}

void proof_step(void) {
    char c = 0;
    DWORD got = 0;
    if (!ReadFile(GetStdHandle(STD_INPUT_HANDLE), &c, 1, &got, NULL) || got != 1 || c != '.') ExitProcess(44);
}

void proof_signal(void) {
    DWORD wrote = 0;
    if (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), ".", 1, &wrote, NULL) || wrote != 1) ExitProcess(45);
}

// Keep a file open as another program does. Plain: others may read it, but not rename or delete it.
// Doomed: it is deleted while this handle is open, so the name stays and nobody can open it.
int proof_hold(const char *path, size_t n, int doomed) {
    wchar_t w[32768];
    int len = MultiByteToWideChar(CP_UTF8, 0, path, (int)n, w, 32767);
    if (len <= 0) return -1;
    w[len] = 0;
    DWORD all = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;
    HANDLE h = CreateFileW(w, GENERIC_READ, doomed ? all : FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return -1;
    if (!doomed) return 0;
    HANDLE d = CreateFileW(w, DELETE, all, NULL, OPEN_EXISTING, 0, NULL);
    FILE_DISPOSITION_INFO gone = {TRUE};
    if (d == INVALID_HANDLE_VALUE || !SetFileInformationByHandle(d, FileDispositionInfo, &gone, sizeof gone)) return -1;
    CloseHandle(d);
    return 0;
}
