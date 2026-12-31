// Keep the titles across openings. Retire rows with the menu so an old AT-SPI
// action can never press the item at the same index in a later menu.
static AtkObject *menu_node(uint64_t host, AtkObject *parent, int index, AtkRole role, const char *name) {
    ItemAccessible *item = g_object_new(item_accessible_get_type(), NULL);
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
static void read_menus(NoteAccessible *note, Native *x) {
    uint64_t host = x->host;
    MenuInfo m;
    sml_menu_info(host, &m);
    AtkObject *parent = ATK_OBJECT(note);
    if (!note->bar) note->bar = menu_node(host, parent, note->items->len, ATK_ROLE_MENU_BAR, "Menu bar");
    AtkObject *next = NULL;
    for (int i=0; i<m.count; i++) {
        bool open = i == m.open;
        AtkObject *menu = menu_child(note->bar, i, ATK_ROLE_MENU, m.titles[i], open ? UI_A11Y_FLAG_EXPANDED : 0, NULL);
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
    AtkObject *old = note->menu_focus;
    if (old != next) {
        note->menu_focus = next;
        if (old) ((ItemAccessible *)old)->focus = false;
        if (next) ((ItemAccessible *)next)->focus = true;
        atk_object_notify_state_change(old ? old : parent, ATK_STATE_FOCUSED, FALSE);
        if (next || gtk_widget_has_focus(x->area))
            atk_object_notify_state_change(next ? next : parent, ATK_STATE_FOCUSED, TRUE);
    }
    for (int i=0; i<item_count(note->bar); i++)
        trim_menu(((ItemAccessible *)note->bar)->children->pdata[i], i == m.open ? m.rows : 0);
    trim_menu(note->bar, m.count);
}
void sml_menu_changed(uint64_t host) {
    Surface *s = surface(host);
    if (!s || !s->x.area) return;
    NoteAccessible *note = (NoteAccessible *)gtk_widget_get_accessible(s->x.area);
    if (note->bar) read_menus(note, &s->x);
}
// GTK keeps the drawing area as its keyboard target during a menu.
static AtkStateSet *note_states(AtkObject *obj) {
    AtkStateSet *set = ATK_OBJECT_CLASS(note_accessible_parent_class)->ref_state_set(obj);
    if (((NoteAccessible *)obj)->menu_open) atk_state_set_remove_state(set, ATK_STATE_FOCUSED);
    return set;
}
