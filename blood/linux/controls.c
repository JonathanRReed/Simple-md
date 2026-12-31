// Draw only our own controls, on an image surface with no display or profile.
#include "app.c"
#include <assert.h>
void sm_wake(void) {}
uint64_t sm_key(void) { return 1; }
void sml_refresh(uint64_t host) {}
uint64_t sml_xid(uint64_t host) { return 0; }
uint64_t blood_ui_clipboard_read(uint64_t host,uint8_t *data,uint64_t n) { return 0; }
uint64_t blood_ui_clipboard_write(uint64_t host,const uint8_t *data,uint64_t n) { return 0; }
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
    for (int dark=0;dark<2;dark++) for (int test=0;test<9;test++) {
        int w=test>=7?420:test==1?680:test==2?420:860,h=test>=7?320:test<2?66:test==2?130:700;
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
        c->sheet.section=test>=7?2:test>=3?test-3:0;
        if (test==0) assert(!tab_layout(w,3,1,0,1).compact);
        if (test==1) assert(tab_layout(w,3,1,0,1).compact);
        if (test>=7) {
            uint32_t current[30];
            memcpy(current,prefs,sizeof current);
            sm_preferences(0,current,30,NULL,0,(const uint8_t *)config_problems,
                test==7?strlen(config_problems):0,NULL,0,NULL,0,2,0);
            assert((settings_issue[0]!=0)==(test==7));
        }
#endif
        cairo_surface_t *image=cairo_image_surface_create(CAIRO_FORMAT_RGB24,w*2,h*2);
        cairo_t *cr=cairo_create(image);
        cairo_scale(cr,2,2);
        box(cr,0,0,w,h,back);
        sml_controls(1,cr,w,h);
#ifndef BEFORE
        cairo_surface_flush(image);
        if (test==3) check_panel_pixels((const uint32_t *)cairo_image_surface_get_data(image),w*2,back,ink);
        if (test==7) check_notice_pixels((const uint32_t *)cairo_image_surface_get_data(image),w*2,back);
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
    assert(c->titles[1].width<c->titles[3].width);
    // Reuse immutable labels between paints. Rebuild at a new scale,
    // including when a monitor changes the backing scale alone.
    cairo_surface_t *surface=cairo_image_surface_create(CAIRO_FORMAT_RGB24,1720,132);
    cairo_t *context=cairo_create(surface);
    // A narrow window repaints after the wide one. A click on the wide
    // window must still open the item under the pointer.
    sm_menu((const uint8_t *)"Format",6,0,0);
    sm_menu((const uint8_t *)"Table",5,0,0);
    sm_menu((const uint8_t *)"Open Recent",11,0,0);
    sm_attach(2);
    Controls *other=controls(2);
    other->width=420;
    c->settings=false;
    menu_bar(context,c);
    int at=c->titles[7].x+c->titles[7].width/2;
    menu_bar(context,other);
    assert(sml_input(1,4,0,at,16,1,NULL,0));
    assert(c->menu==&menus[7]);
    c->menu=NULL;
    sml_closed(2);
    c->searching=true;
    assert(sml_input(1,7,0,0,0,0xf706,NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==80);
    sm_menu_again((const uint8_t *)"File",4);
    sm_item(52,(const uint8_t *)"Save",4,(const uint8_t *)"s",1,1);
    sm_item(11,(const uint8_t *)"Copy as Markdown",16,(const uint8_t *)"c",1,5);
    assert(sml_input(1,7,1,0,0,'s',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==52);
    assert(sml_input(1,7,5,0,0,'c',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==11);
    assert(!search_key(c,'x',3,NULL,0));
    assert(!search_key(c,'g',1,NULL,0));
    c->searching=false;
    sm_item(53,(const uint8_t *)"Save As",7,(const uint8_t *)"S",1,3);
    sm_state(53,0,0);
    assert(!sml_input(1,7,3,0,0,'s',NULL,0));
    assert(!g_async_queue_length(orders));
    sm_state(53,1,0);
    assert(sml_input(1,7,3,0,0,'s',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==53);
    sm_menu_again((const uint8_t *)"Edit",4);
    sm_item(15,(const uint8_t *)"Find Next",9,(const uint8_t *)"\xef\x9c\x86",3,0);
    sm_item(70,(const uint8_t *)"Go to Line",10,(const uint8_t *)"g",1,1);
    assert(sml_input(1,7,0,0,0,0xf706,NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==15);
    assert(sml_input(1,7,1,0,0,'g',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==70);
    // Shortcut aliases stay reachable but take up no menu rows.
    sm_menu_again((const uint8_t *)"View",4);
    sm_item(20,(const uint8_t *)"Zoom In",7,(const uint8_t *)"=",1,3);
    sm_item(20,(const uint8_t *)"Zoom In",7,(const uint8_t *)"=",1,17);
    sm_item(21,(const uint8_t *)"Zoom Out",8,(const uint8_t *)"-",1,1);
    open_menu(c,building,0,31);
    assert(c->rows==2);
    assert(sml_input(1,4,0,30,75,1,NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==21);
    assert(sml_input(1,7,3,0,0,'=',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==20);
    assert(sml_input(1,7,1,0,0,'=',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==20);
    sm_menu_again((const uint8_t *)"Window",6);
    sm_item(103,(const uint8_t *)"Previous",8,(const uint8_t *)"{",1,3);
    sm_item(108,(const uint8_t *)"Select Tab",10,(const uint8_t *)"1",1,17);
    open_menu(c,building,0,31);
    assert(c->rows==1);
    c->menu=NULL;
    assert(sml_input(1,7,1,0,0,'1',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==108);
    assert(sml_input(1,7,3,0,0,'[',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==103);
    // Hide a whole group and the last group. Their shortcuts and separators
    // must disappear together, and clicking the line must not send an order.
    sm_menu_again((const uint8_t *)"Help",4);
    sm_item(0,NULL,0,NULL,0,0);
    sm_item(1,(const uint8_t *)"Open",4,NULL,0,0);
    sm_item(0,NULL,0,NULL,0,0);
    sm_item(181,(const uint8_t *)"Next",4,(const uint8_t *)"]",1,5);
    sm_item(0,NULL,0,NULL,0,0);
    sm_item(45,(const uint8_t *)"Print",5,NULL,0,0);
    sm_item(0,NULL,0,NULL,0,0);
    sm_item(119,(const uint8_t *)"Recreate",8,NULL,0,0);
    sm_state(181,2,0);
    sm_state(119,2,0);
    assert(sml_input(1,7,5,0,0,']',NULL,0) && !g_async_queue_length(orders));
    open_menu(c,building,0,31);
    assert(c->rows==2 && menu_height(c)==63 && row_top(c,1)==36);
    assert(menu_item(building,0)->tag==1 && menu_item(building,1)->tag==45);
    draw_menu(context,c);
    assert(sml_input(1,4,0,30,66,1,NULL,0) && c->menu==building);
    assert(!g_async_queue_length(orders));
    assert(sml_input(1,4,0,30,75,1,NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==45);
    sm_state(181,1,0);
    assert(sml_input(1,7,5,0,0,']',NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==181);
    open_menu(c,building,0,31);
    assert(c->rows==3 && menu_item(building,1)->tag==181);
    assert(sml_input(1,7,0,0,0,0xf701,NULL,0));
    assert(sml_input(1,7,0,0,0,0xf701,NULL,0));
    assert(sml_input(1,7,0,0,0,13,NULL,0));
    assert(sm_take(&moved,message,sizeof message) && moved.tag==181);
    // A file change can hide the highlighted command before Return.
    // The keystroke still belongs to the menu, never the editor below it.
    open_menu(c,building,0,31);
    assert(sml_input(1,7,0,0,0,0xf701,NULL,0));
    assert(sml_input(1,7,0,0,0,0xf701,NULL,0));
    sm_state(181,2,0);
    assert(sml_input(1,7,0,0,0,13,NULL,0));
    assert(!c->menu && !g_async_queue_length(orders));
    // Another window can rebuild the same number of rows with a different command.
    open_menu(c,building,0,31);
    sm_state(1,2,0);
    sm_state(181,1,0);
    sm_attach(2);
    open_menu(controls(2),building,0,31);
    assert(menu_rows(building)==2 && menu_item(building,0)->tag==181);
    assert(!sml_menu_press(1,5,0));
    assert(sml_input(1,7,0,0,0,13,NULL,0) && !c->menu && !g_async_queue_length(orders));
    sml_closed(2);
    cairo_scale(context,2,2);
    menu_bar(context,c);
    cairo_identity_matrix(context);
    PangoLayout *previous=g_object_ref(c->titles[0].label);
    for (int pass=0;pass<3;pass++) {
        if (pass==1) cairo_scale(context,1.5,1.5);
        if (pass==2) cairo_surface_set_device_scale(surface,2,2);
        menu_bar(context,c);
        assert(c->titles[0].label!=previous);
        g_object_unref(previous);
        previous=g_object_ref(c->titles[0].label);
        menu_bar(context,c);
        assert(c->titles[0].label==previous);
    }
    g_object_unref(previous);
    cairo_destroy(context);
    cairo_surface_destroy(surface);
    SettingsPanel p={.height=398,.motion=160};
    select_section(&p,1,1000);
    assert(panel_height(&p,188,1000)==398 && panel_height(&p,188,1080)==293 && panel_height(&p,188,1160)==188);
    p.motion=0;
    select_section(&p,2,1200);
    assert(panel_height(&p,468,1200)==468);
#endif
    sml_closed(1);
}
