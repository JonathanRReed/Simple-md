// The desktop's own answer: 1 is dark, 2 is light, 0 has no preference.
// Until the portal chooses, follow GNOME's preference and then the GTK theme.
#include <gio/gio.h>
#define PORTAL "org.freedesktop.portal.Desktop"
#define OBJECT "/org/freedesktop/portal/desktop"
#define APPEARANCE "org.freedesktop.appearance"
static gint wanted_look, desktop_look;
static GSettings *gnome_look(void) {
    GSettingsSchemaSource *all = g_settings_schema_source_get_default();
    g_autoptr(GSettingsSchema) schema =
        all ? g_settings_schema_source_lookup(all, "org.gnome.desktop.interface", TRUE) : NULL;
    return schema && g_settings_schema_has_key(schema, "color-scheme")
        ? g_settings_new("org.gnome.desktop.interface") : NULL;
}
static gboolean dark_theme(void) {
    GtkSettings *settings = gtk_settings_get_default();
    if (!settings) return FALSE;
    gboolean dark = FALSE;
    g_autofree char *name = NULL;
    g_object_get(settings, "gtk-application-prefer-dark-theme", &dark, "gtk-theme-name", &name, NULL);
    const char *forced = g_getenv("GTK_THEME");
    const char *theme = forced && *forced ? forced : name;
    g_autofree char *lower = theme ? g_ascii_strdown(theme, -1) : NULL;
    return dark || (lower && (g_str_has_suffix(lower, "-dark") || g_str_has_suffix(lower, ":dark") ||
                              !strcmp(lower, "highcontrastinverse")));
}
uint32_t sm_dark(void) {
    if (offscreen) return 0;
    gint look = g_atomic_int_get(&wanted_look);
    if (!look) look = g_atomic_int_get(&desktop_look);
    return look ? look == 1 : dark_theme();
}
static void look_changed(void) { post(3, 0, 0, NULL); }
static gboolean portal_changed;
static void take_look(GVariant *value, gboolean change) {
    g_autoptr(GVariant) v = g_variant_ref(value);
    while (g_variant_is_of_type(v, G_VARIANT_TYPE_VARIANT)) {
        GVariant *inner = g_variant_get_variant(v);
        g_variant_unref(v);
        v = inner;
    }
    if (!g_variant_is_of_type(v, G_VARIANT_TYPE_UINT32)) return;
    gint look = (gint)g_variant_get_uint32(v);
    if (look < 0 || look > 2) return;
    if (change) portal_changed = TRUE;
    if (look == g_atomic_int_get(&wanted_look)) return;
    g_atomic_int_set(&wanted_look, look);
    look_changed();
}
static void look_signal(GDBusConnection *bus, const char *sender, const char *path, const char *interface,
                        const char *signal, GVariant *params, gpointer data) {
    const char *group, *key;
    g_autoptr(GVariant) value = NULL;
    if (!g_variant_is_of_type(params, G_VARIANT_TYPE("(ssv)"))) return;
    g_variant_get(params, "(&s&sv)", &group, &key, &value);
    if (!strcmp(group, APPEARANCE) && !strcmp(key, "color-scheme")) take_look(value, TRUE);
}
static void look_answer(GObject *bus, GAsyncResult *result, gpointer data) {
    g_autoptr(GVariant) reply = g_dbus_connection_call_finish(G_DBUS_CONNECTION(bus), result, NULL);
    // A valid SettingChanged supersedes even a Read that finishes later.
    if (!reply || portal_changed) return;
    g_autoptr(GVariant) value = g_variant_get_child_value(reply, 0);
    take_look(value, FALSE);
}
static void look_bus(GObject *source, GAsyncResult *result, gpointer data) {
    // The one connection stays open for changes, so it is never released.
    GDBusConnection *bus = g_bus_get_finish(result, NULL);
    if (!bus) return;
    g_dbus_connection_signal_subscribe(bus, PORTAL, "org.freedesktop.portal.Settings", "SettingChanged", OBJECT,
                                       APPEARANCE, G_DBUS_SIGNAL_FLAGS_NONE, look_signal, NULL, NULL);
    g_dbus_connection_call(bus, PORTAL, OBJECT, "org.freedesktop.portal.Settings", "Read",
                           g_variant_new("(ss)", APPEARANCE, "color-scheme"), G_VARIANT_TYPE("(v)"),
                           G_DBUS_CALL_FLAGS_NONE, -1, NULL, look_answer, NULL);
}
static void read_gnome(GSettings *gnome, const char *key, gpointer data) {
    g_autofree char *look = g_settings_get_string(gnome, "color-scheme");
    gint value = !strcmp(look, "prefer-dark") ? 1 : !strcmp(look, "prefer-light") ? 2 : 0;
    g_atomic_int_set(&desktop_look, value);
    if (key && !g_atomic_int_get(&wanted_look)) look_changed();
}
static void follow_dark(void) {
    // One subscription for the application, shared by all its windows.
    static GSettings *gnome;
    gnome = gnome_look();
    if (gnome) {
        g_signal_connect(gnome, "changed::color-scheme", G_CALLBACK(read_gnome), NULL);
        read_gnome(gnome, NULL, NULL);
    }
    if (getenv("DBUS_SESSION_BUS_ADDRESS")) g_bus_get(G_BUS_TYPE_SESSION, NULL, look_bus, NULL);
    GtkSettings *settings = gtk_init_check(NULL, NULL) ? gtk_settings_get_default() : NULL;
    if (settings) {
        g_signal_connect(settings, "notify::gtk-theme-name", G_CALLBACK(look_changed), NULL);
        g_signal_connect(settings, "notify::gtk-application-prefer-dark-theme", G_CALLBACK(look_changed), NULL);
    }
}
