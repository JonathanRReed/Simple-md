// Recorder control. Move a pattern by one step for every display callback.
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>
@interface Moving : NSView
@property int step, serial;
@end
@implementation Moving
- (void)advance:(CADisplayLink *)link {
    _step = (_step + 5) % 32;
    self.needsDisplay = YES;
}
- (void)drawRect:(NSRect)rect {
    [NSColor.whiteColor setFill];
    NSRectFill(rect);
    [NSColor.blackColor setFill];
    for (int y = _step - 32; y < self.bounds.size.height; y += 32)
        for (int x = 0; x < self.bounds.size.width; x += 48)
            NSRectFill(NSMakeRect(x, y, 36, 14));
    // Each actual paint gets a distinct number, even if AppKit combined callbacks.
    // The recorder reads the middle of these 16 stripes, away from the title bar.
    ++_serial;
    CGFloat unit = self.bounds.size.width / 64;
    for (int bit = 0; bit < 16; bit++) {
        [((_serial >> bit) & 1 ? NSColor.whiteColor : NSColor.blackColor) setFill];
        NSRectFill(NSMakeRect((24+bit)*unit, 240, unit, 220));
    }
    printf("draw %d %.3f\n", _serial, clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1e6);
    fflush(stdout);
}
@end
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 1000, 700)
        styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
    Moving *view = [Moving new];
    window.contentView = view;
    [window center];
    [window makeKeyAndOrderFront:nil];
    [NSApp activate];
    CADisplayLink *link = [view displayLinkWithTarget:view selector:@selector(advance:)];
    link.preferredFrameRateRange = CAFrameRateRangeMake(120, 120, 120);
    [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
    [NSApp run];
} }
