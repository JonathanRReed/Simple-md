// The chooser runs on the session bus. Only local file URIs are sent
// to the Blood desk and they take the same route as ordinary Open.
#define REQUEST "org.freedesktop.portal.Request"
static gint chooser_open;
typedef struct {
    uint64_t host, xid;
    GMainLoop *loop;
    const char *request;
    int64_t asked;
    gboolean answered;
} Chooser;
static void response(GDBusConnection *bus, const char *sender, const char *path, const char *interface,
                     const char *signal, GVariant *params, gpointer data) {
    Chooser *c = data;
    if (strcmp(c->request, path) || !g_variant_is_of_type(params, G_VARIANT_TYPE("(ua{sv})"))) return;
    guint code;
    GVariant *result;
    g_variant_get(params, "(u@a{sv})", &code, &result);
    // Escape and the close button give 2. So does a portal without a working chooser, but at once.
    c->answered = code == 1 || (code == 2 && g_get_monotonic_time() - c->asked > G_USEC_PER_SEC / 2);
    if (!code) {
        g_auto(GStrv) uris = NULL;
        if (g_variant_lookup(result, "uris", "^as", &uris)) {
            for (int i = 0; uris[i]; i++) {
                g_autofree char *name = g_filename_from_uri(uris[i], NULL, NULL);
                if (name && *name == '/' && strlen(name) < 1024 && g_utf8_validate(name, -1, NULL) &&
                    g_str_has_prefix(uris[i], "file:///")) {
                    post(2, 0, c->host, name);
                    c->answered = TRUE;
                }
            }
        }
    }
    g_variant_unref(result);
    g_main_loop_quit(c->loop);
}
static gboolean expired(gpointer data) {
    g_main_loop_quit(data);
    return G_SOURCE_REMOVE;
}
static gpointer choose(gpointer data) {
    Chooser *c = data;
    g_autoptr(GMainContext) context = g_main_context_new();
    g_main_context_push_thread_default(context);
    g_autoptr(GDBusConnection) bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (bus) {
        char parent[64];
        snprintf(parent, sizeof parent, "x11:%lx", c->xid);
        GVariantBuilder options;
        g_variant_builder_init(&options, G_VARIANT_TYPE_VARDICT);
        g_variant_builder_add(&options, "{sv}", "multiple", g_variant_new_boolean(TRUE));
        // Subscribe first. A portal may answer before OpenFile returns.
        guint subscription = g_dbus_connection_signal_subscribe(bus, PORTAL, REQUEST, "Response", NULL, NULL,
                                                                G_DBUS_SIGNAL_FLAGS_NONE, response, c, NULL);
        c->asked = g_get_monotonic_time();
        g_autoptr(GVariant) reply =
            g_dbus_connection_call_sync(bus, PORTAL, OBJECT, "org.freedesktop.portal.FileChooser", "OpenFile",
                                        g_variant_new("(ssa{sv})", parent, "Open", &options), G_VARIANT_TYPE("(o)"),
                                        G_DBUS_CALL_FLAGS_NONE, 5000, NULL, NULL);
        if (reply) {
            g_variant_get(reply, "(&o)", &c->request);
            c->loop = g_main_loop_new(context, FALSE);
            GSource *timer = g_timeout_source_new_seconds(600);
            g_source_set_callback(timer, expired, c->loop, NULL);
            g_source_attach(timer, context);
            g_main_loop_run(c->loop);
            g_source_destroy(timer);
            g_source_unref(timer);
            g_main_loop_unref(c->loop);
        }
        g_dbus_connection_signal_unsubscribe(bus, subscription);
    }
    g_main_context_pop_thread_default(context);
    if (!c->answered) post(UINT32_MAX, (int32_t)c->xid, c->host, NULL);
    g_atomic_int_set(&chooser_open, 0);
    g_free(c);
    return NULL;
}
static void open_local(uint64_t host) {
    if (!dialogs()) {
        show_notice("The file chooser needs a desktop session. Start SimpleMD from your desktop.");
        return;
    }
    g_autofree char *path = choose_file(NULL, NULL, "md mdx markdown mdown mkd txt", false);
    if (path) post(2, 0, host, path);
}
void sm_open_panel(void) {
    uint64_t host = sm_key();
    uint64_t xid = sml_xid(host);
    if (!xid || !getenv("DBUS_SESSION_BUS_ADDRESS")) {
        open_local(host);
        return;
    }
    if (!g_atomic_int_compare_and_exchange(&chooser_open, 0, 1)) return;
    Chooser *c = g_new0(Chooser, 1);
    c->host = host;
    c->xid = xid;
    g_thread_unref(g_thread_new("file chooser", choose, c));
}
