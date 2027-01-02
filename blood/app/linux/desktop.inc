#include <stdbool.h>
#include "menu.h"
#include "../shared/controls.h"
// Native controls only. The command book, enabled states, tabs, layout,
// search navigation, edits and settings all belong to the Blood desk.
extern uint64_t sm_key(void);
extern void sml_refresh(uint64_t);
extern uint64_t blood_ui_clipboard_write(uint64_t, const uint8_t *, uint64_t);
extern uint64_t blood_ui_clipboard_read(uint64_t, uint8_t *, uint64_t);

typedef struct {
    int tag, key, mods;
    char *label, *path;
    bool enabled, on, hidden;
} Item;
typedef struct {
    unsigned item;
    int y;
} MenuRow;
typedef struct {
    char *title;
    GArray *items, *rows;
    unsigned revision;
} Menu;
// Store only selectable or grey commands. A separator adds space before
// the next visible command, so it never takes a click or a keyboard stop.
static void layout_menu(Menu *menu) {
    if (!menu->rows) menu->rows = g_array_new(FALSE, FALSE, sizeof(MenuRow));
    g_array_set_size(menu->rows, 0);
    int y = 0, gap = 0;
    for (unsigned i = 0; i < menu->items->len; i++) {
        Item *it = &g_array_index(menu->items, Item, i);
        if (it->hidden || shortcut_only(it->tag, it->mods, it->key)) continue;
        if (!it->label[0]) { if (y) gap = 9; continue; }
        MenuRow row = {i, y + gap};
        g_array_append_val(menu->rows, row);
        y = row.y + 27;
        gap = 0;
    }
}
static int menu_rows(Menu *menu) { return menu->rows ? (int)menu->rows->len : 0; }
static MenuRow menu_row(Menu *menu, int i) { return g_array_index(menu->rows, MenuRow, i); }
static Item *menu_item(Menu *menu, int i) {
    return &g_array_index(menu->items, Item, menu_row(menu, i).item);
}
typedef struct {
    PangoLayout *label;
    int x,width,height;
} MenuTitle;
static Menu menus[SM_MENU_LIMIT], popup, *building;
static int nmenus;
static unsigned default_state;
static uint32_t prefs[30];
static char *fonts[3];
static Menu *recent_menu;

typedef struct {
    uint64_t host, selected, focused;
    GArray *tabs;
    bool zen, side, settings;
    unsigned back, ink, bar, muted, accent;
    SettingsPanel sheet;
    int mode, writable, toolbar;
    int width, height, first, hover, scroll, left, top, rows;
    Menu *menu;
    unsigned menu_revision;
    MenuTitle titles[G_N_ELEMENTS(menus)];
    double title_scale,device_scale;
    unsigned title_serial;
    char *notice;
    GString *query, *replacement;
    struct FindJob *scan;
    GArray *hits;
    bool searching, ready, replace, all, exact, regex, words, available, scoped;
    int match;
    const char *issue;
} Controls;
static Controls *windows[65536];
static Controls *controls(uint64_t host) { return host < G_N_ELEMENTS(windows) ? windows[host] : NULL; }
static void tab_free(void *ptr) { g_free(((Tab *)ptr)->name); }
static void item_free(void *ptr) {
    g_free(((Item *)ptr)->label);
    g_free(((Item *)ptr)->path);
}
void sm_attach(uint64_t host) {
    if (offscreen || host >= G_N_ELEMENTS(windows)) return;
    Controls *c = windows[host] = g_new0(Controls, 1);
    c->host = host;
    c->tabs = g_array_new(FALSE, FALSE, sizeof(Tab));
    g_array_set_clear_func(c->tabs, tab_free);
    c->query = g_string_new(NULL);
    c->replacement = g_string_new(NULL);
    c->hits = g_array_new(FALSE, FALSE, sizeof(uint64_t));
    c->back = 0xf8f6f0;
    c->ink = 0x272726;
}
static void cancel_find(Controls *c);
void sml_closed(uint64_t host) {
    Controls *c = controls(host);
    if (!c) return;
    for (unsigned i=0;i<G_N_ELEMENTS(c->titles);i++) g_clear_object(&c->titles[i].label);
    g_array_unref(c->tabs);
    g_array_unref(c->hits);
    g_string_free(c->query, TRUE);
    g_string_free(c->replacement, TRUE);
    cancel_find(c);
    g_free(c->notice);
    g_free(c);
    windows[host] = NULL;
}
static void show_notice(const char *message) {
    Controls *c = controls(sm_key());
    fprintf(stderr, "%s\n", message);
    if (c) {
        g_free(c->notice);
        c->notice = g_strdup(message);
        sml_refresh(c->host);
    }
}
static void unavailable(const char *what) {
    g_autofree char *message = g_strdup_printf("%s isn't available on Linux yet", what);
    show_notice(message);
}
void sm_zen(uint64_t host, uint32_t enabled) {
    Controls *c = controls(host);
    if (c && c->zen != !!enabled) {
        c->zen = enabled;
        if (sml_menu_changed) sml_menu_changed(host);
    }
}
static int bar(Controls *c) { return c->zen ? 0 : 66; }
float sm_top(uint64_t host) {
    Controls *c = controls(host);
    return c ? bar(c) : 0;
}
void sm_tabs(uint64_t host, uint64_t count, uint64_t selected, uint32_t back, uint32_t ink, uint32_t sidebar) {
    Controls *c = controls(host);
    if (!c) return;
    c->back = back;
    c->ink = ink;
    c->side = sidebar & 1;
    if (c->selected != selected) c->focused = 0;
    c->selected = selected;
    g_array_set_size(c->tabs, 0);
    sml_refresh(host);
}
void sm_tab(uint64_t host, uint64_t id, const uint8_t *path, size_t n, uint32_t flags, const uint8_t *name,
            size_t len) {
    Controls *c = controls(host);
    if (!c) return;
    g_autofree char *p = n ? g_strndup((char *)path, n) : g_strdup("Untitled");
    Tab t = {id, len ? g_strndup((char *)name, len) : g_path_get_basename(p), flags};
    g_array_append_val(c->tabs, t);
}
int sml_tab_press(uint64_t host, uint64_t id) {
    Controls *c = controls(host);
    if (!c || c->side || c->zen || c->settings || c->menu || host != sm_key()) return 0;
    for (unsigned i=0; i<c->tabs->len; i++) if (g_array_index(c->tabs, Tab, i).id == id) {
        post(1, 0, host, "pointer");
        post(10, id, host, NULL);
        return 1;
    }
    return 0;
}
void sm_tab_focus(uint64_t host, uint64_t id) {
    Controls *c = controls(host);
    if (c) {
        c->focused = id;
        sml_refresh(host);
    }
}
void sm_select_tab(uint64_t host, uint64_t id) {
    Controls *c = controls(host);
    if (c) {
        if (c->selected != id) c->focused = 0;
        c->selected = id;
        sml_refresh(host);
    }
}
void sm_menu(const uint8_t *title, size_t n, int32_t at, uint32_t under) {
    if (offscreen) return;
    for (int i = 0; i < nmenus; i++)
        if (strlen(menus[i].title) == n && !memcmp(title, menus[i].title, n)) {
            building = menus + i;
            return;
        }
    if (nmenus == SM_MENU_LIMIT) return;
    building = menus + nmenus++;
    building->title = g_strndup((char *)title, n);
    building->items = g_array_new(FALSE, FALSE, sizeof(Item));
    g_array_set_clear_func(building->items, item_free);
}
void sm_menu_again(const uint8_t *title, size_t n) { sm_menu(title, n, 0, 0); }
// A second window may lay out this shared menu again before the first
// gets its next key. Never apply the old selection to the new rows.
static void invalidate_rows(Menu *menu) {
    menu->revision++;
    if (menu->rows) g_array_set_size(menu->rows, 0);
}
static bool current_menu(Controls *c) {
    return c->menu && c->menu_revision == c->menu->revision;
}
void sm_item(int32_t tag, const uint8_t *title, size_t n, const uint8_t *key, size_t m, uint32_t keys) {
    if (!building) return;
    int code = m ? g_unichar_tolower(g_utf8_get_char((char *)key)) : 0;
    if (tag == 101) {
        code = 'w';
        keys = 1;
    }
    Item item = {tag, desktop_key(code, keys), keys, n ? g_strndup((char *)title, n) : g_strdup(""),
                 NULL, n && !(keys & 32), false, false};
    g_array_append_val(building->items, item);
    invalidate_rows(building);
}
void sm_state(int32_t tag, uint32_t enabled, uint32_t on) {
    for (int j = 0; j < nmenus; j++)
        for (unsigned i = 0; i < menus[j].items->len; i++) {
            Item *it = &g_array_index(menus[j].items, Item, i);
            if (it->tag == tag) {
                if (tag == 194) { g_free(it->label); it->label = g_strdup(on ? "Hide Tab Sidebar" : "Show Tab Sidebar"); }
                if (tag == 44) { g_free(it->label); it->label = g_strdup(on ? "Unlock Tab" : "Lock for Review"); }
                if (tag == 39) { g_free(it->label); it->label = g_strdup(on ? "Unpin Tab" : "Pin Tab"); }
                if (it->hidden != (enabled == 2)) invalidate_rows(menus+j);
                it->hidden = enabled == 2;
                it->enabled = enabled == 1;
                it->on = on;
            }
            if (tag == 194 && it->tag == 185) {
                g_free(it->label);
                it->label = g_strdup(on ? "Close Tabs Below" : "Close Tabs to the Right");
            }
        }
}
void sm_recent(const uint8_t *paths,size_t n,const uint8_t *labels,size_t count,int32_t clear) {
    Menu *last=building;
    static Menu private_menu;
    if (offscreen) {
        if (!private_menu.items) {
            private_menu.items=g_array_new(FALSE,FALSE,sizeof(Item));
            g_array_set_clear_func(private_menu.items,item_free);
        }
        building=&private_menu;
    } else {
        building=NULL;
        sm_menu((const uint8_t *)"Open Recent",11,0,0);
    }
    if (!building) { building=last; return; }
    recent_menu=building;
    g_array_set_size(building->items,0);
    g_autofree char *list=n?g_strndup((char *)paths,n):g_strdup("");
    g_autofree char *names=count?g_strndup((char *)labels,count):g_strdup("");
    g_auto(GStrv) files=g_strsplit(list,"\n",-1);
    g_auto(GStrv) titles=g_strsplit(names,"\n",-1);
    for (int i=0;files[i] && titles[i];i++) {
        if (*files[i]!='/') continue;
        Item it={0,0,0,g_strdup(titles[i]),g_strdup(files[i]),true,false,false};
        g_array_append_val(building->items,it);
    }
    if (!n) sm_item(0,(const uint8_t *)"No Recent Files",15,NULL,0,32);
    sm_item(clear,(const uint8_t *)"Clear Recent",12,NULL,0,n?0:32);
    building=last;
}
void sm_popup(void) {
    if (!popup.items) {
        popup.items = g_array_new(FALSE, FALSE, sizeof(Item));
        g_array_set_clear_func(popup.items, item_free);
    }
    popup.title = "Context menu";
    invalidate_rows(&popup);
    g_array_set_size(popup.items, 0);
    building = &popup;
}
static int row_top(Controls *c, int i) {
    return menu_row(c->menu, c->scroll+i).y - menu_row(c->menu, c->scroll).y;
}
static int menu_height(Controls *c) {
    return c->rows ? row_top(c, c->rows-1) + 27 : 0;
}
static void menu_changed(Controls *c) {
    if (sml_menu_changed) sml_menu_changed(c->host);
    sml_refresh(c->host);
}
static void open_menu(Controls *c, Menu *menu, int x, int y) {
    layout_menu(menu);
    c->menu = menu;
    c->menu_revision = menu->revision;
    c->scroll = 0;
    c->hover = -1;
    int n = menu_rows(menu);
    // Allow for the group gaps even after the user scrolls.
    int gaps = n ? menu_row(menu, n-1).y - (n-1)*27 : 0;
    c->rows = MIN(n, MAX(1, (c->height - 50 - gaps) / 27));
    c->left = CLAMP(x, 0, MAX(0, c->width - 315));
    c->top = MIN(y, c->height - 12 - menu_height(c));
    menu_changed(c);
}
void sm_popup_show(uint64_t host, float x, float y) {
    Controls *c = controls(host);
    if (c) open_menu(c, &popup, x, y);
}
static void set_settings_issue(const uint8_t *text,size_t n);
void sm_preferences(uint32_t open, const uint32_t *v, size_t count, const uint32_t *colors, size_t length,
                    const uint8_t *issue, size_t n, const uint8_t *names, size_t sizeNames, const uint8_t *config,
                    size_t pathLen, uint32_t section, uint32_t motion_ms) {

    set_settings_issue(issue,n);
    memcpy(prefs, v, MIN(count, G_N_ELEMENTS(prefs)) * sizeof(uint32_t));
    Controls *c = controls(sm_key());
    for (size_t i=0;i<G_N_ELEMENTS(windows);i++)
        if (windows[i] && windows[i]!=c && windows[i]->settings) sml_refresh(windows[i]->host);
    g_autofree char *text=sizeNames?g_strndup((const char *)names,sizeNames):g_strdup("");
    g_auto(GStrv) parts=g_strsplit(text,"\n",3);
    for (unsigned i=0;i<3;i++) {
        g_free(fonts[i]);
        fonts[i]=i<g_strv_length(parts)?g_strdup(parts[i]):NULL;
    }
    if (!c) return;
    c->sheet.motion=sm_reduce_motion()?0:motion_ms;
    if (open) {
        c->settings=true;
        c->sheet.cursor=0;
        c->sheet.section=section<4?section:0;
        c->sheet.previous=0;
    }
    sml_refresh(c->host);
}
static void color(cairo_t *cr, unsigned rgb) {
    cairo_set_source_rgb(cr, ((rgb >> 16) & 255) / 255., ((rgb >> 8) & 255) / 255., (rgb & 255) / 255.);
}
static void box(cairo_t *cr, int x, int y, int w, int h, unsigned rgb) {
    color(cr, rgb);
    cairo_rectangle(cr, x, y, w, h);
    cairo_fill(cr);
}
static PangoLayout *caption_layout(cairo_t *cr,const char *s,int size,int weight) {
    PangoLayout *p = label(cr, size, weight, 0);
    PangoFontDescription *d = pango_font_description_copy(pango_layout_get_font_description(p));
    pango_font_description_set_family(d, "Inter, Noto Sans");
    pango_layout_set_font_description(p, d);
    pango_font_description_free(d);
    pango_layout_set_text(p, s, -1);
    pango_layout_set_single_paragraph_mode(p, TRUE);
    return p;
}
static void caption_align(cairo_t *cr, const char *s, int x, int y, int width, int size, int weight, unsigned ink, PangoAlignment align) {
    if (width < 1) return;
    PangoLayout *p=caption_layout(cr,s,size,weight);
    pango_layout_set_width(p, width * PANGO_SCALE);
    pango_layout_set_alignment(p, align);
    pango_layout_set_ellipsize(p, align==PANGO_ALIGN_CENTER ? PANGO_ELLIPSIZE_MIDDLE : PANGO_ELLIPSIZE_END);
    int h;
    pango_layout_get_pixel_size(p, NULL, &h);
    color(cr, ink);
    cairo_move_to(cr, x, y - h / 2);
    pango_cairo_show_layout(cr, p);
    g_object_unref(p);
}
static void caption(cairo_t *cr, const char *s, int x, int y, int width, int size, int weight, unsigned ink) {
    caption_align(cr, s, x, y, width, size, weight, ink, PANGO_ALIGN_LEFT);
}
#include "settings.inc"
static const char *menu_title(int i) {
    return !i ? "SimpleMD" : !strcmp(menus[i].title,"Open Recent") ? "Recent" : menus[i].title;
}
static void menu_bar(cairo_t *cr,Controls *c) {
    if (!nmenus) return;
    // Titles don't change as the editor types. Shape each one once per
    // window and refresh it when the scale or installed fonts change.
    cairo_matrix_t matrix;
    cairo_get_matrix(cr,&matrix);
    unsigned serial=pango_font_map_get_serial(pango_cairo_font_map_get_default());
    double dx,dy;
    cairo_surface_get_device_scale(cairo_get_target(cr),&dx,&dy);
    bool refresh=c->title_scale!=matrix.xx || c->device_scale!=dx || c->title_serial!=serial;
    c->device_scale=dx;
    c->title_scale=matrix.xx;
    c->title_serial=serial;
    int total=0;
    for (int i=0;i<nmenus;i++) {
        MenuTitle *m=&c->titles[i];
        if (refresh) g_clear_object(&m->label);
        if (!m->label) {
            m->label=caption_layout(cr,menu_title(i),13,i?450:650);
        }
        pango_layout_get_pixel_size(m->label,&m->width,&m->height);
        total+=m->width;
    }
    int gap=CLAMP((c->width-total-8)/nmenus,4,18),x=4;
    for (int i=0;i<nmenus;i++) {
        MenuTitle *m=&c->titles[i];
        m->x=x;
        m->width+=gap;
        if (c->menu==menus+i) panel_box(cr,x,2,m->width,28,5,c->back);
        color(cr,c->ink);
        cairo_move_to(cr,x+gap/2,16-m->height/2);
        pango_cairo_show_layout(cr,m->label);
        x+=m->width;
    }
}
static void panel(cairo_t *cr, Controls *c, int x, int y, int w, int h) {
    panel_box(cr,x-1,y-1,w+2,h+2,9,tint(c->back,c->ink,22));
    panel_box(cr,x,y,w,h,8,c->back);
}
static void shortcut(Item it, char text[40], bool spoken) {
    char key[] = {g_ascii_toupper(it.key), 0};
    const char *name = it.key < 127 && (it.mods & 9) != 9 ? key : "";
    if (it.key == 0xf706) name = "F3";
    if (spoken && it.key == 0xf709) name = "F6";
    if (spoken && it.key >= 0xf700 && it.key <= 0xf703)
        name = (const char *[]){"Up","Down","Left","Right"}[it.key-0xf700];
    if (*name) snprintf(text, 40, "%s%s%s%s%s", spoken ? ";;" : "", it.mods & 9 ? "Ctrl+" : "",
                        it.mods & 4 ? "Alt+" : "", it.mods & 2 ? "Shift+" : "", name);
    else *text=0;
}
void sml_menu_info(uint64_t host, MenuInfo *info) {
    Controls *c = controls(host);
    *info = (MenuInfo){.open = -1, .focus = -1};
    if (!c) return;
    if (!c->zen && !c->side) {
        info->tabs = c->tabs;
        info->selected = c->selected;
        info->focused = c->focused;
    }
    if (c->searching) {
        info->fields[0] = c->query->str;
        info->fields[1] = c->replacement->str;
        info->replace = c->replace;
        info->available = c->available;
        info->options[0] = c->scoped;
        info->options[1] = c->words;
        info->options[2] = c->exact;
        info->options[3] = c->regex;
        const char *status = c->issue ? c->issue : !c->query->len ? "" :
                             !c->ready ? "Searching" : !c->hits->len ? "No matches" : NULL;
        if (status) g_strlcpy(info->result, status, sizeof info->result);
        else snprintf(info->result, sizeof info->result, "%d of %u", c->match, c->hits->len/2);
    }
    if (!c->zen) for (int i=0;i<nmenus;i++) info->titles[info->count++] = menu_title(i);
    if (!current_menu(c)) return;
    if (c->menu == &popup) {
        info->open = info->count;
        info->titles[info->count++] = popup.title;
    } else if (!c->zen) info->open = c->menu - menus;
    info->rows = menu_rows(c->menu);
    if (c->hover >= 0) info->focus = c->scroll + c->hover;
}
void sml_menu_entry(uint64_t host, int row, MenuEntry *entry) {
    Controls *c = controls(host);
    Item it = *menu_item(c->menu,row);
    entry->label = it.label;
    entry->enabled = it.enabled;
    entry->checked = it.on;
    // sm_state passes the same zero for an unchecked option and an ordinary command.
    static const int toggles[] = {23,24,25,26,27,28,29,39,43,44,48,56,58,87,88,92,94,167,193,194,312,316,317};
    entry->checkable = it.on || (c->menu == &popup && row < 4 && it.tag == mode_commands[row]);
    for (unsigned i=0;i<G_N_ELEMENTS(toggles);i++) if (it.tag==toggles[i]) entry->checkable=true;
    shortcut(it,entry->shortcut,true);
}
static void draw_menu(cairo_t *cr, Controls *c) {
    int x = c->left, y = c->top;
    panel(cr, c, x, y, 310, menu_height(c) + 8);
    for (int i = 0; i < c->rows; i++) {
        Item it = *menu_item(c->menu, c->scroll + i);
        int row = y + 4 + row_top(c, i);
        if (i && row_top(c, i) > row_top(c, i-1) + 27)
            box(cr, x+9, row-5, 292, 1, tint(c->back,c->ink,22));
        if (c->hover == i) panel_box(cr,x+4,row,302,27,5,tint(c->back,c->accent,14));
        if (it.on) caption(cr, "✓", x + 7, row + 13, 16, 13, 600, c->accent);
        caption(cr, it.label, x + 25, row + 13, 180, 13, 450, it.enabled ? c->ink : c->muted);
        char text[40];
        shortcut(it,text,false);
        if (*text) caption_align(cr,text,x+202,row+13,94,12,400,c->muted,PANGO_ALIGN_RIGHT);
    }
    int total = menu_rows(c->menu);
    if (total > c->rows)
        box(cr, x + 305, y + 4 + c->scroll * menu_height(c) / total, 3, c->rows * menu_height(c) / total, c->muted);
}
#include "search.inc"
static TabLayout strip(Controls *c) {
    int index=0,tabs=c->side?0:(int)c->tabs->len;
    for (int i=0;i<tabs;i++) if (g_array_index(c->tabs,Tab,i).id==c->selected) index=i;
    TabLayout l=tab_layout(c->width,tabs,index,c->first,c->toolbar);
    c->first=l.first;
    return l;
}
const char *sml_tip(uint64_t host,int x,int y) {
    Controls *c=controls(host);
    if (!c || c->zen || c->settings || c->menu || y<32 || y>=66) return NULL;
    TabLayout l=strip(c);
    return x>=l.gear?"Settings":x<l.left?"Files in This Folder":NULL;
}
static void reading_menu(Controls *c,int x) {
    Menu *last=building;
    sm_popup();
    popup.title="Reading Options";
    for (unsigned i=0;i<G_N_ELEMENTS(reading_commands);i++) {
        int cmd=reading_commands[i];
        if (!cmd) { sm_item(0,NULL,0,NULL,0,0); continue; }
        for (int j=0;j<nmenus;j++) for (unsigned k=0;k<menus[j].items->len;k++) {
            Item it=g_array_index(menus[j].items,Item,k);
            if (it.tag!=cmd || it.hidden) continue;
            sm_item(cmd,(const uint8_t *)it.label,strlen(it.label),NULL,0,it.enabled?0:32);
            g_array_index(popup.items,Item,popup.items->len-1).on=it.on;
        }
    }
    building=last;
    open_menu(c,&popup,x,65);
}
static void mode_menu(Controls *c,int x) {
    Menu *last=building;
    sm_popup();
    popup.title = "View mode";
    for (int i=0;i<4;i++) {
        sm_item(mode_commands[i],(const uint8_t *)mode_labels[i],strlen(mode_labels[i]),NULL,0,
                i && !c->writable?32:0);
        g_array_index(popup.items,Item,i).on=i==c->mode;
    }
    building=last;
    open_menu(c,&popup,x,65);
}
int sml_control_rows(uint64_t host, int height) {
    Controls *c = controls(host);
    if (!c || c->notice || c->settings || c->menu) return height;
    return MIN(height, bar(c) + (c->searching ? 64 : 0));
}
void sml_controls(uint64_t host, cairo_t *cr, int width, int height) {
    Controls *c = controls(host);
    if (!c) return;
    c->width = width;
    c->height = height;
    bool dark = (c->back & 255) < 140;
    c->bar = dark ? 0x282a2e : 0xeeeae3;
    c->muted = dark ? 0xa1a5ab : 0x676867;
    if (!c->zen) {
        box(cr, 0, 0, width, bar(c), c->bar);
        menu_bar(cr,c);
        if (bar(c) > 32) {
            TabLayout l=strip(c);
            int w=l.width,count=l.count;
            caption_align(cr,"⚙",l.gear,49,32,17,450,c->ink,PANGO_ALIGN_CENTER);
            if (l.left) {
                panel_box(cr,7,42,18,14,2,c->ink);
                panel_box(cr,8,43,5,12,1,c->back);
                panel_box(cr,14,43,10,12,1,c->back);
            }
            if (c->toolbar&1) caption_align(cr,"Aa",l.reading,49,38,13,450,c->ink,PANGO_ALIGN_CENTER);
            if (c->toolbar&1) for (int i=0;i<4;i++) {
                if (l.compact && i!=c->mode) continue;
                int left=l.modes+(l.compact?0:mode_edges[i]);
                int space=l.compact?108:mode_edges[i+1]-mode_edges[i];
                if (i==c->mode) panel_box(cr,left,35,space,28,5,c->accent);
                caption_align(cr,mode_labels[i],left,49,space-(l.compact?16:0),13,450,
                              i==c->mode?c->back:!i || c->writable?c->ink:c->muted,PANGO_ALIGN_CENTER);
                if (l.compact) caption(cr,"⌄",left+91,49,16,12,500,c->ink);
            }
            if (c->tabs->len==1) {
                if (!c->side) {
                    Tab tab=g_array_index(c->tabs,Tab,0);
                    caption_align(cr,tab.flags&1?"●":tab.flags&2?"◆":"×",l.left+32,49,30,14,400,c->muted,PANGO_ALIGN_CENTER);
                }
                int inset=width-l.modes+8;
                caption_align(cr,g_array_index(c->tabs,Tab,0).name,inset,49,width-2*inset,13,450,c->ink,PANGO_ALIGN_CENTER);
            } else for (int i = c->first; i < MIN((int)c->tabs->len, c->first + count); i++) {
                Tab t = g_array_index(c->tabs, Tab, i);
                int left = l.left+(i - c->first) * w;
                bool chosen = t.id == c->selected;
                if (chosen) panel_box(cr,left+3,35,w-6,28,5,c->back);
                caption(cr, t.name, left + 12, 49, w - 40, 13, chosen ? 600 : 450,
                        t.id == c->focused ? c->accent : c->ink);
                caption_align(cr,t.flags&1?"●":t.flags&2?"◆":"×",left+w-30,49,26,14,400,c->muted,PANGO_ALIGN_CENTER);
            }
            caption_align(cr,"+",c->tabs->len==1?l.left:l.modes-32,49,32,18,450,c->ink,PANGO_ALIGN_CENTER);
        }
    }
    if (c->searching) search_bar(c, cr, 0, 0);
    if (c->notice) {
        panel(cr, c, 12, height - 52, MIN(width - 24, 414), 38);
        caption(cr, c->notice, 24, height - 33, width - 54, 13, 550, c->ink);
    }
    if (current_menu(c)) draw_menu(cr, c);
    if (c->settings) settings(c, cr, 0, 0);
}
void sml_close_request(uint64_t host) { post(1, 7, host, NULL); }
static void command(Controls *c, int tag) {
    if (tag < 0) {
        unavailable("This command");
        return;
    }
    if (tag) post(1, tag, c->host, NULL);
}
// Find, a menu or Settings has the keyboard, so nothing typed belongs to the note.
int sml_field(uint64_t host) {
    Controls *c = controls(host);
    return c && (c->settings || c->menu || c->searching);
}
int sml_input(uint64_t host, int kind, int mods, int x, int y, int key, const char *text, int n) {
    Controls *c = controls(host);
    if (!c) return 0;
    if (c->notice && (kind == 7 || kind == 4)) {
        g_clear_pointer(&c->notice, g_free);
        sml_refresh(host);
    }
    if (c->settings) {
        if (kind == 7) settings_key(c,key,mods);
        if (kind == 4 && key == 1) settings(c, NULL, x, y);
        if (kind == 7 || kind == 4) sml_refresh(host);
        return 1;
    }
    if (c->menu && !current_menu(c)) {
        // The rows changed while this menu owned the keyboard and pointer.
        // Don't dispatch the pending click or key to the note underneath.
        c->menu = NULL;
        menu_changed(c);
        return 1;
    }
    if (kind==7 && !mods && !c->menu && !c->zen && nmenus && key==0xf70d) {
        open_menu(c,menus,c->titles[0].x,31); // F10
        return 1;
    }
    if (c->menu) {
        if (kind==7 && c->menu!=&popup && (key==0xf702 || key==0xf703)) {
            int i=(c->menu-menus+nmenus+(key==0xf702?-1:1))%nmenus;
            open_menu(c,menus+i,c->titles[i].x,31);
            return 1;
        }
        int row = -1;
        if (x >= c->left && x < c->left + 310) {
            for (int i = 0; i < c->rows; i++) {
                int top = c->top + 4 + row_top(c, i);
                if (y >= top && y < top + 27) { row = i; break; }
            }
            if (row < 0 && kind == 4 && key == 1 && y >= c->top && y < c->top + 8 + menu_height(c)) return 1;
        }
        if (kind == 3) {
            if (row != c->hover) {
                c->hover = row;
                menu_changed(c);
            }
            return 1;
        }
        if (kind == 5) return 1;
        if ((kind == 4 && key >= 4) || (kind == 7 && (key == 0xf700 || key == 0xf701))) {
            int step = key == 4 ? -4 : key == 5 ? 4 : key == 0xf700 ? -1 : 1;
            if (kind == 7 && c->hover < 0 && step < 0) {
                c->scroll = menu_rows(c->menu) - c->rows;
                c->hover = c->rows - 1;
            } else if (kind == 7 && c->hover + step >= 0 && c->hover + step < c->rows)
                c->hover += step;
            else
                c->scroll = CLAMP(c->scroll + step, 0, menu_rows(c->menu) - c->rows);
        } else {
            if (kind == 7) row = key == 13 ? c->hover : -1;
            if (row >= 0) {
                Item it = *menu_item(c->menu, c->scroll + row);
                if (it.path)
                    post(2, 0, host, it.path);
                else if (it.enabled) {
                    if (kind == 4) post(1, it.tag, host, "pointer");
                    else command(c, it.tag);
                }
            }
            c->menu = NULL;
        }
        menu_changed(c);
        return 1;
    }
    if (kind == 4 && y < bar(c)) {
        if (y < 32) {
            for (int i=0;i<nmenus;i++) {
                MenuTitle *m=&c->titles[i];
                if (x>=m->x && x<m->x+m->width) open_menu(c,menus+i,m->x,31);
            }
        } else {
            TabLayout l=strip(c);
            int w=l.width,i=l.first+(x-l.left)/w;
            if (x<l.left || x>=l.gear) post(1,x<l.left?37:97,host,"pointer");
            else if ((c->toolbar&1) && x>=l.reading) reading_menu(c,l.reading);
            else if ((c->toolbar&1) && x>=l.modes) {
                if (l.compact) mode_menu(c,l.modes);
                else for (int j=0;j<4;j++) if (x<l.modes+mode_edges[j+1]) {
                    if (!j || c->writable) post(1, mode_commands[j], host, "pointer");
                    break;
                }
            } else if (c->tabs->len==1) {
                if (x<l.left+32) post(1,3,host,"pointer");
                else if (x<l.left+62 && !c->side) post(11,g_array_index(c->tabs,Tab,0).id,host,NULL);
            } else if (x>=l.modes-32) post(1, 3, host, "pointer");
            else if (x>=0 && i<l.first+l.count && i<(int)c->tabs->len) {
                Tab tab = g_array_index(c->tabs, Tab, i);
                post(1, 0, host, "pointer");
                post((x-l.left) % w > w - 30 || key == 2 ? 11 : 10, tab.id, host, NULL);
            }
        }
        return 1;
    }
    if (c->searching) {
        if (kind == 4 && y < bar(c) + 64) {
            search_bar(c, NULL, x, y);
            sml_refresh(host);
            return 1;
        }
        if (kind == 7 && search_key(c, key, mods, text, n)) return 1;
    }
    if (kind == 7 && ((mods & 1) || (key == 0xf706 && !mods))) {
        if (key == 'w' && mods == 1) {
            command(c, 101);
            return 1;
        }
        for (int j = 0; j < nmenus; j++)
            for (unsigned i = 0; i < menus[j].items->len; i++) {
                Item it = g_array_index(menus[j].items, Item, i);
                if ((it.mods & 15) == mods && it.key && it.key == key) {
                    if (it.hidden) return 1;
                    if (!it.enabled) continue;
                    if (it.path)
                        post(2, 0, host, it.path);
                    else
                        command(c, it.tag);
                    return 1;
                }
            }
    }
    return 0;
}

int sml_menu_press(uint64_t host, int menu, int row) {
    Controls *c = controls(host);
    if (!c || c->settings || host!=sm_key()) return 0;
    if (row<0) {
        if (c->zen || menu<0 || menu>=nmenus) return 0;
        open_menu(c,menus+menu,c->titles[menu].x,31);
        return 1;
    }
    MenuInfo info;
    sml_menu_info(host, &info);
    if (info.open!=menu || row>=info.rows || !menu_item(c->menu,row)->enabled) return 0;
    c->scroll = CLAMP(c->scroll,row-c->rows+1,row);
    c->hover = row-c->scroll;
    return sml_input(host,7,0,0,0,13,NULL,0);
}
uint32_t sm_context_item(int32_t tag) {
    if (!popup.items) return 0;
    for (unsigned i = 0; i < popup.items->len; ++i) {
        Item *item = &g_array_index(popup.items, Item, i);
        if (item->tag == tag) return item->enabled;
    }
    return 0;
}
void sm_test_open(const uint8_t *a, size_t n, const uint8_t *b, size_t m) {
    if (!offscreen || !n) return;
    g_autofree char *first = g_strndup((char *)a, n);
    post(2, 0, 0, first);
    if (m) {
        g_autofree char *next = g_strndup((char *)b, m);
        post(2, 0, 0, next);
    }
}

void sm_default_button(uint32_t state) {
    if (default_state==state) return;
    default_state=state;
    Controls *c=controls(sm_key());
    if (c && c->settings) sml_refresh(c->host);
}
uint32_t sm_default_action(uint32_t action) {
    if (!offscreen) return 0;
    if (action != 4) return action == default_state;
    if (default_state != 2) return 0;
    post(23, 1, 0, NULL);
    return 1;
}
void sml_drop(uint64_t host,const char *path,int tag,int x,int y) {
    if (tag==2) {
        char pos[24];
        snprintf(pos,sizeof pos,"%d",y*16);
        post(20,x*16,host,pos);
    }
    post(8,tag,host,path);
}
uint32_t sm_login_launch(void) { return 0; }
#include "status.inc"
void sm_toolbar(uint64_t host, uint32_t mode, uint32_t writable, uint32_t ready) {
    Controls *c=controls(host);
    if (!c) return;
    c->toolbar=ready&15;
    c->accent=ready>>8;
    c->writable=writable;
    c->mode=mode;
}
