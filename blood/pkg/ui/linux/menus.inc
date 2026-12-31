// Keep the titles across openings. Retire rows with the menu so an old AT-SPI
// action can never press the item at the same index in a later menu.
#include "fields.inc"
static AtkObject *menu_node(uint64_t host, AtkObject *parent, int index, AtkRole role, const char *name) {
    GType type = role == ATK_ROLE_ENTRY ? field_accessible_get_type() : item_accessible_get_type();
    ItemAccessible *item = g_object_new(type, NULL);
    item->host = host;
    item->index = index;
    AtkObject *obj = ATK_OBJECT(item);
    atk_object_set_role(obj, role);
    atk_object_set_name(obj, name);
    atk_object_set_parent(obj, parent);
    return obj;
}
static AtkObject *menu_child(AtkObject *parent, int index, AtkRole role, const char *name,
                             unsigned flags, const char *shortcut) {
    ItemAccessible *item = (ItemAccessible *)parent;
    if (!item->children) item->children = g_ptr_array_new_with_free_func(free_item);
    bool added = index == item_count(parent);
    AtkObject *obj = added ? menu_node(item->host, parent, index, role, name) : item->children->pdata[index];
    if (g_strcmp0(atk_object_get_name(obj), name)) atk_object_set_name(obj, name);
    if (atk_object_get_role(obj) != role) atk_object_set_role(obj, role);
    if (shortcut && *shortcut && g_strcmp0(binding(ATK_ACTION(obj), 0), shortcut))
        g_object_set_data_full(G_OBJECT(obj), "shortcut", g_strdup(shortcut), g_free);
    unsigned changed = ((ItemAccessible *)obj)->flags ^ flags;
    ((ItemAccessible *)obj)->flags = flags;
    if (added) {
        g_ptr_array_add(item->children, obj);
        g_signal_emit_by_name(parent, "children-changed::add", index, obj, NULL);
    } else {
        if (changed & UI_A11Y_FLAG_DISABLED) {
            atk_object_notify_state_change(obj, ATK_STATE_ENABLED, !(flags & UI_A11Y_FLAG_DISABLED));
            atk_object_notify_state_change(obj, ATK_STATE_SENSITIVE, !(flags & UI_A11Y_FLAG_DISABLED));
        }
        if (changed & UI_A11Y_FLAG_SELECTED)
            atk_object_notify_state_change(obj, ATK_STATE_SELECTED, !!(flags & UI_A11Y_FLAG_SELECTED));
        if (changed & UI_A11Y_FLAG_CHECKED)
            atk_object_notify_state_change(obj, ATK_STATE_CHECKED, !!(flags & UI_A11Y_FLAG_CHECKED));
        if (changed & UI_A11Y_FLAG_EXPANDED)
            atk_object_notify_state_change(obj, ATK_STATE_EXPANDED, !!(flags & UI_A11Y_FLAG_EXPANDED));
    }
    return obj;
}
static void trim_menu(AtkObject *obj, int count) {
    while (item_count(obj) > count) {
        int i = item_count(obj)-1;
        GPtrArray *items = ((ItemAccessible *)obj)->children;
        g_signal_emit_by_name(obj, "children-changed::remove", i, items->pdata[i], NULL);
        g_ptr_array_remove_index(items, i);
    }
}
static AtkObject *read_tabs(AtkObject *panel, MenuInfo *m) {
    AtkObject *list = menu_child(panel, 1, ATK_ROLE_PAGE_TAB_LIST, "Tabs", 0, NULL);
    AtkObject *focus = NULL;
    for (unsigned i=0; i<m->tabs->len; i++) {
        Tab t = g_array_index(m->tabs, Tab, i);
        if (i < (unsigned)item_count(list)) {
            ItemAccessible *old = ((ItemAccessible *)list)->children->pdata[i];
            if (old->id != t.id) trim_menu(list, i);
        }
        g_autofree char *name = t.flags & 3 ? g_strconcat(t.name, t.flags & 2 ? ", Pinned" : "",
                                                        t.flags & 1 ? ", Edited" : "", NULL) : NULL;
        unsigned flags = t.id == m->selected ? UI_A11Y_FLAG_SELECTED : 0;
        AtkObject *tab = menu_child(list, i, ATK_ROLE_PAGE_TAB, name ? name : t.name, flags, NULL);
        ((ItemAccessible *)tab)->id = t.id;
        if (t.id == m->focused) focus = tab;
    }
    trim_menu(list, m->tabs->len);
    return focus;
}
static AtkObject *read_find(AtkObject *panel, int index, MenuInfo *m) {
    AtkObject *bar = menu_child(panel, index, ATK_ROLE_TOOL_BAR, "Find and Replace", 0, NULL);
    const char *names[] = {"Find", "Replace", m->result, "In selection", "Whole words", "Match case",
                           "Regular expression", "Find previous", "Find next", "Replace", "Replace all", "Done"};
    AtkObject *focus = NULL;
    for (unsigned i=0; i<G_N_ELEMENTS(names); i++) {
        AtkRole role = i<2 ? ATK_ROLE_ENTRY : i==2 ? ATK_ROLE_STATUSBAR :
                       i<7 ? ATK_ROLE_TOGGLE_BUTTON : ATK_ROLE_PUSH_BUTTON;
        unsigned flags = i==3 && !m->available ? UI_A11Y_FLAG_DISABLED : 0;
        if (i>=3 && i<7 && m->options[i-3]) flags |= UI_A11Y_FLAG_CHECKED;
        AtkObject *obj = menu_child(bar, i, role, names[i], flags, NULL);
        if (i<2) field_update(obj, m->fields[i]);
        if (i==m->replace) focus = obj;
    }
    return focus;
}
static void read_controls(NoteAccessible *note, Native *x) {
    uint64_t host = x->host;
    MenuInfo m;
    sml_menu_info(host, &m);
    AtkObject *parent = ATK_OBJECT(note);
    x->controls_dirty = false;
    if (!note->controls) note->controls = menu_node(host, parent, note->items->len, ATK_ROLE_PANEL, "");
    AtkObject *panel = note->controls;
    AtkObject *bar = menu_child(panel, 0, ATK_ROLE_MENU_BAR, "Menu bar", 0, NULL);
    int groups = 1;
    bool tabs = m.tabs && m.tabs->len;
    if (item_count(panel)>1) {
        AtkObject *first = ((ItemAccessible *)panel)->children->pdata[1];
        if (tabs != (atk_object_get_role(first) == ATK_ROLE_PAGE_TAB_LIST)) trim_menu(panel, 1);
    }
    AtkObject *next = tabs ? read_tabs(panel, &m) : NULL;
    if (tabs) groups++;
    if (m.fields[0]) next = read_find(panel, groups++, &m);
    trim_menu(panel, groups);
    for (int i=0; i<m.count; i++) {
        bool open = i == m.open;
        AtkObject *menu = menu_child(bar, i, ATK_ROLE_MENU, m.titles[i], open ? UI_A11Y_FLAG_EXPANDED : 0, NULL);
        if (!open) continue;
        next = menu;
        for (int j=0; j<m.rows; j++) {
            MenuEntry entry;
            sml_menu_entry(host, j, &entry);
            unsigned flags = (entry.enabled ? 0 : UI_A11Y_FLAG_DISABLED) | (entry.checked ? UI_A11Y_FLAG_CHECKED : 0);
            AtkRole role = entry.checkable ? ATK_ROLE_CHECK_MENU_ITEM : ATK_ROLE_MENU_ITEM;
            AtkObject *row = menu_child(menu, j, role, entry.label, flags, entry.shortcut);
            if (j == m.focus) next = row;
        }
    }
    note->menu_open = m.open >= 0;
    if (!gtk_window_is_active(GTK_WINDOW(x->win))) next = NULL;
    AtkObject *old = note->control_focus;
    if (old != next) {
        if (old) ((ItemAccessible *)old)->focus = false;
        if (next) ((ItemAccessible *)next)->focus = true;
        atk_object_notify_state_change(old ? old : parent, ATK_STATE_FOCUSED, FALSE);
        g_set_object(&note->control_focus, next);
        if (next || gtk_widget_has_focus(x->area))
            atk_object_notify_state_change(next ? next : parent, ATK_STATE_FOCUSED, TRUE);
    }
    for (int i=0; i<item_count(bar); i++)
        trim_menu(((ItemAccessible *)bar)->children->pdata[i], i == m.open ? m.rows : 0);
    trim_menu(bar, m.count);
}
void sml_menu_changed(uint64_t host) {
    Surface *s = surface(host);
    if (!s || !s->x.area) return;
    NoteAccessible *note = (NoteAccessible *)gtk_widget_get_accessible(s->x.area);
    if (note->controls) read_controls(note, &s->x);
}
// GTK keeps the drawing area as its keyboard target for the drawn controls.
static AtkStateSet *note_states(AtkObject *obj) {
    AtkStateSet *set = ATK_OBJECT_CLASS(note_accessible_parent_class)->ref_state_set(obj);
    if (((NoteAccessible *)obj)->control_focus) atk_state_set_remove_state(set, ATK_STATE_FOCUSED);
    return set;
}
