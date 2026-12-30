// Cross-build with MinGW. Use the real Windows UTF-16 and case conversions.
#include "../windows/common.h"
#include <cstdio>
#include <cassert>
using namespace std;
struct Surface {
    struct {
        bool open, replace, all, ready, exact;
        wstring query, replacement, issue;
        string source;
        vector<u64> hits;
        int match;
    } find;
    HWND hwnd;
    int w, scale, zen;
    unsigned back,ink;
} window;
static Surface *surface(u64 host) { return host == 1 ? &window : nullptr; }
struct Canvas {
    int bar, back, accent, ink, muted;
    void fill(...) {}
    void text(int,int,int,int,const wstring &,int,bool=false) {}
};
using PanelDraw=Canvas;
static unsigned tint(unsigned,unsigned,unsigned) { return 0; }
static void panel_box(...) {}
static void panel_text(...) {}
static void post(int,int,u64) {}
static int clicked;
static void command(u64,int tag) { clicked=tag; }
static string board;
extern "C" u64 blood_ui_clipboard_write(u64,const u8 *data,u64 n) {
    board.assign(reinterpret_cast<const char *>(data),n);
    return 1;
}
extern "C" u64 blood_ui_clipboard_read(u64,u8 *data,u64 n) {
    if (n < board.size()) return 0;
    memcpy(data,board.data(),board.size());
    return board.size();
}
#include "../windows/find.inc"

#include "long_find.h"

int main() {
    long_find();
    sm_search(1,1);
    for (bool replace : {false,true}) {
        if (replace) find_key(window,1,VK_TAB,0);
        auto &field = replace ? window.find.replacement : window.find.query;
        find_insert(window,1,L"old");
        sm_field_action(1,13);
        find_insert(window,1,L"new");
        if (field != L"new") {
            fprintf(stderr,"Select All then type left '%ls'\n",field.c_str());
            return 1;
        }
        board = "keep";
        find_key(window,1,'X',1);
        if (field != L"new" || board != "keep") {
            fprintf(stderr,"Cut without selecting left '%ls' and copied '%s'\n",field.c_str(),board.c_str());
            return 2;
        }
        find_key(window,1,'A',1);
        find_key(window,1,'X',1);
        if (!field.empty() || board != "new") return 3;
    }
    window.scale=1;
    window.w=420;
    search_bar(window,1,nullptr,283,48);
    if (clicked!=81) return 4;
    search_bar(window,1,nullptr,321,48);
    if (clicked!=80) return 5;
    search_bar(window,1,nullptr,366,48);
    if (clicked!=79) return 6;
    search_bar(window,1,nullptr,383,80);
    if (clicked!=78) return 7;
    puts("Windows Find passed");
}
