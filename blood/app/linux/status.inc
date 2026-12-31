// GTK 3 exposes a tray only on desktops that host XEmbed icons. Build
// the menu on demand so the default launch does not create extra widgets.
typedef struct { const char *label; int tag; } StatusAction;
static const StatusAction status_actions[]={
    {"Settings…",97},{"New Window",2},{"New File",3},{"Open…",1},
    {"Editing Mode",8},{"Appearance",0},{"Quit SimpleMD Blood",7}
};
static const char *const status_modes[]={"Live Preview","Side by Side","Source"};
static const char *const status_themes[]={"System","Light","Dark"};
static unsigned status_mode,status_theme;
static bool status_enabled;
static void select_status(GtkWidget *item,gpointer data) {
    int tag=GPOINTER_TO_INT(data);
    if (tag>=100) post(9,tag>=200 ? 8 : 0,tag%100,NULL);
    else if (tag==2) post(4,2,0,NULL);
    else post(1,tag,sm_key(),NULL);
}
G_GNUC_BEGIN_IGNORE_DEPRECATIONS
static GtkStatusIcon *tray;
static void status_popup(GtkStatusIcon *icon,guint button,guint time,gpointer data) {
    GtkWidget *menu=gtk_menu_new();
    for (unsigned i=0;i<G_N_ELEMENTS(status_actions);i++) {
        StatusAction action=status_actions[i];
        GtkWidget *item=gtk_menu_item_new_with_label(action.label);
        gtk_menu_shell_append(GTK_MENU_SHELL(menu),item);
        if (action.tag!=0 && action.tag!=8) {
            g_signal_connect(item,"activate",G_CALLBACK(select_status),GINT_TO_POINTER(action.tag));
            continue;
        }
        GtkWidget *sub=gtk_menu_new();
        gtk_menu_item_set_submenu(GTK_MENU_ITEM(item),sub);
        for (unsigned j=0;j<3;j++) {
            GtkWidget *choice=gtk_check_menu_item_new_with_label(action.tag?status_modes[j]:status_themes[j]);
            gtk_check_menu_item_set_active(GTK_CHECK_MENU_ITEM(choice),j==(action.tag?status_mode:status_theme));
            gtk_menu_shell_append(GTK_MENU_SHELL(sub),choice);
            g_signal_connect(choice,"activate",G_CALLBACK(select_status),GINT_TO_POINTER((action.tag?200:100)+j));
        }
    }
    g_signal_connect_swapped(menu,"selection-done",G_CALLBACK(gtk_widget_destroy),menu);
    gtk_widget_show_all(menu);
    gtk_menu_popup(GTK_MENU(menu),NULL,NULL,gtk_status_icon_position_menu,icon,button,time);
}
static void show_status(GtkStatusIcon *icon,gpointer data) {
    status_popup(icon,1,gtk_get_current_event_time(),NULL);
}
void sm_status_menu(uint32_t enabled,uint32_t mode,uint32_t theme,uint32_t login) {
    if (login_state!=login) {
        login_state=login;
        Controls *c=controls(sm_key());
        if (c && c->settings) sml_refresh(c->host);
    }
    status_enabled=enabled;
    status_mode=mode;
    status_theme=theme;
    if (offscreen) return;
    if (!enabled) {
        g_clear_object(&tray);
        return;
    }
    if (tray || !gdk_display_get_default()) return;
    tray=gtk_status_icon_new_from_icon_name("text-x-generic");
    gtk_status_icon_set_tooltip_text(tray,"SimpleMD Blood");
    g_signal_connect(tray,"activate",G_CALLBACK(show_status),NULL);
    g_signal_connect(tray,"popup-menu",G_CALLBACK(status_popup),NULL);
}
G_GNUC_END_IGNORE_DEPRECATIONS
uint32_t sm_menu_proof(uint32_t which,uint32_t index,const uint8_t *title,size_t n,int32_t tag,uint32_t enabled) {
    if (!offscreen) return 0;
    const char *name=NULL;
    if (which==7 && popup.items && index<popup.items->len) {
        Item row=g_array_index(popup.items,Item,index);
        if (enabled!=1 || !row.enabled || row.tag!=tag) return 0;
        name=row.label;
    } else if (which==0 && recent_menu && index<recent_menu->items->len) {
        Item row=g_array_index(recent_menu->items,Item,index);
        if (row.enabled!=enabled || (enabled && row.tag!=tag)) return 0;
        name=row.label;
    } else if (status_enabled && which==2 && index<G_N_ELEMENTS(status_actions) && status_actions[index].tag==tag)
        name=status_actions[index].label;
    else if (status_enabled && which==3 && index<3 && index==status_mode && tag==8) name=status_modes[index];
    else if (status_enabled && which==4 && index<3 && index==status_theme && tag==0) name=status_themes[index];
    return name && strlen(name)==n && !memcmp(title,name,n);
}
