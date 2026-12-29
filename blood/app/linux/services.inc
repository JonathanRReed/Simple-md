// A profile gets its own session-bus name. Activating a hidden instance
// posts the same reopen order as the other desktop host.
static GApplication *desktop_app;
static void reopen_window(GSimpleAction *action, GVariant *parameter, void *data) {
    if (orders)
        post(4, g_variant_get_int32(parameter), 0, NULL);
}
static void register_desktop(void) {
    if (desktop_app || !getenv("DBUS_SESSION_BUS_ADDRESS"))
        return;
    const char *profile = getenv("SIMPLEMD_BLOOD_HOME");
    g_autofree char *id =
        g_strdup_printf("com.jonathanrreed.simplemd_blood.p%08x", profile ? g_str_hash(profile) : 0);
    desktop_app = g_application_new(id, G_APPLICATION_DEFAULT_FLAGS);
    GSimpleAction *action = g_simple_action_new("reopen", G_VARIANT_TYPE_INT32);
    g_signal_connect(action, "activate", G_CALLBACK(reopen_window), NULL);
    g_action_map_add_action(G_ACTION_MAP(desktop_app), G_ACTION(action));
    g_object_unref(action);
    if (!g_application_register(desktop_app, NULL, NULL))
        g_clear_object(&desktop_app);
}
uint32_t sm_window_request(uint32_t action) {
    register_desktop();
    if (!desktop_app || !g_application_get_is_remote(desktop_app))
        return 0;
    g_action_group_activate_action(G_ACTION_GROUP(desktop_app), "reopen", g_variant_new_int32(action));
    g_dbus_connection_flush_sync(g_application_get_dbus_connection(desktop_app), NULL, NULL);
    return 1;
}
void sm_background(uint32_t hidden) {
    if (hidden && !offscreen)
        register_desktop();
}
static bool safe_external_uri(const uint8_t *url, size_t n) {
    if (!url || !n || n > 8192) return false;
    for (size_t i = 0; i < n; i++) {
        uint8_t c = url[i];
        if (c <= 0x20 || c == 0x7f || c == '"' || c == '<' || c == '>' || c == '`' || c == '\\')
            return false;
    }
    if (n > 8 && !g_ascii_strncasecmp((const char *)url, "https://", 8)) {
        uint8_t h = url[8];
        return h != '/' && h != '?' && h != '#' && h != '@' && h != ':';
    }
    if (n > 7 && !g_ascii_strncasecmp((const char *)url, "http://", 7)) {
        uint8_t h = url[7];
        return h != '/' && h != '?' && h != '#' && h != '@' && h != ':';
    }
    if (n > 7 && !g_ascii_strncasecmp((const char *)url, "mailto:", 7)) {
        uint8_t h = url[7];
        return h != '/' && h != '-';
    }
    return false;
}
uint32_t sm_open_link(const uint8_t *url, size_t n) {
    if (offscreen || !safe_external_uri(url, n))
        return 0;
    g_autofree char *uri = g_strndup((char *)url, n);
    return g_app_info_launch_default_for_uri(uri, NULL, NULL);
}
void sm_reveal(const uint8_t *path, size_t n) {
    if (offscreen || !n)
        return;
    g_autofree char *file = g_strndup((char *)path, n);
    g_autofree char *uri = g_filename_to_uri(file, NULL, NULL);
    g_autoptr(GDBusConnection) bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (uri && bus) {
        const char *uris[] = {uri, NULL};
        g_autoptr(GVariant) reply = g_dbus_connection_call_sync(
            bus, "org.freedesktop.FileManager1", "/org/freedesktop/FileManager1",
            "org.freedesktop.FileManager1", "ShowItems", g_variant_new("(^ass)", uris, ""), NULL,
            G_DBUS_CALL_FLAGS_NONE, 800, NULL, NULL);
        if (reply)
            return;
    }
    g_autofree char *dir = g_path_get_dirname(file);
    g_autofree char *folder = g_filename_to_uri(dir, NULL, NULL);
    if (!folder || !g_app_info_launch_default_for_uri(folder, NULL, NULL))
        unavailable("Show in folder");
}
void sm_share(uint64_t host, const uint8_t *path, size_t n, float x, float y) {
    if (offscreen || !n)
        return;
    g_autofree char *name = g_strndup((char *)path, n);
    int fd = local_open(name, O_RDONLY);
    if (fd < 0)
        return unavailable("Share");
    struct stat st;
    g_autoptr(GUnixFDList) files = g_unix_fd_list_new();
    int index = !fstat(fd, &st) && S_ISREG(st.st_mode) ? g_unix_fd_list_append(files, fd, NULL) : -1;
    close(fd);
    g_autoptr(GDBusConnection) bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (index < 0 || !bus)
        return unavailable("Share");
    GVariantBuilder options;
    g_variant_builder_init(&options, G_VARIANT_TYPE_VARDICT);
    g_variant_builder_add(&options, "{sv}", "attachment_fds",
                          g_variant_new_fixed_array(G_VARIANT_TYPE_HANDLE, &index, 1, sizeof index));
    g_autoptr(GVariant) reply = g_dbus_connection_call_with_unix_fd_list_sync(
        bus, "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
        "org.freedesktop.portal.Email", "ComposeEmail", g_variant_new("(sa{sv})", "", &options), NULL,
        G_DBUS_CALL_FLAGS_NONE, 1500, files, NULL, NULL, NULL);
    if (!reply)
        unavailable("Share");
}
uint64_t sm_edit_prompt(uint32_t kind, uint8_t *out, size_t cap) {
    if (kind != 70 || !dialogs())
        return 0;
    GtkWidget *dialog = gtk_dialog_new_with_buttons("Go to Line", NULL, GTK_DIALOG_MODAL, "Cancel",
                                                    GTK_RESPONSE_CANCEL, "Go", GTK_RESPONSE_ACCEPT, NULL);
    GtkWidget *entry = gtk_entry_new();
    gtk_entry_set_input_purpose(GTK_ENTRY(entry), GTK_INPUT_PURPOSE_DIGITS);
    gtk_entry_set_activates_default(GTK_ENTRY(entry), TRUE);
    gtk_dialog_set_default_response(GTK_DIALOG(dialog), GTK_RESPONSE_ACCEPT);
    gtk_container_set_border_width(GTK_CONTAINER(gtk_dialog_get_content_area(GTK_DIALOG(dialog))), 12);
    gtk_container_add(GTK_CONTAINER(gtk_dialog_get_content_area(GTK_DIALOG(dialog))), entry);
    gtk_widget_show(entry);
    gtk_widget_grab_focus(entry);
    size_t n = 0;
    if (gtk_dialog_run(GTK_DIALOG(dialog)) == GTK_RESPONSE_ACCEPT) {
        const char *line = gtk_entry_get_text(GTK_ENTRY(entry));
        if (strlen(line) <= cap) {
            n = strlen(line);
            memcpy(out, line, n);
        }
    }
    gtk_widget_destroy(dialog);
    return n;
}
#include "integration.inc"
