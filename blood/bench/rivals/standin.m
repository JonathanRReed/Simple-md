// A small stand-in for the real apps, for trying measure.m and rounds.py. Never comes forward.
//   standin KIND DELAY_MS MB FILE    KIND: text, web, never, dialog, licence, busy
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
    BOOL document = argv[1][0] == '/';
    NSString *kind = @(argv[1]), *note = contents(document ? argv[1] : argv[4]);
    size_t n = (size_t)(document ? 0 : atoi(argv[3])) << 20; char *fill = malloc(n + 1); for (size_t i = 0; i < n; i += 4096) fill[i] = i >> 12 | 1;
    [NSApplication sharedApplication]; NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    [NSUserDefaults.standardUserDefaults setObject:@"here" forKey:@"where"];
    if (document) { [NSDocumentController sharedDocumentController]; [NSApp run]; }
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
