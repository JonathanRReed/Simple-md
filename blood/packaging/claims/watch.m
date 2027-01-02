// Writes down when the app waits for events, shows windows and is told to open a file. Only for a test copy on GitHub's Macs.
#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
#include <pthread.h>
#include <stdarg.h>

static FILE *out;
static double begun;
static void say(const char *f, ...) {
    va_list a; va_start(a, f);
    fprintf(out, "%8.1f ms %s ", (NSProcessInfo.processInfo.systemUptime-begun)*1000, pthread_main_np() ? "" : "(other thread)");
    vfprintf(out, f, a); fputc('\n', out); fflush(out); va_end(a);
}
static const char *name(NSWindow *w) { return [NSString stringWithFormat:@"%ld \"%@\" visible %d on %d key %d, app active %d", (long)w.windowNumber, w.title, w.isVisible, (w.occlusionState&NSWindowOcclusionStateVisible)!=0, w.isKeyWindow, NSApp.isActive].UTF8String; }
static IMP swap(Class c, SEL s, id block) {
    Method m = class_getInstanceMethod(c, s);
    IMP old = method_getImplementation(m);
    class_replaceMethod(c, s, imp_implementationWithBlock(block), method_getTypeEncoding(m));
    return old;
}
static void state(const char *why) {
    for (NSWindow *w in NSApp.windows) say("    %s: %s", why, name(w));
}
__attribute__((constructor)) static void begin(void) {
    if (!getenv("GITHUB_ACTIONS_WATCH")) return;
    begun = NSProcessInfo.processInfo.systemUptime;
    out = fopen([NSString stringWithFormat:@"%s-%d.txt", getenv("GITHUB_ACTIONS_WATCH"), getpid()].UTF8String, "w");
    static IMP order, front, next, send, visible, finish, event, activate;
    SEL s = @selector(orderWindow:relativeTo:);
    order = swap(NSWindow.class, s, ^(NSWindow *w, NSWindowOrderingMode m, NSInteger to) {
        say("order %ld relative to %ld: %s", (long)m, (long)to, name(w));
        ((void(*)(id,SEL,NSWindowOrderingMode,NSInteger))order)(w, s, m, to);
        say("  ordered: %s", name(w)); });
    SEL f = @selector(makeKeyAndOrderFront:);
    front = swap(NSWindow.class, f, ^(NSWindow *w, id from) {
        say("front: %s", name(w));
        ((void(*)(id,SEL,id))front)(w, f, from);
        say("  fronted: %s", name(w));
        if (getenv("ORDER_AGAIN") && [w.title isEqual:@"Settings"]) dispatch_async(dispatch_get_main_queue(), ^{ [w orderFront:nil]; say("ordered again"); }); });
    SEL n = @selector(nextEventMatchingMask:untilDate:inMode:dequeue:);
    static int rounds;
    next = swap(NSApplication.class, n, ^NSEvent *(NSApplication *a, NSEventMask mask, NSDate *until, NSRunLoopMode mode, BOOL take) {
        double wait = until ? until.timeIntervalSinceNow*1000 : 0;
        if (wait > 1) { say("wait %.0f ms", wait); if (wait > 1000 && rounds++ < 6) state("asleep"); }
        NSEvent *e = ((NSEvent *(*)(id,SEL,NSEventMask,NSDate*,NSRunLoopMode,BOOL))next)(a, n, mask, until, mode, take);
        if (wait > 1) say("  woke, event %ld subtype %d", e ? (long)e.type : -1, e && e.type >= NSEventTypeAppKitDefined && e.type <= NSEventTypeApplicationDefined ? e.subtype : -1);
        return e; });
    SEL v = @selector(activateIgnoringOtherApps:);
    activate = swap(NSApplication.class, v, ^(NSApplication *a, BOOL force) {
        say("activate %d, active %d", force, a.isActive);
        ((void(*)(id,SEL,BOOL))activate)(a, v, force); });
    for (NSNotificationName what in @[NSApplicationWillFinishLaunchingNotification, NSApplicationDidFinishLaunchingNotification, NSApplicationDidBecomeActiveNotification,
                                      NSApplicationDidResignActiveNotification, NSWindowDidBecomeKeyNotification, NSWindowDidChangeOcclusionStateNotification, NSWindowDidExposeNotification])
        [NSNotificationCenter.defaultCenter addObserverForName:what object:nil queue:nil usingBlock:^(NSNotification *note) {
            say("%s %s", what.UTF8String, [note.object isKindOfClass:NSWindow.class] ? name(note.object) : ""); }];
}
