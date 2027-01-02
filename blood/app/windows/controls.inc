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
        accent=rgb(s.accent);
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
using PanelDraw=Canvas;
static void panel_box(Canvas *c,int x,int y,int w,int h,int radius,unsigned rgb) {
    auto color=RGB(rgb>>16,rgb>>8,rgb);
    if (!radius) { c->fill(x,y,w,h,color); return; }
    auto r=c->rect(x,y,w,h);
    auto brush=SelectObject(c->dc,GetStockObject(DC_BRUSH));
    auto pen=SelectObject(c->dc,GetStockObject(NULL_PEN));
    SetDCBrushColor(c->dc,color);
    int diameter=int(2*radius*c->z);
    RoundRect(c->dc,r.left,r.top,r.right,r.bottom,diameter,diameter);
    SelectObject(c->dc,pen);
    SelectObject(c->dc,brush);
}
static void panel_arrow(Canvas *c,int x,int y,int down,unsigned rgb) {
    LOGBRUSH ink{BS_SOLID,RGB(rgb>>16,rgb>>8,rgb),0};
    auto line=ExtCreatePen(PS_GEOMETRIC|PS_SOLID|PS_ENDCAP_FLAT|PS_JOIN_MITER,std::max(1,int(1.5f*c->z+.5f)),&ink,0,nullptr);
    auto pen=SelectObject(c->dc,line);
    auto at=[&](float dx,float dy) { return POINT{LONG((x+dx)*c->z),LONG((y+dy)*c->z)}; };
    POINT points[]={at(-5,-2.5f*down),at(0,2.5f*down),at(5,-2.5f*down)};
    Polyline(c->dc,points,3);
    SelectObject(c->dc,pen);
    DeleteObject(line);
}
static TabLayout strip(Surface &s) {
    int selected=0,tabs=s.sidebar?0:int(s.tabs.size());
    for (int i=0;i<tabs;i++) if (s.tabs[i].id==s.selected) selected=i;
    auto l=tab_layout(int(s.w/s.scale),tabs,selected,s.first,s.toolbar);
    s.first=l.first;
    return l;
}
// Keep the edited dot and pin diamond distinct even without symbol fonts.
static void tab_mark(Canvas *c,int x,bool edited) {
    auto r=c->rect(x-4,12,8,8);
    auto brush=SelectObject(c->dc,GetStockObject(DC_BRUSH));
    auto pen=SelectObject(c->dc,GetStockObject(NULL_PEN));
    SetDCBrushColor(c->dc,c->muted);
    if (edited) Ellipse(c->dc,r.left,r.top,r.right,r.bottom);
    else {
        LONG cx=(r.left+r.right)/2,cy=(r.top+r.bottom)/2;
        POINT corners[]={{cx,r.top},{r.right,cy},{cx,r.bottom},{r.left,cy}};
        Polygon(c->dc,corners,4);
    }
    SelectObject(c->dc,pen);
    SelectObject(c->dc,brush);
}
static void toolbar(Surface &s,u64 host,Canvas *c,int x) {
    auto l=strip(s);
    if (c) {
        c->fill(0,0,int(s.w/s.scale),32,c->bar);
        c->text(l.gear,0,32,32,L"⚙",c->ink,true);
        if (l.left) {
            panel_box(c,7,9,18,14,2,s.ink);
            panel_box(c,8,10,5,12,1,s.back);
            panel_box(c,14,10,10,12,1,s.back);
        }
        if (s.toolbar&1) c->text(l.reading,0,38,32,L"Aa",c->ink,true);
    } else if (x>=l.gear || x<l.left) {
        post(1,x>=l.gear?97:37,host,"pointer");
        return;
    } else if ((s.toolbar&1) && x>=l.reading) {
        HMENU menu=CreatePopupMenu();
        for (int cmd:reading_commands) {
            if (!cmd) { AppendMenuW(menu,MF_SEPARATOR,0,nullptr); continue; }
            for (const auto &section:menus) for (const auto &it:section.items) if (it.tag==cmd && !it.hidden)
                AppendMenuW(menu,(it.enabled?0:MF_GRAYED)|(it.checked?MF_CHECKED:0),cmd,it.title.c_str());
        }
        POINT at{LONG(l.gear*s.scale),LONG(32*s.scale)};
        ClientToScreen(s.hwnd,&at);
        int tag=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTALIGN,at.x,at.y,0,s.hwnd,nullptr);
        DestroyMenu(menu);
        if (tag) post(1,tag,host,"pointer");
        return;
    }
    // With one document, keep its title centered between equal insets.
    if (s.tabs.size()==1 && !s.sidebar) {
        int close=l.left+32;
        if (!c && x>=close && x<close+30) {
            post(11,int(s.tabs[0].id),host);
            return;
        }
        if (c) {
            if (s.tabs[0].flags&3) tab_mark(c,close+15,s.tabs[0].flags&1);
            else c->text(close,0,30,32,L"×",c->muted,true);
        }
    }
    if (c && s.tabs.size()==1) {
        int width=int(s.w/s.scale),inset=width-l.modes+8;
        auto title=s.tabs[0].title;
        SIZE size{};
        int room=int((width-2*inset)*s.scale);
        size_t left=title.size()/2,right=left;
        while (left && GetTextExtentPoint32W(c->dc,title.c_str(),int(title.size()),&size) && size.cx>room) {
            left--;
            if (left && IS_LOW_SURROGATE(s.tabs[0].title[left])) left--;
            right=std::min(right+1,s.tabs[0].title.size());
            if (right<s.tabs[0].title.size() && IS_LOW_SURROGATE(s.tabs[0].title[right])) right++;
            title=s.tabs[0].title.substr(0,left)+L"…"+s.tabs[0].title.substr(right);
        }
        if (room>0) c->text(inset,0,width-2*inset,32,title,c->ink,true);
    }
    if (s.tabs.size()!=1) for (int i=l.first;i<l.first+l.count && i<int(s.tabs.size());i++) {
        auto &tab=s.tabs[i];
        int left=l.left+(i-l.first)*l.width;
        if (c) {
            if (tab.id==s.selected) panel_box(c,left+3,2,l.width-6,28,5,s.back);
            c->text(left+12,0,l.width-40,32,tab.title,tab.id==s.focused?c->accent:c->ink);
            if (tab.flags&3) tab_mark(c,left+l.width-17,tab.flags&1);
            else c->text(left+l.width-30,0,26,32,L"×",c->muted,true);
        } else if (x>=left && x<left+l.width) {
            post(1,0,host,"pointer");
            post(x>=left+l.width-26?11:10,int(tab.id),host);
            return;
        }
    }
    int plus=s.tabs.size()==1?l.left:l.modes-32;
    if (c) c->text(plus,0,32,32,L"+",c->ink,true);
    else if (x>=plus && x<plus+32) post(1,3,host,"pointer");
    if (!(s.toolbar&1)) return;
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
            if (i==s.mode) panel_box(c,left,2,width,28,5,s.accent);
            c->text(left,0,width-(l.compact?14:0),32,label(mode_labels[i]),i==s.mode?c->back:!i || s.writable?c->ink:c->muted,true);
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
static void panel_text(Canvas *c,int x,int y,int w,int h,const char *s,unsigned rgb,int center) {
    c->text(x,y,w,h,label(s),RGB(rgb>>16,rgb>>8,rgb),center);
}
static void panel_notice(Canvas *c,int x,int y,int w,int h,const char *s,unsigned rgb) {
    auto r=c->rect(x,y,w,h);
    TEXTMETRICW metrics{};
    if (GetTextMetricsW(c->dc,&metrics)) r.bottom=std::min(r.bottom,r.top+3*metrics.tmHeight);
    SetTextColor(c->dc,RGB(rgb>>16,rgb>>8,rgb));
    DrawTextW(c->dc,label(s).c_str(),-1,&r,DT_WORDBREAK|DT_EDITCONTROL|DT_END_ELLIPSIS|DT_NOPREFIX);
}
static const char *panel_font(int i) { return font_names[i].empty()?nullptr:font_names[i].c_str(); }
#include "../shared/settings.inc"
static void settings(Surface &s,u64 host,Canvas *c,int mx,int my) {
    const Setting *rows[12];
    int count=setting_rows(s.sheet.section,rows,default_state);
    auto l=settings_layout(&s.sheet,int(s.w/s.scale),int(s.h/s.scale),count,GetTickCount64());
    if (c) {
        paint_settings(c,&s.sheet,l,rows,count,preferences,default_state,s.back,s.ink,
                       s.accent);
        return;
    }
    int action=0;
    switch (panel_hit(&s.sheet,l,rows,count,preferences,default_state,mx,my,&action)) {
        case PANEL_CLOSE: s.settings=false; break;
        case PANEL_SECTION: change_section(s,action); break;
        case PANEL_FONT:
        case PANEL_FIELD: change_setting(host,rows[s.sheet.cursor-1],action); break;
    }
}
