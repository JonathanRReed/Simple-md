// The settings array omits the section selector. Its field numbers skip
// 20, which selects a section instead of changing a preference.
typedef struct {
    int field;
    const char *label;
    const char *values[6];
    int max,base;
    const char *suffix;
} Setting;
#define TOGGLE {"Off","On"}
#define PROSE {"Charter","System","Georgia","Times New Roman","Helvetica"}
#define SIZE {NULL},30,10," pt"
#define HEIGHT {NULL},150,100,"%"
#define WIDTH {NULL},120,40,""
static const Setting options[][10]={
    {{0,"Appearance",{"System","Light","Dark"},0,0,NULL},
     {1,"Light theme",{"Editorial","GitHub","Solarized","Contrast"},0,0,NULL},
     {2,"Dark theme",{"Editorial","GitHub","Solarized","Contrast"},0,0,NULL},
     {3,"Reading style",{"Editorial","GitHub"},0,0,NULL},
     {9,"Paper size",{"Automatic","A4","Letter"},0,0,NULL},
     {13,"Open files in",{"Tabs","Windows"},0,0,NULL},
     {14,"Folder files",TOGGLE,0,0,NULL},
     {16,"Open Quickly",{"This project","Everywhere"},0,0,NULL},
     {17,"Document info",TOGGLE,0,0,NULL},
     {22,"Status icon",TOGGLE,0,0,NULL}},
    {{10,"Reading font",PROSE,0,0,NULL},{4,"Reading size",SIZE},{11,"Line height",HEIGHT},{12,"Column width",WIDTH},
     {18,"Writing font",PROSE,0,0,NULL},{23,"Writing size",SIZE},{24,"Line height",HEIGHT},{25,"Column width",WIDTH},
     {29,"Outline depth",{NULL},5,1,""}},
    {{8,"Edit in",{"Live Preview","Side by Side","Source"},0,0,NULL},
     {5,"Wrap source lines",TOGGLE,0,0,NULL},{6,"Line numbers",TOGGLE,0,0,NULL},{7,"Check spelling",TOGGLE,0,0,NULL},
     {19,"Code font",{"ui-monospace","Menlo","Monaco","Courier New","Courier"},0,0,NULL},
     {26,"Code size",SIZE},{27,"Line height",HEIGHT},{28,"Column width",{NULL},160,40,""},
     {21,"Load remote pictures",TOGGLE,0,0,NULL},{15,"Autosave",{"Can't save"},0,0,NULL}}
};
#undef TOGGLE
#undef PROSE
#undef SIZE
#undef HEIGHT
#undef WIDTH
static void font_choice(int field) {
    const char *name=field==10?"Reading font":field==18?"Writing font":"Code font";
    GtkWidget *dialog=gtk_font_chooser_dialog_new(name,NULL);
    if (gtk_dialog_run(GTK_DIALOG(dialog))==GTK_RESPONSE_OK) {
        PangoFontFamily *family=gtk_font_chooser_get_font_family(GTK_FONT_CHOOSER(dialog));
        if (family) post(9,field,0,pango_font_family_get_name(family));
    }
    gtk_widget_destroy(dialog);
}
static void settings(Controls *c, cairo_t *cr, int mx, int my) {
    const char *sections[]={"General","Text","Editing"};
    int w=MIN(420,c->width-24),step=CLAMP((c->height-62)/10,18,37);
    int x=(c->width-w)/2,y=(c->height-48-step*10)/2;
    if (cr) {
        panel(cr,c,x,y,w,48+step*10);
        for (int i=0;i<3;i++)
            caption(cr,sections[i],x+18+i*(w-48)/3,y+21,(w-48)/3,14,600,c->section==i?c->accent:c->ink);
        caption(cr,"×",x+w-30,y+20,26,20,400,c->muted);
    } else if (mx<x || mx>=x+w || my<y || my>=y+40+step*10 || (my<y+40 && mx>=x+w-40)) {
        c->settings=false;
        return;
    } else if (my<y+40) {
        c->section=CLAMP((mx-x)*3/(w-48),0,2);
        return;
    }
    for (int i=0;i<10;i++) {
        const Setting *opt=&options[c->section][i];
        if (!opt->label) break;
        int field=opt->field,val=prefs[field-(field>20)],row=y+40+i*step;
        int font=field==10?0:field==18?1:field==19?2:-1;
        bool disabled=field==15 || (prefs[3] && (field==4 || (field>=10 && field<=12)));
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
            caption(cr,opt->label,x+18,row+step/2,w-210,13,450,disabled?c->muted:c->ink);
            if (!disabled) {
                caption(cr,"‹",x+w-185,row+step/2,20,17,500,c->accent);
                caption(cr,"›",x+w-34,row+step/2,20,17,500,c->accent);
            }
            caption(cr,text?text:"",x+w-162,row+step/2,126,13,550,disabled?c->muted:c->accent);
        } else if (!disabled && my>=row && my<row+step) {
            if (font>=0 && mx>=x+w-162 && mx<x+w-38) {font_choice(field);return;}
            int count=0;
            while (count<6 && opt->values[count]) count++;
            int dir=mx<x+w-162?-1:1;
            int next=opt->max?CLAMP(val+dir,0,opt->max):(val+count+dir)%count;
            if (font>=0) post(9,field,0,next==1 && field!=19?"system-ui":opt->values[next]);
            else post(9,field,next,NULL);
        }
    }
}
