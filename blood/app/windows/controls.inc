// GDI overlays are in points. Hit testing uses the same rectangles.
static wstring label(const char *s) { return wide(s,strlen(s)); }
struct Canvas {
    HDC dc;
    float z;
    COLORREF back,ink,bar,muted,accent;
    HFONT font;
    HGDIOBJ saved;
    Canvas(Surface &s,HDC target):dc(target),z(s.scale) {
        bool dark=(s.back&255)<140;
        auto rgb=[](u32 c) {return RGB(c>>16,c>>8,c);};
        back=rgb(s.back);
        ink=rgb(s.ink);
        bar=rgb(dark?0x282a2e:0xeeeae3);
        muted=rgb(dark?0xa1a5ab:0x676867);
        accent=rgb(dark?0x98caff:0x225e96);
        font=CreateFontW(int(-13*z),0,0,0,FW_NORMAL,0,0,0,DEFAULT_CHARSET,0,0,0,0,L"Segoe UI");
        saved=SelectObject(dc,font);
        SetBkMode(dc,TRANSPARENT);
    }
    ~Canvas() { SelectObject(dc,saved); DeleteObject(font); }
    RECT rect(int x,int y,int w,int h) {
        return {LONG(x*z),LONG(y*z),LONG((x+w)*z),LONG((y+h)*z)};
    }
    void fill(int x,int y,int w,int h,COLORREF color) {
        auto r=rect(x,y,w,h);
        SetDCBrushColor(dc,color);
        FillRect(dc,&r,(HBRUSH)GetStockObject(DC_BRUSH));
    }
    void text(int x,int y,int w,int h,const wstring &str,COLORREF color,bool center=false) {
        auto r=rect(x,y,w,h);
        SetTextColor(dc,color);
        DrawTextW(dc,str.c_str(),-1,&r,DT_SINGLELINE|DT_VCENTER|DT_END_ELLIPSIS|DT_NOPREFIX|(center?DT_CENTER:0));
    }
};
static TabLayout strip(Surface &s) {
    int selected=0,tabs=s.sidebar || s.tabs.size()<2?0:int(s.tabs.size());
    for (int i=0;i<tabs;i++) if (s.tabs[i].first==s.selected) selected=i;
    auto l=tab_layout(int(s.w/s.scale),tabs,selected,s.first,s.toolbar);
    s.first=l.first;
    if (!tabs) l.count=0;
    return l;
}
static void toolbar(Surface &s,u64 host,Canvas *c,int x) {
    auto l=strip(s);
    if (c) c->fill(0,0,int(s.w/s.scale),32,c->bar);
    for (int i=l.first;i<l.first+l.count && i<int(s.tabs.size());i++) {
        auto &tab=s.tabs[i];
        int left=(i-l.first)*l.width;
        if (c) {
            if (tab.first==s.selected) c->fill(left+2,0,l.width-4,32,c->back);
            c->text(left+10,0,l.width-34,32,tab.second,c->ink);
            c->text(left+l.width-22,0,18,32,L"×",c->muted);
        } else if (x>=left && x<left+l.width) {
            post(1,0,host,"pointer");
            post(x>=left+l.width-26?11:10,int(tab.first),host);
            return;
        }
    }
    if (c) c->text(l.modes-32,0,32,32,L"+",c->ink,true);
    else if (x>=l.modes-32 && x<l.modes) post(1,3,host,"pointer");
    if (!s.toolbar) return;
    if (!c && l.compact && x>=l.modes) {
        HMENU menu=CreatePopupMenu();
        for (int i=0;i<4;i++)
            AppendMenuW(menu,(i && !s.writable?MF_GRAYED:0)|(s.mode==i?MF_CHECKED:0),mode_commands[i],label(mode_labels[i]).c_str());
        POINT at{LONG(l.modes*s.scale),LONG(32*s.scale)};
        ClientToScreen(s.hwnd,&at);
        int tag=TrackPopupMenu(menu,TPM_RETURNCMD,at.x,at.y,0,s.hwnd,nullptr);
        DestroyMenu(menu);
        if (tag) post(1,tag,host,"pointer");
        return;
    }
    for (int i=0;i<4;i++) {
        if (l.compact && i!=s.mode) continue;
        int left=l.modes+(l.compact?0:mode_edges[i]);
        int width=l.compact?108:mode_edges[i+1]-mode_edges[i];
        if (c) {
            if (i==s.mode) c->fill(left,3,width,26,c->back);
            c->text(left,0,width-(l.compact?14:0),32,label(mode_labels[i]),!i || s.writable?c->ink:c->muted,true);
            if (l.compact) for (int j=0;j<4;j++) c->fill(left+width-13+j,14+j,7-2*j,1,c->ink);
        } else if (x>=left && x<left+width && (!i || s.writable)) post(1,mode_commands[i],host,"pointer");
    }
}
static void change_section(Surface &s,int index) {
    select_section(&s.sheet,index,GetTickCount64());
    if (s.sheet.motion) SetTimer(s.hwnd,902,16,nullptr);
    post(9,20,index);
}
static void change_setting(u64 host,const Setting *opt,int dir) {
    int field=opt->field;
    if (field==LOGIN_ROW) { command(host,311); return; }
    if (field==DEFAULT_ROW) { post(23,1,0); return; }
    int next=next_setting(opt,setting_value(field,preferences,default_state),dir);
    if (field==10 || field==18 || field==19)
        post(9,field,0,next==1 && field!=19?"system-ui":opt->values[next]);
    else post(9,field,next);
}
static void settings_key(Surface &s,u64 host,int key,int mods) {
    if (key==VK_ESCAPE) { s.settings=false; return; }
    if (key==VK_TAB) { change_section(s,(s.sheet.section+(mods&2?3:1))%4); return; }
    if (key==VK_UP || key==VK_DOWN) {
        move_setting(&s.sheet,key==VK_UP?-1:1,preferences,default_state);
        return;
    }
    const Setting *rows[12];
    int count=setting_rows(s.sheet.section,rows,default_state);
    if (!s.sheet.cursor || s.sheet.cursor>count) return;
    auto opt=rows[s.sheet.cursor-1];
    if (setting_disabled(opt->field,preferences,default_state)) return;
    if (key==VK_RETURN || key==VK_SPACE || ((key==VK_LEFT || key==VK_RIGHT) && opt->field<LOGIN_ROW))
        change_setting(host,opt,key==VK_LEFT?-1:1);
}
static void settings(Surface &s,u64 host,Canvas *c,int mx,int my) {
    const Setting *rows[12];
    int count=setting_rows(s.sheet.section,rows,default_state);
    int width=int(s.w/s.scale),height=int(s.h/s.scale);
    int w=std::min(440,width-24),step=std::clamp((height-62)/12,18,35);
    int x=(width-w)/2,y=std::max(6,(height-48-step*12)/2);
    int h=panel_height(&s.sheet,48+step*count,GetTickCount64());
    if (c) {
        c->fill(x-1,y-1,w+2,h+2,c->muted);
        c->fill(x,y,w,h,c->back);
        for (int i=0;i<4;i++)
            c->text(x+i*(w-40)/4,y,(w-40)/4,40,label(sections[i]),s.sheet.section==i?c->accent:c->ink,true);
        c->text(x+w-40,y,40,40,L"×",c->muted,true);
    } else if (mx<x || mx>=x+w || my<y || my>=y+h || (my<y+40 && mx>=x+w-40)) {
        s.settings=false;
        return;
    } else if (my<y+40) {
        change_section(s,std::clamp((mx-x)*4/(w-40),0,3));
        return;
    }
    for (int i=0;i<count;i++) {
        auto opt=rows[i];
        int field=opt->field,row=y+40+i*step;
        if (row+step>y+h) break;
        int val=setting_value(field,preferences,default_state);
        bool disabled=setting_disabled(field,preferences,default_state);
        int font=field==10?0:field==18?1:field==19?2:-1;
        if (c) {
            wstring value;
            if (opt->max) value=std::to_wstring(val+opt->base)+label(opt->suffix);
            else if (font>=0 && !font_names[font].empty()) value=font_names[font];
            else if (val<6 && opt->values[val]) value=label(opt->values[val]);
            if (!(i%2)) c->fill(x+8,row,w-16,step,c->bar);
            if (s.sheet.cursor==i+1) c->fill(x+8,row+2,3,step-4,c->accent);
            c->text(x+18,row,w-210,step,label(opt->label),disabled?c->muted:c->ink);
            if (!disabled && field!=DEFAULT_ROW) {
                c->text(x+w-185,row,20,step,L"‹",c->accent);
                c->text(x+w-34,row,20,step,L"›",c->accent);
            }
            c->text(x+w-162,row,126,step,value,disabled?c->muted:c->accent);
        } else if (!disabled && my>=row && my<row+step) {
            s.sheet.cursor=i+1;
            change_setting(host,opt,mx<x+w-162?-1:1);
        }
    }
}
