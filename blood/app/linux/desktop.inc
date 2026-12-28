#include <stdbool.h>
// Native controls only. The command book, enabled states, tabs, layout,
// search navigation, edits and settings all belong to the Blood desk.
extern uint64_t sm_key(void);
extern void sml_refresh(uint64_t);
extern uint64_t blood_ui_clipboard_write(uint64_t, const uint8_t *, uint64_t);
extern uint64_t blood_ui_clipboard_read(uint64_t, uint8_t *, uint64_t);

typedef struct {
    uint64_t id;
    char *name;
    unsigned flags;
} Tab;
typedef struct {
    int tag, key, mods;
    char *label, *path;
    bool enabled, on;
} Item;
typedef struct {
    char *title;
    GArray *items;
    int x, width;
} Menu;
static Menu menus[20], popup, *building;
static int nmenus;
static uint32_t prefs[24];

typedef struct {
    uint64_t host, selected, focused;
    GArray *tabs;
    bool zen, side, settings;
    unsigned back, ink, bar, muted, accent;
    int width, height, first, hover, scroll, left, top, rows;
    Menu *menu;
    char *notice;
    GString *query, *replacement, *source;
    GArray *hits;
    bool searching, ready, replace, all, exact, regex;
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
    c->source = g_string_new(NULL);
    c->hits = g_array_new(FALSE, FALSE, sizeof(uint64_t));
    c->back = 0xf8f6f0;
    c->ink = 0x272726;
}
void sml_closed(uint64_t host) {
    Controls *c = controls(host);
    if (!c) return;
    g_array_unref(c->tabs);
    g_array_unref(c->hits);
    g_string_free(c->query, TRUE);
    g_string_free(c->replacement, TRUE);
    g_string_free(c->source, TRUE);
    g_free(c->notice);
    g_free(c);
    windows[host] = NULL;
}
static void unavailable(const char *what) {
    Controls *c = controls(sm_key());
    g_autofree char *message = g_strdup_printf("%s isn't available on Linux yet", what);
    fprintf(stderr, "%s\n", message);
    if (c) {
        g_free(c->notice);
        c->notice = g_strdup(message);
        sml_refresh(c->host);
    }
}
void sm_zen(uint64_t host, uint32_t enabled) {
    Controls *c = controls(host);
    if (c) c->zen = enabled;
}
static int bar(Controls *c) { return c->zen ? 0 : 32 + (!c->side && c->tabs->len > 1 ? 34 : 0); }
float sm_top(uint64_t host) {
    Controls *c = controls(host);
    return c ? bar(c) : 0;
}
void sm_tabs(uint64_t host, uint64_t count, uint64_t selected, uint32_t back, uint32_t ink, uint32_t sidebar) {
    Controls *c = controls(host);
    if (!c) return;
    c->back = back;
    c->ink = ink;
    c->side = sidebar;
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
    if (nmenus == 20) return;
    building = menus + nmenus++;
    building->title = g_strndup((char *)title, n);
    building->items = g_array_new(FALSE, FALSE, sizeof(Item));
    g_array_set_clear_func(building->items, item_free);
}
void sm_menu_again(const uint8_t *title, size_t n) { sm_menu(title, n, 0, 0); }
void sm_item(int32_t tag, const uint8_t *title, size_t n, const uint8_t *key, size_t m, uint32_t keys) {
    if (!building || !n) return;
    int code = m ? g_unichar_tolower(g_utf8_get_char((char *)key)) : 0;
    if (tag == 194) {
        code = 'b';
        keys = 5;
    }
    if (tag == 101) {
        code = 'w';
        keys = 1;
    }
    Item item = {tag, code, keys, g_strndup((char *)title, n), NULL, !(keys & 32), false};
    g_array_append_val(building->items, item);
}
void sm_state(int32_t tag, uint32_t enabled, uint32_t on) {
    for (int j = 0; j < nmenus; j++)
        for (unsigned i = 0; i < menus[j].items->len; i++) {
            Item *it = &g_array_index(menus[j].items, Item, i);
            if (it->tag == tag) {
                it->enabled = enabled;
                it->on = on;
            }
        }
}
void sm_recent(const uint8_t *paths, size_t n, int32_t clear) {
    if (offscreen) return;
    Menu *last = building;
    sm_menu((const uint8_t *)"Open Recent", 11, 0, 0);
    if (!building) return;
    g_array_set_size(building->items, 0);
    g_autofree char *list = n ? g_strndup((char *)paths, n) : g_strdup("");
    g_auto(GStrv) files = g_strsplit(list, "\n", -1);
    for (int i = 0; files[i]; i++)
        if (files[i][0] == '/') {
            Item it = {0, 0, 0, g_path_get_basename(files[i]), g_strdup(files[i]), true, false};
            g_array_append_val(building->items, it);
        }
    sm_item(clear, (const uint8_t *)"Clear Recent", 12, NULL, 0, n ? 0 : 32);
    building = last;
}
void sm_popup(void) {
    if (!popup.items) {
        popup.items = g_array_new(FALSE, FALSE, sizeof(Item));
        g_array_set_clear_func(popup.items, item_free);
    }
    g_array_set_size(popup.items, 0);
    building = &popup;
}
static void open_menu(Controls *c, Menu *menu, int x, int y) {
    c->menu = menu;
    c->scroll = 0;
    c->hover = -1;
    c->rows = MIN((int)menu->items->len, MAX(1, (c->height - 50) / 27));
    c->left = CLAMP(x, 0, MAX(0, c->width - 315));
    c->top = MIN(y, c->height - 12 - c->rows * 27);
    sml_refresh(c->host);
}
void sm_popup_show(uint64_t host, float x, float y) {
    Controls *c = controls(host);
    if (c) open_menu(c, &popup, x, y);
}
void sm_preferences(uint32_t open, const uint32_t *v, size_t count, const uint32_t *colors, size_t length,
                    const uint8_t *issue, size_t n, const uint8_t *names, size_t sizeNames, const uint8_t *config,
                    size_t pathLen, uint32_t section) {
    memcpy(prefs, v, MIN(count, G_N_ELEMENTS(prefs)) * sizeof(uint32_t));
    Controls *c = controls(sm_key());
    if (!c) return;
    if (open) c->settings = true;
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
static void caption(cairo_t *cr, const char *s, int x, int y, int width, int size, int weight, unsigned ink) {
    if (width < 1) return;
    PangoLayout *p = label(cr, size, weight, 0);
    PangoFontDescription *d = pango_font_description_copy(pango_layout_get_font_description(p));
    pango_font_description_set_family(d, "Inter, Noto Sans");
    pango_layout_set_font_description(p, d);
    pango_font_description_free(d);
    pango_layout_set_text(p, s, -1);
    pango_layout_set_width(p, width * PANGO_SCALE);
    pango_layout_set_ellipsize(p, PANGO_ELLIPSIZE_END);
    pango_layout_set_single_paragraph_mode(p, TRUE);
    int h;
    pango_layout_get_pixel_size(p, NULL, &h);
    color(cr, ink);
    cairo_move_to(cr, x, y - h / 2);
    pango_cairo_show_layout(cr, p);
    g_object_unref(p);
}
static void panel(cairo_t *cr, Controls *c, int x, int y, int w, int h) {
    cairo_set_source_rgba(cr, 0, 0, 0, .13);
    cairo_rectangle(cr, x - 1, y + 2, w + 3, h + 3);
    cairo_fill(cr);
    box(cr, x - 1, y - 1, w + 2, h + 2, c->muted);
    box(cr, x, y, w, h, c->back);
}
static void draw_menu(cairo_t *cr, Controls *c) {
    int x = c->left, y = c->top;
    panel(cr, c, x, y, 310, c->rows * 27 + 8);
    for (int i = 0; i < c->rows; i++) {
        Item it = g_array_index(c->menu->items, Item, c->scroll + i);
        int row = y + 4 + i * 27;
        if (c->hover == i) box(cr, x + 4, row, 302, 27, c->bar);
        if (it.on) caption(cr, "✓", x + 7, row + 13, 16, 13, 600, c->accent);
        caption(cr, it.label, x + 25, row + 13, 180, 13, 450, it.enabled ? c->ink : c->muted);
        if (it.key && it.key < 127) {
            char text[40];
            snprintf(text, sizeof text, "%s%s%s%c", it.mods & 1 ? "Ctrl+" : "", it.mods & 4 ? "Alt+" : "",
                     it.mods & 2 ? "Shift+" : "", g_ascii_toupper(it.key));
            caption(cr, text, x + 206, row + 13, 98, 11, 400, c->muted);
        }
    }
    int total = c->menu->items->len;
    if (total > c->rows)
        box(cr, x + 305, y + 4 + c->scroll * c->rows * 27 / total, 3, c->rows * c->rows * 27 / total, c->muted);
}
typedef struct {
    int field;
    const char *label;
    const char *values[5];
} Setting;
static const Setting options[] = {{0, "Appearance", {"System", "Light", "Dark"}},
                                  {1, "Light colors", {"Paper", "GitHub", "Solarized", "Contrast"}},
                                  {2, "Dark colors", {"Paper", "GitHub", "Solarized", "Contrast"}},
                                  {4, "Reading size", {NULL}},
                                  {8, "Editor", {"Live Preview", "Side by Side", "Source"}},
                                  {5, "Wrap source", {"Off", "On"}},
                                  {6, "Line numbers", {"Off", "On"}},
                                  {17, "Document info", {"Off", "On"}},
                                  {13, "Open files in", {"Tabs", "Windows"}},
                                  {14, "Folder files", {"Off", "On"}}};
static void settings(Controls *c, cairo_t *cr, int mx, int my) {
    int w = MIN(420, c->width - 24), step = MIN(37, (c->height - 62) / 10);
    int x = (c->width - w) / 2, y = (c->height - 48 - step * 10) / 2;
    if (cr) {
        panel(cr, c, x, y, w, 48 + step * 10);
        caption(cr, "Settings", x + 18, y + 21, 160, 17, 650, c->ink);
        caption(cr, "×", x + w - 30, y + 20, 26, 20, 400, c->muted);
    } else if (mx < x || mx >= x + w || my < y + 40 || my >= y + 40 + step * 10)
        c->settings = false;
    for (int i = 0; i < 10; i++) {
        const Setting *opt = options + i;
        int field = opt->field, val = prefs[field], row = y + 40 + i * step;
        const char *text = NULL;
        char number[24];
        if (field == 4) {
            snprintf(number, sizeof number, "%d pt", val + 10);
            text = number;
        } else if (val < 5)
            text = opt->values[val];
        if (cr) {
            if (i % 2 == 0) box(cr, x + 8, row, w - 16, step, c->bar);
            caption(cr, opt->label, x + 18, row + step / 2, 145, 13, 450, c->ink);
            caption(cr, "‹", x + w - 176, row + step / 2, 20, 17, 500, c->accent);
            caption(cr, text ? text : "", x + w - 148, row + step / 2, 104, 13, 550, c->accent);
            caption(cr, "›", x + w - 34, row + step / 2, 20, 17, 500, c->accent);
        } else if (c->settings && my >= row && my < row + step) {
            int n = 0;
            while (n < 5 && opt->values[n]) n++;
            int dir = mx < x + w - 151 ? -1 : 1;
            int next = field == 4 ? CLAMP(val + dir, 0, 30) : (val + n + dir) % n;
            post(9, field, next, NULL);
        }
    }
}
#include "search.inc"
static int tab_width(Controls *c) { return CLAMP((c->width - 36) / MAX(1, (int)c->tabs->len), 100, 210); }
static int tab_count(Controls *c) { return MAX(1, (c->width - 36) / tab_width(c)); }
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
    c->accent = dark ? 0x98caff : 0x225e96;
    if (!c->zen) {
        box(cr, 0, 0, width, bar(c), c->bar);
        int x = 7;
        for (int i = 0; i < nmenus; i++) {
            Menu *m = menus + i;
            const char *name = i == 0 ? "SimpleMD" : !strcmp(m->title, "Open Recent") ? "Recent" : m->title;
            m->x = x;
            m->width = strlen(name) * 7 + 20;
            if (x + m->width <= width) {
                if (c->menu == m) box(cr, x, 3, m->width, 26, c->back);
                caption(cr, name, x + 8, 16, m->width - 8, 13, i ? 450 : 650, c->ink);
            }
            x += m->width;
        }
        if (width - x > 170) caption(cr, "Saving unavailable", width - 150, 16, 144, 12, 450, c->muted);
        if (bar(c) > 32) {
            int w = tab_width(c), count = tab_count(c);
            for (int i = 0; i < (int)c->tabs->len; i++) {
                Tab t = g_array_index(c->tabs, Tab, i);
                if (t.id == c->selected) c->first = CLAMP(c->first, MAX(0, i - count + 1), i);
            }
            for (int i = c->first; i < MIN((int)c->tabs->len, c->first + count); i++) {
                Tab t = g_array_index(c->tabs, Tab, i);
                int left = (i - c->first) * w;
                bool chosen = t.id == c->selected;
                if (chosen) box(cr, left + 2, 32, w - 4, 34, c->back);
                caption(cr, t.name, left + 12, 49, w - 40, 13, chosen ? 600 : 450,
                        t.id == c->focused ? c->accent : c->ink);
                caption(cr, t.flags & 1 ? "●" : t.flags & 2 ? "◆" : "×", left + w - 23, 49, 20, 13, 400, c->muted);
            }
            caption(cr, "+", width - 26, 49, 24, 18, 450, c->ink);
        }
    }
    if (c->searching) search_bar(c, cr, 0, 0);
    if (c->notice) {
        panel(cr, c, 12, height - 52, MIN(width - 24, 414), 38);
        caption(cr, c->notice, 24, height - 33, width - 54, 13, 550, c->ink);
    }
    if (c->menu && c->scroll + c->rows <= (int)c->menu->items->len) draw_menu(cr, c);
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
int sml_input(uint64_t host, int kind, int mods, int x, int y, int key, const char *text, int n) {
    Controls *c = controls(host);
    if (!c) return 0;
    if (c->notice && (kind == 7 || kind == 4)) {
        g_clear_pointer(&c->notice, g_free);
        sml_refresh(host);
    }
    if (c->settings) {
        if (kind == 7 && key == 27) c->settings = false;
        if (kind == 4 && key == 1) settings(c, NULL, x, y);
        if (kind == 7 || kind == 4) sml_refresh(host);
        return 1;
    }
    if (c->menu && c->scroll + c->rows > (int)c->menu->items->len) c->menu = NULL;
    if (c->menu) {
        int row = (y - c->top - 4) / 27;
        if (x < c->left || x >= c->left + 310 || y < c->top + 4 || row >= c->rows) row = -1;
        if (kind == 3) {
            if (row != c->hover) {
                c->hover = row;
                sml_refresh(host);
            }
            return 1;
        }
        if (kind == 5) return 1;
        if ((kind == 4 && key >= 4) || (kind == 7 && (key == 0xf700 || key == 0xf701))) {
            int step = key == 4 ? -4 : key == 5 ? 4 : key == 0xf700 ? -1 : 1;
            if (kind == 7 && c->hover + step >= 0 && c->hover + step < c->rows)
                c->hover += step;
            else
                c->scroll = CLAMP(c->scroll + step, 0, (int)c->menu->items->len - c->rows);
        } else {
            if (kind == 7) row = key == 13 ? c->hover : -1;
            if (row >= 0) {
                Item it = g_array_index(c->menu->items, Item, c->scroll + row);
                if (it.path)
                    post(2, 0, host, it.path);
                else if (it.enabled)
                    command(c, it.tag);
            }
            c->menu = NULL;
        }
        sml_refresh(host);
        return 1;
    }
    if (kind == 4 && y < bar(c)) {
        if (y < 32) {
            for (int i = 0; i < nmenus; i++)
                if (x >= menus[i].x && x < menus[i].x + menus[i].width) open_menu(c, menus + i, menus[i].x, 31);
        } else {
            int w = tab_width(c), i = c->first + x / w;
            if (x >= c->width - 36)
                command(c, 3);
            else if (i < (int)c->tabs->len) {
                Tab tab = g_array_index(c->tabs, Tab, i);
                post(x % w > w - 30 || key == 2 ? 11 : 10, tab.id, host, NULL);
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
        if (kind == 7) return search_key(c, key, mods, text, n);
    }
    if (kind == 7 && (mods & 1)) {
        if (key == 'w') {
            command(c, 101);
            return 1;
        }
        if (key == 's' && mods == 3) {
            command(c, 53);
            return 1;
        }
        for (int j = 0; j < nmenus; j++)
            for (unsigned i = 0; i < menus[j].items->len; i++) {
                Item it = g_array_index(menus[j].items, Item, i);
                if ((it.mods & 15) == mods && it.key && it.key == key && it.enabled) {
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
static unsigned default_state;
void sm_default_button(uint32_t state) { default_state = state; }
uint32_t sm_default_action(uint32_t action) {
    if (!offscreen) return 0;
    if (action != 4) return action == default_state;
    if (default_state != 2) return 0;
    post(23, 1, 0, NULL);
    return 1;
}
void sm_share(uint64_t host, const uint8_t *path, size_t n, float x, float y) { unavailable("Sharing"); }
uint32_t sm_window_request(uint32_t action) { return 0; }
void sm_announce(uint64_t host, const uint8_t *words, size_t n, uint32_t urgent) {}
uint32_t sm_login_launch(void) { return 0; }
void sm_background(uint32_t hidden) {}
void sm_status_menu(uint32_t enabled, uint32_t mode, uint32_t theme, uint32_t login) {}
void sm_toolbar(uint64_t host, uint32_t mode, uint32_t writable, uint32_t ready) {}
uint32_t sm_menu_proof(uint32_t which, uint32_t index, const uint8_t *title, size_t n, int32_t tag, uint32_t enabled) {
    return 0; // No Dock or macOS status menu here.
}
uint32_t sm_insert_filter(const uint8_t *types, size_t n) { return 0; }
