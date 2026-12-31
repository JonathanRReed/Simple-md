// The count occupies the first 100 points. The two chevrons have 40 each.
enum { FIND_TOOLS=240 };
// A narrow window gets shorter names here, so the word being typed keeps its room.
static int option_space(int x) { return x<320?64:96; }
static int find_navigation(int x) { return x<100?0:x<140?81:x<180?80:79; }
// The status is either a fixed English message or two numbers. Keep
// long results on two lines without moving the buttons or hit targets.
static void find_status(PanelDraw *d,int x,int y,const char *message,unsigned muted) {
    const char *space=strchr(message,' ');
    char first[16];
    if (strlen(message)>12 && space && space-message<(int)sizeof first) {
        memcpy(first,message,space-message);
        first[space-message]=0;
        panel_text(d,x,y,100,16,first,muted,1);
        panel_text(d,x,y+16,100,16,space+1,muted,1);
    } else panel_text(d,x,y,100,32,message,muted,1);
}
static void find_controls(PanelDraw *d,int x,int y,int replace,unsigned back,unsigned ink,unsigned accent,
                          unsigned muted,bool available,bool scoped,bool words,bool exact,bool regex) {
    int space=option_space(x);
    bool narrow=space<96;
    for (int i=0;i<2;i++) {
        int row=y+32*i;
        panel_box(d,12,row+2,x-space-18,28,6,i==replace?accent:tint(back,ink,20));
        panel_box(d,13,row+3,x-space-20,26,5,back);
        panel_arrow(d,x+120+40*i,y+16,i?1:-1,ink);
    }
    panel_text(d,x-space,y,space,32,narrow?"Selection":"In selection",!available?muted:scoped?accent:ink,1);
    panel_text(d,x-space,y+32,space,32,narrow?"Words":"Whole words",words?accent:ink,1);
    panel_text(d,x,y+32,45,32,"Aa",exact?accent:muted,1);
    panel_text(d,x+45,y+32,41,32,".*",regex?accent:muted,1);
    panel_text(d,x+86,y+32,88,32,"Replace",ink,1);
    panel_text(d,x+174,y+32,66,32,"All",ink,1);
    panel_text(d,x+180,y,60,32,"Done",accent,1);
}
