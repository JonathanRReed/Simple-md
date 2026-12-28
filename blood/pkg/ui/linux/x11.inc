// One connection, one event queue per Blood window. Workers wake poll
// through eventfd and never call Xlib.
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <X11/cursorfont.h>
#include <X11/extensions/XShm.h>
#include <sys/shm.h>
#include <sys/eventfd.h>
#include <poll.h>
#include <locale.h>
#include <errno.h>

typedef struct {
    Window win;
    XIC input;
    XImage *image;
    XShmSegmentInfo shm;
    bool shared, refresh;
    unsigned cursor, clicks, button;
    int last_x, last_y;
    Time last;
    GQueue events;
    uint64_t host;
} Native;
static Display *display;
static XIM xim;
static Window owner;
static Atom protocols, wm_close, clipboard, targets, utf8, result;
#include <stdatomic.h>
static _Atomic int bell = -1;
static Cursor cursors[5];

static void init_display(void) {
    if (display) return;
    setlocale(LC_CTYPE, "");
    display = XOpenDisplay(NULL);
    if (!display) {
        fputs("No X11 display available. Set DISPLAY or use --headless-render.\n", stderr);
        exit(1);
    }
    XSetLocaleModifiers("");
    xim = XOpenIM(display, NULL, NULL, NULL);
    protocols = XInternAtom(display, "WM_PROTOCOLS", False);
    wm_close = XInternAtom(display, "WM_DELETE_WINDOW", False);
    clipboard = XInternAtom(display, "CLIPBOARD", False);
    targets = XInternAtom(display, "TARGETS", False);
    utf8 = XInternAtom(display, "UTF8_STRING", False);
    result = XInternAtom(display, "SIMPLEMD_TEXT", False);
    owner = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, 1, 1, 0, 0, 0);
    bell = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);
    unsigned icons[] = {XC_left_ptr, XC_hand2, XC_xterm, XC_sb_h_double_arrow, XC_sb_v_double_arrow};
    for (unsigned i = 0; i < G_N_ELEMENTS(icons); i++) cursors[i] = XCreateFontCursor(display, icons[i]);
}
void sm_wake(void) {
    uint64_t one = 1;
    if (bell >= 0) {
        ssize_t n = write(bell, &one, sizeof one);
        (void)n;
    }
}
static int scale(void) {
    const char *setting = getenv("SIMPLEMD_BLOOD_SCALE");
    if (!setting) setting = getenv("GDK_SCALE");
    if (setting) return atoi(setting) >= 2 ? 2 : 1;
    const char *resources = XResourceManagerString(display);
    const char *dpi = resources ? strstr(resources, "Xft.dpi:") : NULL;
    return dpi && atoi(dpi + 8) >= 144 ? 2 : 1;
}
static int shm_error;
static int attach_failed(Display *d, XErrorEvent *e) {
    shm_error = 1;
    return 0;
}
static void release_image(Native *x) {
    if (!x->image) return;
    if (x->shared) {
        XShmDetach(display, &x->shm);
        XSync(display, False);
        shmdt(x->shm.shmaddr);
        x->image->data = NULL;
    }
    XDestroyImage(x->image);
    x->image = NULL;
    x->shared = false;
}
static uint8_t *allocate(Native *x, int w, int h) {
    if (!x->win) return g_try_malloc0(4ULL * w * h);
    int screen = DefaultScreen(display);
    Visual *v = DefaultVisual(display, screen);
    int depth = DefaultDepth(display, screen);
    if (XShmQueryExtension(display)) {
        x->image = XShmCreateImage(display, v, depth, ZPixmap, NULL, &x->shm, w, h);
        if (x->image && x->image->bytes_per_line == 4 * w) {
            x->shm.shmid = shmget(IPC_PRIVATE, 4ULL * w * h, IPC_CREAT | 0600);
            if (x->shm.shmid >= 0) {
                x->shm.shmaddr = shmat(x->shm.shmid, NULL, 0);
                if (x->shm.shmaddr != (char *)-1) {
                    x->image->data = x->shm.shmaddr;
                    x->shm.readOnly = True;
                    XSync(display, False);
                    shm_error = 0;
                    XErrorHandler old = XSetErrorHandler(attach_failed);
                    int ok = XShmAttach(display, &x->shm);
                    XSync(display, False);
                    XSetErrorHandler(old);
                    x->shared = ok && !shm_error;
                    if (!x->shared) shmdt(x->shm.shmaddr);
                }
                shmctl(x->shm.shmid, IPC_RMID, NULL);
                if (x->shared) return (uint8_t *)x->image->data;
            }
        }
        if (x->image) {
            x->image->data = NULL;
            XDestroyImage(x->image);
        }
    }
    // Remote X servers can decline the shared segment.
    x->image = XCreateImage(display, v, depth, ZPixmap, 0, NULL, w, h, 32, 4 * w);
    if (!x->image || x->image->bits_per_pixel != 32) return NULL;
    x->image->data = g_try_malloc0(4ULL * w * h);
    return (uint8_t *)x->image->data;
}
static void create_window(Native *x, int w, int h, uint64_t host) {
    x->host = host;
    x->win = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, w, h, 0, 0, 0xf9f7f3);
    XStoreName(display, x->win, "SimpleMD Blood");
    XClassHint app = {"simplemd-blood", "SimpleMD Blood"};
    XSetClassHint(display, x->win, &app);
    XSetWMProtocols(display, x->win, &wm_close, 1);
    long mask = ExposureMask | KeyPressMask | ButtonPressMask | ButtonReleaseMask | PointerMotionMask |
                StructureNotifyMask | FocusChangeMask;
    if (xim)
        x->input = XCreateIC(xim, XNInputStyle, XIMPreeditNothing | XIMStatusNothing, XNClientWindow, x->win,
                             XNFocusWindow, x->win, NULL);
    long extra = 0;
    if (x->input) XGetICValues(x->input, XNFilterEvents, &extra, NULL);
    XSelectInput(display, x->win, mask | extra);
}
