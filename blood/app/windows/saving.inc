// Windows file watching (ReadDirectoryChangesW), shutdown guard, and Win32 saving dialogs.
#include <memory>

struct WinWatch {
    int32_t id = 0;
    wstring path;
    wstring dir;
    wstring leaf;
    HANDLE file_h = INVALID_HANDLE_VALUE;
    u64 dev = 0;
    u64 ino = 0;
    HANDLE dir_h = INVALID_HANDLE_VALUE;
    HANDLE stop_ev = nullptr;
    HANDLE thread = nullptr;
};

static std::mutex watch_lock;
static std::map<int32_t, std::shared_ptr<WinWatch>> watches;

static wstring to_win_abs(const u8 *raw, size_t n) {
    auto s = wide(raw, n);
    if (s.size() >= 3 && iswalpha(s[0]) && s[1] == L':' && (s[2] == L'/' || s[2] == L'\\')) {
        std::replace(s.begin(), s.end(), L'/', L'\\');
        return s;
    }
    if (!local(s)) return {};
    wchar_t cwd[32768];
    DWORD cn = GetCurrentDirectoryW(32768, cwd);
    if (cn < 3 || cn >= 32768 || cwd[1] != L':') return {};
    std::replace(s.begin(), s.end(), L'/', L'\\');
    return wstring(cwd, 2) + s;
}

static DWORD WINAPI watch_worker(void *param) {
    std::unique_ptr<std::shared_ptr<WinWatch>> holder(static_cast<std::shared_ptr<WinWatch> *>(param));
    auto w = *holder;
    vector<u8> buf(16384);
    HANDLE ov_ev = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    if (!ov_ev) return 0;
    while (WaitForSingleObject(w->stop_ev, 0) == WAIT_TIMEOUT) {
        ResetEvent(ov_ev);
        OVERLAPPED ov{};
        ov.hEvent = ov_ev;
        DWORD filter = FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_SIZE |
                       FILE_NOTIFY_CHANGE_LAST_WRITE | FILE_NOTIFY_CHANGE_ATTRIBUTES |
                       FILE_NOTIFY_CHANGE_SECURITY;
        if (!ReadDirectoryChangesW(w->dir_h, buf.data(), (DWORD)buf.size(), FALSE, filter, nullptr, &ov, nullptr))
            break;
        HANDLE handles[2] = {ov_ev, w->stop_ev};
        DWORD wait = WaitForMultipleObjects(2, handles, FALSE, INFINITE);
        if (wait != WAIT_OBJECT_0) {
            CancelIo(w->dir_h);
            break;
        }
        DWORD bytes = 0;
        if (!GetOverlappedResult(w->dir_h, &ov, &bytes, FALSE)) break;
        bool hit = bytes == 0;
        size_t off = 0;
        while (!hit && off + sizeof(FILE_NOTIFY_INFORMATION) <= bytes) {
            auto *info = reinterpret_cast<const FILE_NOTIFY_INFORMATION *>(buf.data() + off);
            wstring name(info->FileName, info->FileNameLength / sizeof(wchar_t));
            if (!_wcsicmp(name.c_str(), w->leaf.c_str())) hit = true;
            if (!info->NextEntryOffset) break;
            off += info->NextEntryOffset;
        }
        if (hit) post(5, w->id, 0);
    }
    CloseHandle(ov_ev);
    return 0;
}

static void stop_watch(const std::shared_ptr<WinWatch> &w) {
    if (!w) return;
    if (w->stop_ev) SetEvent(w->stop_ev);
    if (w->dir_h != INVALID_HANDLE_VALUE) CancelIoEx(w->dir_h, nullptr);
    if (w->thread) {
        WaitForSingleObject(w->thread, 1000);
        CloseHandle(w->thread);
        w->thread = nullptr;
    }
    if (w->stop_ev) { CloseHandle(w->stop_ev); w->stop_ev = nullptr; }
    if (w->dir_h != INVALID_HANDLE_VALUE) { CloseHandle(w->dir_h); w->dir_h = INVALID_HANDLE_VALUE; }
    if (w->file_h != INVALID_HANDLE_VALUE) { CloseHandle(w->file_h); w->file_h = INVALID_HANDLE_VALUE; }
}

extern "C" void sm_unwatch(int32_t id) {
    std::shared_ptr<WinWatch> old;
    {
        std::lock_guard<std::mutex> guard(watch_lock);
        auto it = watches.find(id);
        if (it != watches.end()) {
            old = std::move(it->second);
            watches.erase(it);
        }
    }
    stop_watch(old);
}

extern "C" void sm_watch(int32_t id, const u8 *path, size_t n) {
    auto full = to_win_abs(path, n);
    if (full.empty()) return;
    auto sep = full.rfind(L'\\');
    if (sep == wstring::npos || sep < 2) return;
    wstring dir = sep == 2 ? full.substr(0, 3) : full.substr(0, sep);
    wstring leaf = full.substr(sep + 1);
    if (leaf.empty()) return;

    HANDLE fh = CreateFileW(full.c_str(), FILE_READ_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    u64 fdev = 0, fino = 0;
    if (fh != INVALID_HANDLE_VALUE) {
        BY_HANDLE_FILE_INFORMATION info{};
        if (GetFileType(fh) != FILE_TYPE_DISK || !GetFileInformationByHandle(fh, &info) ||
            (info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT))) {
            CloseHandle(fh);
            fh = INVALID_HANDLE_VALUE;
        } else {
            fdev = u64(info.dwVolumeSerialNumber);
            fino = (u64(info.nFileIndexHigh) << 32) | info.nFileIndexLow;
        }
    }

    std::shared_ptr<WinWatch> old;
    {
        std::lock_guard<std::mutex> guard(watch_lock);
        auto it = watches.find(id);
        if (fh == INVALID_HANDLE_VALUE && id > 0 && it != watches.end() &&
            it->second->file_h != INVALID_HANDLE_VALUE && !_wcsicmp(it->second->path.c_str(), full.c_str())) {
            return;
        }
        if (it != watches.end()) {
            old = std::move(it->second);
            watches.erase(it);
        }
    }
    stop_watch(old);

    auto w = std::make_shared<WinWatch>();
    w->id = id;
    w->path = full;
    w->dir = dir;
    w->leaf = leaf;
    w->file_h = fh;
    w->dev = fdev;
    w->ino = fino;
    w->dir_h = CreateFileW(dir.c_str(), FILE_LIST_DIRECTORY,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED, nullptr);
    if (w->dir_h != INVALID_HANDLE_VALUE) {
        w->stop_ev = CreateEventW(nullptr, TRUE, FALSE, nullptr);
        if (w->stop_ev) {
            auto *arg = new std::shared_ptr<WinWatch>(w);
            w->thread = CreateThread(nullptr, 0, watch_worker, arg, 0, nullptr);
            if (!w->thread) delete arg;
        }
    }
    std::lock_guard<std::mutex> guard(watch_lock);
    watches[id] = std::move(w);
}

extern "C" u64 sm_moved(int32_t id, const u8 *old, size_t n, u64 dev, u64 ino, u8 *out, size_t cap) {
    auto full = to_win_abs(old, n);
    if (full.empty()) return 0;
    std::lock_guard<std::mutex> guard(watch_lock);
    auto it = watches.find(id);
    if (it == watches.end()) return 0;
    auto &w = it->second;
    if (w->file_h == INVALID_HANDLE_VALUE || _wcsicmp(w->path.c_str(), full.c_str())) return 0;
    DWORD attrs = GetFileAttributesW(full.c_str());
    if (attrs != INVALID_FILE_ATTRIBUTES || GetLastError() != ERROR_FILE_NOT_FOUND) return 0;
    BY_HANDLE_FILE_INFORMATION info{};
    if (!GetFileInformationByHandle(w->file_h, &info) || info.nNumberOfLinks != 1 ||
        w->dev != dev || w->ino != ino ||
        ((u64(info.nFileIndexHigh) << 32) | info.nFileIndexLow) != ino)
        return 0;
    HANDLE query_h = w->file_h;
    HANDLE fresh = INVALID_HANDLE_VALUE;
    if (w->path.size() >= 3 && w->path[1] == L':') {
        wchar_t vol_root[4] = {w->path[0], L':', L'\\', 0};
        HANDLE vh = CreateFileW(vol_root, FILE_READ_ATTRIBUTES,
                                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
        if (vh != INVALID_HANDLE_VALUE) {
            FILE_ID_DESCRIPTOR fid{};
            fid.dwSize = sizeof fid;
            fid.Type = FileIdType;
            fid.FileId.LowPart = (DWORD)(ino & 0xFFFFFFFFULL);
            fid.FileId.HighPart = (LONG)(ino >> 32);
            fresh = OpenFileById(vh, &fid, FILE_READ_ATTRIBUTES,
                                 FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, nullptr, 0);
            CloseHandle(vh);
            if (fresh != INVALID_HANDLE_VALUE) query_h = fresh;
        }
    }
    auto real = final_path(query_h);
    if (fresh != INVALID_HANDLE_VALUE) CloseHandle(fresh);
    if (real.size() <= 3) return 0;
    wchar_t cwd[32768];
    DWORD cn = GetCurrentDirectoryW(32768, cwd);
    if (cn < 3 || cn >= 32768 || towupper(real[0]) != towupper(cwd[0])) return 0;
    auto slash_path = real.substr(2);
    auto pos = slash_path.rfind(L'/');
    if (pos == wstring::npos || pos + 1 >= slash_path.size() || slash_path[pos + 1] == L'.') return 0;
    if (slash_path.find(L"/$Recycle.Bin") != wstring::npos || slash_path.find(L"/.Trash") != wstring::npos) return 0;
    auto check_path = to_win_abs((const u8 *)utf8(slash_path.data(), slash_path.size()).c_str(),
                                 utf8(slash_path.data(), slash_path.size()).size());
    HANDLE ch = CreateFileW(check_path.c_str(), FILE_READ_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (ch == INVALID_HANDLE_VALUE) return 0;
    BY_HANDLE_FILE_INFORMATION ci;
    bool ok = GetFileInformationByHandle(ch, &ci) &&
              u64(ci.dwVolumeSerialNumber) == dev &&
              ((u64(ci.nFileIndexHigh) << 32) | ci.nFileIndexLow) == ino;
    CloseHandle(ch);
    if (!ok) return 0;
    return copy_bytes(utf8(slash_path.data(), slash_path.size()), out, cap);
}

extern "C" int32_t sm_config_watch(const u8 *path, size_t n) {
    sm_unwatch(-1);
    auto full = to_win_abs(path, n);
    if (full.empty()) return -1;
    auto sep = full.rfind(L'\\');
    if (sep == wstring::npos || sep < 2) return -1;
    wstring dir = sep == 2 ? full.substr(0, 3) : full.substr(0, sep);
    DWORD dattrs = GetFileAttributesW(dir.c_str());
    if (dattrs != INVALID_FILE_ATTRIBUTES && !(dattrs & FILE_ATTRIBUTE_DIRECTORY)) return -1;
    int found = 0;
    HANDLE h = CreateFileW(full.c_str(), FILE_READ_ATTRIBUTES,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (h == INVALID_HANDLE_VALUE) {
        DWORD e = GetLastError();
        if (e != ERROR_FILE_NOT_FOUND && e != ERROR_PATH_NOT_FOUND) return -1;
    } else {
        BY_HANDLE_FILE_INFORMATION info;
        bool ok = GetFileType(h) == FILE_TYPE_DISK && GetFileInformationByHandle(h, &info) &&
                  !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) &&
                  info.nNumberOfLinks == 1 && !info.nFileSizeHigh && info.nFileSizeLow < 1000000;
        CloseHandle(h);
        if (!ok) return -1;
        found = 1;
    }
    sm_watch(-1, path, n);
    std::lock_guard<std::mutex> guard(watch_lock);
    auto it = watches.find(-1);
    bool ok = it != watches.end() && it->second->dir_h != INVALID_HANDLE_VALUE && it->second->thread != nullptr;
    return found | (ok ? 0 : 2);
}

static DWORD WINAPI leave_worker(void *arg) {
    DWORD secs = (DWORD)(uintptr_t)arg;
    Sleep(secs * 1000);
    TerminateProcess(GetCurrentProcess(), 0);
    return 0;
}

extern "C" void sm_leave_after(u32 seconds) {
    HANDLE t = CreateThread(nullptr, 0, leave_worker, (void *)(uintptr_t)seconds, 0, nullptr);
    if (t) CloseHandle(t);
}

extern "C" u32 sm_confirm_replace(const u8 *path, size_t n, u64 bytes) {
    if (offscreen) return 0;
    auto p = wide(path, n);
    auto sep = p.rfind(L'/');
    auto name = sep == wstring::npos ? p : p.substr(sep + 1);
    wstring msg = L"Replace \"" + name + L"\"?\n\nThe file now contains " + std::to_wstring(bytes) +
                  L" bytes. This will replace its contents.";
    HWND owner = surface(active) ? surface(active)->hwnd : nullptr;
    return MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_OKCANCEL | MB_ICONWARNING | MB_DEFBUTTON2) == IDOK;
}

extern "C" u64 sm_save_panel(const u8 *root, size_t n, const u8 *name, size_t m, u8 *out, size_t cap) {
    if (offscreen) return 0;
    vector<wchar_t> file(32768, 0);
    auto leaf = wide(name, m);
    if (!leaf.empty() && leaf.size() < file.size()) memcpy(file.data(), leaf.c_str(), (leaf.size() + 1) * sizeof(wchar_t));
    auto folder = to_win_abs(root, n);
    OPENFILENAMEW picker{sizeof(OPENFILENAMEW)};
    picker.hwndOwner = surface(active) ? surface(active)->hwnd : nullptr;
    picker.lpstrFile = file.data();
    picker.nMaxFile = (DWORD)file.size();
    picker.lpstrInitialDir = folder.empty() ? nullptr : folder.c_str();
    picker.lpstrFilter = documents;
    picker.lpstrDefExt = L"md";
    picker.Flags = OFN_NOCHANGEDIR | OFN_PATHMUSTEXIST | OFN_EXPLORER | OFN_OVERWRITEPROMPT | OFN_NOREADONLYRETURN;
    if (!GetSaveFileNameW(&picker)) return 0;
    auto chosen = slash(file.data());
    if (chosen.empty() || chosen.size() > cap) {
        if (chosen.empty())
            MessageBoxW(picker.hwndOwner, L"Choose a file on the drive where you started SimpleMD Blood.",
                        L"SimpleMD Blood", MB_OK);
        return 0;
    }
    memcpy(out, chosen.data(), chosen.size());
    bool existing = GetFileAttributesW(file.data()) != INVALID_FILE_ATTRIBUTES;
    return chosen.size() + (existing ? cap : 0);
}

extern "C" u32 sm_close_choice(const u8 *path, size_t n, u32 revert) {
    if (offscreen) return 0;
    auto p = wide(path, n);
    auto sep = p.rfind(L'/');
    auto name = p.empty() ? wstring(L"Untitled") : (sep == wstring::npos ? p : p.substr(sep + 1));
    HWND owner = surface(active) ? surface(active)->hwnd : nullptr;
    if (revert) {
        wstring msg = L"Revert \"" + name + L"\" to the version on disk?";
        return MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_OKCANCEL | MB_ICONQUESTION | MB_DEFBUTTON2) == IDOK ? 2 : 0;
    }
    wstring msg = L"Save changes to \"" + name + L"\"?";
    if (!p.empty()) msg += L"\n\n" + p;
    int res = MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_YESNOCANCEL | MB_ICONQUESTION);
    return res == IDYES ? 1 : res == IDNO ? 2 : 0;
}

extern "C" u32 sm_save_problem(const u8 *path, size_t n, const u8 *reason, size_t m, u32 missing) {
    if (offscreen) return 0;
    auto p = wide(path, n);
    auto sep = p.rfind(L'/');
    auto name = p.empty() ? wstring(L"Untitled") : (sep == wstring::npos ? p : p.substr(sep + 1));
    wstring msg = L"Could not save \"" + name + L"\".\n\n" + wide(reason, m);
    if (!p.empty()) msg += L"\n" + p;
    msg += missing ? L"\n\nYes: Recreate File\nNo: Save As...\nCancel: Cancel"
                   : L"\n\nYes: Retry\nNo: Save As...\nCancel: Cancel";
    HWND owner = surface(active) ? surface(active)->hwnd : nullptr;
    int res = MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_YESNOCANCEL | MB_ICONWARNING);
    return res == IDYES ? 1 : res == IDNO ? 2 : 0;
}

extern "C" int32_t sm_compare(u64 host, const u8 *draft, size_t n, const u8 *file, size_t m,
                              const u64 *, size_t, const u64 *, size_t) {
    if (offscreen) return 0;
    auto a = wide(draft, std::min<size_t>(n, 400));
    auto b = wide(file, std::min<size_t>(m, 400));
    wstring msg = L"The file changed on disk while you were editing.\n\n"
                  L"Your version:\n" + a + L"\n\nOn disk:\n" + b +
                  L"\n\nYes: Save My Version\nNo: Use Disk Version\nCancel: Cancel";
    HWND owner = surface(host) ? surface(host)->hwnd : nullptr;
    int res = MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_YESNOCANCEL | MB_ICONWARNING);
    return res == IDYES ? 60 : res == IDNO ? 61 : 0;
}
