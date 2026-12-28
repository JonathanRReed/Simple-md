#include <shlwapi.h>
#include <atomic>
#include <memory>
#include <set>
#include <sstream>

// Never invoke a command in a project. Inspect marker names and enumerate
// ordinary local files only. Skip hidden folders, junctions and other volumes.
static wstring project(wstring dir, bool &astro) {
    constexpr const wchar_t *markers[] = {L"astro.config.mjs", L"astro.config.ts", L"astro.config.js",
        L"astro.config.cjs", L"astro.config.mts", L"astro.config.cts", L".git", L"package.json",
        L"mkdocs.yml", L"hugo.toml", L"_config.yml"};
    auto guard = getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    auto limit = guard ? wide(guard, strlen(guard)) : wstring{};
    for (int i = 0; i < 32 && local(dir); ++i) {
        if (!limit.empty() && dir != limit && dir.find(limit + L"/") != 0) break;
        DWORD a = GetFileAttributesW(dir.c_str());
        if (a == INVALID_FILE_ATTRIBUTES || !(a & FILE_ATTRIBUTE_DIRECTORY) || (a & FILE_ATTRIBUTE_REPARSE_POINT)) break;
        for (size_t j = 0; j < std::size(markers); ++j) {
            DWORD flags = GetFileAttributesW((dir + L"/" + markers[j]).c_str());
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
extern "C" u64 smt_picture_root(const u8 *p, u64 n, u8 *out, u64 cap) { return sm_project(p, n, out, cap); }

static bool earlier(const wstring &a, const wstring &b) {
    int order = StrCmpLogicalW(a.c_str(), b.c_str());
    return order ? order < 0 : a < b;
}
struct Walk {
    u64 host;
    int turn, direction;
    wstring paths;
    std::atomic<bool> cancelled{false};
    unsigned left = 20000;
    vector<wstring> names;

    bool gather(const wstring &dir, int depth, bool folders) {
        if (!local(dir) || dir.find(L"/../") != wstring::npos || directory(dir).size() <= 3) return false;
        WIN32_FIND_DATAW f;
        HANDLE search = FindFirstFileW((dir + L"/*").c_str(), &f);
        if (search == INVALID_HANDLE_VALUE) return false;
        do {
            if (!left || cancelled) break;
            --left;
            if (*f.cFileName == '.' || (f.dwFileAttributes & (FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM |
                                                            FILE_ATTRIBUTE_REPARSE_POINT))) continue;
            wstring name = f.cFileName, file = dir + L"/" + name;
            if (name.find_first_of(L"\r\n") != wstring::npos || file.size() > 2700) continue;
            auto ext = PathFindExtensionW(name.c_str());
            if (f.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
                if (!_wcsicmp(ext, L".app") || name == L"node_modules") continue;
                if (folders) names.push_back(file + L"/");
                if (depth && name != L"build" && name != L"dist" && name != L"vendor")
                    gather(file, depth - 1, false);
            } else if (!_wcsicmp(ext, L".md") || !_wcsicmp(ext, L".mdx") || !_wcsicmp(ext, L".markdown") ||
                       !_wcsicmp(ext, L".mdown") || !_wcsicmp(ext, L".mkd"))
            {
                if (direction == INT_MIN) {
                    HANDLE h = CreateFileW(file.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE |
                                           FILE_SHARE_DELETE, nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
                    if (h == INVALID_HANDLE_VALUE) continue;
                    auto real = final_path(h);
                    CloseHandle(h);
                    if (real.size() <= 2 || real.substr(2) != file) continue;
                }
                names.push_back(file);
            }
        } while (FindNextFileW(search, &f));
        FindClose(search);
        return true;
    }
    void send(u32 kind, const wstring &path = {}) {
        if (!cancelled) post(kind, turn, host, utf8(path.data(), path.size()));
    }
    void run() {
        if (direction == INT_MIN) {
            std::wistringstream lines(paths);
            std::set<wstring> visited;
            wstring dir;
            while (visited.size() < 32 && left && !cancelled && std::getline(lines, dir)) {
                bool astro = false;
                auto root = project(dir, astro);
                if (!root.empty()) {
                    dir = root;
                    send(17, dir);
                }
                if (visited.insert(dir).second) gather(dir, 6, false);
            }
            std::sort(names.begin(), names.end(), earlier);
            string batch;
            for (auto &file : names) {
                if (cancelled) return;
                auto name = utf8(file.data(), file.size());
                if (batch.size() + name.size() >= 8192) {
                    post(7, turn, host, std::move(batch));
                    batch.clear();
                }
                batch += name + "\n";
            }
            if (!batch.empty()) post(7, turn, host, std::move(batch));
            return send(7);
        }
        auto dir = direction == 2 || direction == 3 ? paths : paths.substr(0, paths.rfind('/'));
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
    scan->direction = direction;
    scan->paths = wide(p, n);
    scans[host] = scan;
    auto job = new std::shared_ptr<Walk>(scan);
    if (!QueueUserWorkItem(walk_thread, job, WT_EXECUTEDEFAULT)) {
        delete job;
        scan->send(15, L"Could not read this folder.");
    }
}
extern "C" void sm_nearby(u64 host, int turn, u32, const u8 *p, size_t n) {
    sm_siblings(host, turn, INT_MIN, p, n);
}
