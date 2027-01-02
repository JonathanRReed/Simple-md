// Cross-build with MinGW. Use the real Windows UTF-16 and case conversions.
#include "../windows/common.h"
#include <cstdio>
#include <cassert>
using namespace std;
#include "../windows/find_panel.h"
struct Surface {
    FindPanel find;
    HWND hwnd;
    int w, scale, zen;
    unsigned back,ink,accent;
} window;
static Surface *surface(u64 host) { return host == 1 ? &window : nullptr; }
static vector<string> status_lines;
struct Canvas {
    int bar, back, accent, ink, muted;
    void fill(...) {}
    void text(int,int,int,int,const wstring &,int,bool=false) {}
};
using PanelDraw=Canvas;
static unsigned tint(unsigned,unsigned,unsigned) { return 0; }
static void panel_box(...) {}
static void panel_text(Canvas *,int x,int y,int w,int h,const char *s,unsigned,int) {
    if (x==180 && w==100 && y<64) {
        assert(y==32+16*int(status_lines.size()) && h==16);
        status_lines.push_back(s);
    }
}
static void panel_arrow(...) {}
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
#include "../windows/pattern.cpp"

static void reader_pattern() {
    u32 spans[4];
    assert(sm_pattern((const u8 *)"K.",2,1,150000000));
    Sleep(200);
    assert(sm_pattern_ranges((const u8 *)"Keep",4,spans,4)==2);
    assert(spans[0]==0 && spans[1]==2);
    assert(!sm_pattern((const u8 *)"(a+)+$",6,1,150000000));
}

static void cancel_windows() {
    string note(1024*1024,'a');
    note+="stop";
    for (int i=0;i<60;i++) {
        begin_find("stop");
        auto old=window.find.scan;
        assert(sm_search_chunk(1,(const u8 *)note.data(),note.size(),1));
        switch (i%3) {
        case 0: find_character(window,1,'x'); break;
        case 1: sm_search(1,0); break;
        case 2: sm_cancel_search(1); break;
        }
        assert(old->cancelled && !sm_search_ready(1));
        u64 pairs[4];
        assert(sm_matches(1,0,pairs,4)==0);
        begin_find("OK");
        assert(sm_search_chunk(1,(const u8 *)"OK",2,1));
        while (!old->done) Sleep(1);
        assert(results(pairs)==1 && pairs[0]==0 && pairs[1]==2);
        sm_search(1,0);
    }
}

int main() {
    reader_pattern();
    long_find();
    find_options();
    cancel_windows();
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
    Canvas canvas{};
    window.find.hits.resize(200000);
    window.find.match=100000;
    search_bar(window,1,&canvas,0,0);
    assert((status_lines==vector<string>{"100000","of 100000"}));
    status_lines.clear();
    window.find.issue=L"Search timed out";
    search_bar(window,1,&canvas,0,0);
    assert((status_lines==vector<string>{"Search","timed out"}));
    search_bar(window,1,nullptr,283,48);
    if (clicked!=81) return 4;
    search_bar(window,1,nullptr,321,48);
    if (clicked!=80) return 5;
    search_bar(window,1,nullptr,366,48);
    if (clicked!=79) return 6;
    search_bar(window,1,nullptr,383,80);
    if (clicked!=78) return 7;
    // In a narrow window the fields reach further than in a wide one.
    window.find.replace=window.find.words=false;
    search_bar(window,1,nullptr,110,80);
    if (!window.find.replace || window.find.words) return 8;
    search_bar(window,1,nullptr,130,80);
    if (!window.find.words) return 9;
    puts("Windows Find passed");
}
