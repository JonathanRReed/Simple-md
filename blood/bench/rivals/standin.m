// A small stand-in for the real apps, for trying measure.m and rounds.py. Never comes forward.
//   standin KIND DELAY_MS MB FILE    KIND: text, web, never, dialog, licence, busy, delay, chrome, split, hold, release, helper
//   standin FILE                     an NSDocument app: AppKit opens FILE. Does it without document types?
#import <Cocoa/Cocoa.h>
static NSString *contents(const char *path) {
    return [NSString stringWithContentsOfFile:@(path) encoding:NSUTF8StringEncoding error:nil];
}
static NSString *standinText(NSString *kind, NSString *note) {
    if ([kind isEqual:@"never"]) return @"nothing here";
    if ([kind isEqual:@"licence"]) return @"Welcome. Start 15 Days Trial";
    if ([kind isEqual:@"dialog"]) return @"A question";
    return note;
}

#ifndef HEADLESS
#import <WebKit/WebKit.h>
#include <spawn.h>
#include <sys/mman.h>

static double mark(const char *event) {
    double stamp = clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1e6;
    NSString *path = [@(getenv("HOME")) stringByAppendingPathComponent:@"paint"];
    FILE *log = fopen(path.fileSystemRepresentation, "a");
    if (!log) exit(3);
    fprintf(log, "%s %.17g\n", event, stamp);
    fclose(log);
    return stamp;
}

// Metadata only. Keep the main run loop free to commit the initial drawing.
static void whenVisible(CGWindowID wanted, int delay, dispatch_block_t paint) {
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INTERACTIVE, 0), ^{
        uint64_t deadline = clock_gettime_nsec_np(CLOCK_UPTIME_RAW) + 4*NSEC_PER_SEC;
        while (clock_gettime_nsec_np(CLOCK_UPTIME_RAW) < deadline) { @autoreleasepool {
            NSArray *list = CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly |
                                                                         kCGWindowListExcludeDesktopElements, 0));
            for (NSDictionary *w in list) {
                if ([w[(id)kCGWindowNumber] unsignedIntValue] != wanted ||
                    [w[(id)kCGWindowOwnerPID] intValue] != getpid() ||
                    [w[(id)kCGWindowAlpha] doubleValue] < .1) continue;
                double due = mark("onscreen") + delay;
                int64_t remaining = llround(due*1e6) - (int64_t)clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW, MAX(0,remaining)), dispatch_get_main_queue(), paint);
                return;
            }
            usleep(500);
        } }
        exit(3);
    });
}

@interface Paint : NSView
@property NSString *kind;
@property BOOL ready, logged;
@end
@implementation Paint
- (void)drawRect:(NSRect)rect {
    [NSColor.whiteColor setFill];
    NSRectFill(rect);
    NSDictionary *style = @{NSFontAttributeName: [NSFont systemFontOfSize:14],
                            NSForegroundColorAttributeName: NSColor.blackColor};
    if ([_kind isEqual:@"chrome"]) {
        [@"note.md > Sunflower by the water" drawAtPoint:NSMakePoint(12, 275) withAttributes:style];
        [@"Unrelated note" drawAtPoint:NSMakePoint(12, 208) withAttributes:style];
        [@"A flower grows near the bank." drawAtPoint:NSMakePoint(12, 170) withAttributes:style];
    } else if (_ready) {
        for (int i = 0; i < ([_kind isEqual:@"split"] ? 2 : 1); i++) {
            [@"Sunflower by the water" drawAtPoint:NSMakePoint(8+210*i, 208) withAttributes:style];
            [@"A flower grows near the bank." drawAtPoint:NSMakePoint(8+210*i, 175) withAttributes:style];
        }
        if (!_logged) { _logged = YES; mark("paint"); }
    }
}
@end

static void *hold(size_t n) {
    if (!n) return NULL;
    void *p = mmap(NULL, n, PROT_READ|PROT_WRITE, MAP_ANON|MAP_PRIVATE, -1, 0);
    if (p == MAP_FAILED) exit(3);
    arc4random_buf(p, n); // Touch every page and keep the allocation incompressible.
    return p;
}
static NSWindow *window(NSString *title, NSView *v, CGFloat x) {
    static NSMutableArray *kept; if (!kept) kept = [NSMutableArray new];
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(x, 60, 420, 300) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable backing:NSBackingStoreBuffered defer:NO];
    w.title = title; w.releasedWhenClosed = NO; w.contentView = v; [kept addObject:w]; [w orderFrontRegardless]; return w;
}
// In a scroll view, or a long note grows past the window and only its end shows.
static NSView *text(NSString *s) {
    NSScrollView *v = [NSTextView scrollableTextView]; v.frame = NSMakeRect(0, 0, 420, 300);
    ((NSTextView *)v.documentView).string = s; return v;
}
@interface Note : NSDocument @end
@implementation Note { NSString *body; }
- (BOOL)readFromData:(NSData *)d ofType:(NSString *)t error:(NSError **)e { body = [[NSString alloc] initWithData:d encoding:NSUTF8StringEncoding]; return YES; }
- (void)makeWindowControllers { [self addWindowController:[[NSWindowController alloc] initWithWindow:window(@"note", text(body), 60)]]; }
@end
int main(int argc, char **argv) { @autoreleasepool {
    if (strcmp(getenv("RUNNER_ENVIRONMENT") ?: "", "github-hosted")) return 2;
    if (!strcmp(argv[1], "child")) {
        hold((size_t)atoi(argv[2]) << 20);
        // Keep one helper busy through the earliest possible quiet sample.
        uint64_t stop = clock_gettime_nsec_np(CLOCK_UPTIME_RAW) + 6*NSEC_PER_SEC;
        while (clock_gettime_nsec_np(CLOCK_UPTIME_RAW) < stop && getppid() == atoi(argv[3])) {}
        if (getppid() != atoi(argv[3])) return 0;
        mark("helper_idle");
        while (getppid() == atoi(argv[3])) sleep(1);
        return 0;
    }
    BOOL document = argv[1][0] == '/';
    NSString *kind = @(argv[1]), *note = contents(document ? argv[1] : argv[4]);
    size_t n = (size_t)(document ? 0 : atoi(argv[3])) << 20;
    if ([kind isEqual:@"helper"]) {
        char parent[32];
        snprintf(parent, sizeof parent, "%d", getpid());
        char *args[] = {argv[0], "child", argv[3], parent, NULL};
        pid_t child;
        extern char **environ;
        if (posix_spawn(&child, argv[0], NULL, NULL, args, environ)) return 3;
        n = 0;
    }
    void *fill = hold(n);
    [NSApplication sharedApplication]; NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    [NSUserDefaults.standardUserDefaults setObject:@"here" forKey:@"where"];
    if (document) { [NSDocumentController sharedDocumentController]; [NSApp run]; }
    if ([@[@"delay", @"chrome", @"split", @"hold", @"release", @"helper"] containsObject:kind]) {
        Paint *view = [Paint new];
        view.kind = kind;
        NSWindow *w = window([kind isEqual:@"chrome"] ? @"Sunflower by the water" : @"note", view, 60);
        [w display];
        mark("window");
        whenVisible((CGWindowID)w.windowNumber, atoi(argv[2]), ^{
            view.ready = YES;
            [view display];
            if ([kind isEqual:@"release"]) {
                dispatch_after(dispatch_time(0, 2*NSEC_PER_SEC), dispatch_get_main_queue(), ^{
                    if (munmap(fill, 100UL << 20)) exit(3);
                    mark("release");
                });
            }
        });
        [NSApp run];
        return 0;
    }
    dispatch_after(dispatch_time(0, atoi(argv[2]) * NSEC_PER_MSEC), dispatch_get_main_queue(), ^{
        if ([kind isEqual:@"web"]) {
            WKWebView *v = [[WKWebView alloc] initWithFrame:NSMakeRect(0, 0, 420, 300)];
            [v loadHTMLString:[NSString stringWithFormat:@"<pre>%@</pre>", note] baseURL:nil]; window(@"note", v, 60);
        } else window(@"note", text([kind isEqual:@"never"] ? standinText(kind, note) : note), 60);
        if ([kind isEqual:@"licence"]) window(@"Welcome", text(standinText(kind, note)), 500);
        if ([kind isEqual:@"dialog"]) { NSAlert *a = [NSAlert new]; a.messageText = standinText(kind, note); [a runModal]; }
    });
    if ([kind isEqual:@"busy"]) dispatch_async(dispatch_get_global_queue(0, 0), ^{ for (volatile long i = 0;; i++); });
    [NSApp run];
} }
#endif
