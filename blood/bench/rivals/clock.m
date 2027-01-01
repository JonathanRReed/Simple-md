// The whole strip fits inside the menu bar. AppKit normally keeps windows below it.
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>

@interface Strip : NSPanel
@end
@implementation Strip
- (NSRect)constrainFrameRect:(NSRect)rect toScreen:(NSScreen *)screen { return rect; }
- (BOOL)canBecomeKeyWindow { return NO; }
- (BOOL)canBecomeMainWindow { return NO; }
@end

@interface ClockView : NSView
@property int ticks;
@end
@implementation ClockView
- (BOOL)isFlipped { return YES; }
- (void)tick:(CADisplayLink *)link {
    [self display];
    if (++_ticks == 3) {
        NSScreen *s = self.window.screen;
        printf("%.0f %.0f %ld\n", s.frame.size.width, s.frame.size.height, (long)s.maximumFramesPerSecond);
        fflush(stdout);
    }
}
- (void)drawRect:(NSRect)rect {
    uint64_t ms = clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1000000;
    if (ms >= (1ULL << 40)) exit(1);
    [NSColor.whiteColor setFill];
    NSRectFill(self.bounds);
    NSDictionary *style = @{NSFontAttributeName: [NSFont monospacedDigitSystemFontOfSize:18 weight:NSFontWeightBold],
                            NSForegroundColorAttributeName: NSColor.blackColor};
    NSString *digits = [NSString stringWithFormat:@"%llu", ms];
    NSSize size = [digits sizeWithAttributes:style];
    [digits drawAtPoint:NSMakePoint(floor((832-size.width)/2), floor((20-size.height)/2)) withAttributes:style];

    // Black marker, 40 Gray bits, even parity. Repeat across both possible tear lines.
    uint64_t gray = ms ^ (ms >> 1);
    uint64_t bits = 1 | (gray << 1) | ((uint64_t)__builtin_parityll(gray) << 41);
    [NSColor.blackColor setFill];
    for (int x = 0; x <= 496; x += 496)
        for (int i = 0; i < 42; ++i)
            NSRectFill(NSMakeRect(x + 8*i, (bits >> i) & 1 ? 1 : 11, 8, 8));
}
@end

int main(void) { @autoreleasepool {
    const char *runner = getenv("RUNNER_ENVIRONMENT");
    if (!runner || strcmp(runner, "github-hosted")) return 1;
    [NSApplication sharedApplication];
    NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    NSScreen *screen = NSScreen.screens.firstObject;
    if (screen.frame.size.width < 856 || screen.maximumFramesPerSecond <= 0) return 1;
    NSRect frame = NSMakeRect(NSMinX(screen.frame)+24, NSMaxY(screen.frame)-20, 832, 20);
    __attribute__((objc_precise_lifetime)) Strip *panel = [[Strip alloc] initWithContentRect:frame styleMask:NSWindowStyleMaskNonactivatingPanel
                                            backing:NSBackingStoreBuffered defer:NO];
    panel.level = NSMainMenuWindowLevel + 1;
    panel.hidesOnDeactivate = NO;
    panel.ignoresMouseEvents = YES;
    panel.hasShadow = NO;
    panel.collectionBehavior = NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorStationary;
    ClockView *view = [ClockView new];
    panel.contentView = view;
    [panel orderFrontRegardless];
    CADisplayLink *link = [screen displayLinkWithTarget:view selector:@selector(tick:)];
    float hz = screen.maximumFramesPerSecond;
    link.preferredFrameRateRange = CAFrameRateRangeMake(hz, hz, hz);
    [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
    [NSApp run];
} }
