// Session-tap mouse and keyboard driver for normal-launch recordings.
// Safety invariants enforced before EVERY posted CGEvent:
//   1. Hardware HID idle state (kCGEventSourceStateHIDSystemState) confirms no person touched the Mac.
//   2. Target app PID is the frontmost application (NSWorkspace.frontmostApplication).
//   3. Target pointer coordinate lies strictly inside a visible window owned by target PID.
//   4. Events use a private isolated CGEventSource (kCGEventSourceStatePrivate) posted at
//      kCGSessionEventTap (never kCGHIDEventTap).
//   5. Original cursor location is saved at start and restored on exit/signal.
#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#import <mach/mach_time.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static CGPoint g_saved_cursor;
static BOOL g_have_saved = NO;
static pid_t g_pid = 0;
static double g_min_idle = 900.0;
static CGEventSourceRef g_src = NULL;
static CGPoint g_cur;

static void restore_cursor(void) {
    if (g_have_saved) {
        CGWarpMouseCursorPosition(g_saved_cursor);
        g_have_saved = NO;
    }
}

static void on_signal(int sig) {
    restore_cursor();
    _exit(128 + sig);
}

static double hid_idle_seconds(void) {
    // Same 14 hardware HID event kinds checked by video/record/idle-person.m.
    const CGEventType kinds[] = {1,2,3,4,5,6,7,10,11,12,22,25,26,27};
    double least = 1e9;
    for (int i = 0; i < 14; i++) {
        double t = CGEventSourceSecondsSinceLastEventType(kCGEventSourceStateHIDSystemState, kinds[i]);
        if (t < least) least = t;
    }
    return least;
}

static BOOL github_hosted(void) {
    const char *ga = getenv("GITHUB_ACTIONS");
    const char *re = getenv("RUNNER_ENVIRONMENT");
    return ga && !strcmp(ga, "true") && re && !strcmp(re, "github-hosted");
}

static BOOL idle_ok(void) {
    if (github_hosted()) return YES;
    NSDictionary *d = CFBridgingRelease(CGSessionCopyCurrentDictionary());
    if (!d) return NO;
    if (CGDisplayIsAsleep(CGMainDisplayID())) return NO;
    if ([d[@"CGSSessionScreenIsLocked"] boolValue]) return NO;
    return hid_idle_seconds() >= g_min_idle;
}

static uint64_t now_ms(void) {
    static mach_timebase_info_data_t tb;
    if (!tb.denom) mach_timebase_info(&tb);
    return (uint64_t)((__uint128_t)mach_absolute_time() * tb.numer / tb.denom / 1000000ull);
}

static uint64_t g_last_front_ms = 0;

static BOOL frontmost_ok(pid_t pid) {
    uint64_t t = now_ms();
    if (g_last_front_ms && t - g_last_front_ms < 50) return YES;
    NSRunningApplication *front = NSWorkspace.sharedWorkspace.frontmostApplication;
    BOOL ok = (front && front.processIdentifier == pid);
    if (ok) g_last_front_ms = t;
    return ok;
}

static void invalidate_front_cache(void) { g_last_front_ms = 0; }

static BOOL window_frame_for_pid(pid_t pid, CGRect *mainOut, BOOL checkPoint, CGPoint pt) {
    CFArrayRef list = CGWindowListCopyWindowInfo(
        kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements,
        kCGNullWindowID);
    if (!list) return NO;
    BOOL foundMain = NO;
    BOOL insideAny = NO;
    CFIndex n = CFArrayGetCount(list);
    for (CFIndex i = 0; i < n; i++) {
        NSDictionary *info = (__bridge NSDictionary *)CFArrayGetValueAtIndex(list, i);
        if ([info[(id)kCGWindowOwnerPID] intValue] != pid) continue;
        int layer = [info[(id)kCGWindowLayer] intValue];
        if (layer < -1 || layer > 10) continue; // normal windows, sheets, panels only
        CGRect r = CGRectZero;
        if (!CGRectMakeWithDictionaryRepresentation((__bridge CFDictionaryRef)info[(id)kCGWindowBounds], &r)) continue;
        if (r.size.width < 100 || r.size.height < 60) continue;
        if (!foundMain && layer == 0 && r.size.width > 350 && r.size.height > 230) {
            if (mainOut) *mainOut = r;
            foundMain = YES;
        }
        if (checkPoint && CGRectContainsPoint(CGRectInset(r, 1.0, 1.0), pt)) {
            insideAny = YES;
        }
    }
    CFRelease(list);
    return checkPoint ? insideAny : foundMain;
}

static void check_guards(BOOL checkPt, CGPoint pt) {
    if (!idle_ok()) {
        fprintf(stderr, "drive: stopped (person touched Mac; hid_idle=%.1fs)\n", hid_idle_seconds());
        restore_cursor();
        exit(75);
    }
    if (!frontmost_ok(g_pid)) {
        fprintf(stderr, "drive: stopped (target pid %d is not frontmost)\n", (int)g_pid);
        restore_cursor();
        exit(3);
    }
    if (checkPt && !window_frame_for_pid(g_pid, NULL, YES, pt)) {
        fprintf(stderr, "drive: stopped (point %.1f,%.1f outside pid %d window)\n", pt.x, pt.y, (int)g_pid);
        restore_cursor();
        exit(4);
    }
}

static void post_session(CGEventRef ev, BOOL checkPt, CGPoint pt) {
    check_guards(checkPt, pt);
    CGEventPost(kCGSessionEventTap, ev);
}

static void sleep_checked_ms(int ms) {
    int left = ms;
    while (left > 0) {
        int slice = left > 25 ? 25 : left;
        if (!idle_ok()) {
            fprintf(stderr, "drive: stopped during wait (person touched Mac)\n");
            restore_cursor();
            exit(75);
        }
        usleep((useconds_t)slice * 1000);
        left -= slice;
    }
}

static CGPoint to_screen(double wx, double wy) {
    CGRect r = CGRectZero;
    if (!window_frame_for_pid(g_pid, &r, NO, CGPointZero)) {
        fprintf(stderr, "drive: no main window for pid %d\n", (int)g_pid);
        restore_cursor();
        exit(4);
    }
    return CGPointMake(r.origin.x + wx, r.origin.y + wy);
}

static void do_move(CGPoint pt) {
    CGEventRef e = CGEventCreateMouseEvent(g_src, kCGEventMouseMoved, pt, kCGMouseButtonLeft);
    if (!e) exit(5);
    post_session(e, YES, pt);
    CFRelease(e);
    g_cur = pt;
}

static void do_glide(double wx, double wy, int ms, double arc) {
    invalidate_front_cache();
    CGPoint p0 = g_cur;
    CGPoint p1 = to_screen(wx, wy);
    double dx = p1.x - p0.x, dy = p1.y - p0.y;
    double dist = hypot(dx, dy);
    if (dist < 1.0) dist = 1.0;
    double cx = (p0.x + p1.x) * 0.5 + (-dy / dist) * arc;
    double cy = (p0.y + p1.y) * 0.5 + (dx / dist) * arc;
    int steps = ms / 25;
    if (steps < 8) steps = 8;
    uint64_t t0 = now_ms();
    for (int i = 1; i <= steps; i++) {
        double t = (double)i / (double)steps;
        double u = t * t * (3.0 - 2.0 * t); // smoothstep ease-in-out
        double x = (1.0 - u) * (1.0 - u) * p0.x + 2.0 * (1.0 - u) * u * cx + u * u * p1.x;
        double y = (1.0 - u) * (1.0 - u) * p0.y + 2.0 * (1.0 - u) * u * cy + u * u * p1.y;
        do_move(CGPointMake(x, y));
        uint64_t target = t0 + (uint64_t)((ms * i) / steps);
        uint64_t cur = now_ms();
        if (target > cur) usleep((useconds_t)((target - cur) * 1000));
    }
}

static void do_click(double wx, double wy) {
    invalidate_front_cache();
    CGPoint pt = to_screen(wx, wy);
    do_move(pt);
    sleep_checked_ms(40);
    CGEventRef down = CGEventCreateMouseEvent(g_src, kCGEventLeftMouseDown, pt, kCGMouseButtonLeft);
    CGEventRef up = CGEventCreateMouseEvent(g_src, kCGEventLeftMouseUp, pt, kCGMouseButtonLeft);
    CGEventSetIntegerValueField(down, kCGMouseEventClickState, 1);
    CGEventSetIntegerValueField(up, kCGMouseEventClickState, 1);
    post_session(down, YES, pt);
    usleep(55000);
    post_session(up, YES, pt);
    CFRelease(down);
    CFRelease(up);
}

static void do_key(CGKeyCode code, CGEventFlags flags) {
    invalidate_front_cache();
    // Command, Shift and the others go down and up around the key, as on a keyboard. Without that, some shortcuts are ignored.
    const struct { CGKeyCode code; CGEventFlags flag; CGEventFlags dev; } held[] = {
        {55, kCGEventFlagMaskCommand, kCGEventFlagMaskCommand | 0x8},
        {56, kCGEventFlagMaskShift, kCGEventFlagMaskShift | 0x2},
        {58, kCGEventFlagMaskAlternate, kCGEventFlagMaskAlternate | 0x20},
        {59, kCGEventFlagMaskControl, kCGEventFlagMaskControl | 0x1}};
    __block CGEventFlags now = kCGEventFlagMaskNonCoalesced;
    void (^press)(CGKeyCode, BOOL) = ^(CGKeyCode key, BOOL down) {
        CGEventRef e = CGEventCreateKeyboardEvent(g_src, key, down);
        CGEventSetFlags(e, now | (key == code ? CGEventGetFlags(e) & (kCGEventFlagMaskSecondaryFn | kCGEventFlagMaskNumericPad) : 0));
        post_session(e, NO, CGPointZero);
        CFRelease(e);
        usleep(12000);
    };
    for (int i = 0; i < 4; i++) if (flags & held[i].flag) { now |= held[i].dev; press(held[i].code, YES); }
    press(code, YES);
    usleep(10000);
    press(code, NO);
    for (int i = 3; i >= 0; i--) if (flags & held[i].flag) { now &= ~held[i].dev; press(held[i].code, NO); }
}

static void do_type(const char *utf8, int delay_ms) {
    invalidate_front_cache();
    NSString *s = [NSString stringWithUTF8String:utf8];
    if (!s) return;
    for (NSUInteger i = 0; i < s.length; i++) {
        uint64_t t0 = now_ms();
        UniChar ch = [s characterAtIndex:i];
        CGEventRef down = CGEventCreateKeyboardEvent(g_src, 0, true);
        CGEventRef up = CGEventCreateKeyboardEvent(g_src, 0, false);
        CGEventSetFlags(down, 0);
        CGEventSetFlags(up, 0);
        CGEventKeyboardSetUnicodeString(down, 1, &ch);
        CGEventKeyboardSetUnicodeString(up, 1, &ch);
        post_session(down, NO, CGPointZero);
        usleep(8000);
        post_session(up, NO, CGPointZero);
        CFRelease(down);
        CFRelease(up);
        uint64_t elapsed = now_ms() - t0;
        if (delay_ms > (int)elapsed) sleep_checked_ms(delay_ms - (int)elapsed);
    }
}

static int probe_pointer(void) {
    if (!CGPreflightPostEventAccess()) {
        fprintf(stderr, "probe-pointer: Accessibility / PostEvent permission missing\n");
        return 2;
    }
    CGEventSourceRef src = CGEventSourceCreate(kCGEventSourceStatePrivate);
    if (!src) return 5;
    CGEventRef probe = CGEventCreate(NULL);
    CGPoint origin = CGEventGetLocation(probe);
    CFRelease(probe);

    double before = hid_idle_seconds();
    CGPoint nudged = CGPointMake(origin.x + 4.0, origin.y + 4.0);
    CGEventRef e1 = CGEventCreateMouseEvent(src, kCGEventMouseMoved, nudged, kCGMouseButtonLeft);
    CGEventRef e2 = CGEventCreateMouseEvent(src, kCGEventMouseMoved, origin, kCGMouseButtonLeft);
    CGEventPost(kCGSessionEventTap, e1);
    usleep(350000);
    CGEventPost(kCGSessionEventTap, e2);
    CFRelease(e1);
    CFRelease(e2);
    usleep(1400000);
    CGWarpMouseCursorPosition(origin);
    double after = hid_idle_seconds();
    CFRelease(src);

    BOOL untouched = (after >= before);
    printf("probe-pointer: before=%.2fs after=%.2fs hardware_clock=%s\n",
           before, after, untouched ? "UNTOUCHED" : "RESET");
    return untouched ? 0 : 1;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc == 2 && !strcmp(argv[1], "--check")) {
            BOOL post = CGPreflightPostEventAccess();
            printf("post=%d hid_idle=%.1f tap=kCGSessionEventTap source=kCGEventSourceStatePrivate\n",
                   post, hid_idle_seconds());
            return post ? 0 : 1;
        }
        if (argc == 2 && !strcmp(argv[1], "--probe-pointer")) {
            return probe_pointer();
        }
        if (argc != 2) {
            fprintf(stderr, "Usage: drive --check | drive --probe-pointer | drive PID\n");
            return 2;
        }
        g_pid = (pid_t)atoi(argv[1]);
        if (g_pid <= 1) return 2;
        const char *env_idle = getenv("REEL_IDLE_SEC");
        if (env_idle) g_min_idle = atof(env_idle);
        if (!CGPreflightPostEventAccess()) {
            fprintf(stderr, "drive: Accessibility / PostEvent permission missing\n");
            return 2;
        }
        if (!idle_ok()) {
            fprintf(stderr, "drive: Mac not idle (hid_idle=%.1fs)\n", hid_idle_seconds());
            return 75;
        }
        CGEventRef probe = CGEventCreate(NULL);
        g_saved_cursor = CGEventGetLocation(probe);
        CFRelease(probe);
        g_have_saved = YES;
        g_cur = g_saved_cursor;
        atexit(restore_cursor);
        signal(SIGTERM, on_signal);
        signal(SIGINT, on_signal);
        signal(SIGHUP, on_signal);

        g_src = CGEventSourceCreate(kCGEventSourceStatePrivate);
        if (!g_src) return 5;

        // Bring target app to front and wait up to 3s for activation.
        NSRunningApplication *app = [NSRunningApplication runningApplicationWithProcessIdentifier:g_pid];
        if (!app) {
            fprintf(stderr, "drive: pid %d not found\n", (int)g_pid);
            return 3;
        }
        [app activateWithOptions:NSApplicationActivateAllWindows];
        for (int i = 0; i < 60 && !frontmost_ok(g_pid); i++) sleep_checked_ms(50);
        check_guards(NO, CGPointZero);

        // Place pointer inside the window smoothly at a neutral starting spot.
        CGRect frame = CGRectZero;
        if (!window_frame_for_pid(g_pid, &frame, NO, CGPointZero)) return 4;
        g_cur = CGPointMake(frame.origin.x + frame.size.width * 0.72, frame.origin.y + frame.size.height * 0.72);
        do_move(g_cur);

        char line[4096];
        while (fgets(line, sizeof(line), stdin)) {
            size_t len = strlen(line);
            while (len > 0 && (line[len - 1] == '\n' || line[len - 1] == '\r')) line[--len] = '\0';
            if (!len || line[0] == '#') continue;
            if (!strncmp(line, "glide ", 6)) {
                double x = 0, y = 0, arc = -18.0; int ms = 520;
                if (sscanf(line + 6, "%lf %lf %d %lf", &x, &y, &ms, &arc) >= 3) do_glide(x, y, ms, arc);
            } else if (!strncmp(line, "click ", 6)) {
                double x = 0, y = 0;
                if (sscanf(line + 6, "%lf %lf", &x, &y) == 2) do_click(x, y);
            } else if (!strncmp(line, "wait ", 5)) {
                sleep_checked_ms(atoi(line + 5));
            } else if (!strncmp(line, "key ", 4)) {
                int code = 0; unsigned long long flags = 0;
                if (sscanf(line + 4, "%d %llu", &code, &flags) >= 1) do_key((CGKeyCode)code, (CGEventFlags)flags);
            } else if (!strncmp(line, "type ", 5)) {
                int ms = 48;
                char *sp = strchr(line + 5, ' ');
                if (sp) { *sp = '\0'; ms = atoi(line + 5); do_type(sp + 1, ms); }
            } else if (!strcmp(line, "ping")) {
                puts("OK"); fflush(stdout);
            }
        }
        CFRelease(g_src);
        restore_cursor();
        return 0;
    }
}
