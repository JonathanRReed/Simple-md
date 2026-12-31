// Windows file watching (ReadDirectoryChangesW), shutdown guard, and Win32 saving dialogs.
#include <winioctl.h>
#include <commctrl.h>
#include <atomic>
#include <cstddef>
#include <memory>

struct WinWatch {
    int32_t id = 0;
    wstring opened;
    wstring path;
    wstring dir;
    wstring leaf;
    wstring dir_leaf;
    wstring target_dir;
    wstring target_leaf;
    u64 dev = 0;
    u64 ino = 0;
    u64 created = 0;
    std::atomic<bool> over{false};  // The system gave no more news, so another watcher is needed.
    std::atomic<u64> grew_at{0};  // When the open file was last found longer without any news of it.
    HANDLE dir_h = INVALID_HANDLE_VALUE;
    HANDLE parent_h = INVALID_HANDLE_VALUE;
    HANDLE target_dir_h = INVALID_HANDLE_VALUE;
    HANDLE stop_ev = nullptr;
    HANDLE thread = nullptr;
    HANDLE config_ready = nullptr;
    ~WinWatch() {
        if (config_ready) CloseHandle(config_ready);
        if (stop_ev) CloseHandle(stop_ev);
        if (dir_h != INVALID_HANDLE_VALUE) CloseHandle(dir_h);
        if (parent_h != INVALID_HANDLE_VALUE) CloseHandle(parent_h);
        if (target_dir_h != INVALID_HANDLE_VALUE) CloseHandle(target_dir_h);
    }
};

static std::mutex watch_lock;
static std::map<int32_t, std::shared_ptr<WinWatch>> watches;

static wstring to_win_abs(const u8 *raw, size_t n) {
    auto s = drive_name(wide(raw, n));
    if (s.empty()) return {};
    std::replace(s.begin(), s.end(), L'/', L'\\');
    if (s.size() >= 240) s = L"\\\\?\\" + s;
    return s;
}

static wstring win_parent_dir(const wstring &full, size_t sep) {
    if (sep > 0 && full[sep - 1] == L':') return full.substr(0, sep + 1);
    return full.substr(0, sep);
}

static bool notify_matches(const vector<u8> &buf, DWORD bytes, const wstring &target, bool any_arrival = false) {
    if (bytes == 0) return true;
    size_t off = 0;
    const size_t name_off = offsetof(FILE_NOTIFY_INFORMATION, FileName);
    while (off + name_off <= bytes) {
        auto *info = reinterpret_cast<const FILE_NOTIFY_INFORMATION *>(buf.data() + off);
        if (info->FileNameLength > bytes - off - name_off) break;
        wstring name(info->FileName, info->FileNameLength / sizeof(wchar_t));
        if (!_wcsicmp(name.c_str(), target.c_str())) return true;
        if (any_arrival && (info->Action == FILE_ACTION_ADDED || info->Action == FILE_ACTION_RENAMED_NEW_NAME)) return true;
        if (!info->NextEntryOffset || info->NextEntryOffset > bytes - off) break;
        off += info->NextEntryOffset;
    }
    return false;
}

// Asks by name and keeps no handle, so another program's save by replacement never meets one of ours.
static bool file_size(const wstring &path, u64 &size) {
    WIN32_FILE_ATTRIBUTE_DATA data{};
    if (!GetFileAttributesExW(path.c_str(), GetFileExInfoStandard, &data)) return false;
    size = (u64(data.nFileSizeHigh) << 32) | data.nFileSizeLow;
    return true;
}

static bool file_gone(const wstring &path) {
    if (GetFileAttributesW(path.c_str()) != INVALID_FILE_ATTRIBUTES) return false;
    DWORD err = GetLastError();
    return err == ERROR_FILE_NOT_FOUND || err == ERROR_PATH_NOT_FOUND;
}

static DWORD WINAPI watch_worker(void *param) {
    std::unique_ptr<std::shared_ptr<WinWatch>> holder(static_cast<std::shared_ptr<WinWatch> *>(param));
    auto w = *holder;
    vector<u8> buf(16384), pbuf(8192), tbuf(16384);
    HANDLE ov_ev = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    if (!ov_ev) return 0;
    HANDLE pov_ev = w->parent_h != INVALID_HANDLE_VALUE ? CreateEventW(nullptr, TRUE, FALSE, nullptr) : nullptr;
    HANDLE tov_ev = w->target_dir_h != INVALID_HANDLE_VALUE ? CreateEventW(nullptr, TRUE, FALSE, nullptr) : nullptr;
    OVERLAPPED ov{}, pov{}, tov{};
    bool dir_armed = false, parent_armed = false, target_armed = false;
    DWORD dir_filter = FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_SIZE |
                       FILE_NOTIFY_CHANGE_LAST_WRITE | FILE_NOTIFY_CHANGE_ATTRIBUTES |
                       FILE_NOTIFY_CHANGE_SECURITY;
    auto drain = [&]() {
        DWORD b = 0;
        if (dir_armed) {
            CancelIo(w->dir_h);
            GetOverlappedResult(w->dir_h, &ov, &b, TRUE);
            dir_armed = false;
        }
        if (parent_armed) {
            CancelIo(w->parent_h);
            GetOverlappedResult(w->parent_h, &pov, &b, TRUE);
            parent_armed = false;
        }
        if (target_armed) {
            CancelIo(w->target_dir_h);
            GetOverlappedResult(w->target_dir_h, &tov, &b, TRUE);
            target_armed = false;
        }
    };
    // Windows reports nothing while a program keeps the file open and writes on. After a change the size is
    // compared for a moment, and for ten seconds once it has grown that way.
    const ULONGLONG SOON = 150, LATER = 10000;
    u64 size = 0;
    ULONGLONG changed_at = 0;
    auto changed = [&]() {
        file_size(w->path, size);
        changed_at = GetTickCount64();
        post(5, w->id, 0);
    };
    auto patience = [&]() -> DWORD {
        ULONGLONG now = GetTickCount64();
        if (changed_at && now - changed_at < SOON) return 10;
        if (w->grew_at && now - w->grew_at < LATER) return 250;
        return INFINITE;
    };
    if (w->id > 0 && file_size(w->path, size)) changed_at = GetTickCount64();
    while (WaitForSingleObject(w->stop_ev, 0) == WAIT_TIMEOUT) {
        if (!dir_armed) {
            ResetEvent(ov_ev);
            ov = OVERLAPPED{};
            ov.hEvent = ov_ev;
            if (!ReadDirectoryChangesW(w->dir_h, buf.data(), (DWORD)buf.size(), FALSE, dir_filter, nullptr, &ov, nullptr))
                break;
            dir_armed = true;
        }
        if (pov_ev && !parent_armed) {
            ResetEvent(pov_ev);
            pov = OVERLAPPED{};
            pov.hEvent = pov_ev;
            if (ReadDirectoryChangesW(w->parent_h, pbuf.data(), (DWORD)pbuf.size(), FALSE,
                                      FILE_NOTIFY_CHANGE_DIR_NAME, nullptr, &pov, nullptr)) {
                parent_armed = true;
            } else {
                CloseHandle(pov_ev);
                pov_ev = nullptr;
            }
        }
        if (w->config_ready) {
            // A replacement profile won't send events to the old directory.
            // Fall back to retries if the parent watch couldn't be armed.
            if (!w->dir_leaf.empty() && !parent_armed) break;
            SetEvent(w->config_ready);
        }
        if (tov_ev && !target_armed) {
            ResetEvent(tov_ev);
            tov = OVERLAPPED{};
            tov.hEvent = tov_ev;
            if (ReadDirectoryChangesW(w->target_dir_h, tbuf.data(), (DWORD)tbuf.size(), FALSE,
                                      dir_filter, nullptr, &tov, nullptr)) {
                target_armed = true;
            } else {
                CloseHandle(tov_ev);
                tov_ev = nullptr;
            }
        }
        HANDLE handles[4] = {w->stop_ev, ov_ev, nullptr, nullptr};
        int tags[4] = {0, 1, 0, 0};
        DWORD count = 2;
        if (pov_ev && parent_armed) { handles[count] = pov_ev; tags[count] = 2; count++; }
        if (tov_ev && target_armed) { handles[count] = tov_ev; tags[count] = 3; count++; }
        DWORD wait = WaitForMultipleObjects(count, handles, FALSE, w->id > 0 ? patience() : INFINITE);
        if (wait == WAIT_TIMEOUT) {
            u64 before = size;
            if (file_size(w->path, size) && size != before) {
                changed();
                w->grew_at = changed_at;
            }
            continue;
        }
        if (wait < WAIT_OBJECT_0 || wait >= WAIT_OBJECT_0 + count) break;
        int hit = tags[wait - WAIT_OBJECT_0];
        if (hit == 0) break;
        if (hit == 1) {
            dir_armed = false;
            DWORD bytes = 0;
            if (!GetOverlappedResult(w->dir_h, &ov, &bytes, FALSE)) break;
            // A note that was moved away may come back under any name.
            if (notify_matches(buf, bytes, w->leaf, w->ino && file_gone(w->path)) ||
                (w->target_dir_h == INVALID_HANDLE_VALUE && !w->target_leaf.empty() &&
                 notify_matches(buf, bytes, w->target_leaf)))
                changed();
        } else if (hit == 2 && pov_ev) {
            parent_armed = false;
            DWORD bytes = 0;
            if (!GetOverlappedResult(w->parent_h, &pov, &bytes, FALSE)) {
                CloseHandle(pov_ev);
                pov_ev = nullptr;
            } else if (notify_matches(pbuf, bytes, w->dir_leaf)) {
                post(5, w->id, 0);
            }
        } else if (hit == 3 && tov_ev) {
            target_armed = false;
            DWORD bytes = 0;
            if (!GetOverlappedResult(w->target_dir_h, &tov, &bytes, FALSE)) {
                CloseHandle(tov_ev);
                tov_ev = nullptr;
            } else if (notify_matches(tbuf, bytes, w->target_leaf)) {
                changed();
            }
        }
    }
    drain();
    if (w->config_ready && WaitForSingleObject(w->config_ready,0)==WAIT_OBJECT_0 &&
        WaitForSingleObject(w->stop_ev,0)==WAIT_TIMEOUT) post(5,-1,0);
    if (w->id > 0 && WaitForSingleObject(w->stop_ev, 0) == WAIT_TIMEOUT) {
        w->over = true;
        post(5, w->id, 1);
    }
    if (tov_ev) CloseHandle(tov_ev);
    if (pov_ev) CloseHandle(pov_ev);
    CloseHandle(ov_ev);
    return 0;
}

static void stop_watch(const std::shared_ptr<WinWatch> &w) {
    if (!w) return;
    if (w->stop_ev) SetEvent(w->stop_ev);
    if (w->dir_h != INVALID_HANDLE_VALUE) CancelIoEx(w->dir_h, nullptr);
    if (w->parent_h != INVALID_HANDLE_VALUE) CancelIoEx(w->parent_h, nullptr);
    if (w->target_dir_h != INVALID_HANDLE_VALUE) CancelIoEx(w->target_dir_h, nullptr);
    if (w->thread) {
        WaitForSingleObject(w->thread, 1000);
        CloseHandle(w->thread);
        w->thread = nullptr;
    }
    // stop_ev, dir_h, parent_h and target_dir_h are closed by ~WinWatch() once both stop_watch and watch_worker release w.
}

// In looks.h.
extern "C" u64 smd_look(int32_t id, const char *path, size_t n, const void *known, void (*changed)(int32_t));
extern "C" void smd_look_away(int32_t id);
static void looked(int32_t id) { post(5, id, 0); }
extern "C" u64 sm_look(int32_t id, const u8 *path, size_t n, const void *known) {
    return smd_look(id, (const char *)path, n, known, looked);
}

extern "C" void sm_unwatch(int32_t id) {
    smd_look_away(id);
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

// 2: a watcher could not start. Then the app looks itself.
extern "C" int32_t sm_watch(int32_t id, const u8 *path, size_t n) {
    auto full = to_win_abs(path, n);
    if (full.empty()) return 0;
    auto sep = full.rfind(L'\\');
    if (sep == wstring::npos || sep < 2) return 0;
    wstring dir = win_parent_dir(full, sep);
    wstring leaf = full.substr(sep + 1);
    if (leaf.empty()) return 0;

    // Record the file identity (dev, ino, creation time) for document watches (id > 0)
    // and close the file handle immediately so we never block atomic MoveFileExW
    // replacements by external editors or config saves. sm_moved re-opens by FileId.
    u64 fdev = 0, fino = 0, fcreated = 0;
    if (id > 0) {
        HANDLE fh = CreateFileW(full.c_str(), FILE_READ_ATTRIBUTES,
                                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
        if (fh != INVALID_HANDLE_VALUE) {
            BY_HANDLE_FILE_INFORMATION info{};
            if (GetFileType(fh) == FILE_TYPE_DISK && GetFileInformationByHandle(fh, &info) &&
                !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT))) {
                fdev = u64(info.dwVolumeSerialNumber);
                fino = (u64(info.nFileIndexHigh) << 32) | info.nFileIndexLow;
                fcreated = (u64(info.ftCreationTime.dwHighDateTime) << 32) | info.ftCreationTime.dwLowDateTime;
            }
            CloseHandle(fh);
        }
    }

    std::shared_ptr<WinWatch> old;
    {
        std::lock_guard<std::mutex> guard(watch_lock);
        auto it = watches.find(id);
        if (!fino && id > 0 && it != watches.end() &&
            it->second->ino != 0 && !_wcsicmp(it->second->path.c_str(), full.c_str())) {
            // One that never started, because the folder was gone too, watches nothing.
            if (it->second->thread && !it->second->over) return 0;
            fdev = it->second->dev; fino = it->second->ino; fcreated = it->second->created;
        }
        if (it != watches.end()) {
            old = std::move(it->second);
            watches.erase(it);
        }
    }
    stop_watch(old);

    auto w = std::make_shared<WinWatch>();
    w->id = id;
    w->opened = drive_name(wide(path, n));
    w->path = full;
    w->dir = dir;
    w->leaf = leaf;
    w->dev = fdev;
    w->ino = fino;
    w->created = fcreated;
    if (old && !_wcsicmp(old->path.c_str(), full.c_str())) w->grew_at = old->grew_at.load();
    w->dir_h = CreateFileW(dir.c_str(), FILE_LIST_DIRECTORY,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED, nullptr);
    // Watch the parent for a rename of the note or config folder itself.
    if ((id > 0 || id == -1) && w->dir_h != INVALID_HANDLE_VALUE) {
        auto psep = dir.rfind(L'\\');
        if (psep != wstring::npos && psep + 1 < dir.size()) {
            wstring grand = win_parent_dir(dir, psep);
            w->dir_leaf = dir.substr(psep + 1);
            if (!grand.empty() && !w->dir_leaf.empty()) {
                w->parent_h = CreateFileW(grand.c_str(), FILE_LIST_DIRECTORY,
                                          FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                          nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED, nullptr);
            }
        }
    }
    if (id > 0 && w->dir_h != INVALID_HANDLE_VALUE) {
        // If full is a symlink/junction target in another directory, watch the target folder too.
        wstring target_full;
        HANDLE th = CreateFileW(full.c_str(), FILE_READ_ATTRIBUTES,
                                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                nullptr, OPEN_EXISTING, 0, nullptr);
        if (th != INVALID_HANDLE_VALUE) {
            auto real = final_path(th, w->opened);
            CloseHandle(th);
            if (real.size() > 3) {
                auto rutf = utf8(real.data(), real.size());
                target_full = to_win_abs((const u8 *)rutf.c_str(), rutf.size());
            }
        } else {
            // Dangling symlink: resolve the reparse target's parent directory so recreating the target notifies us.
            HANDLE rh = CreateFileW(full.c_str(), FILE_READ_ATTRIBUTES,
                                    FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                    nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS, nullptr);
            if (rh != INVALID_HANDLE_VALUE) {
                struct {
                    ULONG ReparseTag;
                    USHORT ReparseDataLength;
                    USHORT Reserved;
                    USHORT SubstituteNameOffset;
                    USHORT SubstituteNameLength;
                    USHORT PrintNameOffset;
                    USHORT PrintNameLength;
                    ULONG Flags;
                    WCHAR PathBuffer[4096];
                } rdb{};
                DWORD returned = 0;
                if (DeviceIoControl(rh, FSCTL_GET_REPARSE_POINT, nullptr, 0, &rdb, sizeof rdb, &returned, nullptr) &&
                    rdb.ReparseTag == IO_REPARSE_TAG_SYMLINK && rdb.SubstituteNameLength > 0 &&
                    (size_t)rdb.SubstituteNameOffset + rdb.SubstituteNameLength <= sizeof rdb.PathBuffer) {
                    wstring sub(reinterpret_cast<const wchar_t *>(reinterpret_cast<const u8 *>(rdb.PathBuffer) + rdb.SubstituteNameOffset),
                                rdb.SubstituteNameLength / sizeof(wchar_t));
                    if (sub.rfind(L"\\??\\", 0) == 0) sub = sub.substr(4);
                    if (rdb.Flags & 1) { // SYMLINK_FLAG_RELATIVE
                        wstring rel = dir;
                        if (!rel.empty() && rel.back() != L'\\') rel += L'\\';
                        rel += sub;
                        wchar_t resolved_buf[32768];
                        DWORD got = GetFullPathNameW(rel.c_str(), 32760, resolved_buf, nullptr);
                        if (got > 0 && got < 32760) sub.assign(resolved_buf, got);
                    }
                    auto sutf = utf8(sub.data(), sub.size());
                    target_full = to_win_abs((const u8 *)sutf.c_str(), sutf.size());
                }
                CloseHandle(rh);
            }
        }
        if (!target_full.empty()) {
            auto rsep = target_full.rfind(L'\\');
            if (rsep != wstring::npos && rsep >= 2) {
                wstring rdir = win_parent_dir(target_full, rsep);
                wstring rleaf = target_full.substr(rsep + 1);
                if (!rdir.empty() && !rleaf.empty()) {
                    if (_wcsicmp(rdir.c_str(), dir.c_str()) != 0) {
                        w->target_dir = rdir;
                        w->target_leaf = rleaf;
                        w->target_dir_h = CreateFileW(rdir.c_str(), FILE_LIST_DIRECTORY,
                                                      FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                                      nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED, nullptr);
                    } else if (_wcsicmp(rleaf.c_str(), leaf.c_str()) != 0) {
                        w->target_leaf = rleaf;
                    }
                }
            }
        }
    }
    if (w->dir_h != INVALID_HANDLE_VALUE) {
        w->stop_ev = CreateEventW(nullptr, TRUE, FALSE, nullptr);
        if (w->stop_ev) {
            if (id==-1) w->config_ready=CreateEventW(nullptr,TRUE,FALSE,nullptr);
            auto *arg = new std::shared_ptr<WinWatch>(w);
            w->thread = CreateThread(nullptr, 0, watch_worker, arg, 0, nullptr);
            if (!w->thread) delete arg;
        }
    }
    int32_t doubt = !w->thread || (!w->target_dir.empty() && w->target_dir_h == INVALID_HANDLE_VALUE) ? 2 : 0;
    std::shared_ptr<WinWatch> raced;
    {
        std::lock_guard<std::mutex> guard(watch_lock);
        auto it = watches.find(id);
        if (it != watches.end()) raced = std::move(it->second);
        watches[id] = std::move(w);
    }
    stop_watch(raced);
    return doubt;
}

extern "C" u64 sm_moved(int32_t id, const u8 *old, size_t n, u64 dev, u64 ino, int64_t, u8 *out, size_t cap) {
    auto full = to_win_abs(old, n);
    if (full.empty()) return 0;
    std::lock_guard<std::mutex> guard(watch_lock);
    auto it = watches.find(id);
    if (it == watches.end()) return 0;
    auto &w = it->second;
    if (!w->ino || _wcsicmp(w->path.c_str(), full.c_str())) return 0;
    if (w->dev != dev || w->ino != ino) return 0;
    DWORD attrs = GetFileAttributesW(full.c_str());
    DWORD err = attrs == INVALID_FILE_ATTRIBUTES ? GetLastError() : 0;
    if (attrs != INVALID_FILE_ATTRIBUTES || (err != ERROR_FILE_NOT_FOUND && err != ERROR_PATH_NOT_FOUND)) return 0;
    HANDLE fresh = INVALID_HANDLE_VALUE;
    if (w->opened.size() >= 3 && w->opened[1] == L':') {
        wchar_t vol_root[4] = {w->opened[0], L':', L'\\', 0};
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
        }
    }
    if (fresh == INVALID_HANDLE_VALUE) return 0;
    BY_HANDLE_FILE_INFORMATION info{};
    bool same_id = GetFileInformationByHandle(fresh, &info) &&
                   !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) &&
                   info.nNumberOfLinks == 1 &&
                   u64(info.dwVolumeSerialNumber) == dev &&
                   ((u64(info.nFileIndexHigh) << 32) | info.nFileIndexLow) == ino &&
                   (((u64(info.ftCreationTime.dwHighDateTime) << 32) | info.ftCreationTime.dwLowDateTime) == w->created);
    auto real = same_id ? final_path(fresh, w->opened) : wstring{};
    CloseHandle(fresh);
    if (real.size() <= 3 || !local(real)) return 0;
    auto pos = real.rfind(L'/');
    if (pos == wstring::npos || pos + 1 >= real.size() || real[pos + 1] == L'.') return 0;
    wstring lowered = real;
    for (auto &c : lowered) c = towlower(c);
    if (lowered.find(L"/$recycle.bin") != wstring::npos || lowered.find(L"/.trash") != wstring::npos) return 0;
    auto real_utf8 = utf8(real.data(), real.size());
    auto check_path = to_win_abs((const u8 *)real_utf8.c_str(), real_utf8.size());
    HANDLE ch = CreateFileW(check_path.c_str(), FILE_READ_ATTRIBUTES,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (ch == INVALID_HANDLE_VALUE) return 0;
    BY_HANDLE_FILE_INFORMATION ci{};
    bool ok = GetFileInformationByHandle(ch, &ci) &&
              !(ci.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) &&
              u64(ci.dwVolumeSerialNumber) == dev &&
              ((u64(ci.nFileIndexHigh) << 32) | ci.nFileIndexLow) == ino;
    CloseHandle(ch);
    if (!ok) return 0;
    return copy_bytes(real_utf8, out, cap);
}

extern "C" int32_t sm_config_status(const u8 *path, size_t n) {
    auto full = to_win_abs(path, n);
    if (full.empty()) return -1;
    auto sep = full.rfind(L'\\');
    if (sep == wstring::npos || sep < 2) return -1;
    wstring dir = win_parent_dir(full, sep);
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
    return found;
}

extern "C" int32_t sm_config_watch(const u8 *path, size_t n) {
    sm_unwatch(-1);
    if (sm_config_status(path,n)<0) return -1;
    sm_watch(-1,path,n);
    // Creating the thread doesn't arm ReadDirectoryChangesW. Read the
    // current name only after the worker has submitted its request.
    std::shared_ptr<WinWatch> config;
    {
        std::lock_guard<std::mutex> guard(watch_lock);
        auto it=watches.find(-1);
        if (it!=watches.end()) config=it->second;
    }
    bool armed=false;
    if (config && config->thread && config->config_ready) {
        HANDLE ready[]={config->config_ready,config->thread};
        armed=WaitForMultipleObjects(2,ready,FALSE,250)==WAIT_OBJECT_0;
    }
    int found=sm_config_status(path,n);
    return found<0 ? -1 : found | (armed ? 0 : 2);
}

static DWORD WINAPI leave_worker(void *arg) {
    DWORD secs = (DWORD)(uintptr_t)arg;
    if (secs > 86400) secs = 86400;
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
    auto sep = p.find_last_of(L"/\\");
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
    auto chosen_w = drive_name(file.data());
    auto chosen = chosen_w.empty() ? string{} : utf8(chosen_w.data(), chosen_w.size());
    if (chosen.empty() || chosen.size() > cap) {
        if (chosen.empty())
            MessageBoxW(picker.hwndOwner, L"Choose a file on a local drive. Network shares are not supported.",
                        L"SimpleMD Blood", MB_OK);
        return 0;
    }
    memcpy(out, chosen.data(), chosen.size());
    auto chosen_abs = to_win_abs((const u8 *)chosen.data(), chosen.size());
    bool existing = !chosen_abs.empty() && GetFileAttributesW(chosen_abs.c_str()) != INVALID_FILE_ATTRIBUTES;
    return chosen.size() + (existing ? cap : 0);
}

// 0 asks before closing, 1 before reverting, 2 before moving, 3 before sharing.
extern "C" u32 sm_close_choice(const u8 *path, size_t n, u32 kind) {
    if (offscreen) return 0;
    auto p = wide(path, n);
    auto sep = p.find_last_of(L"/\\");
    auto name = p.empty() ? wstring(L"Untitled") : (sep == wstring::npos ? p : p.substr(sep + 1));
    HWND owner = surface(active) ? surface(active)->hwnd : nullptr;
    if (kind == 1) {
        wstring msg = L"Revert \u201C" + name + L"\u201D to the version on disk?";
        return MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_OKCANCEL | MB_ICONQUESTION | MB_DEFBUTTON2) == IDOK ? 2 : 0;
    }
    wstring heading = L"Save changes to \u201C" + name + L"\u201D?";
    if (kind) heading = L"Save \u201C" + name + (kind == 2 ? L"\u201D before moving?" : L"\u201D before sharing?");
    wstring detail = kind ? L"" : (sep != wstring::npos) ? p : L"Your changes will be lost if you don\u2019t save them.";
    using TaskDialogIndirectFn = HRESULT(WINAPI *)(const TASKDIALOGCONFIG *, int *, int *, BOOL *);
    static HMODULE mod = LoadLibraryW(L"comctl32.dll"); // Stays loaded between questions.
    if (mod) {
        auto fn = reinterpret_cast<TaskDialogIndirectFn>(reinterpret_cast<void *>(GetProcAddress(mod, "TaskDialogIndirect")));
        if (fn) {
            const TASKDIALOG_BUTTON buttons[] = {
                { 101, L"&Save" },
                { 102, L"Do&n't Save" },
            };
            TASKDIALOGCONFIG cfg{};
            cfg.cbSize = sizeof(cfg);
            cfg.hwndParent = owner;
            cfg.dwFlags = TDF_ALLOW_DIALOG_CANCELLATION;
            cfg.dwCommonButtons = TDCBF_CANCEL_BUTTON;
            cfg.pszWindowTitle = L"SimpleMD Blood";
            cfg.pszMainIcon = TD_WARNING_ICON;
            cfg.pszMainInstruction = heading.c_str();
            cfg.pszContent = detail.c_str();
            cfg.cButtons = kind ? 1 : 2;
            cfg.pButtons = buttons;
            cfg.nDefaultButton = 101;
            int pressed = IDCANCEL;
            if (SUCCEEDED(fn(&cfg, &pressed, nullptr, nullptr)))
                return pressed == 101 ? 1 : pressed == 102 ? 2 : 0;
        }
    }
    wstring msg = heading + (kind ? L"" : L"\n\n") + detail;
    int res = MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", (kind ? MB_OKCANCEL : MB_YESNOCANCEL) | MB_ICONWARNING);
    return res == IDOK || res == IDYES ? 1 : res == IDNO ? 2 : 0;
}

extern "C" u32 sm_save_problem(const u8 *path, size_t n, const u8 *reason, size_t m, u32 kind) {
    if (offscreen) return 0;
    auto p = wide(path, n);
    auto sep = p.find_last_of(L"/\\");
    auto name = p.empty() ? wstring(L"Untitled") : (sep == wstring::npos ? p : p.substr(sep + 1));
    wstring msg = (kind == 2 ? L"Close \"" + name + L"\"?" : L"Could not save \"" + name + L"\".") + L"\n\n" + wide(reason, m);
    if (!p.empty()) msg += L"\n" + p;
    HWND owner = surface(active) ? surface(active)->hwnd : nullptr;
    if (kind == 2) return MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_OKCANCEL | MB_ICONWARNING) == IDOK;
    if (kind == 1) {
        msg += L"\n\nYes: Recreate File\nNo: Save As... or Discard Changes\nCancel: Cancel";
        int res = MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_YESNOCANCEL | MB_ICONWARNING);
        if (res == IDYES) return 1;
        if (res != IDNO) return 0;
        wstring next = L"Save \"" + name + L"\" to a new file, or discard your unsaved changes?\n\n"
                       L"Yes: Save As...\nNo: Discard Changes\nCancel: Cancel";
        int res2 = MessageBoxW(owner, next.c_str(), L"SimpleMD Blood", MB_YESNOCANCEL | MB_ICONWARNING | MB_DEFBUTTON3);
        return res2 == IDYES ? 2 : res2 == IDNO ? 3 : 0;
    }
    msg += L"\n\nYes: Retry\nNo: Save As...\nCancel: Cancel";
    int res = MessageBoxW(owner, msg.c_str(), L"SimpleMD Blood", MB_YESNOCANCEL | MB_ICONWARNING);
    return res == IDYES ? 1 : res == IDNO ? 2 : 0;
}
