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
static void settings(Controls *c, cairo_t *cr, int mx, int my) {
    const Setting *rows[12];
    int count=setting_rows(c->sheet.section,rows,default_state);
    int w=MIN(440,c->width-24),step=CLAMP((c->height-62)/12,18,35);
    int x=(c->width-w)/2,y=MAX(6,(c->height-48-step*12)/2);
    int h=panel_height(&c->sheet,48+step*count,g_get_monotonic_time()/1000);
    if (cr) {
        panel(cr,c,x,y,w,h);
        cairo_save(cr);
        cairo_rectangle(cr,x,y,w,h);
        cairo_clip(cr);
        for (int i=0;i<4;i++)
            caption(cr,sections[i],x+12+i*(w-40)/4,y+21,(w-40)/4-3,13,600,c->sheet.section==i?c->accent:c->ink);
        caption(cr,"×",x+w-30,y+20,26,20,400,c->muted);
    } else if (mx<x || mx>=x+w || my<y || my>=y+h || (my<y+40 && mx>=x+w-40)) {
        c->settings=false;
        return;
    } else if (my<y+40) {
        section(c,CLAMP((mx-x)*4/(w-40),0,3));
        return;
    }
    for (int i=0;i<count;i++) {
        const Setting *opt=rows[i];
        int field=opt->field,val=setting_value(field,prefs,default_state),row=y+40+i*step;
        int font=field==10?0:field==18?1:field==19?2:-1;
        bool disabled=setting_disabled(field,prefs,default_state);
        const char *text=NULL;
        char number[24];
        if (opt->max) {
            snprintf(number,sizeof number,"%d%s",val+opt->base,opt->suffix);
            text=number;
        } else if (font>=0 && fonts[font] && *fonts[font]) text=fonts[font];
        else if (field==15) text=opt->values[0];
        else if (val<6) text=opt->values[val];
        if (cr) {
            if (!(i%2)) box(cr,x+8,row,w-16,step,c->bar);
            if (c->sheet.cursor==i+1) box(cr,x+8,row+2,3,step-4,c->accent);
            caption(cr,opt->label,x+18,row+step/2,w-210,13,450,disabled?c->muted:c->ink);
            if (!disabled && field!=DEFAULT_ROW) {
                caption(cr,"‹",x+w-185,row+step/2,20,17,500,c->accent);
                caption(cr,"›",x+w-34,row+step/2,20,17,500,c->accent);
            }
            caption(cr,text?text:"",x+w-162,row+step/2,126,13,550,disabled?c->muted:c->accent);
        } else if (!disabled && my>=row && my<row+step) {
            c->sheet.cursor=i+1;
            if (font>=0 && mx>=x+w-162 && mx<x+w-38) {font_choice(field);return;}
            change_setting(c,opt,mx<x+w-162?-1:1);
        }
    }
    if (cr) cairo_restore(cr);
}
