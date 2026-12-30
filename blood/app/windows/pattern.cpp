#include "pattern.h"
#include <cwctype>

// Bounded fallback for Read and Vim. Reject syntax we cannot interpret.
// Offsets always refer to the original UTF-8, including after a surrogate pair.
extern "C" u64 sm_search_work_ns() {
    FILETIME start,end,kernel,user;
    if (!GetThreadTimes(GetCurrentThread(),&start,&end,&kernel,&user)) return 0;
    auto ticks=[](FILETIME t) { return (u64(t.dwHighDateTime)<<32) | t.dwLowDateTime; };
    return (ticks(kernel)+ticks(user))*100;
}
static WinPattern reader;
static u64 deadline;
static bool exact;
static u32 scalar(const u8 *p, size_t &at) {
    u32 c = p[at++];
    if (c >= 192) {
        int tails = c < 224 ? 1 : c < 240 ? 2 : 3;
        c &= 63 >> tails;
        while (tails--) c = (c << 6) | (p[at++] & 63);
    }
    return !exact && c <= 65535 ? towlower(c) : c;
}
extern "C" u32 sm_pattern(const u8 *q, size_t n, u32 sensitive, u64 remaining) {
    reader={};
    if (!n || n > 2048) return 0;
    exact = sensitive;
    deadline = sm_search_work_ns() + remaining;
    auto query=wide(q,n);
    if (!exact) for (auto &c:query) c=towlower(c);
    return reader.compile(query);
}
extern "C" u32 sm_pattern_ranges(const u8 *s, size_t n, u32 *out, size_t cap) {
    if (reader.atoms.empty() || n > UINT32_MAX) return UINT32_MAX - 2;
    u32 count = 0, steps = 0;
    for (size_t i = 0; i < n;) {
        size_t end = i;
        bool ok = true;
        for (u32 atom : reader.atoms) {
            if (!(steps++ % 1024) && sm_search_work_ns() >= deadline) return UINT32_MAX - 1;
            if (end == n) return count;
            u32 c = scalar(s,end);
            if (!WinPattern::accepts(atom,c)) {
                ok = false;
                break;
            }
        }
        if (ok && (!reader.last || end == n)) {
            if (count + 2 > cap) return UINT32_MAX;
            out[count++] = i;
            out[count++] = end;
            i = end;
        } else scalar(s,i);
        if (reader.first) break;
    }
    return count;
}
