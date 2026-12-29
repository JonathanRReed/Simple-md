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
    return failed ? 1 : 0;
}
