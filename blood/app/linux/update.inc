#define SM_SYSTEM SM_LINUX
static bool sm_release(void) {
    return load_transfer() && load_signatures("libsodium.so.23");
}
void sm_update_label(const uint8_t *text,size_t len) {
    for(int j=0;j<nmenus;j++) {
        for(unsigned i=0;i<menus[j].items->len;i++) {
            Item *item=&g_array_index(menus[j].items,Item,i);
            if(item->tag==328) {
                g_free(item->label);
                item->label=g_strndup((const char *)text,len);
            }
        }
    }
}
uint32_t sm_update_prompt(void) {
    if(sm_update_status()!=SM_AVAILABLE) return 0;
    GtkWidget *alert=gtk_message_dialog_new(NULL,GTK_DIALOG_MODAL,GTK_MESSAGE_INFO,GTK_BUTTONS_NONE,
        "SimpleMD Blood %s is available.",sm_package.version);
    gtk_dialog_add_buttons(GTK_DIALOG(alert),"Later",GTK_RESPONSE_CANCEL,"View Package",GTK_RESPONSE_OK,NULL);
    gtk_dialog_set_default_response(GTK_DIALOG(alert),GTK_RESPONSE_CANCEL);
    int choice=gtk_dialog_run(GTK_DIALOG(alert));
    gtk_widget_destroy(alert);
    if(choice==GTK_RESPONSE_OK) g_app_info_launch_default_for_uri(sm_package.url,NULL,NULL);
    return 0;
}
uint32_t sm_update_install(uint32_t restart) { (void)restart; return 0; }
