#include "common.h"
#include <cwctype>

// Bounded fallback for Read and Vim. Reject syntax we cannot interpret.
// Offsets always refer to the original UTF-8, including after a surrogate pair.
extern "C" u64 sm_search_work_ns() {
    FILETIME start,end,kernel,user;
    if (!GetThreadTimes(GetCurrentThread(),&start,&end,&kernel,&user)) return 0;
    auto ticks=[](FILETIME t) { return (u64(t.dwHighDateTime)<<32) | t.dwLowDateTime; };
    return (ticks(kernel)+ticks(user))*100;
}
static vector<u32> atoms;
static u64 deadline;
static bool exact, first, last;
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
    atoms.clear();
    if (!n || n > 2048 || wide(q,n).empty()) return 0;
    exact = sensitive;
    deadline = sm_search_work_ns() + remaining;
    first = q[0] == '^';
    last = false;
    for (size_t i = first; i < n;) {
        u32 c = scalar(q, i);
        if (c == '$' && i == n) { last = true; break; }
        if (c == '.') c = UINT32_MAX;
        else if (c == '\\') {
            if (i == n || q[i] >= 128 || iswalnum(q[i])) return 0;
            c = scalar(q,i);
        } else if (c < 128 && strchr("^$*+?[]{}()|", c)) return 0;
        atoms.push_back(c);
    }
    return !atoms.empty();
}
extern "C" u32 sm_pattern_ranges(const u8 *s, size_t n, u32 *out, size_t cap) {
    if (atoms.empty() || n > UINT32_MAX) return UINT32_MAX - 2;
    u32 count = 0, steps = 0;
    for (size_t i = 0; i < n;) {
        size_t end = i;
        bool ok = true;
        for (u32 atom : atoms) {
            if (!(steps++ % 1024) && sm_search_work_ns() >= deadline) return UINT32_MAX - 1;
            if (end == n) return count;
            u32 c = scalar(s,end);
            if (atom == UINT32_MAX ? (c == '\r' || c == '\n' || c == 0x2028 || c == 0x2029) : c != atom) {
                ok = false;
                break;
            }
        }
        if (ok && (!last || end == n)) {
            if (count + 2 > cap) return UINT32_MAX;
            out[count++] = i;
            out[count++] = end;
            i = end;
        } else scalar(s,i);
        if (first) break;
    }
    return count;
}
