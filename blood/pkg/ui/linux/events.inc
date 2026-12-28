#include <X11/Xatom.h>
extern int sml_control_rows(uint64_t, int) __attribute__((weak));
extern void sml_controls(uint64_t, cairo_t *, int, int) __attribute__((weak));
extern int sml_input(uint64_t, int, int, int, int, int, const char *, int) __attribute__((weak));
extern void sml_close_request(uint64_t) __attribute__((weak));
static void present(Surface *s) {
    Native *x = &s->x;
    if (!s->visible || !s->pixels || !x->win) return;
    int screen = DefaultScreen(display);
    GC gc = DefaultGC(display, screen);
    // The controls and page share one CPU buffer and reach the server in
    // one request. Keep the clean page for dismissing transient menus.
    int rows = sml_control_rows ? sml_control_rows(x->host, s->h / s->z) * s->z : s->h;
    size_t bytes = (size_t)s->w * rows * 4;
    uint8_t *base = g_memdup2(s->pixels, bytes);
    cairo_surface_t *layer =
        cairo_image_surface_create_for_data(s->pixels, CAIRO_FORMAT_ARGB32, s->w, s->h, s->w * 4);
    cairo_t *cr = cairo_create(layer);
    cairo_scale(cr, s->z, s->z);
    if (sml_controls) sml_controls(x->host, cr, s->w / s->z, s->h / s->z);
    cairo_destroy(cr);
    cairo_surface_destroy(layer);
    if (x->shared)
        XShmPutImage(display, x->win, gc, x->image, 0, 0, 0, 0, s->w, s->h, False);
    else
        XPutImage(display, x->win, gc, x->image, 0, 0, 0, 0, s->w, s->h);
    // The server must have consumed the shared memory before the next paint.
    XSync(display, False);
    if (bytes) memcpy(s->pixels, base, bytes);
    g_free(base);
    XFlush(display);
    x->refresh = false;
}
uint64_t sml_xid(uint64_t host) {
    Surface *s = surface(host);
    return s ? s->x.win : 0;
}
void sml_refresh(uint64_t host) {
    Surface *s = surface(host);
    if (s && s->x.win) {
        s->x.refresh = true;
        sm_wake();
    }
}
uint64_t blood_ui_set_visible(uint64_t host, uint64_t visible) {
    Surface *s = surface(host);
    if (!s) return 0;
    s->visible = visible;
    if (s->x.win) {
        if (visible)
            XMapRaised(display, s->x.win);
        else
            XUnmapWindow(display, s->x.win);
        XFlush(display);
    }
    return 1;
}
uint64_t blood_ui_set_min_size(uint64_t host, float w, float h) {
    Surface *s = surface(host);
    if (!s) return 0;
    XSizeHints hints = {.flags = PMinSize, .min_width = w * s->z, .min_height = h * s->z};
    if (s->x.win) XSetWMNormalHints(display, s->x.win, &hints);
    return 1;
}
uint64_t blood_ui_set_cursor(uint64_t host, uint32_t kind) {
    Surface *s = surface(host);
    if (!s || kind >= G_N_ELEMENTS(cursors)) return 0;
    if (s->x.win && s->x.cursor != kind) {
        XDefineCursor(display, s->x.win, cursors[kind]);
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
    if (!s) return;
    active = host;
    blood_ui_set_visible(host, 1);
    if (s->x.win) XSetInputFocus(display, s->x.win, RevertToParent, CurrentTime);
}
void sm_show_follow(uint64_t host) {
    Surface *s=surface(host);
    if (!s || !s->x.win) {fprintf(stderr,"follow: show without activation\n");return;}
    blood_ui_set_visible(host,1);
}
void sm_frame(uint64_t host, float *out, size_t n) {
    Surface *s = surface(host);
    if (s && s->x.win && n >= 4) {
        int x, y;
        Window child;
        XTranslateCoordinates(display, s->x.win, DefaultRootWindow(display), 0, 0, &x, &y, &child);
        out[0] = x / s->z;
        out[1] = y / s->z;
        out[2] = s->w / s->z;
        out[3] = s->h / s->z;
    }
}
void sm_place(uint64_t host, const float *f, size_t n) {
    Surface *s = surface(host);
    if (s && s->x.win && n >= 4) XMoveWindow(display, s->x.win, f[0] * s->z, f[1] * s->z);
}
void sm_title(uint64_t host, const uint8_t *title, size_t n, const uint8_t *path, size_t len) {
    Surface *s = surface(host);
    if (!s || !s->x.win) return;
    g_autofree char *name = g_strdup_printf("%.*s · SimpleMD Blood", (int)n, title);
    XStoreName(display, s->x.win, name);
    XChangeProperty(display, s->x.win, XInternAtom(display, "_NET_WM_NAME", False), utf8, 8, PropModeReplace,
                    (uint8_t *)name, strlen(name));
}
#include "clipboard.inc"
static void send_event(Native *x, int kind, int mods, int a, int b) {
    HostEvent *e = g_new(HostEvent, 1);
    *e = (HostEvent){kind, mods, a, b, blood_ui_now_ns()};
    g_queue_push_tail(&x->events, e);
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
static void keypress(Native *x, XKeyEvent *e) {
    KeySym key = 0;
    Status status = 0;
    char local[128], *text = local;
    int n = x->input ? Xutf8LookupString(x->input, e, local, sizeof local, &key, &status)
                     : XLookupString(e, local, sizeof local, &key, NULL);
    if (status == XBufferOverflow && n > 0 && n < 1048576) {
        text = g_malloc(n + 1);
        n = Xutf8LookupString(x->input, e, text, n, &key, &status);
    }
    if (status == XBufferOverflow || n < 0 || !g_utf8_validate(text, n, NULL)) n = 0;
    int code = keycode(key), m = mods(e->state);
    if (m & 1) code = keycode(XLookupKeysym(e, 0));
    if (!(m & 1) && n && (uint8_t)*text >= 32 && *text != 127) code = 0;
    if ((code || n) && (!sml_input || !sml_input(x->host, 7, m, 0, 0, code, text, n))) {
        if (code == 9 && (m & 1)) m = (m & 2) | 8;
        // The editor uses modified Up/Down for the document boundaries.
        if ((m & 1) && editor(x->host) && editor(x->host)->box) {
            if (code == UI_KEY_HOME) code = UI_KEY_UP;
            if (code == UI_KEY_END) code = UI_KEY_DOWN;
        }
        if (code)
            send_event(x, 7, m, code, 0);
        else if (!(m & 1))
            for (char *p = text; p < text + n; p = g_utf8_next_char(p)) send_event(x, 8, m, 0, g_utf8_get_char(p));
    }
    if (text != local) g_free(text);
}
static void dispatch(XEvent *e) {
    if (XFilterEvent(e, None)) return;
    Surface *s = NULL;
    for (unsigned i = 1; i <= UI_MAX_WINDOWS; i++)
        if (surfaces[i] && surfaces[i]->x.win == e->xany.window) {
            s = surfaces[i];
            break;
        }
    if (!s) return;
    Native *x = &s->x;
    switch (e->type) {
    case ClientMessage:
        if (sml_close_request && e->xclient.message_type == protocols && (Atom)e->xclient.data.l[0] == wm_close)
            sml_close_request(x->host);
        break;
    case ConfigureNotify:
        if (e->xconfigure.width != s->w || e->xconfigure.height != s->h) {
            release_surface(s);
            s->w = CLAMP(e->xconfigure.width, 1, 16384);
            s->h = CLAMP(e->xconfigure.height, 1, 16384);
            send_event(x, 2, 0, s->w * 16 / s->z, s->h * 16 / s->z);
        }
        break;
    case Expose:
        x->refresh = true;
        break;
    case FocusIn:
        active = x->host;
        if (x->input) XSetICFocus(x->input);
        send_event(x, 13, 0, 0, 0);
        break;
    case FocusOut:
        if (x->input) XUnsetICFocus(x->input);
        send_event(x, 12, 0, 0, 0);
        break;
    case KeyPress:
        keypress(x, &e->xkey);
        break;
    case MotionNotify:
    case ButtonPress:
    case ButtonRelease: {
        int kind = e->type == MotionNotify ? 3 : e->type == ButtonPress ? 4 : 5;
        int a = e->xbutton.x / s->z, b = e->xbutton.y / s->z;
        unsigned m = mods(e->xbutton.state), button = kind == 3 ? 0 : e->xbutton.button;
        if (kind == 4) active = x->host;
        if (sml_input && sml_input(x->host, kind, m, a, b, button, NULL, 0)) break;
        if (button >= 4) {
            if (kind == 4) {
                int dy = button == 4 ? 88 : button == 5 ? -88 : 0;
                int dx = button == 6 ? 88 : button == 7 ? -88 : 0;
                if (m & 2) {
                    dx = dy;
                    dy = 0;
                }
                send_event(x, 3, m, a * 16, b * 16);
                send_event(x, 6, m, dx * 16, dy * 16);
            }
            break;
        }
        if (kind == 4) {
            x->clicks = button == x->button && e->xbutton.time - x->last < 400 && abs(a - x->last_x) < 5 &&
                                abs(b - x->last_y) < 5
                            ? MIN(3, x->clicks + 1)
                            : 1;
            x->last = e->xbutton.time;
            x->button = button;
            x->last_x = a;
            x->last_y = b;
            m |= x->clicks << 18;
        }
        m |= (button == 3 ? 1 : button == 2 ? 2 : 0) << 16;
        send_event(x, kind, m, a * 16, b * 16);
        break;
    }
    }
}
uint64_t blood_ui_poll_live(uint64_t host, uint64_t wait, HostEvent *out, uint64_t cap, UiLiveEventFn callback,
                            uint64_t ctx) {
    Surface *s = surface(host);
    if (!s || !s->x.win) return 0;
    if (s->x.refresh) present(s);
    for (int i=0;i<32 && g_main_context_iteration(NULL,FALSE);i++) {}
    if (gdk_display_get_default()) wait=MIN(wait,16);
    GQueue *queue = &s->x.events;
    if (g_queue_is_empty(queue) && !XPending(display) && wait) {
        struct pollfd fds[] = {{ConnectionNumber(display), POLLIN, 0}, {bell, POLLIN, 0}};
        if (poll(fds, 2, MIN(wait, INT_MAX)) > 0 && fds[1].revents & POLLIN) {
            uint64_t n;
            ssize_t r = read(bell, &n, sizeof n);
            (void)r;
        }
    }
    // Give Blood a turn between commands so e.g. Ctrl+F owns the next key.
    for (int i = 0; i < 128 && XPending(display); i++) {
        XEvent e;
        XNextEvent(display, &e);
        dispatch(&e);
        if (e.type == KeyPress || e.type == ButtonPress || e.type == ButtonRelease || e.type == ClientMessage)
            break;
    }
    if (s->x.refresh) present(s);
    unsigned n = 0;
    while (n < cap && queue->length) {
        HostEvent *event = g_queue_pop_head(queue);
        out[n++] = *event;
        g_free(event);
    }
    return n;
}
