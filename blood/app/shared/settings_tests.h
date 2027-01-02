// Renderers have different pixel formats but the same RGB byte order.
static void check_panel_pixels(const uint32_t *pixels,int stride,unsigned back,unsigned ink) {
    // The sample column sits between every label and control.
    for (int i=0;i<8;i++)
        assert((pixels[(173+i*35)*2*stride+398*2]&0xffffff)==back);
    assert((pixels[173*2*stride+209*2]&0xffffff)==tint(back,ink,22));
}
static const char config_problems[]="10 config problems. Line 1: Expected true or false for vim.\n"
    "Line 2: Expected key = value.\nLine 3: Unknown setting: theme-name.\n"
    "Line 4: Expected key = value.\nLine 5: Expected key = value.\nLine 6: Expected key = value.\n"
    "Line 7: Expected key = value.\nLine 8: Expected key = value.\nLine 9: Expected key = value.\n"
    "Line 10: Expected key = value.";
static void check_notice_pixels(const uint32_t *pixels,int stride,unsigned back) {
    // 420 x 320 at double scale. The first row must move below the message.
    int bands=0,last=0;
    for (int y=48*2;y<112*2;y++) {
        int ink=0;
        for (int x=30*2;x<390*2;x++) ink+=(pixels[y*stride+x]&0xffffff)!=back;
        if (ink>10 && !last) bands++;
        last=ink>10;
    }
    assert(bands>=2);
}
static void check_panel_layout(void) {
    uint32_t values[30]={0};
    const Setting *rows[12];
    int hidden=setting_rows(0,rows,0);
    assert(setting_rows(0,rows,1)==hidden);
    assert(setting_rows(0,rows,2)==hidden+1 && rows[hidden]->field==DEFAULT_ROW);
    for (int width=420;width<=1200;width++) for (int n=0;n<=10;n++) for (int flags=0;flags<16;flags++) {
        TabLayout t=tab_layout(width,n,n?n-1:0,0,flags);
        assert(t.gear+32<=width && t.reading+38<=t.gear);
        assert(t.left+t.width*t.count<=t.modes-32);
        assert(!(flags&1) || t.modes+(t.compact?108:314)<=t.reading);
    }
    SettingsPanel p={};
    p.section=2;
    int count=setting_rows(2,rows,0);
    assert(count==12);
    assert(next_setting(rows[1],1000850000,1)==1000950000);
    assert(next_setting(rows[3],1000050000,-1)==0);
    for (int i=2;i<12;i+=4) assert(next_setting(rows[i],68,1)==73);
    for (int errors=1;errors>=0;errors--) {
        set_settings_issue((const uint8_t *)config_problems,errors?strlen(config_problems):0);
        for (int height=260;height<=700;height++) {
            p.cursor=0;
            int visited=0;
            do {
                SettingsLayout l=settings_layout(&p,420,height,count,0);
                assert(l.step>=32 && l.y>=6 && l.y+l.h<=height-6);
                assert(l.first==visited);
                assert(errors ? l.notice>0 : !l.notice);
                for (int offset=0;offset<l.notice;offset++) {
                    int action=0;
                    assert(panel_hit(&p,l,rows,count,values,0,l.x+l.w-30,l.y+40+offset,&action)==PANEL_NONE);
                }
                for (int i=0;i<l.visible && visited<count;i++,visited++) {
                    int action=0,y=l.y+40+l.notice+i*l.step;
                    for (int dy=0;dy<l.step;dy++) {
                        assert(panel_hit(&p,l,rows,count,values,0,l.x+l.w-30,y+dy,&action)==PANEL_FIELD);
                        assert(p.cursor==visited+1 && action==1);
                        assert(panel_hit(&p,l,rows,count,values,0,l.x+l.w-186,y+dy,&action)==PANEL_FIELD);
                        assert(p.cursor==visited+1 && action==-1);
                    }
                }
                if (visited<count) {
                    int action=0;
                    panel_hit(&p,l,rows,count,values,0,l.x+l.w/2+42,l.y+l.h-20,&action);
                    assert(p.cursor==visited+1);
                }
            } while (visited<count);
            move_setting(&p,1,values,0);
            assert(p.cursor==1 && settings_layout(&p,420,height,count,0).first==0);
        }
    }
}
