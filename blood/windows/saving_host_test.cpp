#include "../app/windows/common.h"
#include <commdlg.h>
#include <cstdio>
#include <mutex>

struct Surface { HWND hwnd = nullptr; };
static int offscreen = 1;
static u64 active = 0;
static const wchar_t *documents = L"Markdown\0*.md\0All\0*.*\0";
static Surface *surface(u64) { return nullptr; }
static volatile LONG posted_events = 0;
static void post(int kind, int32_t, u64) {
    if (kind == 5) InterlockedIncrement(&posted_events);
}

#include "../app/windows/saving.inc"

int main() {
    int failed = 0;

    // 1. sm_moved must follow a note when its parent directory is renamed (ERROR_PATH_NOT_FOUND).
    wchar_t root_w[256];
    swprintf(root_w, 256, L"C:\\smd-mv-%08lx", (unsigned long)GetTickCount());
    wstring subA = wstring(root_w) + L"\\subA";
    wstring subB = wstring(root_w) + L"\\subB";
    wstring noteA = subA + L"\\note.md";
    wstring noteB = subB + L"\\note.md";
    CreateDirectoryW(root_w, nullptr);
    CreateDirectoryW(subA.c_str(), nullptr);
    HANDLE fh = CreateFileW(noteA.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (fh == INVALID_HANDLE_VALUE) {
        fprintf(stderr, "FAIL setup: cannot create %ls\n", noteA.c_str());
        return 1;
    }
    DWORD wrote = 0;
    WriteFile(fh, "hello", 5, &wrote, nullptr);
    BY_HANDLE_FILE_INFORMATION fi{};
    GetFileInformationByHandle(fh, &fi);
    CloseHandle(fh);
    u64 dev = u64(fi.dwVolumeSerialNumber);
    u64 ino = (u64(fi.nFileIndexHigh) << 32) | fi.nFileIndexLow;

    string utfA = utf8(drive_name(noteA).data(), drive_name(noteA).size());
    InterlockedExchange(&posted_events, 0);
    sm_watch(1, (const u8 *)utfA.data(), utfA.size());
    Sleep(50);
    if (!MoveFileW(subA.c_str(), subB.c_str())) {
        fprintf(stderr, "FAIL setup: MoveFileW subA->subB err=%lu\n", (unsigned long)GetLastError());
        sm_unwatch(1);
        return 1;
    }
    for (int i = 0; i < 40 && InterlockedCompareExchange(&posted_events, 0, 0) == 0; i++) Sleep(25);
    if (InterlockedCompareExchange(&posted_events, 0, 0) == 0) {
        fprintf(stderr, "FAIL sm_watch did not notify on parent dir rename\n");
        failed++;
    } else {
        printf("PASS sm_watch notifies on parent dir rename\n");
    }
    u8 moved_buf[4096] = {0};
    u64 mlen = sm_moved(1, (const u8 *)utfA.data(), utfA.size(), dev, ino, moved_buf, sizeof moved_buf);
    sm_unwatch(1);
    string expectedB = utf8(drive_name(noteB).data(), drive_name(noteB).size());
    if (mlen == 0 || string((const char *)moved_buf, mlen) != expectedB) {
        fprintf(stderr, "FAIL sm_moved parent dir rename: got '%.*s' want '%s'\n",
                (int)mlen, (const char *)moved_buf, expectedB.c_str());
        failed++;
    } else {
        printf("PASS sm_moved parent dir rename\n");
    }
    DeleteFileW(noteB.c_str());
    RemoveDirectoryW(subB.c_str());
    RemoveDirectoryW(root_w);

    // 2. compare_excerpt must never split UTF-8/UTF-16 surrogates and must show diffs past byte 400.
    string utf_split(399, 'a');
    utf_split += "\xF0\x9F\x8C\x99"; // 4-byte emoji crossing byte 400
    utf_split += " DIFF_MARKER tail";
    u64 range[2] = {401, 412};
    auto ex = compare_excerpt((const u8 *)utf_split.data(), utf_split.size(), range, 2, 400);
    if (ex.empty() || ex.find(L"DIFF_MARKER") == wstring::npos) {
        fprintf(stderr, "FAIL compare_excerpt: empty or missing DIFF_MARKER\n");
        failed++;
    } else {
        printf("PASS compare_excerpt utf8+offset\n");
    }

    // 3. Extended drive-root path \\?\C:\long... must keep trailing backslash on parent dir.
    wstring ext_root = L"\\\\?\\C:\\" + wstring(250, L'x');
    auto sep = ext_root.rfind(L'\\');
    if (win_parent_dir(ext_root, sep) != L"\\\\?\\C:\\") {
        fprintf(stderr, "FAIL win_parent_dir on extended drive root\n");
        failed++;
    } else {
        printf("PASS win_parent_dir extended drive root\n");
    }

    // 4. sm_moved must never follow a file moved into uppercase /$RECYCLE.BIN/.
    wstring rb_root = wstring(root_w) + L"\\$RECYCLE.BIN";
    wstring rb_src = wstring(root_w) + L"\\trash_src.md";
    wstring rb_dst = rb_root + L"\\trashed.md";
    CreateDirectoryW(root_w, nullptr);
    CreateDirectoryW(rb_root.c_str(), nullptr);
    HANDLE th = CreateFileW(rb_src.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (th != INVALID_HANDLE_VALUE) {
        WriteFile(th, "bye", 3, &wrote, nullptr);
        BY_HANDLE_FILE_INFORMATION tfi{};
        GetFileInformationByHandle(th, &tfi);
        CloseHandle(th);
        u64 tdev = u64(tfi.dwVolumeSerialNumber);
        u64 tino = (u64(tfi.nFileIndexHigh) << 32) | tfi.nFileIndexLow;
        string utf_src = utf8(drive_name(rb_src).data(), drive_name(rb_src).size());
        sm_watch(2, (const u8 *)utf_src.data(), utf_src.size());
        if (MoveFileW(rb_src.c_str(), rb_dst.c_str())) {
            u8 tbuf[4096] = {0};
            u64 tlen = sm_moved(2, (const u8 *)utf_src.data(), utf_src.size(), tdev, tino, tbuf, sizeof tbuf);
            if (tlen != 0) {
                fprintf(stderr, "FAIL sm_moved followed uppercase $RECYCLE.BIN: '%.*s'\n", (int)tlen, (const char *)tbuf);
                failed++;
            } else {
                printf("PASS sm_moved ignores uppercase $RECYCLE.BIN\n");
            }
        }
        sm_unwatch(2);
        DeleteFileW(rb_dst.c_str());
        DeleteFileW(rb_src.c_str());
    }
    RemoveDirectoryW(rb_root.c_str());
    RemoveDirectoryW(root_w);

    // 5. directory() in common.h must resolve paths > 260 characters (needed by sm_allowed).
    wstring long_ext = L"\\\\?\\" + wstring(root_w) + L"_long";
    CreateDirectoryW(long_ext.c_str(), nullptr);
    vector<wstring> created_dirs = {long_ext};
    wstring cur = long_ext;
    for (int i = 0; i < 6; i++) {
        cur += L"\\seg_" + std::to_wstring(i) + L"_" + wstring(42, L'x');
        CreateDirectoryW(cur.c_str(), nullptr);
        created_dirs.push_back(cur);
    }
    wstring plain_long = drive_name(cur.substr(4));
    wstring resolved_long = directory(plain_long);
    for (auto it = created_dirs.rbegin(); it != created_dirs.rend(); ++it) RemoveDirectoryW(it->c_str());
    if (plain_long.size() <= 260 || resolved_long.empty()) {
        fprintf(stderr, "FAIL directory() on >260 char path (len=%zu, resolved_empty=%d)\n",
                plain_long.size(), resolved_long.empty());
        failed++;
    } else {
        printf("PASS directory() resolves >260 char path\n");
    }

    // 6. Same-directory symlink (dir\link.md -> dir\real.md) must record target_leaf and match it.
    wstring sym_dir = wstring(root_w) + L"_samedir";
    wstring real_f = sym_dir + L"\\real.md";
    wstring link_f = sym_dir + L"\\link.md";
    wstring tmp_f = sym_dir + L"\\real.tmp";
    CreateDirectoryW(sym_dir.c_str(), nullptr);
    HANDLE rf = CreateFileW(real_f.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (rf != INVALID_HANDLE_VALUE) {
        WriteFile(rf, "v1", 2, &wrote, nullptr);
        CloseHandle(rf);
        if ((CreateSymbolicLinkW(link_f.c_str(), L"real.md", 0x2) || CreateSymbolicLinkW(link_f.c_str(), L"real.md", 0)) &&
            GetFileAttributesW(link_f.c_str()) != INVALID_FILE_ATTRIBUTES) {
            string utf_link = utf8(drive_name(link_f).data(), drive_name(link_f).size());
            InterlockedExchange(&posted_events, 0);
            sm_watch(3, (const u8 *)utf_link.data(), utf_link.size());
            Sleep(50);
            HANDLE tf = CreateFileW(tmp_f.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
            if (tf != INVALID_HANDLE_VALUE) {
                WriteFile(tf, "v2", 2, &wrote, nullptr);
                CloseHandle(tf);
                MoveFileExW(tmp_f.c_str(), real_f.c_str(), MOVEFILE_REPLACE_EXISTING);
            }
            for (int i = 0; i < 40 && InterlockedCompareExchange(&posted_events, 0, 0) == 0; i++) Sleep(25);
            LONG got_same = InterlockedCompareExchange(&posted_events, 0, 0);
            sm_unwatch(3);
            DeleteFileW(link_f.c_str());
            if (got_same == 0) {
                fprintf(stderr, "FAIL windows same-dir symlink atomic replace did not notify\n");
                failed++;
            } else {
                printf("PASS windows same-dir symlink watch notified\n");
            }
        } else {
            printf("SKIP windows same-dir symlink (CreateSymbolicLinkW err=%lu)\n", (unsigned long)GetLastError());
        }
        DeleteFileW(tmp_f.c_str());
        DeleteFileW(real_f.c_str());
    }
    RemoveDirectoryW(sym_dir.c_str());

    return failed ? 1 : 0;
}
