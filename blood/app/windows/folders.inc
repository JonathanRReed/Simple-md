#include <shlobj.h>
#include <shlwapi.h>
#include <atomic>
#include <memory>
#include <set>
#include <sstream>
#include "../shared/search.h"
static char *rules_file(const wstring &file, DWORD limit, size_t &size) {
    HANDLE h=CreateFileW(file.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                         nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if (h==INVALID_HANDLE_VALUE) return nullptr;
    auto full=final_path(h,file);
    BY_HANDLE_FILE_INFORMATION info;
    char *data=nullptr;
    if (GetFileType(h)==FILE_TYPE_DISK && GetFileInformationByHandle(h,&info) &&
        !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) &&
        !info.nFileSizeHigh && info.nFileSizeLow && info.nFileSizeLow<=limit && full==file) {
        data=(char *)malloc(info.nFileSizeLow+1);
        DWORD got;
        if (data && ReadFile(h,data,info.nFileSizeLow,&got,nullptr) && got==info.nFileSizeLow) {
            data[got]=0;
            size=got;
        } else {
            free(data);
            data=nullptr;
        }
    }
    CloseHandle(h);
    return data;
}


static bool is_under_ci(const wstring &path, const wstring &root) {
    return !root.empty() && path.size() >= root.size() && !_wcsnicmp(path.c_str(), root.c_str(), root.size()) &&
           (root.back() == '/' || path.size() == root.size() || path[root.size()] == '/');
}

// The folder itself, however its name is written: through a junction, a SUBST drive or a short name.
using FolderId = std::pair<DWORD, u64>;
static FolderId folder_id(const wstring &dir, wstring *real = nullptr) {
    HANDLE h = CreateFileW(win_open_path(dir).c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
    if (h == INVALID_HANDLE_VALUE) return {};
    // Without the opened name it stays the path on the disk, not one on a SUBST drive.
    if (real) *real = final_path(h, {});
    BY_HANDLE_FILE_INFORMATION info{};
    FolderId id{};
    if (GetFileInformationByHandle(h, &info)) id = {info.dwVolumeSerialNumber, (u64)info.nFileIndexHigh << 32 | info.nFileIndexLow};
    CloseHandle(h);
    return id;
}
// Every real folder above `home` and itself. If its last folders are missing, the nearest one that exists decides.
static void add_homes(wstring home, std::set<FolderId> &homes) {
    wstring real;
    while (local(home) && home.size() > 3 && folder_id(home, &real) == FolderId{}) home = parent_of(home);
    if (real.empty() && local(home)) real = home;
    for (; real.size() > 3; real = parent_of(real)) homes.insert(folder_id(real));
}

// Never invoke a command in a project. Inspect marker names and enumerate
// ordinary local files only. Skip hidden folders, junctions and other volumes.
static wstring project(wstring dir, bool &astro) {
    auto limit = environment_path(L"SIMPLEMD_BLOOD_EDIT_ONLY");
    if (getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && limit.empty()) return {};
    if (limit.empty()) {
        auto profile = environment_path(L"SIMPLEMD_BLOOD_HOME");
        if (!profile.empty()) limit = parent_of(profile);
    }
    // A command can set a USERPROFILE other than the account's own folder. Neither grants a root.
    std::set<FolderId> homes;
    add_homes(environment_path(L"USERPROFILE"), homes);
    PWSTR known = nullptr;
    if (SUCCEEDED(SHGetKnownFolderPath(FOLDERID_Profile, 0, nullptr, &known))) add_homes(drive_name(known), homes);
    CoTaskMemFree(known);
    for (int i = 0; i < 32 && local(dir) && dir.size() > 3; ++i) {
        if (!limit.empty() && !is_under_ci(dir, limit)) break;
        auto id = folder_id(dir);
        if (id == FolderId{} || homes.count(id)) break;
        DWORD a = GetFileAttributesW(dir.c_str());
        if (a == INVALID_FILE_ATTRIBUTES || !(a & FILE_ATTRIBUTE_DIRECTORY) || (a & FILE_ATTRIBUTE_REPARSE_POINT)) break;
        for (size_t j = 0; j < std::size(markers); ++j) {
            DWORD flags = GetFileAttributesW((dir + L"/" + wide(markers[j],strlen(markers[j]))).c_str());
            if (flags != INVALID_FILE_ATTRIBUTES && !(flags & FILE_ATTRIBUTE_REPARSE_POINT) &&
                (!(flags & FILE_ATTRIBUTE_DIRECTORY) || j == 6)) {
                astro = j < 6;
                return dir;
            }
        }
        dir.resize(dir.rfind('/'));
    }
    return {};
}
extern "C" u64 sm_project(const u8 *raw, size_t n, u8 *out, size_t cap) {
    bool astro = false;
    auto root = project(wide(raw, n), astro);
    auto bytes = utf8(root.data(), root.size());
    if (bytes.empty() || bytes.size() >= cap) return 0;
    *out = astro;
    return 1 + copy_bytes(bytes, out + 1, cap - 1);
}
extern "C" u64 smt_picture_root(const u8 *p, u64 n, u8 *out, u64 cap) {
    auto got = sm_project(p, n, out, cap);
    if (got > 1 && !out[0]) {
        // A package manifest alone is not a grant to embed sibling files.
        auto git = wide(out + 1, got - 1) + L"/.git";
        DWORD flags = GetFileAttributesW(git.c_str());
        if (flags == INVALID_FILE_ATTRIBUTES || (flags & FILE_ATTRIBUTE_REPARSE_POINT)) return 0;
    }
    return got;
}

static bool earlier(const wstring &a, const wstring &b) {
    int order = StrCmpLogicalW(a.c_str(), b.c_str());
    return order ? order < 0 : a < b;
}
struct Walk {
    u64 host;
    int turn, direction;
    wstring paths;
    std::atomic<bool> cancelled{false};
    unsigned left = scan_limit;
    bool everywhere = false;
    ProjectFiles files{};
    size_t prefix=0;
    vector<wstring> names;

    bool gather(const wstring &dir, int depth, bool folders, const Ignore *parent=nullptr) {
        if (!local(dir) || dir.find(L"/../") != wstring::npos || directory(dir).empty()) return false;
        WIN32_FIND_DATAW f;
        auto prefix_dir = child_prefix(dir);
        HANDLE search = FindFirstFileW((prefix_dir + L"*").c_str(), &f);
        if (search == INVALID_HANDLE_VALUE) return false;
        size_t len=0;
        auto dir_bytes=utf8(dir.data(),dir.size());
        Ignore rules{parent, parent ? dir_bytes.size()+1-prefix : 0,
                     direction==INT_MIN ? rules_file(dir+L"/.gitignore",65536,len) : nullptr};
        do {
            if (!left || cancelled) break;
            --left;
            if (*f.cFileName == '.' || (f.dwFileAttributes & (FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM))) continue;
            // Folder Files includes note aliases. Never descend into junctions
            // or include aliases in a project-wide search.
            if ((f.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) &&
                (direction == INT_MIN || (f.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) ||
                 f.dwReserved0 != IO_REPARSE_TAG_SYMLINK)) continue;
            wstring name = f.cFileName, file = prefix_dir + name;
            if (name.find_first_of(L"\r\n") != wstring::npos || file.size() > 2700) continue;
            auto ext = PathFindExtensionW(name.c_str());
            if (f.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
                if (!_wcsicmp(ext, L".app") || name == L"node_modules") continue;
                if (folders) names.push_back(file + L"/");
                if (depth && name != L"build" && name != L"dist" && name != L"vendor")
                    gather(file, depth - 1, false,&rules);
            } else {
                auto suffix=utf8(ext,wcslen(ext));
                if (!note_extension(suffix.c_str())) continue;
                if (direction == INT_MIN) {
                    auto path=utf8(file.data(),file.size());
                    if (path.size()<=prefix || !visible_file(&files,&rules,path.c_str()+prefix)) continue;
                    HANDLE h = CreateFileW(file.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE |
                                           FILE_SHARE_DELETE, nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
                    if (h == INVALID_HANDLE_VALUE) continue;
                    auto real = final_path(h,file);
                    CloseHandle(h);
                    if (real != file) continue;
                }
                names.push_back(file);
            }
        } while (FindNextFileW(search, &f));
        free(rules.lines);
        FindClose(search);
        return true;
    }
    void scan(const wstring &dir) {
        if (!local(dir)) return;
        size_t n=0;
        auto data=rules_file(dir+L"/.git/index",8u<<20,n);
        files=project_files(data,n);
        prefix=utf8(dir.data(),dir.size()).size()+1;
        gather(dir,scan_depth,false);
        release_files(&files);
    }
    void send(u32 kind, const wstring &path = {}) {
        if (!cancelled) post(kind, turn, host, utf8(path.data(), path.size()));
    }
    void run() {
        if (direction == INT_MIN) {
            std::wistringstream lines(paths);
            std::set<wstring> visited;
            wstring dir;
            while (visited.size() < scan_roots && left && !cancelled && std::getline(lines, dir)) {
                bool astro = false;
                auto root = project(dir, astro);
                if (!root.empty()) {
                    dir = root;
                    send(17, dir);
                }
                if (visited.insert(dir).second) scan(dir);
            }
            std::sort(names.begin(), names.end(), earlier);
            string batch;
            for (auto &file : names) {
                if (cancelled) return;
                auto name = utf8(file.data(), file.size());
                if (batch.size() + name.size() >= path_batch) {
                    post(7, turn, host, std::move(batch));
                    batch.clear();
                }
                batch += name + "\n";
            }
            if (!batch.empty()) post(7, turn, host, std::move(batch));
            if (everywhere && left && !cancelled) {
                send(18);
                names.clear();
                auto wguard=environment_path(L"SIMPLEMD_BLOOD_EDIT_ONLY");
                auto guard_utf8=utf8(wguard.data(),wguard.size());
                const char *sample=getenv("SIMPLEMD_BLOOD_TEST_SPOTLIGHT");
                if (!guard_utf8.empty() && sample) {
                    std::istringstream rows(sample);
                    string path;
                    while (left && !cancelled && std::getline(rows,path)) {
                        --left;
                        auto file=drive_name(wide(path.data(),path.size()));
                        if (file.empty()) continue;
                        auto norm=utf8(file.data(),file.size());
                        if (!search_candidate(norm.c_str(),guard_utf8.c_str())) continue;
                        auto flags=GetFileAttributesW(file.c_str());
                        if (flags!=INVALID_FILE_ATTRIBUTES && !(flags & (FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY)))
                            names.push_back(file);
                    }
                } else if (!getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && !getenv("SIMPLEMD_BLOOD_HOME")) {
                    wchar_t home[32768];
                    DWORD n=GetEnvironmentVariableW(L"USERPROFILE",home,32768);
                    if (n && n<32768) {
                        auto path=slash(home);
                        if (!path.empty()) scan(wide(path.data(),path.size()));
                    }
                }
                std::sort(names.begin(),names.end(),earlier);
                for (auto &file:names) send(7,file);
            }
            return send(7);
        }
        auto dir = direction == 2 || direction == 3 ? paths : parent_of(paths);
        if (!gather(dir, 0, !direction || direction == 3)) return send(15, L"Could not read this folder.");
        std::sort(names.begin(), names.end(), earlier);
        size_t total = names.size(), i = std::lower_bound(names.begin(), names.end(), paths, earlier) - names.begin();
        size_t listed = i < total && names[i] == paths;
        if (direction == 1 || direction == -1) {
            if (total > 300 && ((direction < 0 && !i) || (direction > 0 && i + listed == total)))
                return send(15, L"That’s the end of this list.");
            auto next = direction > 0 ? i + listed : i + total - 1;
            return send(13, total > listed ? names[next % total] : wstring{});
        }
        size_t start = total > 300 && i > 150 ? std::min(i - 150, total - 300) : 0;
        for (i = start; i < std::min(total, start + 300); ++i) send(6, names[i]);
        send(!direction && total > 300 ? 19 : 6);
    }
};
static std::map<u64, std::weak_ptr<Walk>> scans;
extern "C" void sm_cancel_nearby(u64 host) {
    if (auto scan = scans[host].lock()) scan->cancelled = true;
    scans.erase(host);
}
static DWORD WINAPI walk_thread(void *param) {
    std::unique_ptr<std::shared_ptr<Walk>> scan(static_cast<std::shared_ptr<Walk> *>(param));
    (*scan)->run();
    return 0;
}
extern "C" void sm_siblings(u64 host, int turn, int direction, const u8 *p, size_t n) {
    sm_cancel_nearby(host);
    auto scan = std::make_shared<Walk>();
    scan->host = host;
    scan->turn = turn;
    scan->everywhere = direction==INT_MIN+1;
    scan->direction = scan->everywhere ? INT_MIN : direction;
    scan->paths = wide(p, n);
    scans[host] = scan;
    auto job = new std::shared_ptr<Walk>(scan);
    if (!QueueUserWorkItem(walk_thread, job, WT_EXECUTEDEFAULT)) {
        delete job;
        scan->send(15, L"Could not read this folder.");
    }
}
extern "C" void sm_nearby(u64 host, int turn, u32 everywhere, const u8 *p, size_t n) {
    sm_siblings(host, turn, INT_MIN+!!everywhere, p, n);
}
