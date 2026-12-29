// c++ -std=c++17 app/proof/windows_find.cpp -o build/windows-find
// Run the Windows field handlers with an ASCII clipboard and no window.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace std;
using u64 = size_t;
static_assert(sizeof(u64)==8);
using u32 = uint32_t;
using u8 = uint8_t;
struct Surface {
    struct {
        bool open, replace, all, ready, exact;
        wstring query, replacement, issue;
        string source;
        vector<u64> hits;
        int match;
    } find;
    int hwnd, w, scale, zen;
    unsigned back,ink;
} window;
static Surface *surface(u64 host) { return host == 1 ? &window : nullptr; }
enum { FALSE, VK_ESCAPE, VK_RETURN, VK_TAB, VK_BACK, VK_DELETE };
#define IS_LOW_SURROGATE(c) ((c) >= 0xdc00 && (c) <= 0xdfff)
struct Canvas {
    int bar, back, accent, ink, muted;
    void fill(...) {}
    void text(int,int,int,int,const wstring &,int,bool=false) {}
};
using PanelDraw=Canvas;
static unsigned tint(unsigned,unsigned,unsigned) { return 0; }
static void panel_box(...) {}
static void panel_text(...) {}
static void InvalidateRect(int,void *,int) {}
static void CharLowerBuffW(wchar_t *,size_t) {}
static void post(int,int,u64) {}
static int clicked;
static void command(u64,int tag) { clicked=tag; }
static wstring wide(const void *data,size_t n) {
    auto p = static_cast<const char *>(data);
    return wstring(p,p+n);
}
static string utf8(const wchar_t *p,size_t n) { return string(p,p+n); }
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

int main() {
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
