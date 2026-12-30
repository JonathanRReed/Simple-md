#pragma once
#include "common.h"

extern "C" u64 sm_search_work_ns();

// The bounded Windows matcher is shared by Read, Vim and editor Find.
// Keep each compiled query private to the thread that uses it.
struct WinPattern {
    vector<u32> atoms;
    bool first=false,last=false;

    bool compile(const wstring &q) {
        atoms.clear();
        first=!q.empty() && q.front()=='^';
        last=false;
        for (size_t i=first;i<q.size();) {
            u32 c=q[i++];
            if (c=='$' && i==q.size()) { last=true; break; }
            if (c=='.') c=UINT32_MAX;
            else if (c=='\\') {
                if (i==q.size() || q[i]>=128 || iswalnum(q[i])) return false;
                c=q[i++];
            } else if (c<128 && strchr("^$*+?[]{}()|",c)) return false;
            else if (IS_HIGH_SURROGATE(c) && i<q.size() && IS_LOW_SURROGATE(q[i]))
                c=0x10000+((c-0xd800)<<10)+(q[i++]-0xdc00);
            atoms.push_back(c);
        }
        return !atoms.empty();
    }
    static bool accepts(u32 atom,u32 c) {
        return atom==UINT32_MAX ? c!='\r' && c!='\n' && c!=0x2028 && c!=0x2029 : atom==c;
    }
};
