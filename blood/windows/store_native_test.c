#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint64_t device, inode, size;
    int64_t modified, changed, created;
    uint64_t mode, links, writable;
} Identity;

extern uint64_t smd_nonce(void);
extern int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap);
extern int smd_close(int fd);
extern int smd_create(const char *s, size_t n);
extern int smd_write(int fd, const char *data, size_t len);
extern int smd_flush(int fd);
extern int smd_remove(const char *s, size_t n);
extern int smd_elsewhere(const char *s, size_t n, const Identity *id);
extern int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op);

static int test_remove_readonly_held(void) {
    wchar_t dir[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, dir);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t wpath[MAX_PATH];
    swprintf(wpath, MAX_PATH, L"%lssmd-ro-%016llx.md", dir, (unsigned long long)smd_nonce());
    char path[1024];
    int ulen = WideCharToMultiByte(CP_UTF8, 0, wpath, -1, path, sizeof path, NULL, NULL);
    if (ulen <= 1) return 1;
    for (int i = 0; path[i]; i++) if (path[i] == '\\') path[i] = '/';

    int cfd = smd_create(path, strlen(path));
    if (cfd < 0) { fprintf(stderr, "FAIL remove_readonly_held: create=%d\n", cfd); return 1; }
    smd_write(cfd, "keep", 4);
    smd_flush(cfd);
    smd_close(cfd);

    SetFileAttributesW(wpath, FILE_ATTRIBUTE_READONLY);
    Identity id;
    char target[4096];
    int rfd = smd_reader(path, strlen(path), 1, &id, target, sizeof target);
    if (rfd < 0) {
        SetFileAttributesW(wpath, FILE_ATTRIBUTE_NORMAL);
        DeleteFileW(wpath);
        fprintf(stderr, "FAIL remove_readonly_held: reader=%d\n", rfd);
        return 1;
    }
    int rc = smd_remove(path, strlen(path));
    DWORD attrs_after = GetFileAttributesW(wpath);
    smd_close(rfd);
    SetFileAttributesW(wpath, FILE_ATTRIBUTE_NORMAL);
    DeleteFileW(wpath);

    if (rc != -2 || attrs_after == INVALID_FILE_ATTRIBUTES) {
        fprintf(stderr, "FAIL remove_readonly_held: rc=%d (want -2), still_at_path=%d\n",
                rc, attrs_after != INVALID_FILE_ATTRIBUTES);
        return 1;
    }
    printf("PASS remove_readonly_held\n");
    return 0;
}

static int test_drive_root_elsewhere(void) {
    char path[128];
    snprintf(path, sizeof path, "C:/simplemd-root-%016llx.md", (unsigned long long)smd_nonce());
    int cfd = smd_create(path, strlen(path));
    if (cfd == -2) {
        printf("SKIP drive_root_elsewhere (C:/ not writable)\n");
        return 0;
    }
    if (cfd < 0) {
        fprintf(stderr, "FAIL drive_root_elsewhere: create(%s) = %d\n", path, cfd);
        return 1;
    }
    smd_write(cfd, "root", 4);
    smd_flush(cfd);
    smd_close(cfd);

    Identity id;
    char target[4096];
    int rfd = smd_reader(path, strlen(path), 1, &id, target, sizeof target);
    if (rfd < 0) {
        smd_remove(path, strlen(path));
        fprintf(stderr, "FAIL drive_root_elsewhere: reader = %d\n", rfd);
        return 1;
    }
    smd_close(rfd);

    wchar_t prev_cwd[32768];
    DWORD prev_len = GetCurrentDirectoryW(32768, prev_cwd);
    wchar_t sub[128];
    swprintf(sub, 128, L"C:\\simplemd-cwd-%016llx", (unsigned long long)smd_nonce());
    CreateDirectoryW(sub, NULL);
    SetCurrentDirectoryW(sub);

    int exists_while_present = smd_elsewhere(path, strlen(path), &id);
    smd_remove(path, strlen(path));
    int exists_after_delete = smd_elsewhere(path, strlen(path), &id);

    if (prev_len > 0 && prev_len < 32768) SetCurrentDirectoryW(prev_cwd);
    RemoveDirectoryW(sub);

    if (exists_while_present != 1 || exists_after_delete != 0) {
        fprintf(stderr, "FAIL drive_root_elsewhere: present=%d (want 1), deleted=%d (want 0)\n",
                exists_while_present, exists_after_delete);
        return 1;
    }
    printf("PASS drive_root_elsewhere\n");
    return 0;
}

static int test_case_rename_short_path(void) {
    wchar_t tmp[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t dir[MAX_PATH];
    swprintf(dir, MAX_PATH, L"%lssmd long folder %08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    if (!CreateDirectoryW(dir, NULL)) return 1;
    wchar_t short_dir[MAX_PATH];
    DWORD sn = GetShortPathNameW(dir, short_dir, MAX_PATH);
    if (!sn || sn >= MAX_PATH) wcscpy(short_dir, dir);
    wchar_t wsrc[MAX_PATH], wdst[MAX_PATH];
    swprintf(wsrc, MAX_PATH, L"%ls\\before.md", dir);
    swprintf(wdst, MAX_PATH, L"%ls\\Before.md", short_dir);
    char src[1024], dst[1024];
    WideCharToMultiByte(CP_UTF8, 0, wsrc, -1, src, sizeof src, NULL, NULL);
    WideCharToMultiByte(CP_UTF8, 0, wdst, -1, dst, sizeof dst, NULL, NULL);
    for (int i = 0; src[i]; i++) if (src[i] == '\\') src[i] = '/';
    for (int i = 0; dst[i]; i++) if (dst[i] == '\\') dst[i] = '/';

    int cfd = smd_create(src, strlen(src));
    if (cfd < 0) { RemoveDirectoryW(dir); fprintf(stderr, "FAIL case_rename_short_path: create=%d\n", cfd); return 1; }
    smd_write(cfd, "abc", 3);
    smd_flush(cfd);
    smd_close(cfd);

    int rc = smd_publish(src, strlen(src), dst, strlen(dst), 0);
    Identity id;
    char target[4096] = {0};
    int rfd = rc == 0 ? smd_reader(dst, strlen(dst), 1, &id, target, sizeof target) : -1;
    if (rfd >= 0) smd_close(rfd);
    DeleteFileW(wdst);
    DeleteFileW(wsrc);
    RemoveDirectoryW(dir);

    size_t tlen = strlen(target);
    int ended = tlen >= 10 && strcmp(target + tlen - 10, "/Before.md") == 0;
    if (rc != 0 || rfd < 0 || !ended) {
        fprintf(stderr, "FAIL case_rename_short_path: rc=%d rfd=%d target='%s'\n", rc, rfd, target);
        return 1;
    }
    printf("PASS case_rename_short_path\n");
    return 0;
}

int main(int argc, char **argv) {
    if (argc == 4 && strcmp(argv[1], "--publish-loop") == 0) {
        char c;
        while (fread(&c, 1, 1, stdin) == 1) {
            int rc = smd_publish(argv[2], strlen(argv[2]), argv[3], strlen(argv[3]), 0);
            printf("%d\n", rc);
            fflush(stdout);
        }
        return 0;
    }
    int failed = 0;
    failed += test_drive_root_elsewhere();
    failed += test_remove_readonly_held();
    failed += test_case_rename_short_path();
    return failed ? 1 : 0;
}
