// Draw only our own controls, on an image surface with no display or profile.
#include "app.c"
#include <assert.h>
void sm_wake(void) {}
uint64_t sm_key(void) { return 1; }
void sml_refresh(uint64_t host) {}
#ifndef BEFORE
#include "../app/shared/settings_tests.h"
#endif
int main(void) {
    sm_start(0);
    sm_attach(1);
    Controls *c=controls(1);
    const char *titles[]={"SimpleMD","File","Edit","View","Window","Help"};
    for (int i=0;i<6;i++) sm_menu((const uint8_t *)titles[i],strlen(titles[i]),0,0);
    const char *names[]={"North · Plan.md","South · Plan.md","Walk.md"};
    for (int dark=0;dark<2;dark++) for (int test=0;test<7;test++) {
        int w=test==1?680:test==2?420:860,h=test<2?66:test==2?130:700;
        unsigned back=dark?0x191918:0xf8f6f0,ink=dark?0xeeeeec:0x272726;
        sm_tabs(1,3,2,back,ink,0);
        for (int i=0;i<3;i++) {
            const char *name=names[i];
#ifdef BEFORE
            if (i<2) name="Plan.md";
#endif
            sm_tab(1,i+1,NULL,0,0,(const uint8_t *)name,strlen(name));
        }
        sm_toolbar(1,0,1,1);
        c->searching=test==2;
        g_string_assign(c->query,"pier");
        g_string_assign(c->replacement,"dock");
        c->settings=test>=3;
        prefs[0]=1+dark;
        prefs[4]=9;
        prefs[11]=60;
        prefs[12]=18;
        prefs[22]=prefs[25]=4;
        prefs[23]=prefs[26]=55;
        prefs[24]=18; prefs[27]=60;
#ifdef BEFORE
        c->section=test<=4?0:test-4;
#else
        c->sheet.section=test>=3?test-3:0;
        if (test==0) assert(!tab_layout(w,3,1,0,1).compact);
        if (test==1) assert(tab_layout(w,3,1,0,1).compact);
#endif
        cairo_surface_t *image=cairo_image_surface_create(CAIRO_FORMAT_RGB24,w*2,h*2);
        cairo_t *cr=cairo_create(image);
        cairo_scale(cr,2,2);
        box(cr,0,0,w,h,back);
        sml_controls(1,cr,w,h);
#ifndef BEFORE
        cairo_surface_flush(image);
        if (test==3) check_panel_pixels((const uint32_t *)cairo_image_surface_get_data(image),w*2,back,ink);
#endif
        char file[64];
        snprintf(file,sizeof file,"linux-%s-%d.png",dark?"dark":"light",test);
        assert(!cairo_surface_write_to_png(image,file));
        cairo_destroy(cr);
        cairo_surface_destroy(image);
    }
#ifndef BEFORE
    // The count is informational. Only the button to its right moves.
    uint8_t message[16];
    search_bar(c,NULL,c->width-195,bar(c)+16);
    assert(!g_async_queue_length(orders));
    search_bar(c,NULL,c->width-137,bar(c)+16);
    SmOrder moved;
    assert(sm_take(&moved,message,sizeof message) && moved.tag==81);
    check_panel_layout();
    sm_tabs(1,1,1,0xf8f6f0,0x272726,0);
    sm_tab(1,1,NULL,0,0,(const uint8_t *)"Walk.md",7);
    assert(strip(c).count>=1);
    // File and View have the same letter count but different advances.
    assert(menus[1].width<menus[3].width);
    SettingsPanel p={.height=398,.motion=160};
    select_section(&p,1,1000);
    assert(panel_height(&p,188,1000)==398 && panel_height(&p,188,1080)==293 && panel_height(&p,188,1160)==188);
    p.motion=0;
    select_section(&p,2,1200);
    assert(panel_height(&p,468,1200)==468);
#endif
    sml_closed(1);
}
