#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <aclapi.h>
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
extern int smd_encrypt(int fd, const char *s, size_t n);
extern int smd_write(int fd, const char *data, size_t len);
extern int smd_flush(int fd);
extern int smd_last_error(void);
extern int smd_remove(const char *s, size_t n);
extern int smd_elsewhere(const char *s, size_t n, const Identity *id);
extern int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op);
extern int smd_metadata(int fd, const char *s, size_t n, const Identity *expected, char *names, size_t cap);
extern int smd_private(const char *s, size_t n);
extern int smd_lock_dir(const char *s, size_t n);
extern int smd_unlock_dir(int fd);
extern int64_t smd_realpath(const char *s, size_t n, char *out, size_t cap);
extern int64_t smd_git_run(
    const char *prog, size_t prog_n,
    const char *cwd, size_t cwd_n,
    const char *args_nul, size_t args_len,
    uint64_t timeout_ms, uint64_t max_bytes,
    char *out, size_t out_cap,
    char *err_out, size_t err_cap, uint64_t *err_len_out
);

static int running_under_wine(void) {
    HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    return ntdll && GetProcAddress(ntdll, "wine_get_version") != NULL;
}

static int test_ntfs_metadata_inheritance_and_ads(void) {
    if (running_under_wine()) {
        printf("SKIP ntfs_metadata_inheritance_and_ads (Wine)\n");
        return 0;
    }
    wchar_t tmp[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t dir[MAX_PATH], src_w[MAX_PATH], dst_w[MAX_PATH], ads_w[MAX_PATH], dst_ads_w[MAX_PATH];
    swprintf(dir, MAX_PATH, L"%lssmd-ntfs-%016llx", tmp, (unsigned long long)smd_nonce());
    if (!CreateDirectoryW(dir, NULL)) return 1;
    swprintf(src_w, MAX_PATH, L"%ls\\src.md", dir);
    swprintf(dst_w, MAX_PATH, L"%ls\\dst.md", dir);
    swprintf(ads_w, MAX_PATH, L"%ls:Zone.Identifier", src_w);
    swprintf(dst_ads_w, MAX_PATH, L"%ls:Zone.Identifier", dst_w);

    // Create src.md with default inherited NTFS DACL (NOT protected).
    HANDLE sh = CreateFileW(src_w, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (sh == INVALID_HANDLE_VALUE) return 1;
    DWORD w = 0;
    WriteFile(sh, "hello", 5, &w, NULL);
    CloseHandle(sh);

    HANDLE ah = CreateFileW(ads_w, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (ah == INVALID_HANDLE_VALUE) return 1;
    const char *zone = "[ZoneTransfer]\r\nZoneId=3\r\n";
    WriteFile(ah, zone, (DWORD)strlen(zone), &w, NULL);
    CloseHandle(ah);

    char src_u8[1024], dst_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, src_w, -1, src_u8, sizeof src_u8, NULL, NULL);
    WideCharToMultiByte(CP_UTF8, 0, dst_w, -1, dst_u8, sizeof dst_u8, NULL, NULL);
    for (int i = 0; src_u8[i]; i++) if (src_u8[i] == '\\') src_u8[i] = '/';
    for (int i = 0; dst_u8[i]; i++) if (dst_u8[i] == '\\') dst_u8[i] = '/';

    Identity id;
    char target[4096];
    int rfd = smd_reader(src_u8, strlen(src_u8), 1, &id, target, sizeof target);
    if (rfd < 0) return 1;
    smd_close(rfd);

    int dfd = smd_create(dst_u8, strlen(dst_u8));
    if (dfd < 0) return 1;
    smd_write(dfd, "updated", 7);
    char lost[4096] = {0};
    int mrc = smd_metadata(dfd, src_u8, strlen(src_u8), &id, lost, sizeof lost);
    smd_flush(dfd);
    smd_close(dfd);

    int failed = 0;
    if (mrc != 0) {
        fprintf(stderr, "FAIL ntfs_metadata: mrc=%d lost='%s'\n", mrc, lost);
        failed = 1;
    }

    // Check SE_DACL_PROTECTED is NOT set on dst_w (inheritance survived) and owner matches src_w.
    PSID src_owner = NULL, dst_owner = NULL;
    PACL dst_dacl = NULL;
    PSECURITY_DESCRIPTOR src_sd = NULL, dst_sd = NULL;
    if (GetNamedSecurityInfoW(src_w, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION, &src_owner, NULL, NULL, NULL, &src_sd) != ERROR_SUCCESS ||
        GetNamedSecurityInfoW(dst_w, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION, &dst_owner, NULL, &dst_dacl, NULL, &dst_sd) != ERROR_SUCCESS) {
        fprintf(stderr, "FAIL ntfs_metadata: GetNamedSecurityInfoW failed\n");
        failed = 1;
    } else {
        SECURITY_DESCRIPTOR_CONTROL ctrl = 0;
        DWORD rev = 0;
        if (!GetSecurityDescriptorControl(dst_sd, &ctrl, &rev) || (ctrl & SE_DACL_PROTECTED)) {
            fprintf(stderr, "FAIL ntfs_metadata: SE_DACL_PROTECTED was set (inheritance broken, ctrl=0x%x)\n", (unsigned)ctrl);
            failed = 1;
        }
        if (!src_owner || !dst_owner || !EqualSid(src_owner, dst_owner)) {
            fprintf(stderr, "FAIL ntfs_metadata: owner SID mismatch\n");
            failed = 1;
        }
        ACL_SIZE_INFORMATION asi;
        int has_inherited = 0;
        if (dst_dacl && GetAclInformation(dst_dacl, &asi, sizeof asi, AclSizeInformation)) {
            for (DWORD i = 0; i < asi.AceCount; i++) {
                LPVOID ace = NULL;
                if (GetAce(dst_dacl, i, &ace) && (((ACE_HEADER *)ace)->AceFlags & INHERITED_ACE))
                    has_inherited = 1;
            }
        }
        if (!has_inherited) {
            fprintf(stderr, "FAIL ntfs_metadata: no INHERITED_ACE remained on dst.md\n");
            failed = 1;
        }
    }
    if (src_sd) LocalFree(src_sd);
    if (dst_sd) LocalFree(dst_sd);

    // Check Zone.Identifier ADS survived byte-for-byte.
    HANDLE rh = CreateFileW(dst_ads_w, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (rh == INVALID_HANDLE_VALUE) {
        fprintf(stderr, "FAIL ntfs_metadata: Zone.Identifier ADS missing after metadata copy\n");
        failed = 1;
    } else {
        char buf[128] = {0};
        DWORD got = 0;
        ReadFile(rh, buf, sizeof buf - 1, &got, NULL);
        CloseHandle(rh);
        if (got != strlen(zone) || memcmp(buf, zone, got) != 0) {
            fprintf(stderr, "FAIL ntfs_metadata: Zone.Identifier content mismatch '%s'\n", buf);
            failed = 1;
        }
    }

    DeleteFileW(dst_w);
    DeleteFileW(src_w);
    RemoveDirectoryW(dir);
    if (!failed) printf("PASS ntfs_metadata_inheritance_and_ads\n");
    return failed;
}

static DWORD attributes(const wchar_t *path) {
    DWORD a = GetFileAttributesW(path);
    return a == INVALID_FILE_ATTRIBUTES ? 0 : a;
}

// The new version of a note that Windows encrypts: encrypted while it is still empty, and refused in every other case.
static int test_encrypted_note(void) {
    if (running_under_wine()) {
        printf("SKIP encrypted_note (Wine)\n");
        return 0;
    }
    wchar_t tmp[MAX_PATH], wsrc[MAX_PATH], wdst[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp), w = 0;
    if (!n || n >= MAX_PATH) return 1;
    unsigned long long tag = smd_nonce();
    swprintf(wsrc, MAX_PATH, L"%lssmd-efs-%016llx.md", tmp, tag);
    swprintf(wdst, MAX_PATH, L"%lssmd-efs-%016llx.new", tmp, tag);
    HANDLE sh = CreateFileW(wsrc, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    if (sh == INVALID_HANDLE_VALUE) return 1;
    WriteFile(sh, "secret", 6, &w, NULL);
    CloseHandle(sh);
    BOOL encrypted = EncryptFileW(wsrc);
    DWORD e = GetLastError();
    if (!encrypted || !(attributes(wsrc) & FILE_ATTRIBUTE_ENCRYPTED)) {
        DeleteFileW(wsrc);
        printf("UNPROVEN encrypted_note: this Windows can't encrypt a file here (error %lu)\n", encrypted ? 0 : e);
        return 0;
    }
    char src[1024], dst[1024], target[4096], lost[4096];
    WideCharToMultiByte(CP_UTF8, 0, wsrc, -1, src, sizeof src, NULL, NULL);
    WideCharToMultiByte(CP_UTF8, 0, wdst, -1, dst, sizeof dst, NULL, NULL);
    for (int i = 0; src[i]; i++) if (src[i] == '\\') src[i] = '/';
    for (int i = 0; dst[i]; i++) if (dst[i] == '\\') dst[i] = '/';
    Identity id;
    int rfd = smd_reader(src, strlen(src), 1, &id, target, sizeof target);
    int failed = rfd < 0;
    if (rfd >= 0) smd_close(rfd);

    // 0: as a save does it. 1: text is already in the file. 2: another program has the new file open.
    for (int way = 0; way < 3 && !failed; way++) {
        HANDLE other = INVALID_HANDLE_VALUE;
        int fd = smd_create(dst, strlen(dst));
        if (fd < 0) { failed = 1; break; }
        if (way == 1) smd_write(fd, "bare", 4);
        if (way == 2) other = CreateFileW(wdst, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                          NULL, OPEN_EXISTING, 0, NULL);
        int rc = smd_metadata(fd, src, strlen(src), &id, lost, sizeof lost);
        DWORD native = (DWORD)smd_last_error();
        int is = (attributes(wdst) & FILE_ATTRIBUTE_ENCRYPTED) != 0;
        int wrote = way == 1 ? -1 : smd_write(fd, "secret two", 10);
        printf("encrypted_note way %d: metadata %d (Windows error %lu), encrypted %d, write %d\n", way, rc, native, is, wrote);
        if (way == 0) failed = rc != 0 || !is || wrote != 0;
        if (way == 1) failed = rc != -12;
        // Windows may allow it. If it doesn't, no text can follow.
        if (way == 2) failed = rc < 0 ? wrote == 0 : !is;
        if (other != INVALID_HANDLE_VALUE) CloseHandle(other);
        smd_close(fd);
        if (smd_remove(dst, strlen(dst)) != 0) failed = 1;
    }
    // A recovery log or a copy, which has no old version. 0: like the note. 1: text is already in it.
    // 2: another program has it open. 3: the note is gone, so for this user alone. 4: like a plain file.
    for (int way = 0; way < 5 && !failed; way++) {
        HANDLE other = INVALID_HANDLE_VALUE;
        if (way == 3) DeleteFileW(wsrc);
        if (way == 4) {
            HANDLE plain = CreateFileW(wsrc, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
            if (plain == INVALID_HANDLE_VALUE) { failed = 1; break; }
            CloseHandle(plain);
        }
        int fd = smd_create(dst, strlen(dst));
        if (fd < 0) { failed = 1; break; }
        if (way == 1) smd_write(fd, "bare", 4);
        if (way == 2) other = CreateFileW(wdst, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                          NULL, OPEN_EXISTING, 0, NULL);
        int rc = smd_encrypt(fd, src, strlen(src));
        DWORD native = (DWORD)smd_last_error();
        int is = (attributes(wdst) & FILE_ATTRIBUTE_ENCRYPTED) != 0;
        int wrote = way == 1 ? -1 : smd_write(fd, "secret two", 10);
        printf("encrypted_log way %d: encrypt %d (Windows error %lu), encrypted %d, write %d\n", way, rc, native, is, wrote);
        if (way == 0 || way > 2) failed = rc != 0 || !is || wrote != 0;
        if (way == 1) failed = rc != -12;
        if (way == 2) failed = rc < 0 ? wrote == 0 : !is;
        if (other != INVALID_HANDLE_VALUE) CloseHandle(other);
        smd_close(fd);
        if (smd_remove(dst, strlen(dst)) != 0) failed = 1;
    }
    DeleteFileW(wdst);
    DeleteFileW(wsrc);
    if (failed) fprintf(stderr, "FAIL encrypted_note\n");
    else printf("PASS encrypted_note\n");
    return failed;
}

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

static int test_reader_direct_flag(void) {
    wchar_t tmp[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t dir[MAX_PATH], sub[MAX_PATH], wfile[MAX_PATH];
    swprintf(dir, MAX_PATH, L"%lssmd direct folder %08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    if (!CreateDirectoryW(dir, NULL)) return 1;
    swprintf(sub, MAX_PATH, L"%ls\\MixedSubDir", dir);
    if (!CreateDirectoryW(sub, NULL)) { RemoveDirectoryW(dir); return 1; }
    swprintf(wfile, MAX_PATH, L"%ls\\Note.md", sub);
    char file_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, wfile, -1, file_u8, sizeof file_u8, NULL, NULL);
    for (int i = 0; file_u8[i]; i++) if (file_u8[i] == '\\') file_u8[i] = '/';
    int cfd = smd_create(file_u8, strlen(file_u8));
    if (cfd < 0) { RemoveDirectoryW(sub); RemoveDirectoryW(dir); return 1; }
    smd_write(cfd, "abc", 3);
    smd_flush(cfd);
    smd_close(cfd);

    // 1. 8.3 short path (on real NTFS) + different folder capitalization must report direct (target[len+1] == 1).
    wchar_t short_dir[MAX_PATH];
    DWORD sn = GetShortPathNameW(dir, short_dir, MAX_PATH);
    if (!sn || sn >= MAX_PATH) wcscpy(short_dir, dir);
    wchar_t wshort[MAX_PATH];
    swprintf(wshort, MAX_PATH, L"%ls\\mixedsubdir\\note.md", short_dir);
    char short_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, wshort, -1, short_u8, sizeof short_u8, NULL, NULL);
    Identity id;
    char target[4096];
    memset(target, 0, sizeof target);
    int rfd = smd_reader(short_u8, strlen(short_u8), 1, &id, target, sizeof target);
    int short_direct = (rfd >= 0) ? (int)(unsigned char)target[strlen(target) + 1] : -1;
    if (rfd >= 0) smd_close(rfd);

    // 2. Relative path must NOT report direct (target[len+1] == 0).
    wchar_t prev_cwd[32768];
    DWORD prev_len = GetCurrentDirectoryW(32768, prev_cwd);
    SetCurrentDirectoryW(sub);
    memset(target, 0, sizeof target);
    int rel_fd = smd_reader("Note.md", 7, 1, &id, target, sizeof target);
    int rel_direct = (rel_fd >= 0) ? (int)(unsigned char)target[strlen(target) + 1] : -1;
    if (rel_fd >= 0) smd_close(rel_fd);
    if (prev_len > 0 && prev_len < 32768) SetCurrentDirectoryW(prev_cwd);

    // 3. Directory junction must NOT report direct (target[len+1] == 0).
    int junc_direct = 0;
    wchar_t junc[MAX_PATH];
    swprintf(junc, MAX_PATH, L"%ls\\JuncDir", dir);
    wchar_t cmd[2048];
    swprintf(cmd, 2048, L"cmd /c mklink /J \"%ls\" \"%ls\" >NUL 2>&1", junc, sub);
    if (_wsystem(cmd) == 0) {
        DWORD ja = GetFileAttributesW(junc);
        if (ja != INVALID_FILE_ATTRIBUTES && (ja & FILE_ATTRIBUTE_REPARSE_POINT)) {
            wchar_t wjfile[MAX_PATH];
            swprintf(wjfile, MAX_PATH, L"%ls\\Note.md", junc);
            char jfile_u8[1024];
            WideCharToMultiByte(CP_UTF8, 0, wjfile, -1, jfile_u8, sizeof jfile_u8, NULL, NULL);
            memset(target, 0, sizeof target);
            int jfd = smd_reader(jfile_u8, strlen(jfile_u8), 1, &id, target, sizeof target);
            junc_direct = (jfd >= 0) ? (int)(unsigned char)target[strlen(target) + 1] : -1;
            if (jfd >= 0) smd_close(jfd);
        }
        RemoveDirectoryW(junc);
    }

    DeleteFileW(wfile);
    RemoveDirectoryW(sub);
    RemoveDirectoryW(dir);

    if (short_direct != 1 || rel_direct != 0 || junc_direct != 0) {
        fprintf(stderr, "FAIL reader_direct_flag: short=%d (want 1) rel=%d (want 0) junc=%d (want 0)\n",
                short_direct, rel_direct, junc_direct);
        return 1;
    }
    printf("PASS reader_direct_flag\n");
    return 0;
}

static int test_private_dir_preserves_owner_access(void) {
    wchar_t tmp[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t dir[MAX_PATH], sub[MAX_PATH], child[MAX_PATH];
    swprintf(dir, MAX_PATH, L"%lssmd-priv-%08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    if (!CreateDirectoryW(dir, NULL)) return 1;
    swprintf(sub, MAX_PATH, L"%ls\\settings", dir);
    if (!CreateDirectoryW(sub, NULL)) { RemoveDirectoryW(dir); return 1; }
    swprintf(child, MAX_PATH, L"%ls\\steps", dir);
    HANDLE ch = CreateFileW(child, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (ch == INVALID_HANDLE_VALUE) { RemoveDirectoryW(sub); RemoveDirectoryW(dir); return 1; }
    DWORD wrote = 0;
    WriteFile(ch, "one", 3, &wrote, NULL);
    CloseHandle(ch);

    char dir_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, dir, -1, dir_u8, sizeof dir_u8, NULL, NULL);
    int rc = smd_private(dir_u8, strlen(dir_u8));

    // Existing child file and subfolder must remain accessible to the owner after smd_private.
    HANDLE rw = CreateFileW(child, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    DWORD rw_err = rw == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    if (rw != INVALID_HANDLE_VALUE) CloseHandle(rw);

    wchar_t pat[MAX_PATH];
    swprintf(pat, MAX_PATH, L"%ls\\*", sub);
    WIN32_FIND_DATAW fd;
    HANDLE fh = FindFirstFileW(pat, &fd);
    DWORD fh_err = fh == INVALID_HANDLE_VALUE ? GetLastError() : 0;
    if (fh != INVALID_HANDLE_VALUE) FindClose(fh);

    int dacl_ok = 1;
    if (!running_under_wine()) {
        HANDLE tok = NULL;
        TOKEN_USER *user = NULL;
        DWORD need = 0;
        if (OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &tok)) {
            GetTokenInformation(tok, TokenUser, NULL, 0, &need);
            user = need ? (TOKEN_USER *)malloc(need) : NULL;
            if (!user || !GetTokenInformation(tok, TokenUser, user, need, &need)) {
                free(user);
                user = NULL;
            }
            CloseHandle(tok);
        }
        PACL dacl = NULL;
        PSECURITY_DESCRIPTOR sd = NULL;
        DWORD grc = GetNamedSecurityInfoW(dir, SE_FILE_OBJECT, DACL_SECURITY_INFORMATION, NULL, NULL, &dacl, NULL, &sd);
        if (!user || grc != ERROR_SUCCESS || !dacl || !sd) {
            dacl_ok = 0;
        } else {
            SECURITY_DESCRIPTOR_CONTROL ctrl = 0;
            DWORD rev = 0;
            ACL_SIZE_INFORMATION asi;
            memset(&asi, 0, sizeof asi);
            if (!GetSecurityDescriptorControl(sd, &ctrl, &rev) || !(ctrl & SE_DACL_PROTECTED) ||
                !GetAclInformation(dacl, &asi, sizeof asi, AclSizeInformation) || asi.AceCount == 0) {
                dacl_ok = 0;
            } else {
                int has_inherit = 0;
                for (DWORD i = 0; i < asi.AceCount; i++) {
                    void *ace = NULL;
                    if (!GetAce(dacl, i, &ace)) { dacl_ok = 0; break; }
                    ACCESS_ALLOWED_ACE *aa = (ACCESS_ALLOWED_ACE *)ace;
                    if (aa->Header.AceType != ACCESS_ALLOWED_ACE_TYPE ||
                        (aa->Header.AceFlags & INHERITED_ACE) ||
                        !EqualSid((PSID)&aa->SidStart, user->User.Sid)) {
                        dacl_ok = 0;
                        break;
                    }
                    if ((aa->Header.AceFlags & (OBJECT_INHERIT_ACE | CONTAINER_INHERIT_ACE)) ==
                        (OBJECT_INHERIT_ACE | CONTAINER_INHERIT_ACE))
                        has_inherit = 1;
                }
                if (!has_inherit) dacl_ok = 0;
            }
            LocalFree(sd);
        }
        free(user);
    }

    DeleteFileW(child);
    RemoveDirectoryW(sub);
    RemoveDirectoryW(dir);

    if (rc != 0 || rw == INVALID_HANDLE_VALUE || fh == INVALID_HANDLE_VALUE || !dacl_ok) {
        fprintf(stderr, "FAIL private_dir_preserves_owner_access: rc=%d rw_err=%lu fh_err=%lu dacl_ok=%d\n",
                rc, (unsigned long)rw_err, (unsigned long)fh_err, dacl_ok);
        return 1;
    }
    printf("PASS private_dir_preserves_owner_access\n");
    return 0;
}

typedef struct {
    char dir[1024];
    HANDLE locked_ev;
} AbandonArg;

static DWORD WINAPI abandon_lock_thread(void *param) {
    AbandonArg *arg = (AbandonArg *)param;
    int fd = smd_lock_dir(arg->dir, strlen(arg->dir));
    if (fd >= 0) {
        SetEvent(arg->locked_ev);
        // Deliberately exit without calling smd_unlock_dir so the Win32 mutex becomes WAIT_ABANDONED.
        return 0;
    }
    SetEvent(arg->locked_ev);
    return 1;
}

static int test_folder_lock_mutex_and_abandoned(void) {
    wchar_t tmp[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t dir1[MAX_PATH], dir2[MAX_PATH];
    swprintf(dir1, MAX_PATH, L"%lssmd-LockDir-%08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    swprintf(dir2, MAX_PATH, L"%lssmd-OtherDir-%08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    if (!CreateDirectoryW(dir1, NULL) || !CreateDirectoryW(dir2, NULL)) return 1;

    char d1_u8[1024], d1_lower[1024], d2_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, dir1, -1, d1_u8, sizeof d1_u8, NULL, NULL);
    WideCharToMultiByte(CP_UTF8, 0, dir2, -1, d2_u8, sizeof d2_u8, NULL, NULL);
    strcpy(d1_lower, d1_u8);
    for (size_t i = 0; d1_lower[i]; i++) {
        if (d1_lower[i] == '\\') d1_lower[i] = '/';
        else if (d1_lower[i] >= 'A' && d1_lower[i] <= 'Z') d1_lower[i] = (char)(d1_lower[i] - 'A' + 'a');
    }

    int fd1 = smd_lock_dir(d1_u8, strlen(d1_u8));
    if (fd1 < 0) {
        fprintf(stderr, "FAIL folder_lock: initial lock failed rc=%d\n", fd1);
        RemoveDirectoryW(dir1); RemoveDirectoryW(dir2);
        return 1;
    }

    // Zero lock files may exist inside the locked directory.
    wchar_t pat[MAX_PATH];
    swprintf(pat, MAX_PATH, L"%ls\\*", dir1);
    WIN32_FIND_DATAW ffd;
    HANDLE ff = FindFirstFileW(pat, &ffd);
    int extra_files = 0;
    if (ff != INVALID_HANDLE_VALUE) {
        do {
            if (wcscmp(ffd.cFileName, L".") && wcscmp(ffd.cFileName, L"..")) extra_files++;
        } while (FindNextFileW(ff, &ffd));
        FindClose(ff);
    }

    // Different folder must acquire immediately without waiting.
    ULONGLONG t0 = GetTickCount64();
    int fd2 = smd_lock_dir(d2_u8, strlen(d2_u8));
    ULONGLONG other_ms = GetTickCount64() - t0;
    if (fd2 >= 0) smd_unlock_dir(fd2);

    // Lowercase/forward-slash alias of dir1 must hash to the same mutex and time out around 500 ms with -6.
    ULONGLONG t1 = GetTickCount64();
    int dup = smd_lock_dir(d1_lower, strlen(d1_lower));
    ULONGLONG dup_ms = GetTickCount64() - t1;

    smd_unlock_dir(fd1);

    // Thread exits while holding dir1's mutex -> WAIT_ABANDONED must count as obtained!
    AbandonArg arg;
    memset(&arg, 0, sizeof arg);
    strcpy(arg.dir, d1_u8);
    arg.locked_ev = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE th = CreateThread(NULL, 0, abandon_lock_thread, &arg, 0, NULL);
    WaitForSingleObject(arg.locked_ev, 5000);
    WaitForSingleObject(th, 5000);
    DWORD th_rc = 1;
    GetExitCodeThread(th, &th_rc);
    CloseHandle(th);
    CloseHandle(arg.locked_ev);

    ULONGLONG t2 = GetTickCount64();
    int recovered = smd_lock_dir(d1_lower, strlen(d1_lower));
    ULONGLONG rec_ms = GetTickCount64() - t2;
    if (recovered >= 0) smd_unlock_dir(recovered);

    // Drive root C:/ must lock cleanly (\\?\C:\ has length 7).
    int fd_root = smd_lock_dir("C:/", 3);
    int root_dup = fd_root >= 0 ? smd_lock_dir("c:\\", 3) : -99;
    if (fd_root >= 0) smd_unlock_dir(fd_root);

    // Renaming a locked folder must still keep the same lock identity across the rename.
    wchar_t dir1_ren[MAX_PATH];
    swprintf(dir1_ren, MAX_PATH, L"%lssmd-LockDirRen-%08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    char d1_ren_u8[1024] = {0};
    int ren_busy = -99, ren_after = -99;
    int fd_ren = smd_lock_dir(d1_u8, strlen(d1_u8));
    if (fd_ren >= 0 && MoveFileW(dir1, dir1_ren)) {
        WideCharToMultiByte(CP_UTF8, 0, dir1_ren, -1, d1_ren_u8, sizeof d1_ren_u8, NULL, NULL);
        ren_busy = smd_lock_dir(d1_ren_u8, strlen(d1_ren_u8));
        smd_unlock_dir(fd_ren);
        ren_after = smd_lock_dir(d1_ren_u8, strlen(d1_ren_u8));
        if (ren_after >= 0) smd_unlock_dir(ren_after);
        MoveFileW(dir1_ren, dir1);
    } else if (fd_ren >= 0) {
        smd_unlock_dir(fd_ren);
    }

    // smd_unlock_dir on a non-lock file fd must not close that file handle.
    wchar_t probe_w[MAX_PATH];
    swprintf(probe_w, MAX_PATH, L"%ls\\probe.md", dir2);
    char probe_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, probe_w, -1, probe_u8, sizeof probe_u8, NULL, NULL);
    int pfd = smd_create(probe_u8, strlen(probe_u8));
    if (pfd >= 0) smd_unlock_dir(pfd);
    int write_after_wrong_unlock = pfd >= 0 ? smd_write(pfd, "ok", 2) : -99;
    if (pfd >= 0) smd_close(pfd);
    DeleteFileW(probe_w);

    RemoveDirectoryW(dir1);
    RemoveDirectoryW(dir2);

    if (extra_files != 0 || fd2 < 0 || other_ms >= 250 || dup != -6 || dup_ms < 400 ||
        th_rc != 0 || recovered < 0 || rec_ms >= 250 ||
        fd_root < 0 || root_dup != -6 || ren_busy != -6 || ren_after < 0 ||
        write_after_wrong_unlock != 0) {
        fprintf(stderr, "FAIL folder_lock: extra=%d fd2=%d other_ms=%llu dup=%d dup_ms=%llu th_rc=%lu rec=%d rec_ms=%llu root=%d root_dup=%d ren_busy=%d ren_after=%d wrong_unlock=%d\n",
                extra_files, fd2, (unsigned long long)other_ms, dup, (unsigned long long)dup_ms,
                (unsigned long)th_rc, recovered, (unsigned long long)rec_ms,
                fd_root, root_dup, ren_busy, ren_after, write_after_wrong_unlock);
        return 1;
    }
    printf("PASS folder_lock_mutex_and_abandoned (other=%llums dup=%llums rec=%llums)\n",
           (unsigned long long)other_ms, (unsigned long long)dup_ms, (unsigned long long)rec_ms);
    return 0;
}

static int test_git_ignores_cwd_and_note_folder(void) {
    wchar_t tmp[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH) return 1;
    wchar_t dir[MAX_PATH], fake_exe[MAX_PATH], fake_cmd[MAX_PATH];
    swprintf(dir, MAX_PATH, L"%lssmd-git-%08lx", tmp, (unsigned long)(smd_nonce() & 0xFFFFFFFFULL));
    if (!CreateDirectoryW(dir, NULL)) return 1;
    swprintf(fake_exe, MAX_PATH, L"%ls\\git.exe", dir);
    swprintf(fake_cmd, MAX_PATH, L"%ls\\git.cmd", dir);
    HANDLE h1 = CreateFileW(fake_exe, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    HANDLE h2 = CreateFileW(fake_cmd, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    DWORD w = 0;
    if (h1 != INVALID_HANDLE_VALUE) { WriteFile(h1, "NOT-A-VALID-PE", 14, &w, NULL); CloseHandle(h1); }
    if (h2 != INVALID_HANDLE_VALUE) { WriteFile(h2, "@echo HIJACKED\r\n", 16, &w, NULL); CloseHandle(h2); }

    char dir_u8[1024];
    WideCharToMultiByte(CP_UTF8, 0, dir, -1, dir_u8, sizeof dir_u8, NULL, NULL);
    char out[256] = {0}, err[256] = {0};
    uint64_t err_len = 0;
    const char args[] = "--version\0";
    int64_t rc = smd_git_run("git", 3, dir_u8, strlen(dir_u8), args, sizeof(args) - 1,
                             2000, sizeof(out) - 1, out, sizeof(out) - 1, err, sizeof(err) - 1, &err_len);

    // Relative non-"git" name must be refused (-8).
    int64_t bad_rc = smd_git_run("git.cmd", 7, dir_u8, strlen(dir_u8), args, sizeof(args) - 1,
                                 2000, sizeof(out) - 1, out, sizeof(out) - 1, err, sizeof(err) - 1, &err_len);

    // Drive root realpath must succeed (\\?\C:\ has length 7).
    char root_real[64] = {0};
    int64_t root_rc = smd_realpath("C:/", 3, root_real, sizeof root_real);

    // Over-32 caller arguments must fail (-8) rather than silently truncate.
    char many_args[128];
    size_t many_len = 0;
    for (int i = 0; i < 33; i++) {
        many_args[many_len++] = 'a';
        many_args[many_len++] = '\0';
    }
    int64_t many_rc = smd_git_run("C:/Windows/System32/cmd.exe", 27, dir_u8, strlen(dir_u8),
                                  many_args, many_len, 2000, sizeof(out) - 1, out, sizeof(out) - 1,
                                  err, sizeof(err) - 1, &err_len);

    // NULL output buffer with nonzero capacity must be rejected safely (-8).
    int64_t null_rc = smd_git_run("git", 3, dir_u8, strlen(dir_u8), args, sizeof(args) - 1,
                                  2000, 16, NULL, 16, err, sizeof(err) - 1, &err_len);

    DeleteFileW(fake_exe);
    DeleteFileW(fake_cmd);
    RemoveDirectoryW(dir);

    if (bad_rc != -8 || root_rc != 3 || strncmp(root_real, "C:/", 3) != 0 ||
        many_rc != -8 || null_rc != -8) {
        fprintf(stderr, "FAIL git_ignores_cwd: bad_rc=%lld root_rc=%lld(%.*s) many_rc=%lld null_rc=%lld\n",
                (long long)bad_rc, (long long)root_rc, (int)(root_rc > 0 ? root_rc : 0), root_real,
                (long long)many_rc, (long long)null_rc);
        return 1;
    }
    if (running_under_wine()) {
        if (rc != -1) {
            fprintf(stderr, "FAIL git_ignores_cwd (Wine): rc=%lld (want -1)\n", (long long)rc);
            return 1;
        }
        printf("PASS git_ignores_cwd (Wine: no installed git -> -1)\n");
        return 0;
    }
    if (rc <= 0 || strncmp(out, "git version", 11) != 0) {
        fprintf(stderr, "FAIL git_ignores_cwd: rc=%lld out='%.*s' err='%.*s'\n",
                (long long)rc, (int)(rc > 0 ? rc : 0), out, (int)err_len, err);
        return 1;
    }
    printf("PASS git_ignores_cwd_and_note_folder (%.*s)\n", (int)rc - 1, out);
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
    failed += test_reader_direct_flag();
    failed += test_private_dir_preserves_owner_access();
    failed += test_ntfs_metadata_inheritance_and_ads();
    failed += test_encrypted_note();
    failed += test_folder_lock_mutex_and_abandoned();
    failed += test_git_ignores_cwd_and_note_folder();
    return failed ? 1 : 0;
}
