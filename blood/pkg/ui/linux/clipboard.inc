// A separate selection owner keeps a copy alive when its tab closes.
static GBytes *copied, *received, *article;
static Atom html;
static void selection(XSelectionRequestEvent *q) {
    XEvent reply = {0};
    reply.xselection = (XSelectionEvent){.type = SelectionNotify,
                                         .display = display,
                                         .requestor = q->requestor,
                                         .selection = q->selection,
                                         .target = q->target,
                                         .time = q->time,
                                         .property = None};
    Atom property = q->property ? q->property : q->target;
    if (copied && q->selection == clipboard) {
        if (q->target == targets) {
            Atom kinds[] = {targets, utf8, XA_STRING, html};
            XChangeProperty(display, q->requestor, property, XA_ATOM, 32, PropModeReplace, (uint8_t *)kinds, article ? 4 : 3);
            reply.xselection.property = property;
        } else if (q->target == utf8 || q->target == XA_STRING || (article && q->target == html)) {
            size_t len;
            const uint8_t *data = g_bytes_get_data(q->target == html ? article : copied, &len);
            XChangeProperty(display, q->requestor, property, q->target, 8, PropModeReplace, data, len);
            reply.xselection.property = property;
        }
    }
    XSendEvent(display, q->requestor, False, 0, &reply);
    XFlush(display);
}
static size_t selection_limit(void) {
    long limit = XExtendedMaxRequestSize(display);
    return 4ULL * ((limit ? limit : XMaxRequestSize(display)) - 32);
}
uint64_t blood_ui_clipboard_write(uint64_t host, const uint8_t *text, uint64_t n) {
    if (!display || n > selection_limit()) return 0;
    XSetSelectionOwner(display, clipboard, owner, CurrentTime);
    if (XGetSelectionOwner(display, clipboard) != owner) return 0;
    g_clear_pointer(&article, g_bytes_unref);
    g_clear_pointer(&copied, g_bytes_unref);
    copied = g_bytes_new(text, n);
    return 1;
}
uint32_t sm_rich(const uint8_t *text, size_t n, const uint8_t *markup, size_t size, uint32_t testing) {
    if (testing || !blood_ui_clipboard_write(active, text, n)) return 0;
    if (!html) html = XInternAtom(display, "text/html", False);
    if (size <= selection_limit()) article = g_bytes_new(markup, size);
    return 1;
}
static GBytes *read_selection(void) {
    Window source = XGetSelectionOwner(display, clipboard);
    if (!source) return NULL;
    if (source == owner) return copied ? g_bytes_ref(copied) : NULL;
    XDeleteProperty(display, owner, result);
    XConvertSelection(display, clipboard, utf8, result, owner, CurrentTime);
    XFlush(display);
    XEvent e;
    gint64 end = g_get_monotonic_time() + 500000;
    while (!XCheckTypedWindowEvent(display, owner, SelectionNotify, &e)) {
        int left = (end - g_get_monotonic_time()) / 1000;
        struct pollfd p = {ConnectionNumber(display), POLLIN, 0};
        if (left <= 0 || poll(&p, 1, left) <= 0) return NULL;
    }
    if (e.xselection.property != result) return NULL;
    unsigned char *data = NULL;
    unsigned long len, after;
    int fmt;
    Atom type;
    GBytes *bytes = NULL;
    if (XGetWindowProperty(display, owner, result, 0, 4 * 1024 * 1024, True, AnyPropertyType, &type, &fmt, &len,
                           &after, &data) == Success &&
        fmt == 8 && !after && type == utf8 && data && g_utf8_validate((char *)data, len, NULL))
        bytes = g_bytes_new(data, len);
    if (data) XFree(data);
    return bytes;
}
uint64_t blood_ui_clipboard_read(uint64_t host, uint8_t *out, uint64_t cap) {
    if (!display) return 0;
    if (!cap || !received) {
        g_clear_pointer(&received, g_bytes_unref);
        received = read_selection();
    }
    if (!received) return 0;
    size_t n;
    const void *data = g_bytes_get_data(received, &n);
    if (!cap) return n;
    if (cap >= n && n) memcpy(out, data, n);
    g_clear_pointer(&received, g_bytes_unref);
    return cap >= n ? n : 0;
}
