// A small cloud drive of our own, for app/proof/cloud_notes.py on real Windows. The system gets the
// text of a listed file from us at the first read, as it does with OneDrive. No account, no network.
//   cloud_drive.exe FOLDER ANSWERS
// FOLDER becomes the cloud folder. ANSWERS/text holds what the cloud has, ANSWERS/rule says how it
// answers (`go`, `wait MS` or `err N`), and ANSWERS/log gets a line for each text that was asked for.
// Commands come in on stdin, one a line, each with one line back:
//   list NAME   show NAME in FOLDER, with its text still in the cloud
//   away NAME   take the text of NAME off the disk again. What the file says now is in the cloud then.
//   where NAME  "cloud" or "disk"
//   quit
#define WIN32_NO_STATUS
#include <windows.h>
#undef WIN32_NO_STATUS
#include <ntstatus.h>
#include <winternl.h>
#include <cfapi.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

static wchar_t folder[MAX_PATH], answers[MAX_PATH];
static CRITICAL_SECTION one;

static char *text_at(const wchar_t *path, DWORD *size) {
    HANDLE h = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return NULL;
    DWORD n = GetFileSize(h, NULL), got = 0;
    char *all = calloc(1, (size_t)n + 1);
    if (all && n && (!ReadFile(h, all, n, &got, NULL) || got != n)) { free(all); all = NULL; }
    CloseHandle(h);
    *size = n;
    return all;
}

static void CALLBACK fetch(const CF_CALLBACK_INFO *info, const CF_CALLBACK_PARAMETERS *asked) {
    wchar_t name[MAX_PATH] = L"", path[MAX_PATH];
    (void)asked;
    memcpy(name, info->FileIdentity, min(info->FileIdentityLength, sizeof name - sizeof *name));
    EnterCriticalSection(&one);
    swprintf(path, MAX_PATH, L"%ls\\log", answers);
    FILE *log = _wfopen(path, L"ab");
    if (log) { fprintf(log, "0 0 %ls\n", name); fclose(log); }
    LeaveCriticalSection(&one);
    DWORD size = 0;
    long n = 0, wrong = 0;
    swprintf(path, MAX_PATH, L"%ls\\rule", answers);
    char *rule = text_at(path, &size);
    if (rule && sscanf(rule, "wait %ld", &n) == 1) Sleep((DWORD)n);
    else if (rule && sscanf(rule, "err %ld", &n) == 1) wrong = 1;
    free(rule);
    swprintf(path, MAX_PATH, L"%ls\\text\\%ls", answers, name);
    char *text = wrong ? NULL : text_at(path, &size);
    CF_OPERATION_INFO to = {0};
    to.StructSize = sizeof to;
    to.Type = CF_OPERATION_TYPE_TRANSFER_DATA;
    to.ConnectionKey = info->ConnectionKey;
    to.TransferKey = info->TransferKey;
    to.RequestKey = info->RequestKey;
    CF_OPERATION_PARAMETERS data = {0};
    data.ParamSize = offsetof(CF_OPERATION_PARAMETERS, TransferData) + sizeof data.TransferData;
    data.TransferData.CompletionStatus = text ? STATUS_SUCCESS : STATUS_CLOUD_FILE_NETWORK_UNAVAILABLE;
    data.TransferData.Buffer = text;
    data.TransferData.Offset.QuadPart = 0;
    data.TransferData.Length.QuadPart = text ? (LONGLONG)size : info->FileSize.QuadPart;
    HRESULT done = CfExecute(&to, &data);
    if (FAILED(done)) fprintf(stderr, "transfer of %ls: 0x%08lx\n", name, (unsigned long)done);
    free(text);
}

static HRESULT list(const wchar_t *name) {
    wchar_t path[MAX_PATH];
    WIN32_FILE_ATTRIBUTE_DATA at;
    swprintf(path, MAX_PATH, L"%ls\\text\\%ls", answers, name);
    if (!GetFileAttributesExW(path, GetFileExInfoStandard, &at)) return HRESULT_FROM_WIN32(GetLastError());
    CF_PLACEHOLDER_CREATE_INFO p = {0};
    p.RelativeFileName = name;
    p.FsMetadata.BasicInfo.FileAttributes = FILE_ATTRIBUTE_NORMAL;
    p.FsMetadata.BasicInfo.CreationTime.LowPart = at.ftCreationTime.dwLowDateTime;
    p.FsMetadata.BasicInfo.CreationTime.HighPart = (LONG)at.ftCreationTime.dwHighDateTime;
    p.FsMetadata.BasicInfo.LastWriteTime.LowPart = at.ftLastWriteTime.dwLowDateTime;
    p.FsMetadata.BasicInfo.LastWriteTime.HighPart = (LONG)at.ftLastWriteTime.dwHighDateTime;
    p.FsMetadata.BasicInfo.ChangeTime = p.FsMetadata.BasicInfo.LastWriteTime;
    p.FsMetadata.BasicInfo.LastAccessTime = p.FsMetadata.BasicInfo.LastWriteTime;
    p.FsMetadata.FileSize.QuadPart = at.nFileSizeLow;
    p.FileIdentity = name;
    p.FileIdentityLength = (DWORD)((wcslen(name) + 1) * sizeof *name);
    p.Flags = CF_PLACEHOLDER_CREATE_FLAG_MARK_IN_SYNC;
    DWORD made = 0;
    HRESULT r = CfCreatePlaceholders(folder, &p, 1, CF_CREATE_FLAG_STOP_ON_ERROR, &made);
    return FAILED(r) ? r : p.Result;
}

static HRESULT away(const wchar_t *name) {
    wchar_t path[MAX_PATH], copy[MAX_PATH];
    swprintf(path, MAX_PATH, L"%ls\\%ls", folder, name);
    swprintf(copy, MAX_PATH, L"%ls\\text\\%ls", answers, name);
    if (!CopyFileW(path, copy, FALSE)) return HRESULT_FROM_WIN32(GetLastError());
    HANDLE h = CreateFileW(path, FILE_READ_ATTRIBUTES | FILE_WRITE_ATTRIBUTES | FILE_READ_DATA | FILE_WRITE_DATA,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return HRESULT_FROM_WIN32(GetLastError());
    // A note the app has saved is an ordinary new file, until a sync program takes it over.
    HRESULT r = CfConvertToPlaceholder(h, name, (DWORD)((wcslen(name) + 1) * sizeof *name), CF_CONVERT_FLAG_MARK_IN_SYNC, NULL, NULL);
    if (r == HRESULT_FROM_WIN32(ERROR_CLOUD_FILE_NOT_UNDER_SYNC_ROOT)) { CloseHandle(h); return r; }
    CfSetInSyncState(h, CF_IN_SYNC_STATE_IN_SYNC, CF_SET_IN_SYNC_FLAG_NONE, NULL);
    LARGE_INTEGER from = {0}, all;
    all.QuadPart = -1;
    r = CfDehydratePlaceholder(h, from, all, CF_DEHYDRATE_FLAG_NONE, NULL);
    CloseHandle(h);
    return r;
}

static const char *where(const wchar_t *name) {
    wchar_t path[MAX_PATH];
    swprintf(path, MAX_PATH, L"%ls\\%ls", folder, name);
    HANDLE h = CreateFileW(path, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return "missing";
    char room[sizeof(CF_PLACEHOLDER_STANDARD_INFO) + 1024];
    DWORD got = 0;
    HRESULT r = CfGetPlaceholderInfo(h, CF_PLACEHOLDER_INFO_STANDARD, room, sizeof room, &got);
    CloseHandle(h);
    if (FAILED(r)) return "disk";
    return ((CF_PLACEHOLDER_STANDARD_INFO *)room)->OnDiskDataSize.QuadPart ? "disk" : "cloud";
}

int wmain(int argc, wchar_t **argv) {
    if (argc != 3 || wcslen(argv[1]) > 200 || wcslen(argv[2]) > 200) return 2;
    wcscpy(folder, argv[1]);
    wcscpy(answers, argv[2]);
    InitializeCriticalSection(&one);
    CF_SYNC_REGISTRATION us = {0};
    us.StructSize = sizeof us;
    us.ProviderName = L"SimpleMD test drive";
    us.ProviderVersion = L"1";
    CoCreateGuid(&us.ProviderId);
    CF_SYNC_POLICIES how = {0};
    how.StructSize = sizeof how;
    how.Hydration.Primary = CF_HYDRATION_POLICY_FULL;
    how.Population.Primary = CF_POPULATION_POLICY_ALWAYS_FULL;
    how.InSync = CF_INSYNC_POLICY_NONE;
    how.HardLink = CF_HARDLINK_POLICY_NONE;
    HRESULT r = CfRegisterSyncRoot(folder, &us, &how, CF_REGISTER_FLAG_DISABLE_ON_DEMAND_POPULATION_ON_ROOT);
    if (FAILED(r)) { printf("register 0x%08lx\n", (unsigned long)r); return 1; }
    CF_CALLBACK_REGISTRATION calls[] = {{CF_CALLBACK_TYPE_FETCH_DATA, fetch}, CF_CALLBACK_REGISTRATION_END};
    CF_CONNECTION_KEY key;
    r = CfConnectSyncRoot(folder, calls, NULL, CF_CONNECT_FLAG_NONE, &key);
    if (FAILED(r)) { printf("connect 0x%08lx\n", (unsigned long)r); CfUnregisterSyncRoot(folder); return 1; }
    printf("ready\n");
    fflush(stdout);
    char line[400];
    while (fgets(line, sizeof line, stdin)) {
        line[strcspn(line, "\r\n")] = 0;
        wchar_t name[MAX_PATH] = L"";
        char *space = strchr(line, ' ');
        if (space) MultiByteToWideChar(CP_UTF8, 0, space + 1, -1, name, MAX_PATH);
        if (!strncmp(line, "quit", 4)) break;
        if (!strncmp(line, "where ", 6)) printf("%s\n", where(name));
        else {
            r = !strncmp(line, "list ", 5) ? list(name) : !strncmp(line, "away ", 5) ? away(name) : E_INVALIDARG;
            if (FAILED(r)) printf("failed 0x%08lx\n", (unsigned long)r); else printf("ok\n");
        }
        fflush(stdout);
    }
    CfDisconnectSyncRoot(key);
    CfUnregisterSyncRoot(folder);
    return 0;
}
