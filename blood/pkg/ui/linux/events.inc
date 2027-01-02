#include <X11/keysym.h>
#include <sys/stat.h>
extern void sml_controls(uint64_t, cairo_t *, int, int) __attribute__((weak));
extern int sml_input(uint64_t, int, int, int, int, int, const char *, int) __attribute__((weak));
extern int sml_field(uint64_t) __attribute__((weak));
extern void sml_close_request(uint64_t) __attribute__((weak));
extern void sml_drop(uint64_t, const char *, int, int, int) __attribute__((weak));
#include "clipboard.inc"
static void send_event(Native *x, int kind, int mods, int a, int b) {
    HostEvent *e = g_new(HostEvent, 1);
    *e = (HostEvent){kind, mods, a, b, blood_ui_now_ns()};
    g_queue_push_tail(&x->events, e);
    sm_wake();
}
static double zoom(Surface *s) {
    return (double)s->z / gtk_widget_get_scale_factor(s->x.area);
}
static void present(Surface *s) {
    if (s->x.area)
        gtk_widget_queue_draw(s->x.area);
}
static gboolean draw(GtkWidget *area, cairo_t *cr, Surface *s) {
    if (!s->pixels)
        return FALSE;
    cairo_surface_t *image =
        cairo_image_surface_create_for_data(s->pixels, CAIRO_FORMAT_ARGB32, s->w, s->h, s->w * 4);
    cairo_save(cr);
    cairo_scale(cr, 1. / gtk_widget_get_scale_factor(area), 1. / gtk_widget_get_scale_factor(area));
    cairo_set_source_surface(cr, image, 0, 0);
    cairo_paint(cr);
    cairo_restore(cr);
    cairo_surface_destroy(image);
    cairo_scale(cr, zoom(s), zoom(s));
    if (sml_controls)
        sml_controls(s->x.host, cr, s->w / s->z, s->h / s->z);
    return TRUE;
}
static void resize(GtkWidget *area, GtkAllocation *bounds, Surface *s) {
    int factor = gtk_widget_get_scale_factor(area);
    float z = forced_scale ? forced_scale : factor;
    int w = CLAMP(bounds->width * factor, 1, 16384), h = CLAMP(bounds->height * factor, 1, 16384);
    if (s->w == w && s->h == h && s->z == z)
        return;
    release_surface(s);
    s->w = w;
    s->h = h;
    s->z = z;
    send_event(&s->x, 2, 0, w * 16 / z, h * 16 / z);
}
static void rescale(GtkWidget *area, GParamSpec *prop, Surface *s) {
    GtkAllocation rect;
    gtk_widget_get_allocation(area, &rect);
    resize(area, &rect, s);
}
uint64_t sml_xid(uint64_t host) {
    Surface *s = surface(host);
    GdkWindow *w = s && s->x.win ? gtk_widget_get_window(s->x.win) : NULL;
    return w && GDK_IS_X11_WINDOW(w) ? gdk_x11_window_get_xid(w) : 0;
}
void sml_refresh(uint64_t host) {
    Surface *s = surface(host);
    if (s) {
        s->x.controls_dirty = true;
        present(s);
    }
}
uint64_t blood_ui_set_visible(uint64_t host, uint64_t visible) {
    Surface *s = surface(host);
    if (!s)
        return 0;
    s->visible = visible;
    if (s->x.win)
        gtk_widget_set_visible(s->x.win, visible);
    return 1;
}
uint64_t blood_ui_set_min_size(uint64_t host, float w, float h) {
    Surface *s = surface(host);
    if (!s)
        return 0;
    if (s->x.win)
        gtk_widget_set_size_request(s->x.area, w * zoom(s), h * zoom(s));
    return 1;
}
uint64_t blood_ui_set_cursor(uint64_t host, uint32_t kind) {
    static const char *names[] = {"default", "pointer", "text", "ew-resize", "ns-resize"};
    Surface *s = surface(host);
    if (!s || kind >= G_N_ELEMENTS(names))
        return 0;
    if (s->x.win && s->x.cursor != kind && gtk_widget_get_realized(s->x.area)) {
        GdkWindow *w = gtk_widget_get_window(s->x.area);
        GdkCursor *cursor = gdk_cursor_new_from_name(gdk_window_get_display(w), names[kind]);
        gdk_window_set_cursor(w, cursor);
        if (cursor)
            g_object_unref(cursor);
        s->x.cursor = kind;
    }
    return 1;
}
uint32_t sm_visible(uint64_t host) {
    Surface *s = surface(host);
    return s && s->visible;
}
void sm_front(uint64_t host) {
    Surface *s = surface(host);
    if (!s)
        return;
    active = host;
    blood_ui_set_visible(host, 1);
    if (s->x.win)
        gtk_window_present(GTK_WINDOW(s->x.win));
}
void sm_show_follow(uint64_t host) {
    Surface *s = surface(host);
    if (!s || !s->x.win) {
        fprintf(stderr, "follow: show without activation\n");
        return;
    }
    gtk_window_set_focus_on_map(GTK_WINDOW(s->x.win), FALSE);
    blood_ui_set_visible(host, 1);
}
void sm_frame(uint64_t host, float *out, size_t n) {
    Surface *s = surface(host);
    if (!s || !s->x.win || n < 4)
        return;
    int x, y;
    gtk_window_get_position(GTK_WINDOW(s->x.win), &x, &y);
    out[0] = x / zoom(s);
    out[1] = y / zoom(s);
    out[2] = s->w / s->z;
    out[3] = s->h / s->z;
}
static gboolean place_window(GtkWidget *widget, GdkFrameClock *clock, gpointer data) {
    Native *native = data;
    GdkRectangle saved = native->restore;
    GtkWindow *window = GTK_WINDOW(widget);
    GdkWindow *client = gtk_widget_get_window(widget);
    GdkMonitor *monitor = gdk_display_get_monitor_at_point(gtk_widget_get_display(widget), saved.x, saved.y);
    if (!monitor)
        return G_SOURCE_REMOVE;
    GdkRectangle area, frame;
    gdk_monitor_get_workarea(monitor, &area);
    gdk_window_get_frame_extents(client, &frame);
    // X11 can resize the client before GTK reallocates the drawing area.
    // On Wayland the client includes GTK's own title bar and borders.
    int content_w = GDK_IS_X11_WINDOW(client) ? gdk_window_get_width(client) : gtk_widget_get_allocated_width(native->area);
    int content_h = GDK_IS_X11_WINDOW(client) ? gdk_window_get_height(client) : gtk_widget_get_allocated_height(native->area);
    int width = MAX(1, area.width - MAX(0, frame.width - content_w));
    int height = MAX(1, area.height - MAX(0, frame.height - content_h));
    int min_w, min_h;
    gtk_widget_get_size_request(native->area, &min_w, &min_h);
    gtk_widget_set_size_request(native->area, MIN(min_w, width), MIN(min_h, height));
    int w = MIN(saved.width, width), h = MIN(saved.height, height);
    gtk_window_resize(window, w, h);
    gtk_window_move(window, CLAMP(saved.x, area.x, area.x + width - w),
                    CLAMP(saved.y, area.y, area.y + height - h));
    return G_SOURCE_REMOVE;
}
void sm_place(uint64_t host, const float *f, size_t n) {
    Surface *s = surface(host);
    if (!s || !s->x.win || n < 4)
        return;
    // The window manager adds the title bar after mapping the window.
    double z = zoom(s);
    s->x.restore = (GdkRectangle){f[0] * z, f[1] * z, f[2] * z, f[3] * z};
    gtk_widget_add_tick_callback(s->x.win, place_window, &s->x, NULL);
}
void sm_title(uint64_t host, const uint8_t *title, size_t n, const uint8_t *path, size_t len) {
    Surface *s = surface(host);
    if (!s || !s->x.win)
        return;
    g_autofree char *name = g_strdup_printf("%.*s · SimpleMD", (int)n, title);
    gtk_window_set_title(GTK_WINDOW(s->x.win), name);
}
static int keycode(KeySym k) {
    switch (k) {
    case XK_Left:
        return UI_KEY_LEFT;
    case XK_Right:
        return UI_KEY_RIGHT;
    case XK_Down:
        return UI_KEY_DOWN;
    case XK_Up:
        return UI_KEY_UP;
    case XK_Home:
        return 0xf729;
    case XK_End:
        return 0xf72b;
    case XK_Page_Up:
        return 0xf72c;
    case XK_Page_Down:
        return 0xf72d;
    case XK_Delete:
        return 0xf728;
    case XK_Escape:
        return 27;
    case XK_Tab:
    case XK_ISO_Left_Tab:
        return 9;
    case XK_Return:
    case XK_KP_Enter:
        return 13;
    case XK_BackSpace:
        return 127;
    default:
        return k >= XK_F1 && k <= XK_F12 ? 0xf704 + (k - XK_F1) : k < 128 ? k : 0;
    }
}
static unsigned mods(unsigned state) {
    return (state & ControlMask ? 1 : 0) | (state & ShiftMask ? 2 : 0) | (state & Mod1Mask ? 4 : 0);
}

#define NO_RANGE INT64_MAX
static uint64_t request(Editor *e, unsigned op, uint64_t at, uint64_t len, float *rect) {
    if (!e || !e->box)
        return NO_RANGE;
    return e->callback(e->box, op, at, len, 0, 0, 0, NULL, 0, NULL, 0, rect, rect ? 4 : 0);
}
#include "access.inc"
static void type_text(Native *x, const char *text) {
    if (sml_input && sml_input(x->host, 7, 0, 0, 0, 0, text, strlen(text)))
        return;
    for (const char *p = text; *p; p = g_utf8_next_char(p))
        send_event(x, 8, 0, 0, g_utf8_get_char(p));
}
static bool in_field(Native *x) {
    return x->picking || (sml_field && sml_field(x->host));
}
static void compose(Native *x, int op, const char *text, int cursor) {
    Editor *e = editor(x->host);
    if (in_field(x) || !e || !e->box) {
        if (op == 1)
            type_text(x, text);
        return;
    }
    size_t units = 0, sel = 0;
    for (const char *p = text; *p; p = g_utf8_next_char(p)) {
        units += g_utf8_get_char(p) > 0xffff ? 2 : 1;
        if (cursor-- > 0)
            sel = units;
    }
    e->callback(e->box, op, NO_RANGE, 0, sel, 0, units, text, strlen(text), NULL, 0, NULL, 0);
    sm_wake();
}
static gboolean surrounding(GtkIMContext *im, Native *x) {
    Editor *e = editor(x->host);
    if (!e || !e->box || in_field(x))
        return FALSE;
    uint64_t cursor = request(e, 6, 0, 0, NULL);
    if (cursor > e->text->len)
        return FALSE;
    if (!e->text->len) {
        gtk_im_context_set_surrounding(im, "", 0, 0);
        return TRUE;
    }
    unsigned lo = cursor > 512 ? cursor - 512 : 0, hi = MIN(e->text->len, cursor + 512);
    if (!blood_ui_editor_boundary(x->host, lo))
        lo--;
    if (!blood_ui_editor_boundary(x->host, hi))
        hi++;
    gunichar2 *text = (gunichar2 *)e->text->data;
    g_autofree char *before = g_utf16_to_utf8(text + lo, cursor - lo, NULL, NULL, NULL);
    g_autofree char *range = g_utf16_to_utf8(text + lo, hi - lo, NULL, NULL, NULL);
    if (!before || !range)
        return FALSE;
    gtk_im_context_set_surrounding(im, range, -1, strlen(before));
    return TRUE;
}
static void preedit(GtkIMContext *im, Native *x) {
    g_autofree char *text = NULL;
    int cursor = 0;
    gtk_im_context_get_preedit_string(im, &text, NULL, &cursor);
    if (*text || x->marked)
        compose(x, 2, text, cursor);
    x->marked = !!*text;
    if (x->marked)
        x->composing = true;
}
static void commit_text(GtkIMContext *im, const char *text, Native *x) {
    if (x->composing || g_utf8_strlen(text, -1) > 1)
        compose(x, 1, text, 0);
    else
        type_text(x, text);
    x->marked = x->composing = false;
}
static gboolean keyboard(GtkWidget *widget, GdkEventKey *event, Surface *s) {
    if (hold((GdkEvent *)event))
        return TRUE;
    Native *x = &s->x;
    int m = mods(event->state);
    guint key = event->keyval;
    if (m & 1)
        gdk_keymap_translate_keyboard_state(gdk_keymap_get_for_display(gtk_widget_get_display(widget)),
                                            event->hardware_keycode, 0, event->group, &key, NULL, NULL, NULL);
    int code = keycode(key);
    if (!(m & 1) && gtk_im_context_filter_keypress(x->im, event))
        return TRUE;
    if (event->type == GDK_KEY_RELEASE)
        return TRUE;
    if (sml_input && sml_input(x->host, 7, m, 0, 0, code, event->string, event->length))
        return TRUE;
    if (code == 9 && (m & 1))
        m = (m & 2) | 8;
    if ((m & 1) && editor(x->host) && editor(x->host)->box) {
        if (code == UI_KEY_HOME)
            code = UI_KEY_UP;
        if (code == UI_KEY_END)
            code = UI_KEY_DOWN;
    }
    if (code)
        send_event(x, 7, m, code, 0);
    return TRUE;
}
void sm_picker(uint64_t host, uint32_t open) {
    Surface *s = surface(host);
    if (!s || !s->x.win || !!open == s->x.picking)
        return;
    gtk_im_context_reset(s->x.im);
    s->x.picking = open;
    gtk_widget_grab_focus(open ? s->x.field : s->x.area);
}
static gboolean focus(GtkWidget *win, GdkEventFocus *ev, Surface *s) {
    Native *x = &s->x;
    x->controls_dirty = true;
    if (ev->in) {
        active = x->host;
        gtk_im_context_focus_in(x->im);
    } else {
        gtk_im_context_reset(x->im);
        gtk_im_context_focus_out(x->im);
    }
    send_event(x, ev->in ? 13 : 12, 0, 0, 0);
    return FALSE;
}
static gboolean pointer(GtkWidget *area, GdkEvent *event, Surface *s) {
    double px, py;
    GdkModifierType state;
    if (!gdk_event_get_coords(event, &px, &py) || !gdk_event_get_state(event, &state))
        return FALSE;
    if (hold(event))
        return TRUE;
    Native *x = &s->x;
    int a = px / zoom(s), b = py / zoom(s), m = mods(state);
    unsigned button = 0;
    int kind = event->type == GDK_MOTION_NOTIFY ? 3 : event->type == GDK_BUTTON_RELEASE ? 5 : 4;
    if (event->type == GDK_SCROLL) {
        double dx = 0, dy = 0;
        if (!gdk_event_get_scroll_deltas(event, &dx, &dy)) {
            GdkScrollDirection direction = event->scroll.direction;
            dx = (direction == GDK_SCROLL_RIGHT) - (direction == GDK_SCROLL_LEFT);
            dy = (direction == GDK_SCROLL_DOWN) - (direction == GDK_SCROLL_UP);
        }
        button = dy < 0 ? 4 : dy > 0 ? 5 : dx < 0 ? 6 : 7;
        if (sml_input && sml_input(x->host, 4, m, a, b, button, NULL, 0))
            return TRUE;
        if (m & 2) {
            dx = dy;
            dy = 0;
        }
        send_event(x, 3, m, a * 16, b * 16);
        send_event(x, 6, m, -dx * 88 * 16, -dy * 88 * 16);
        return TRUE;
    }
    if (kind != 3)
        gdk_event_get_button(event, &button);
    if (kind == 4 && event->type != GDK_BUTTON_PRESS)
        return TRUE;
    if (kind == 4)
        active = x->host;
    if (sml_input && sml_input(x->host, kind, m, a, b, button, NULL, 0))
        return TRUE;
    if (kind == 4) {
        const guint32 now = event->button.time;
        x->clicks =
            button == x->button && now - x->last < 400 && abs(a - x->last_x) < 5 && abs(b - x->last_y) < 5
                ? MIN(3, x->clicks + 1)
                : 1;
        x->last = now;
        x->button = button;
        x->last_x = a;
        x->last_y = b;
        m |= x->clicks << 18;
    }
    m |= (button == 3 ? 1 : button == 2 ? 2 : 0) << 16;
    send_event(x, kind, m, a * 16, b * 16);
    return TRUE;
}
static gboolean close_request(GtkWidget *widget, GdkEvent *ev, Surface *s) {
    if (sml_close_request)
        sml_close_request(s->x.host);
    return TRUE;
}
static void drop(GtkWidget *widget, GdkDragContext *ctx, int x, int y, GtkSelectionData *data, unsigned info,
                 unsigned time, Surface *s) {
    g_auto(GStrv) uris = gtk_selection_data_get_uris(data);
    bool accepted = false;
    for (int i = 0; sml_drop && uris && uris[i] && i < 128; i++) {
        if (!g_str_has_prefix(uris[i], "file:///"))
            continue;
        g_autofree char *path = g_filename_from_uri(uris[i], NULL, NULL);
        struct stat st;
        if (!path || strlen(path) > 8192 || !g_utf8_validate(path, -1, NULL) || stat(path, &st))
            continue;
        int tag = S_ISDIR(st.st_mode) ? 1 : 0;
        if (!tag && !S_ISREG(st.st_mode))
            continue;
        if (editor(s->x.host) &&
            g_regex_match_simple("\\.(png|jpe?g|gif|webp|svg|avif|heic|tiff)$", path, G_REGEX_CASELESS, 0))
            tag = 2;
        sml_drop(s->x.host, path, tag, x / zoom(s), y / zoom(s));
        accepted = true;
    }
    gtk_drag_finish(ctx, accepted, FALSE, time);
}
extern const char *sml_tip(uint64_t,int,int) __attribute__((weak));
static gboolean toolbar_tip(GtkWidget *widget,int x,int y,gboolean keyboard,GtkTooltip *tip,Surface *s) {
    if (keyboard || !sml_tip) return FALSE;
    const char *label=sml_tip(s->x.host,x/zoom(s),y/zoom(s));
    if (label) gtk_tooltip_set_text(tip,label);
    return label!=NULL;
}
static void create_window(Surface *s) {
    Native *x = &s->x;
    x->win = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title(GTK_WINDOW(x->win), "SimpleMD");
    GtkWidget *overlay = gtk_overlay_new();
    gtk_container_add(GTK_CONTAINER(x->win), overlay);
    x->area = note_area_new(x->host);
    gtk_widget_set_can_focus(x->area, TRUE);
    if (sml_tip) {
        gtk_widget_set_has_tooltip(x->area,TRUE);
        g_signal_connect(x->area,"query-tooltip",G_CALLBACK(toolbar_tip),s);
    }
    gtk_container_add(GTK_CONTAINER(overlay), x->area);
    // The command list is painted by Blood. Give it a separate focus
    // owner so selection and IM events cannot reach the editor behind it.
    x->field = gtk_drawing_area_new();
    gtk_widget_set_can_focus(x->field, TRUE);
    gtk_widget_set_halign(x->field, GTK_ALIGN_START);
    gtk_widget_set_valign(x->field, GTK_ALIGN_START);
    gtk_overlay_add_overlay(GTK_OVERLAY(overlay), x->field);
    gtk_overlay_set_overlay_pass_through(GTK_OVERLAY(overlay), x->field, TRUE);
    gtk_widget_show_all(overlay);
    gtk_window_set_default_size(GTK_WINDOW(x->win), s->w / gtk_widget_get_scale_factor(x->area),
                                s->h / gtk_widget_get_scale_factor(x->area));
    x->im = gtk_im_multicontext_new();
    g_signal_connect(x->im, "retrieve-surrounding", G_CALLBACK(surrounding), x);
    g_signal_connect(x->im, "commit", G_CALLBACK(commit_text), x);
    g_signal_connect(x->im, "preedit-changed", G_CALLBACK(preedit), x);
    g_signal_connect(x->area, "draw", G_CALLBACK(draw), s);
    g_signal_connect(x->area, "size-allocate", G_CALLBACK(resize), s);
    g_signal_connect(x->area, "notify::scale-factor", G_CALLBACK(rescale), s);
    g_signal_connect(x->win, "key-press-event", G_CALLBACK(keyboard), s);
    g_signal_connect(x->win, "key-release-event", G_CALLBACK(keyboard), s);
    g_signal_connect(x->win, "focus-in-event", G_CALLBACK(focus), s);
    g_signal_connect(x->win, "focus-out-event", G_CALLBACK(focus), s);
    g_signal_connect(x->win, "delete-event", G_CALLBACK(close_request), s);
    gtk_widget_add_events(x->area, GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK | GDK_POINTER_MOTION_MASK |
                                       GDK_SCROLL_MASK | GDK_SMOOTH_SCROLL_MASK);
    for (const char **p = (const char *[]){"button-press-event", "button-release-event",
                                           "motion-notify-event", "scroll-event", NULL};
         *p; p++)
        g_signal_connect(x->area, *p, G_CALLBACK(pointer), s);
    gtk_drag_dest_set(x->area, GTK_DEST_DEFAULT_ALL, NULL, 0, GDK_ACTION_COPY);
    gtk_drag_dest_add_uri_targets(x->area);
    g_signal_connect(x->area, "drag-data-received", G_CALLBACK(drop), s);
    gtk_widget_realize(x->win);
    gtk_widget_realize(x->area);
    if (gdk_display_get_default_seat(gtk_widget_get_display(x->area)))
        gtk_im_context_set_client_window(x->im, gtk_widget_get_window(x->area));
    gtk_widget_grab_focus(x->area);
    if (s->visible)
        gtk_widget_show(x->win);
}
static gboolean tick(void *unused) {
    return G_SOURCE_REMOVE;
}
uint64_t blood_ui_poll_live(uint64_t host, uint64_t wait, HostEvent *out, uint64_t cap,
                            UiLiveEventFn callback, uint64_t ctx) {
    Surface *s = surface(host);
    if (!s || !s->x.win)
        return 0;
    Native *x = &s->x;
    Editor *e = editor(host);
    AtkObject *obj = gtk_widget_get_accessible(x->area);
    AtkRole role = e && e->box ? ATK_ROLE_TEXT : ATK_ROLE_DOCUMENT_TEXT;
    if (atk_object_get_role(obj) != role) {
        atk_object_set_role(obj, role);
        atk_object_set_name(obj, role == ATK_ROLE_TEXT ? "Editor" : "Markdown");
    }
    NoteAccessible *note = (NoteAccessible *)obj;
    if (note->controls && (x->controls_dirty || note->menu_open)) read_controls(note, x);
    if (e && e->box && !x->picking) {
        if (e->notify && g_getenv("DBUS_SESSION_BUS_ADDRESS")) {
            if (e->notify & 1)
                g_signal_emit_by_name(obj, "visible-data-changed");
            if (e->notify & 2) {
                g_signal_emit_by_name(obj, "text-selection-changed");
                g_signal_emit_by_name(obj, "text-caret-moved", caret(ATK_TEXT(obj)));
            }
            e->notify = 0;
        }
        float rect[4] = {0};
        uint64_t at = request(e, 6, 0, 0, NULL);
        if (request(e, 12, at, 0, rect) != NO_RANGE) {
            GdkRectangle bounds = {rect[0] * zoom(s), rect[1] * zoom(s), MAX(1, rect[2] * zoom(s)),
                                   MAX(1, rect[3] * zoom(s))};
            gtk_im_context_set_cursor_location(x->im, &bounds);
        }
    }
    GQueue *queue = &x->events;
    // Blood checks each window once a round and then runs letters before commands.
    // Hand out nothing more, in any window, until it has answered what it has.
    if (answering == host)
        answering = 0;
    if (!answering) {
        bool busy = queue->length || atomic_exchange(&awake, 0);
        if (wait && !busy) {
            GSource *timer = g_timeout_source_new(MIN(wait, INT_MAX));
            g_source_set_callback(timer, tick, NULL, NULL);
            g_source_attach(timer, NULL);
            g_main_context_iteration(NULL, TRUE);
            g_source_destroy(timer);
            g_source_unref(timer);
            busy = queue->length || atomic_exchange(&awake, 0);
        }
        for (int i = 0; i < 64 && !busy && g_main_context_iteration(NULL, FALSE); i++)
            busy = queue->length || atomic_exchange(&awake, 0);
        if (busy)
            answering = host;
    }

    unsigned n = 0;
    while (n < cap && queue->length) {
        HostEvent *event = g_queue_pop_head(queue);
        out[n++] = *event;
        g_free(event);
    }
    if (queue->length)
        sm_wake();
    return n;
}
