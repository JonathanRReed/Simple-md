static void font_choice(int field) {
    const char *name=field==10?"Reading font":field==18?"Writing font":"Code font";
    GtkWidget *dialog=gtk_font_chooser_dialog_new(name,NULL);
    if (gtk_dialog_run(GTK_DIALOG(dialog))==GTK_RESPONSE_OK) {
        PangoFontFamily *family=gtk_font_chooser_get_font_family(GTK_FONT_CHOOSER(dialog));
        if (family) post(9,field,0,pango_font_family_get_name(family));
    }
    gtk_widget_destroy(dialog);
}
static gboolean resize_settings(gpointer data) {
    Controls *c=controls((uintptr_t)data);
    if (!c || !c->settings || !c->sheet.previous) return G_SOURCE_REMOVE;
    sml_refresh(c->host);
    return G_SOURCE_CONTINUE;
}
static void section(Controls *c,int index) {
    if (index==c->sheet.section) return;
    gboolean moving=c->sheet.previous!=0;
    select_section(&c->sheet,index,g_get_monotonic_time()/1000);
    if (!moving && c->sheet.motion)
        g_timeout_add(16,resize_settings,(gpointer)(uintptr_t)c->host);
    post(9,20,index,NULL);
}
static void change_setting(Controls *c,const Setting *opt,int dir) {
    int field=opt->field;
    if (field==LOGIN_ROW) { post(1,311,c->host,NULL); return; }
    if (field==DEFAULT_ROW) { post(23,1,0,NULL); return; }
    int next=next_setting(opt,setting_value(field,prefs,default_state),dir);
    if (field==10 || field==18 || field==19)
        post(9,field,0,next==1 && field!=19?"system-ui":opt->values[next]);
    else post(9,field,next,NULL);
}
static void settings_key(Controls *c,int key,int mods) {
    if (key==27) { c->settings=false; return; }
    if (key==9) { section(c,(c->sheet.section+(mods&2?3:1))%4); return; }
    if (key==0xf700 || key==0xf701) {
        move_setting(&c->sheet,key==0xf700?-1:1,prefs,default_state);
        return;
    }
    const Setting *rows[12];
    int count=setting_rows(c->sheet.section,rows,default_state);
    if (!c->sheet.cursor || c->sheet.cursor>count) return;
    const Setting *opt=rows[c->sheet.cursor-1];
    if (setting_disabled(opt->field,prefs,default_state)) return;
    if (key==13 && (opt->field==10 || opt->field==18 || opt->field==19)) font_choice(opt->field);
    else if (key==13 || key==32 || ((key==0xf702 || key==0xf703) && opt->field<LOGIN_ROW))
        change_setting(c,opt,key==0xf702?-1:1);
}
typedef cairo_t PanelDraw;
static void panel_box(cairo_t *cr,int x,int y,int w,int h,int radius,unsigned rgb) {
    if (!radius) { box(cr,x,y,w,h,rgb); return; }
    color(cr,rgb);
    cairo_new_sub_path(cr);
    cairo_arc(cr,x+w-radius,y+radius,radius,-G_PI_2,0);
    cairo_arc(cr,x+w-radius,y+h-radius,radius,0,G_PI_2);
    cairo_arc(cr,x+radius,y+h-radius,radius,G_PI_2,G_PI);
    cairo_arc(cr,x+radius,y+radius,radius,G_PI,3*G_PI_2);
    cairo_close_path(cr);
    cairo_fill(cr);
}
static void panel_arrow(cairo_t *cr,int x,int y,int down,unsigned rgb) {
    color(cr,rgb);
    cairo_set_line_width(cr,1.5);
    cairo_move_to(cr,x-5,y-2.5*down);
    cairo_line_to(cr,x,y+2.5*down);
    cairo_line_to(cr,x+5,y-2.5*down);
    cairo_stroke(cr);
}
static void panel_text(cairo_t *cr,int x,int y,int w,int h,const char *s,unsigned rgb,int center) {
    caption_align(cr,s,x,y+h/2,w,13,450,rgb,center?PANGO_ALIGN_CENTER:PANGO_ALIGN_LEFT);
}
static void panel_notice(cairo_t *cr,int x,int y,int w,int h,const char *s,unsigned ink) {
    PangoLayout *p=caption_layout(cr,s,13,450);
    pango_layout_set_width(p,w*PANGO_SCALE);
    pango_layout_set_wrap(p,PANGO_WRAP_WORD_CHAR);
    pango_layout_set_height(p,h*PANGO_SCALE);
    cairo_save(cr);
    cairo_rectangle(cr,x,y,w,h);
    cairo_clip(cr);
    pango_layout_set_ellipsize(p,PANGO_ELLIPSIZE_END);
    color(cr,ink);
    cairo_move_to(cr,x,y);
    pango_cairo_show_layout(cr,p);
    cairo_restore(cr);
    g_object_unref(p);
}
static const char *panel_font(int i) { return fonts[i] && *fonts[i]?fonts[i]:NULL; }
#include "../shared/settings.inc"
static void settings(Controls *c,cairo_t *cr,int mx,int my) {
    const Setting *rows[12];
    int count=setting_rows(c->sheet.section,rows,default_state);
    SettingsLayout l=settings_layout(&c->sheet,c->width,c->height,count,g_get_monotonic_time()/1000);
    if (cr) {
        paint_settings(cr,&c->sheet,l,rows,count,prefs,default_state,c->back,c->ink,c->accent);
        return;
    }
    int action=0;
    switch (panel_hit(&c->sheet,l,rows,count,prefs,default_state,mx,my,&action)) {
        case PANEL_CLOSE: c->settings=false; break;
        case PANEL_SECTION: section(c,action); break;
        case PANEL_FONT: font_choice(rows[c->sheet.cursor-1]->field); break;
        case PANEL_FIELD: change_setting(c,rows[c->sheet.cursor-1],action); break;
    }
}
