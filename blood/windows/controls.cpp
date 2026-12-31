// Exercise the GDI painter on a memory DC. Never read the display.
#include "window.cpp"
#include <cassert>
#ifndef BEFORE
#include "../app/shared/settings_tests.h"
#include "share_test.inc"
#endif
int main() {
#ifndef BEFORE
    check_panel_layout();
    assert(shortcut_only(20,17,'=') && shortcut_only(108,17,'1'));
    assert(!shortcut_only(309,17,'n') && !shortcut_only(312,16,0));
    assert(desktop_key('{',3)=='[' && desktop_key('}',3)==']' && desktop_key('|',3)=='\\');
    assert(menu_title(L"SimpleMD Blood")==wstring(L"SimpleMD"));
    assert(menu_title(L"Open Recent")==wstring(L"Recent"));
    assert(menu_label({70,'g',8,L"Go to Line…",true,false})==L"Go to Line…\tCtrl+G");
    assert(menu_label({15,'g',1,L"Find Next",true,false})==L"Find Next\tF3");
    assert(menu_label({194,'s',9,L"Show Tab Sidebar",true,false})==L"Show Tab Sidebar");
    assert(SUCCEEDED(CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED)));
    sharing::check_share(GetDesktopWindow());
    CoUninitialize();
    offscreen=true;
    sm_status_menu(1,2,1,2);
    auto menu=status_popup();
    assert(GetMenuItemID(menu,0)==97 && GetMenuItemID(menu,6)==311 && GetMenuItemID(menu,7)==7);
    assert(GetMenuState(menu,311,MF_BYCOMMAND)&MF_CHECKED);
    assert(GetMenuState(GetSubMenu(menu,4),202,MF_BYCOMMAND)&MF_CHECKED);
    assert(GetMenuState(GetSubMenu(menu,5),101,MF_BYCOMMAND)&MF_CHECKED);
    DestroyMenu(menu);
    status_select(202,1);
    status_select(101,1);
    status_select(2,1);
    status_select(97,1);
    Order o;
    assert(sm_take(&o,nullptr,0) && o.kind==9 && o.tag==8 && o.host==2);
    assert(sm_take(&o,nullptr,0) && o.kind==9 && o.tag==0 && o.host==1);
    assert(sm_take(&o,nullptr,0) && o.kind==4 && o.tag==2);
    assert(sm_take(&o,nullptr,0) && o.kind==1 && o.tag==97 && o.host==1);
    sm_status_menu(0,0,0,0);
    assert(!status_enabled);
    offscreen=false;
    for (size_t offset=0;offset<16;offset++) for (size_t n=0;n<=129;n++) {
        vector<u8> bytes(16+offset+4*n);
        for (size_t i=0;i<bytes.size();i++) bytes[i]=u8(i*37);
        auto expected=bytes;
        for (size_t i=0;i<n;i++) expected[offset+4*i+3]=255;
        make_opaque(bytes.data()+offset,n);
        assert(bytes==expected);
    }
#endif
    Surface &s=windows[1];
#ifndef BEFORE
    sm_menu((const u8 *)"View",4,0,0);
    sm_item(194,(const u8 *)"Show Tab Sidebar",16,(const u8 *)"b",1,5);
    sm_item(185,(const u8 *)"Close Tabs to the Right",23,nullptr,0,0);
    s.menu_dirty=false;
    sm_state(194,1,1);
    assert(s.menu_dirty && menus.back().items[0].title==L"Hide Tab Sidebar" &&
           menus.back().items[1].title==L"Close Tabs Below");
    s.menu_dirty=false;
    sm_state(194,1,1);
    assert(!s.menu_dirty);
    sm_menu((const u8 *)"File",4,0,0);
    sm_item(0,nullptr,0,nullptr,0,0);
    sm_item(1,(const u8 *)"Open",4,nullptr,0,0);
    sm_item(0,nullptr,0,nullptr,0,0);
    sm_item(181,(const u8 *)"Next",4,(const u8 *)"]",1,5);
    sm_item(0,nullptr,0,nullptr,0,0);
    sm_item(45,(const u8 *)"Print",5,nullptr,0,32);
    sm_item(0,nullptr,0,nullptr,0,0);
    sm_item(119,(const u8 *)"Recreate",8,nullptr,0,0);
    s.menu_dirty=false;
    sm_state(181,2,0);
    sm_state(119,2,0);
    assert(s.menu_dirty && !menus.back().items[3].enabled);
    menu=section_menu(menus.back());
    assert(GetMenuItemCount(menu)==3 && GetMenuItemID(menu,0)==1 && GetMenuItemID(menu,2)==45);
    assert(GetMenuState(menu,1,MF_BYPOSITION)&MF_SEPARATOR);
    assert(GetMenuState(menu,45,MF_BYCOMMAND)&MF_GRAYED);
    DestroyMenu(menu);
    s.menu_dirty=false;
    sm_state(181,1,0);
    assert(s.menu_dirty && menus.back().items[3].enabled);
    menu=section_menu(menus.back());
    assert(GetMenuItemCount(menu)==5 && GetMenuItemID(menu,2)==181);
    DestroyMenu(menu);
#endif
    s.scale=2;
    for (int dark=0;dark<2;dark++) for (int test=0;test<9;test++) {
#ifdef BEFORE
        if (test>=2) continue; // No Find bar, Settings used the system popup.
#endif
        int w=test>=7?420:test==1?680:test==2?420:860,h=test>=7?320:test<2?32:test==2?96:700;
        s.w=w*2; s.h=h*2;
        s.pixels.resize(s.w,s.h);
        s.selected=2;
        s.tabs={{1,L"Plan.md"},{2,L"Plan.md"},{3,L"Walk.md"}};
        unsigned back=dark?0x191918:0xf8f6f0;
        for (int i=0;i<s.w*s.h;i++) memcpy(s.pixels.data()+4*i,&back,4);
#ifndef BEFORE
        s.back=back;
        s.ink=dark?0xeeeeec:0x272726;
        s.tabs[0].title=L"North · Plan.md";
        s.tabs[0].flags=1;
        s.tabs[1].flags=2;
        s.tabs[1].title=L"South · Plan.md";
        sm_toolbar(1,0,1,1);
        if (test==0) assert(!strip(s).compact);
        if (test==1) assert(strip(s).compact);
        s.find.open=test==2;
        s.find.query=L"pier";
        s.find.replacement=L"dock";
        s.settings=test>=3;
        s.sheet.section=test>=7?2:test>=3?test-3:0;
        preferences[0]=1+dark;
        preferences[4]=9;
        preferences[11]=60;
        preferences[12]=18;
        preferences[22]=preferences[25]=4;
        preferences[23]=preferences[26]=55;
        preferences[24]=18; preferences[27]=60;
        if (test>=7) {
            uint32_t current[30];
            memcpy(current,preferences,sizeof current);
            sm_preferences(0,current,30,NULL,0,(const uint8_t *)config_problems,
                test==7?strlen(config_problems):0,NULL,0,NULL,0,2,0);
            assert((settings_issue[0]!=0)==(test==7));
        }
#endif
        HDC dc=CreateCompatibleDC(nullptr);
        BITMAPINFO info{};
        info.bmiHeader={sizeof(BITMAPINFOHEADER),s.w,-s.h,1,32,BI_RGB};
        void *pixels=nullptr;
        HBITMAP image=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&pixels,nullptr,0);
        auto old=SelectObject(dc,image);
        paint(s,dc);
        GdiFlush();
#ifndef BEFORE
        if (test==0) {
            // Missing Segoe UI glyphs used to leave two hollow boxes.
            int width=strip(s).width;
            for (int i=1;i<=2;i++) {
                int center=2*(i*width-17);
                auto expected=dark?0xa1a5abu:0x676867u;
                assert((((uint32_t *)pixels)[32*s.w+center]&0xffffff)==expected);
            }
        }
        if (test==3) check_panel_pixels((const uint32_t *)pixels,s.w,back,s.ink);
        if (test==7) check_notice_pixels((const uint32_t *)pixels,s.w,back);
#endif
        char file[80];
        snprintf(file,sizeof file,"wine-%s-%d-%dx%d.bgra",dark?"dark":"light",test,s.w,s.h);
        FILE *out=fopen(file,"wb");
        assert(out && fwrite(pixels,4,s.w*s.h,out)==size_t(s.w*s.h));
        fclose(out);
        SelectObject(dc,old);
        DeleteObject(image);
        DeleteDC(dc);
    }
#ifndef BEFORE
    s.tabs.resize(1);
    assert(strip(s).count>=1);
    const Setting *rows[12];
    assert(setting_rows(0,rows,0)==8 && rows[7]->field==22);
    sm_search(1,1);
    sm_find_seed(1,(const u8 *)"pier",4);
    assert(sm_begin_search(1,0,0));
    string text="☕🙂 Pier pier";
    assert(sm_search_chunk(1,(const u8 *)text.data(),5,0));
    assert(sm_search_chunk(1,(const u8 *)text.data()+5,text.size()-5,1));
    u64 pairs[4];
    while (sm_matches(1,0,pairs,4)==UINT64_MAX) Sleep(1);
    assert(sm_search_ready(1) && sm_matches(1,0,pairs,4)==2);
    assert(pairs[0]==4 && pairs[1]==8 && pairs[2]==9 && pairs[3]==13);
    assert(!find_key(s,1,'C',5) && !find_key(s,1,'C',3) && !find_key(s,1,'X',3));
    assert(!find_key(s,1,'G',1));
    find_key(s,1,VK_TAB,0);
    find_character(s,1,'x');
    u8 value[32];
    assert(sm_replacement(1,0,value,sizeof value)==1 && value[0]=='x');
    sm_search(1,0);
    assert(!sm_field_action(1,0));
#endif
}
