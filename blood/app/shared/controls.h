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

enum { LOGIN_ROW=311, DEFAULT_ROW=312 };
static const char *const sections[]={"General","Appearance","Text","Editing"};
static const Setting options[][13]={
    {{17,"Document info",TOGGLE,0,0,NULL},
     {13,"Open files in",{"Tabs","Windows"},0,0,NULL},
     {14,"Folder files",TOGGLE,0,0,NULL},
     {16,"Open Quickly",{"This project","Everywhere"},0,0,NULL},
     {29,"Outline depth",{NULL},5,1,""},
     {9,"Paper size",{"Automatic","A4","Letter"},0,0,NULL},
     {21,"Load remote pictures",TOGGLE,0,0,NULL},
     {22,"Status icon",TOGGLE,0,0,NULL},
     {LOGIN_ROW,"Launch at Login",TOGGLE,0,0,NULL},
     {DEFAULT_ROW,"Markdown files",{"","Default app","Set default…","Waiting…"},0,0,NULL}},
    {{0,"Appearance",{"System","Light","Dark"},0,0,NULL},
     {1,"Light theme",{"Editorial","GitHub","Solarized","Contrast"},0,0,NULL},
     {2,"Dark theme",{"Editorial","GitHub","Solarized","Contrast"},0,0,NULL},
     {3,"Reading style",{"Editorial","GitHub"},0,0,NULL}},
    {{10,"Reading font",PROSE,0,0,NULL},{4,"Reading size",SIZE},{11,"Line height",HEIGHT},{12,"Column width",WIDTH},
     {18,"Writing font",PROSE,0,0,NULL},{23,"Writing size",SIZE},{24,"Line height",HEIGHT},{25,"Column width",WIDTH},
     {19,"Code font",{"ui-monospace","Menlo","Monaco","Courier New","Courier"},0,0,NULL},
     {26,"Code size",SIZE},{27,"Line height",HEIGHT},{28,"Column width",{NULL},160,40,""}},
    {{8,"Edit in",{"Live Preview","Side by Side","Source"},0,0,NULL},
     {15,"Autosave",TOGGLE,0,0,NULL},
     {5,"Wrap source lines",TOGGLE,0,0,NULL},{6,"Line numbers",TOGGLE,0,0,NULL},{7,"Check spelling",TOGGLE,0,0,NULL}}
};
#undef TOGGLE
#undef PROSE
#undef SIZE
#undef HEIGHT
#undef WIDTH

typedef struct {
    int section, previous, height, cursor;
    unsigned motion;
    uint64_t changed;
} SettingsPanel;
static unsigned login_state;
static int setting_rows(int section,const Setting **rows,unsigned handler) {
    int count=0;
    for (const Setting *o=options[section];o->label;o++) {
        if ((o->field==LOGIN_ROW && !login_state) || (o->field==DEFAULT_ROW && handler<=1)) continue;
        rows[count++]=o;
    }
    return count;
}
static void select_section(SettingsPanel *p,int section,uint64_t now) {
    if (p->section==section) return;
    p->cursor=0;
    p->previous=p->height;
    p->changed=now;
    p->section=section;
}
static int panel_height(SettingsPanel *p,int target,uint64_t now) {
    uint64_t elapsed=now-p->changed;
    if (!p->previous || elapsed>=p->motion) {
        p->previous=0;
        return p->height=target;
    }
    double t=(double)elapsed/p->motion;
    double ease=t*t*(3-2*t);
    return p->height=(int)(p->previous+(target-p->previous)*ease+0.5);
}
static int setting_value(int field,const uint32_t *values,unsigned handler) {
    if (field==LOGIN_ROW) return (login_state&7)==2;
    if (field==DEFAULT_ROW) return handler;
    return values[field-(field>20)];
}
static int setting_disabled(int field,const uint32_t *values,unsigned handler) {
    return (field==DEFAULT_ROW && handler!=2) ||
           (values[3] && (field==4 || (field>=10 && field<=12)));
}
// Zero means the section has focus. Skip disabled rows in both directions.
static void move_setting(SettingsPanel *p, int step, const uint32_t *values, unsigned handler) {
    const Setting *rows[12];
    int count=setting_rows(p->section,rows,handler);
    int row=p->cursor ? p->cursor-1 : step>0 ? -1 : 0;
    for (int n=0;n<count;n++) {
        row=(row+step+count)%count;
        if (!setting_disabled(rows[row]->field,values,handler)) {
            p->cursor=row+1;
            return;
        }
    }
    p->cursor=0;
}
static int next_setting(const Setting *o,int value,int dir) {
    if (o->max) {
        if (value>=1000000000) {
            int next=value+dir*100000;
            return next<1000000000?0:next>1000000000+o->max*100000?o->max:next;
        }
        if (o->field==11 || o->field==24 || o->field==27) dir*=5;
        return value+dir<0?0:value+dir>o->max?o->max:value+dir;
    }
    int count=0;
    while (count<6 && o->values[count]) count++;
    return (value+count+dir)%count;
}
// The ports show New, but the other hidden shortcuts have a visible
// command already or select a tab by number. Keep them off the menu.
static int shortcut_only(int tag,unsigned mods,int key) {
    return (mods&16) && key && tag!=309;
}
// Both hosts report the unshifted key with Ctrl held.
static int desktop_key(int key,unsigned mods) {
    if ((mods&15)!=3) return key;
    if (key=='{') return '[';
    if (key=='}') return ']';
    if (key=='|') return '\\';
    return key;
}

// Low toolbar bits come from Desk. Higher bits hold the page accent.
static const int reading_commands[]={8,9,48,97,0,194,92,193,0,47,46};
static const int mode_commands[]={187,59,84,51};
static const char *const mode_labels[]={"Read","Live Preview","Side by Side","Source"};
static const int mode_edges[]={0,50,150,250,314};
typedef struct {
    int width, count, first, modes, compact, left, reading, gear;
} TabLayout;
// Leave room for three readable titles before expanding the mode menu.
static TabLayout tab_layout(int width,int tabs,int selected,int first,int ready) {
    int room=tabs?32+112*(tabs<3?tabs:3):0;
    int left=(ready&4)?32:0,gear=width-34,reading=gear-38;
    int compact=width<=679 || width<left+room+mode_edges[4]+78 || (tabs<=1 && (ready&8));
    int modes=(ready&1)?reading-(compact?108:mode_edges[4]):gear;
    int available=modes-32-left;
    int w=tabs?available/tabs:210;
    w=w<112?112:w>210?210:w;
    int count=available/w;
    if (count<1) count=1;
    if (first>tabs-count) first=tabs-count;
    if (first>selected) first=selected;
    if (first<selected-count+1) first=selected-count+1;
    TabLayout l={w,tabs?count:0,first<0?0:first,modes,compact,left,reading,gear};
    return l;
}
