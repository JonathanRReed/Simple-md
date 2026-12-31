// Both hosts supply panel_box, panel_text, panel_notice and panel_font. All dimensions
// below are logical pixels, including the rectangles used for clicks.
// Keep only a small prefix for drawing. A config can contain thousands of
// errors. Collapse line breaks so both text engines wrap a single paragraph.
static char settings_issue[1028];
static int notice_height;
static void set_settings_issue(const uint8_t *text,size_t n) {
    size_t end=n>1024?1024:n;
    while (end && end<n && (text[end]&0xc0)==0x80) end--;
    notice_height=end?46:0;
    for (size_t i=0;i<end;i++) {
        if (text[i]=='\n') notice_height=66;
        settings_issue[i]=text[i]=='\n'?' ':(char)text[i];
    }
    strcpy(settings_issue+end,end<n?"…":"");
}
typedef struct {
    int x,y,w,h,step,first,visible,pages,notice;
} SettingsLayout;
static SettingsLayout settings_layout(SettingsPanel *p,int width,int height,int count,uint64_t now) {
    int w=width<464?width-24:440;
    int notice=notice_height;
    int available=height-notice;
    int step=(available-62)/12;
    if (step>35) step=35;
    if (step<32) step=32;
    int y=(available-48-12*step)/2;
    if (y<6) y=6;
    int capacity=(available-2*y-48)/step;
    int pages=count>capacity;
    if (pages) capacity=(available-2*y-84)/step;
    if (capacity<1) capacity=1;
    int first=pages && p->cursor ? (p->cursor-1)/capacity*capacity : 0;
    if (first>=count) first=0;
    int visible=pages?capacity:count;
    int h=panel_height(p,notice+48+visible*step+36*pages,now);
    if (h>height-2*y) h=height-2*y;
    SettingsLayout l={(width-w)/2,y,w,h,step,first,visible,pages,notice};
    return l;
}
static int font_index(int field) { return field==10?0:field==18?1:field==19?2:-1; }
static int is_switch(const Setting *o) {
    return o->values[0] && !strcmp(o->values[0],"Off");
}
static void page_settings(SettingsPanel *p,SettingsLayout l,int count,int direction,
                          const uint32_t *values,unsigned handler) {
    int start=l.first+direction*l.visible;
    if (!l.pages || start<0 || start>=count) return;
    p->cursor=start;
    move_setting(p,1,values,handler);
}
// A click can close the panel, pick a section, or change one value.
// Whitespace and disabled controls never change a preference.
enum { PANEL_NONE, PANEL_CLOSE, PANEL_SECTION, PANEL_FIELD, PANEL_FONT };
static int panel_hit(SettingsPanel *p,SettingsLayout l,const Setting **rows,int count,
                     const uint32_t *values,unsigned handler,int x,int y,int *action) {
    x-=l.x;
    y-=l.y;
    if (x<0 || x>=l.w || y<0 || y>=l.h) return PANEL_CLOSE;
    if (y<40) {
        if (x>=l.w-40) return PANEL_CLOSE;
        if (x<8 || x>=l.w-44) return PANEL_NONE;
        *action=(x-8)*4/(l.w-52);
        return PANEL_SECTION;
    }
    if (y<40+l.notice) return PANEL_NONE;
    y-=l.notice;
    int i=(y-40)/l.step;
    if (i>=l.visible) {
        if (l.pages && y<40+l.visible*l.step+36 && x>=l.w/2-76 && x<l.w/2+76)
            page_settings(p,l,count,x<l.w/2?-1:1,values,handler);
        return PANEL_NONE;
    }
    if (40+l.notice+(i+1)*l.step>l.h || i+l.first>=count) return PANEL_NONE;
    i+=l.first;
    const Setting *o=rows[i];
    if (setting_disabled(o->field,values,handler) || x<12 || x>=l.w-12) return PANEL_NONE;
    p->cursor=i+1;
    if (is_switch(o)) { *action=1; return PANEL_FIELD; }
    if (x<l.w-204) return PANEL_NONE;
    *action=x<l.w-170?-1:1;
    if (font_index(o->field)>=0 && x>=l.w-170 && x<l.w-46) return PANEL_FONT;
    return PANEL_FIELD;
}
static unsigned tint(unsigned back,unsigned ink,unsigned percent) {
    unsigned color=0;
    for (int i=0;i<24;i+=8)
        color|=((((back>>i)&255)*(100-percent)+((ink>>i)&255)*percent)/100)<<i;
    return color;
}
static void paint_settings(PanelDraw *d,SettingsPanel *p,SettingsLayout l,const Setting **rows,
                           int count,const uint32_t *values,unsigned handler,
                           unsigned back,unsigned ink,unsigned accent) {
    int x=l.x,y=l.y,w=l.w,h=l.h;
    unsigned edge=tint(back,ink,22),track=tint(back,ink,8),muted=tint(back,ink,64);
    panel_box(d,x-1,y-1,w+2,h+2,10,edge);
    panel_box(d,x,y,w,h,9,back);
    panel_box(d,x+8,y+7,w-52,28,6,track);
    for (int i=0;i<4;i++) {
        int left=x+8+i*(w-52)/4,right=x+8+(i+1)*(w-52)/4;
        if (i==p->section) panel_box(d,left,y+7,right-left,28,6,accent);
        panel_text(d,left,y+7,right-left,28,sections[i],i==p->section?back:ink,1);
    }
    panel_text(d,x+w-40,y+5,36,32,"×",muted,1);
    if (l.notice) {
        panel_notice(d,x+18,y+42,w-36,l.notice-6,settings_issue,ink);
        y+=l.notice;
        h-=l.notice;
    }
    for (int j=0;j<l.visible && j+l.first<count;j++) {
        int row=y+40+j*l.step,top=row+(l.step-28)/2,i=j+l.first;
        if (row+l.step>y+h) break;
        const Setting *o=rows[i];
        int f=o->field,v=setting_value(f,values,handler);
        int disabled=setting_disabled(f,values,handler);
        unsigned text=disabled?muted:ink;
        if (p->cursor==i+1) panel_box(d,x+7,top+2,3,24,1,accent);
        panel_text(d,x+18,top,w-228,28,o->label,text,0);
        int right=x+w-14;
        if (is_switch(o)) {
            panel_box(d,right-50,top,50,28,14,v?accent:edge);
            panel_box(d,right-(v?25:47),top+3,22,22,11,back);
            continue;
        }
        int font=font_index(f);
        char number[32];
        const char *value=v>=0 && v<6?o->values[v]:NULL;
        if (o->max) {
            double offset=v>=1000000000?(v-1000000000)/100000.:v;
            snprintf(number,sizeof number,"%.8g%s",offset+o->base,o->suffix);
            value=number;
        } else if (font>=0 && panel_font(font)) value=panel_font(font);
        panel_box(d,right-188,top,188,28,6,track);
        if (f==DEFAULT_ROW) {
            panel_text(d,right-188,top,188,28,value,disabled?muted:accent,1);
            continue;
        }
        panel_text(d,right-154,top,120,28,value?value:"",text,1);
        if (disabled) continue;
        for (int k=0;k<2;k++) {
            int left=right-188+k*156;
            panel_box(d,left+(k?0:31),top+6,1,16,0,edge);
            if (o->max) {
                panel_box(d,left+10,top+13,12,2,0,accent);
                if (k) panel_box(d,left+15,top+8,2,12,0,accent);
            } else {
                for (int a=-5;a<=5;a++)
                    panel_box(d,left+15+(k?1:-1)*(3-abs(a)),top+14+a,2,1,0,accent);
            }
        }
    }
    if (l.pages && 40+l.visible*l.step+34<=h) {
        int top=y+44+l.visible*l.step;
        for (int k=0;k<2;k++) {
            int left=x+w/2-76+k*80;
            int enabled=k ? l.first+l.visible<count : l.first>0;
            panel_box(d,left,top,72,28,6,track);
            panel_text(d,left,top,72,28,k?"Next":"Previous",enabled?accent:muted,1);
        }
    }
}
