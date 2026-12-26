// Exercise the real damage tracker and Blood rasterizer without opening windows.
// Three independently aged buffers. Every call to repaint checks a full draw.
static void paint_random(void) {
    static bool ran;
    if (ran || !getenv("SMD_RANDOM_PAINT")) return;
    ran=true;
    if (!getenv("SMD_CHECK_PAINT")) abort();
    uint32_t seed=795261;
    #define DRAW(n) ((seed=seed*1664525u+1013904223u)>>8)%(n)
    Painted history[3]={0};
    int origin[3]={0};
    uint8_t *frames[3]={0};
    uint8_t bank[2048];
    for (int i=0;i<2048;i++) bank[i]=DRAW(256);
    uint8_t *saved=masks;
    unsigned end=next_photo;
    masks=bank; next_photo=sizeof(bank);
    int w=144,h=104,z=1,y=0,select=0,edit=0;
    float paper=1;
    int scrolls=0,partial=0;
    for (int step=0;step<20000;step++) {
        switch (DRAW(32)) {
            case 0: w=130+DRAW(52); h=94+DRAW(46); break;
            case 1: z=3-z; break;
            case 2: paper=1-paper; break;
            case 3: case 4: case 5: select=DRAW(96); break;
            case 6: case 7: case 8: case 9: edit=DRAW(90); break;
            default: y+=(int)(DRAW(17))-8; break;
        }
        PaintItem commands[140];
        int n=0;
        PaintItem back={.w=w,.h=h,.right=w,.bottom=h,.a=1,.r=paper,.g=paper,.b=paper};
        commands[n++]=back;
        if (select) commands[n++]=(PaintItem){.x=select,.y=32,.w=42,.h=15,.right=w,.bottom=h,.b=.4,.a=.4};
        for (int row=0;row<10;row++) for (int col=0;col<11;col++) {
            int k=row*11+col;
            if (k==edit) continue;
            commands[n++]=(PaintItem){.kind=1,.pitch=16,.offset=(k%7)*256,.x=col*11+4,.y=12*row+y%25,
                .w=7*z,.h=8*z,.top=9,.bottom=h-12,.right=w-5,.r=1-paper,.a=1,.sx=1,.sy=1};
        }
        commands[n++]=(PaintItem){.x=w-4,.y=20+y%13,.w=3,.h=25,.radius=1,.right=w,.bottom=h,.g=.5,.a=.6};
        commands[n++]=(PaintItem){.x=0,.y=0,.w=w,.h=9,.right=w,.bottom=h,.r=.2,.a=.9};
        commands[n++]=(PaintItem){.x=0,.y=h-12,.w=w,.h=12,.right=w,.bottom=h,.g=.3,.a=1};
        commands[n++]=(PaintItem){.x=select+.5,.y=43,.w=1,.h=13,.right=w,.bottom=h,.b=1,.a=1};
        int i=DRAW(3);
        Painted next={commands,n,z,w,h};
        frames[i]=realloc(frames[i],w*h*4);
        Damage d=changes(history[i],next);
        if (d.dy) scrolls++;
        if (d.n>1) partial++;
        repaint(frames[i],w*4,&history[i],next,i ? origin+i : NULL);
    }
    for (int i=0;i<3;i++) { free(frames[i]); free(history[i].items); }
    masks=saved; next_photo=end;
    fprintf(stderr,"checked 20000 frames, %d scroll guesses, %d with multiple rectangles\n",scrolls,partial);
    if (!scrolls || !partial) abort();
    #undef DRAW
}
