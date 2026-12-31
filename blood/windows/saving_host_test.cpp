#include "../app/windows/common.h"
#include <commdlg.h>
#include <cstdio>
#include <mutex>

struct Surface { HWND hwnd = nullptr; };
static int offscreen = 1;
static u64 active = 0;

static Surface *surface(u64) { return nullptr; }
static volatile LONG posted_events = 0;
static void post(int kind, int32_t, u64) {
    if (kind == 5) InterlockedIncrement(&posted_events);
}

extern "C" u64 smd_look(int32_t, const char *, size_t, const void *, void (*)(int32_t)) { return 4000; }
extern "C" void smd_look_away(int32_t) {}

static wstring picked_folder, picked_name, picked_filter, picked_ending;
static BOOL fake_save_name(OPENFILENAMEW *p) {
    picked_folder = p->lpstrInitialDir ? p->lpstrInitialDir : L"";
    picked_name = p->lpstrFile;
    picked_filter = p->lpstrFilter + wcslen(p->lpstrFilter) + 1;
    picked_ending = p->lpstrDefExt;
    return FALSE;
}
#undef GetSaveFileNameW
#define GetSaveFileNameW fake_save_name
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
    u64 mlen = sm_moved(1, (const u8 *)utfA.data(), utfA.size(), dev, ino, 0, moved_buf, sizeof moved_buf);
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

    // 2. The comparison dialog has its own test: compare_test.cpp. Save As starts in the given folder with the
    //    given name, adds .md, and shows the Markdown endings first.
    offscreen = 0;
    u8 chosen[64];
    const char *walk = "Walk.mdx";
    auto windows_folder = drive_name(L"C:\\Windows");
    auto windows_utf8 = utf8(windows_folder.data(), windows_folder.size());
    u64 picked = sm_save_panel((const u8 *)windows_utf8.data(), windows_utf8.size(), (const u8 *)walk, 8, chosen, sizeof chosen);
    offscreen = 1;
    if (picked || picked_name != L"Walk.mdx" || picked_folder.find(L"C:\\Windows") == wstring::npos || picked_ending != L"md" ||
        picked_filter.find(L"*.md;") || picked_filter.find(L"*.mdx") == wstring::npos || picked_filter.find(L"*.markdown") == wstring::npos) {
        fprintf(stderr, "FAIL Save As panel: %ls %ls %ls %ls\n", picked_folder.c_str(), picked_name.c_str(), picked_filter.c_str(), picked_ending.c_str());
        failed++;
    } else {
        printf("PASS Save As panel folder, name and endings\n");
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
            u64 tlen = sm_moved(2, (const u8 *)utf_src.data(), utf_src.size(), tdev, tino, 0, tbuf, sizeof tbuf);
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

    // 7. A program that keeps the note open and writes on is followed after its first change, also by the next watcher.
    //    A note that was parked under a dotted name is heard when it comes back, and other notes are not.
    wstring open_dir = wstring(root_w) + L"_open";
    wstring open_f = open_dir + L"\\note.md", parked_f = open_dir + L"\\.parked.md", back_f = open_dir + L"\\renamed.md";
    CreateDirectoryW(open_dir.c_str(), nullptr);
    string utf_open = utf8(drive_name(open_f).data(), drive_name(open_f).size());
    auto heard = [&](int wait_ms) {
        for (int i = 0; i < wait_ms / 10 && InterlockedCompareExchange(&posted_events, 0, 0) == 0; i++) Sleep(10);
        return InterlockedExchange(&posted_events, 0) != 0;
    };
    auto check = [&](bool ok, const char *what) {
        fprintf(ok ? stdout : stderr, "%s %s\n", ok ? "PASS" : "FAIL", what);
        failed += !ok;
    };
    HANDLE of = CreateFileW(open_f.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (of == INVALID_HANDLE_VALUE) return 1;
    WriteFile(of, "one\n", 4, &wrote, nullptr);
    CloseHandle(of);
    sm_watch(5, (const u8 *)utf_open.data(), utf_open.size());
    Sleep(300);
    InterlockedExchange(&posted_events, 0);
    of = CreateFileW(open_f.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    check(of != INVALID_HANDLE_VALUE && heard(1000), "a rewrite is heard when it begins");
    bool each = true;
    for (int i = 0; i < 6; i++) {
        WriteFile(of, "more\n", 5, &wrote, nullptr);
        each = heard(400) && each;
        Sleep(20);
    }
    check(each, "every part of an open rewrite is heard");
    sm_watch(5, (const u8 *)utf_open.data(), utf_open.size());
    Sleep(1000);
    InterlockedExchange(&posted_events, 0);
    WriteFile(of, "after a rest\n", 13, &wrote, nullptr);
    check(heard(1000), "a writer that rested for a second is heard by the next watcher");
    CloseHandle(of);
    Sleep(400);
    InterlockedExchange(&posted_events, 0);
    check(MoveFileW(open_f.c_str(), parked_f.c_str()) && heard(1000), "a parked note is heard");
    sm_watch(5, (const u8 *)utf_open.data(), utf_open.size());
    Sleep(300);
    InterlockedExchange(&posted_events, 0);
    check(MoveFileW(parked_f.c_str(), back_f.c_str()) && heard(1000), "a parked note that comes back under another name is heard");
    sm_unwatch(5);
    string utf_back = utf8(drive_name(back_f).data(), drive_name(back_f).size());
    sm_watch(5, (const u8 *)utf_back.data(), utf_back.size());
    Sleep(300);
    InterlockedExchange(&posted_events, 0);
    of = CreateFileW(parked_f.c_str(), GENERIC_WRITE, 7, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (of != INVALID_HANDLE_VALUE) CloseHandle(of);
    check(!heard(400), "another file in the folder is not heard while the note is there");
    sm_unwatch(5);
    DeleteFileW(parked_f.c_str());
    DeleteFileW(back_f.c_str());
    DeleteFileW(open_f.c_str());
    RemoveDirectoryW(open_dir.c_str());

    return failed ? 1 : 0;
}
