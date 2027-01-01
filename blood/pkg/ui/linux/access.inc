// AT-SPI offsets count Unicode characters. The editing mirror and the
// layout callback use UTF-16, including two units for a non-BMP character.
typedef struct {
    GtkDrawingArea parent;
    uint64_t host;
} NoteArea;
typedef GtkDrawingAreaClass NoteAreaClass;
typedef struct {
    GtkWidgetAccessible parent;
    GPtrArray *items;
    GString *words;
    AtkObject *controls, *control_focus;
    bool menu_open;
} NoteAccessible;
typedef GtkWidgetAccessibleClass NoteAccessibleClass;
typedef struct {
    AtkObject parent;
    uint64_t host, id;
    int index;
    unsigned flags;
    bool focus;
    GPtrArray *children;
} ItemAccessible;
typedef AtkObjectClass ItemAccessibleClass;
static void text_iface(AtkTextIface *iface);
static void action_iface(AtkActionIface *iface);
G_DEFINE_TYPE_WITH_CODE(NoteAccessible, note_accessible, GTK_TYPE_WIDGET_ACCESSIBLE,
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_TEXT, text_iface))
G_DEFINE_TYPE_WITH_CODE(ItemAccessible, item_accessible, ATK_TYPE_OBJECT,
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_ACTION, action_iface))
G_DEFINE_TYPE(NoteArea, note_area, GTK_TYPE_DRAWING_AREA)
static void note_area_init(NoteArea *area) {
}
static void note_area_class_init(NoteAreaClass *klass) {
    gtk_widget_class_set_accessible_type(GTK_WIDGET_CLASS(klass), note_accessible_get_type());
}
static GtkWidget *note_area_new(uint64_t host) {
    NoteArea *area = g_object_new(note_area_get_type(), NULL);
    area->host = host;
    return GTK_WIDGET(area);
}
static Native *native_for(AtkText *a) {
    GtkWidget *area = gtk_accessible_get_widget(GTK_ACCESSIBLE(a));
    Surface *s = area ? surface(((NoteArea *)area)->host) : NULL;
    return s ? &s->x : NULL;
}
static Editor *document(AtkText *a) {
    Native *x = native_for(a);
    Editor *e = x ? editor(x->host) : NULL;
    return e && e->box ? e : NULL;
}
static int units_at(Editor *e, int offset) {
    if (!e || offset < 0)
        return -1;
    const gunichar2 *text = (const gunichar2 *)e->text->data;
    int i = 0, end = e->text->len;
    while (i < end && offset > 0) {
        i += text[i] >= 0xd800 && text[i] <= 0xdbff ? 2 : 1;
        offset--;
    }
    return offset ? -1 : i;
}
static int characters(Editor *e, uint64_t units) {
    if (!e || units > e->text->len)
        return 0;
    int count = 0;
    for (uint64_t i = 0; i < units; i++) {
        gunichar2 c = g_array_index(e->text, gunichar2, i);
        count += c < 0xdc00 || c > 0xdfff;
    }
    return count;
}
static char *get_text(AtkText *a, int start, int end) {
    Editor *e = document(a);
    if (!e) {
        GString *s = ((NoteAccessible *)a)->words;
        int n = g_utf8_strlen(s->str, s->len);
        char *text =
            g_utf8_substring(s->str, CLAMP(start, 0, n), CLAMP(end < 0 ? n : end, CLAMP(start, 0, n), n));
        return text;
    }
    int first = units_at(e, start), last = units_at(e, end);
    if (last < 0)
        last = e->text->len;
    if (first < 0 || first >= last)
        return g_strdup("");
    return g_utf16_to_utf8((gunichar2 *)e->text->data + first, last - first, NULL, NULL, NULL);
}
static int char_count(AtkText *a) {
    Editor *e = document(a);
    if (e)
        return characters(e, e->text->len);
    g_autofree char *text = get_text(a, 0, -1);
    return g_utf8_strlen(text, -1);
}
static gunichar char_at(AtkText *a, int index) {
    g_autofree char *text = atk_text_get_text(a, index, index + 1);
    return text && *text ? g_utf8_get_char(text) : 0;
}
static char *string_at(AtkText *a, int at, AtkTextGranularity grain, int *start, int *end) {
    g_autofree char *s = atk_text_get_text(a, 0, -1);
    int n = g_utf8_strlen(s, -1);
    if (at < 0 || at >= n) {
        *start = *end = -1;
        return NULL;
    }
    int lo = at, hi = at + 1;
    if (grain == ATK_TEXT_GRANULARITY_WORD || grain == ATK_TEXT_GRANULARITY_SENTENCE) {
        g_autofree PangoLogAttr *attrs = g_new0(PangoLogAttr, n + 1);
        pango_get_log_attrs(s, -1, -1, pango_language_get_default(), attrs, n + 1);
        bool word = grain == ATK_TEXT_GRANULARITY_WORD;
        while (lo && !(word ? attrs[lo].is_word_start : attrs[lo].is_sentence_start))
            lo--;
        while (hi < n && !(word ? attrs[hi].is_word_start : attrs[hi].is_sentence_start))
            hi++;
    } else if (grain != ATK_TEXT_GRANULARITY_CHAR) {
        char *p = g_utf8_offset_to_pointer(s, at);
        while (p > s && p[-1] != '\n') {
            p = g_utf8_prev_char(p);
            lo--;
        }
        p = g_utf8_offset_to_pointer(s, hi);
        while (hi < n && p[-1] != '\n') {
            p = g_utf8_next_char(p);
            hi++;
        }
    }
    *start = lo;
    *end = hi;
    return g_utf8_substring(s, lo, hi);
}
static int caret(AtkText *a) {
    Editor *e = document(a);
    return e ? characters(e, request(e, 6, 0, 0, NULL) + request(e, 7, 0, 0, NULL)) : 0;
}
static int selections(AtkText *a) {
    Editor *e = document(a);
    return e && request(e, 7, 0, 0, NULL) > 0;
}
static char *get_selection(AtkText *a, int index, int *start, int *end) {
    Editor *e = document(a);
    if (!e || index || !selections(a))
        return NULL;
    *start = characters(e, request(e, 6, 0, 0, NULL));
    *end = caret(a);
    return get_text(a, *start, *end);
}
static gboolean select_span(AtkText *a, int index, int start, int end) {
    Editor *e = document(a);
    int x = units_at(e, start), y = units_at(e, end);
    if (!e || index || x < 0 || y < x || !blood_ui_editor_boundary(native_for(a)->host, x) ||
        !blood_ui_editor_boundary(native_for(a)->host, y) || request(e, 8, 0, 0, NULL) != NO_RANGE)
        return FALSE;
    if (request(e, 5, x, y - x, NULL) != 1)
        return FALSE;
    sm_wake();
    return TRUE;
}
static gboolean add_span(AtkText *a, int start, int end) {
    return select_span(a, 0, start, end);
}
static gboolean set_caret(AtkText *a, int at) {
    return add_span(a, at, at);
}
static gboolean deselect(AtkText *a, int which) {
    return which == 0 && set_caret(a, caret(a));
}
static void origin(Native *x, AtkCoordType type, int *left, int *top) {
    *left = *top = 0;
    if (type == ATK_XY_SCREEN)
        gdk_window_get_origin(gtk_widget_get_window(x->area), left, top);
}
static void extents(AtkText *a, int start, int end, AtkCoordType type, AtkTextRectangle *bounds) {
    *bounds = (AtkTextRectangle){0};
    Editor *e = document(a);
    int x = units_at(e, start), y = units_at(e, end);
    float rect[4] = {0};
    if (!e || x < 0 || y < x || request(e, 13, x, y - x, rect) == NO_RANGE)
        return;
    Native *native = native_for(a);
    double z = zoom(surface(native->host));
    origin(native, type, &bounds->x, &bounds->y);
    bounds->x += round(rect[0] * z);
    bounds->y += round(rect[1] * z);
    bounds->width = ceil(rect[2] * z);
    bounds->height = ceil(rect[3] * z);
}
static void extent(AtkText *a, int at, int *x, int *y, int *w, int *h, AtkCoordType type) {
    AtkTextRectangle r;
    extents(a, at, at + 1, type, &r);
    *x = r.x;
    *y = r.y;
    *w = r.width;
    *h = r.height;
}
static int at_point(AtkText *a, int x, int y, AtkCoordType type) {
    Editor *e = document(a);
    if (!e)
        return -1;
    int left, top;
    Native *native = native_for(a);
    origin(native, type, &left, &top);
    double z = zoom(surface(native->host));
    float point[] = {(x - left) / z, (y - top) / z, 0, 0};
    return characters(e, request(e, 11, 0, 0, point));
}
static void text_iface(AtkTextIface *i) {
    i->get_text = get_text;
    i->get_character_count = char_count;
    i->get_character_at_offset = char_at;
    i->get_string_at_offset = string_at;
    i->get_caret_offset = caret;
    i->set_caret_offset = set_caret;
    i->get_n_selections = selections;
    i->get_selection = get_selection;
    i->set_selection = select_span;
    i->add_selection = add_span;
    i->remove_selection = deselect;
    i->get_range_extents = extents;
    i->get_character_extents = extent;
    i->get_offset_at_point = at_point;
}
#include "../../../app/linux/menu.h"
static bool menu_role(AtkRole role) {
    return role == ATK_ROLE_MENU || role == ATK_ROLE_MENU_ITEM || role == ATK_ROLE_CHECK_MENU_ITEM;
}
static const char *binding(AtkAction *a, int i) {
    return !i ? g_object_get_data(G_OBJECT(a), "shortcut") : NULL;
}
static int action_count(AtkAction *a) {
    AtkRole role = atk_object_get_role(ATK_OBJECT(a));
    return role == ATK_ROLE_PAGE_TAB || (role == ATK_ROLE_ENTRY && ATK_IS_TEXT(a)) || menu_role(role) ||
           role == ATK_ROLE_PUSH_BUTTON || role == ATK_ROLE_LINK || role == ATK_ROLE_TOGGLE_BUTTON ||
           role == ATK_ROLE_CHECK_BOX || role == ATK_ROLE_LIST_ITEM;
}
static const char *action_name(AtkAction *a, int i) {
    return !i && action_count(a) ? "press" : NULL;
}
static gboolean press(AtkAction *a, int i) {
    ItemAccessible *item = (ItemAccessible *)a;
    Surface *s = surface(item->host);
    if (i || !s || !action_count(a) || (item->flags & UI_A11Y_FLAG_DISABLED))
        return FALSE;
    AtkRole role = atk_object_get_role(ATK_OBJECT(a));
    if (role == ATK_ROLE_PAGE_TAB) return sml_tab_press(item->host, item->id);
    if (atk_object_get_role(atk_object_get_parent(ATK_OBJECT(a))) == ATK_ROLE_TOOL_BAR)
        return sml_find_press(item->host, item->index);
    if (menu_role(role)) {
        if (role == ATK_ROLE_MENU) return sml_menu_press(item->host, item->index, -1);
        AtkObject *menu = atk_object_get_parent(ATK_OBJECT(a));
        return sml_menu_press(item->host, atk_object_get_index_in_parent(menu), item->index);
    }
    send_event(&s->x, UI_EV_A11Y_ACTION, UI_A11Y_ACT_PRESS, item->id, item->id >> 32);
    return TRUE;
}
static void action_iface(AtkActionIface *i) {
    i->get_n_actions = action_count;
    i->get_name = action_name;
    i->do_action = press;
    i->get_keybinding = binding;
}
static int child_index(AtkObject *obj) {
    return ((ItemAccessible *)obj)->index;
}
static AtkStateSet *states(AtkObject *obj) {
    ItemAccessible *item = (ItemAccessible *)obj;
    AtkStateSet *set = atk_state_set_new();
    if (!item->host) {
        atk_state_set_add_state(set, ATK_STATE_DEFUNCT);
        return set;
    }
    atk_state_set_add_state(set, ATK_STATE_SHOWING);
    atk_state_set_add_state(set, ATK_STATE_VISIBLE);
    if (!(item->flags & UI_A11Y_FLAG_DISABLED))
        atk_state_set_add_state(set, ATK_STATE_ENABLED);
    AtkRole role = atk_object_get_role(obj);
    if (role == ATK_ROLE_PAGE_TAB) atk_state_set_add_state(set, ATK_STATE_SELECTABLE);
    if (role == ATK_ROLE_ENTRY && ATK_IS_TEXT(obj)) {
        atk_state_set_add_state(set, ATK_STATE_EDITABLE);
        atk_state_set_add_state(set, ATK_STATE_SINGLE_LINE);
    }
    if (menu_role(role) || role == ATK_ROLE_PAGE_TAB ||
        (atk_object_get_parent(obj) && atk_object_get_role(atk_object_get_parent(obj)) == ATK_ROLE_TOOL_BAR)) {
        atk_state_set_add_state(set, ATK_STATE_FOCUSABLE);
        if (!(item->flags & UI_A11Y_FLAG_DISABLED)) atk_state_set_add_state(set, ATK_STATE_SENSITIVE);
        if (role == ATK_ROLE_CHECK_MENU_ITEM || role == ATK_ROLE_TOGGLE_BUTTON) atk_state_set_add_state(set, ATK_STATE_CHECKABLE);
        if (item->flags & UI_A11Y_FLAG_EXPANDED) atk_state_set_add_state(set, ATK_STATE_EXPANDED);
    }
    if (item->flags & UI_A11Y_FLAG_SELECTED)
        atk_state_set_add_state(set, ATK_STATE_SELECTED);
    if (item->flags & UI_A11Y_FLAG_CHECKED)
        atk_state_set_add_state(set, ATK_STATE_CHECKED);
    if (item->focus)
        atk_state_set_add_state(set, ATK_STATE_FOCUSED);
    return set;
}
static int item_count(AtkObject *obj) {
    GPtrArray *items = ((ItemAccessible *)obj)->children;
    return items ? items->len : 0;
}
static AtkObject *item_child(AtkObject *obj, int i) {
    return i >= 0 && i < item_count(obj) ? g_object_ref(((ItemAccessible *)obj)->children->pdata[i]) : NULL;
}
static void item_accessible_class_init(ItemAccessibleClass *klass) {
    klass->get_n_children = item_count;
    klass->ref_child = item_child;
    klass->get_index_in_parent = child_index;
    klass->ref_state_set = states;
}
static void item_accessible_init(ItemAccessible *item) {
}
static void free_item(void *ptr) {
    ((ItemAccessible *)ptr)->host = 0;
    g_clear_pointer(&((ItemAccessible *)ptr)->children, g_ptr_array_unref);
    atk_object_set_parent(ptr, NULL);
    g_object_unref(ptr);
}
#include "menus.inc"
static int child_count(AtkObject *obj) {
    NoteAccessible *note = (NoteAccessible *)obj;
    if (!note->controls && sml_menu_info) {
        Native *x = native_for(ATK_TEXT(obj));
        if (x) read_controls(note, x);
    }
    return note->items->len + !!note->controls;
}
static AtkObject *child(AtkObject *obj, int i) {
    NoteAccessible *note = (NoteAccessible *)obj;
    if (i < 0 || i >= child_count(obj)) return NULL;
    return g_object_ref((unsigned)i == note->items->len ? note->controls : note->items->pdata[i]);
}
static void unset_note(GtkAccessible *obj) {
    // ATK children hold a reference to their parent.
    NoteAccessible *note = (NoteAccessible *)obj;
    g_clear_object(&note->control_focus);
    g_ptr_array_set_size(note->items, 0);
    g_clear_pointer(&note->controls, free_item);
    GTK_ACCESSIBLE_CLASS(note_accessible_parent_class)->widget_unset(obj);
}
static void finish_accessible(GObject *obj) {
    g_string_free(((NoteAccessible *)obj)->words, TRUE);
    g_ptr_array_unref(((NoteAccessible *)obj)->items);
    G_OBJECT_CLASS(note_accessible_parent_class)->finalize(obj);
}
static void note_accessible_class_init(NoteAccessibleClass *klass) {
    GTK_ACCESSIBLE_CLASS(klass)->widget_unset = unset_note;
    ATK_OBJECT_CLASS(klass)->ref_state_set = note_states;
    ATK_OBJECT_CLASS(klass)->get_n_children = child_count;
    ATK_OBJECT_CLASS(klass)->ref_child = child;
    G_OBJECT_CLASS(klass)->finalize = finish_accessible;
}
static void note_accessible_init(NoteAccessible *a) {
    a->words = g_string_new(NULL);
    a->items = g_ptr_array_new_with_free_func(free_item);
}
#include "../../../app/shared/speech.h"
static void append_words(void *out, const char *words, size_t n) {
    g_string_append_len(out, words, n);
}
uint64_t blood_ui_a11y_update(uint64_t host, const A11yNode *nodes, uint64_t count, const uint64_t *removed,
                              uint64_t n, const uint8_t *text, uint64_t len, uint64_t focus_id,
                              uint64_t changed) {
    Surface *s = surface(host);
    if (!s || !s->x.area)
        return 0;
    static const AtkRole roles[] = {
        ATK_ROLE_PANEL,     ATK_ROLE_TABLE,     ATK_ROLE_SCROLL_PANE, ATK_ROLE_LIST,
        ATK_ROLE_LIST_ITEM, ATK_ROLE_HEADING,   ATK_ROLE_LABEL,       ATK_ROLE_PUSH_BUTTON,
        ATK_ROLE_ENTRY,     ATK_ROLE_CHECK_BOX, ATK_ROLE_DIALOG,      ATK_ROLE_EMBEDDED,
        ATK_ROLE_RADIO_BUTTON, ATK_ROLE_IMAGE,  ATK_ROLE_TABLE,       ATK_ROLE_TABLE_CELL,
        ATK_ROLE_LINK};
    AtkObject *parent = gtk_widget_get_accessible(s->x.area);
    GPtrArray *items = ((NoteAccessible *)parent)->items;
    GString *words = ((NoteAccessible *)parent)->words;
    g_string_truncate(words,0);
    if (!spoken_labels(nodes,count,text,len,words,append_words)) return 0;
    for (unsigned i = 0; i < count; i++) {
        A11yNode node = nodes[i];
        ItemAccessible *item = i < items->len ? items->pdata[i] : NULL;
        if (item && item->id != node.id) {
            g_signal_emit_by_name(parent, "children-changed::remove", i, item, NULL);
            g_ptr_array_remove_index(items, i);
            item = NULL;
        }
        bool added = !item;
        if (!item) {
            item = g_object_new(item_accessible_get_type(), NULL);
            item->id = node.id;
            item->host = host;
            item->index = i;
            atk_object_set_parent(ATK_OBJECT(item), parent);
            g_ptr_array_insert(items, i, item);
        }
        g_autofree char *name =
            node.label_len ? g_strndup((char *)text + node.label_at, node.label_len) : g_strdup("");
        AtkObject *obj = ATK_OBJECT(item);
        if (g_strcmp0(atk_object_get_name(obj), name))
            atk_object_set_name(obj, name);
        AtkRole role = node.role < G_N_ELEMENTS(roles) ? roles[node.role] : ATK_ROLE_UNKNOWN;
        if (atk_object_get_role(obj) != role)
            atk_object_set_role(obj, role);
        item->flags = node.flags;
        if (added)
            g_signal_emit_by_name(parent, "children-changed::add", i, item, NULL);
        bool focused = node.id == focus_id;
        if (focused != item->focus) {
            item->focus = focused;
            atk_object_notify_state_change(obj, ATK_STATE_FOCUSED, focused);
            if (focused)
                g_signal_emit_by_name(parent, "active-descendant-changed", obj);
        }
        if (focused && s->x.picking)
            atk_object_set_name(gtk_widget_get_accessible(s->x.field), name);
    }
    while (items->len > count) {
        unsigned i = items->len - 1;
        g_signal_emit_by_name(parent, "children-changed::remove", i, items->pdata[i], NULL);
        g_ptr_array_remove_index(items, i);
    }
    ItemAccessible *controls = (ItemAccessible *)((NoteAccessible *)parent)->controls;
    if (controls) controls->index = count;
    return 1;
}
void sm_announce(uint64_t host, const uint8_t *words, size_t n, uint32_t urgent) {
    Surface *s = surface(host);
    if (!s || !s->visible || !s->x.area || !n)
        return;
    g_autofree char *value = g_strndup((char *)words, n);
    AtkObject *source = gtk_widget_get_accessible(s->x.area);
    // Since ATK 2.50, notification carries the priority to object:announcement.
    // The older signal always reports polite. Never emit both.
    if (g_signal_lookup("notification", ATK_TYPE_OBJECT))
        g_signal_emit_by_name(source, "notification", value, urgent ? ATK_LIVE_ASSERTIVE : ATK_LIVE_POLITE);
    else if (g_signal_lookup("announcement", ATK_TYPE_OBJECT))
        g_signal_emit_by_name(source, "announcement", value);
}
