// The count occupies the first 100 points. The two chevrons have 40 each.
enum { FIND_TOOLS=240 };
static int find_navigation(int x) { return x<100?0:x<140?81:x<180?80:79; }
static void find_controls(PanelDraw *d,int x,int y,int replace,unsigned back,unsigned ink,unsigned accent) {
    for (int i=0;i<2;i++) {
        int row=y+32*i;
        panel_box(d,12,row+2,x-18,28,6,i==replace?accent:tint(back,ink,20));
        panel_box(d,13,row+3,x-20,26,5,back);
        for (int j=-5;j<=5;j++)
            panel_box(d,x+120+40*i+j,y+15+(i?-1:1)*(abs(j)-2),1,2,0,ink);
    }
    panel_text(d,x+180,y,60,32,"Done",accent,1);
}
