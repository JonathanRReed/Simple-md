// Recorder control. Move a pattern by one step for every display callback.
// Every step only changes layers, so that the control itself can keep up with the screen.
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>
@interface Moving : NSView
@property int step, serial;
@property CALayer *pattern;
@property NSMutableArray<CALayer *> *bits;
@end
@implementation Moving
- (void)build {
    self.wantsLayer = YES;
    self.layer.backgroundColor = NSColor.whiteColor.CGColor;
    self.layer.masksToBounds = YES;
    NSSize size = self.bounds.size;
    _pattern = [CALayer layer];
    _pattern.frame = NSMakeRect(0, -32, size.width, size.height+64);
    for (int y = 0; y < size.height+64; y += 32)
        for (int x = 0; x < size.width; x += 48) {
            CALayer *mark = [CALayer layer];
            mark.frame = NSMakeRect(x, y, 36, 14);
            mark.backgroundColor = NSColor.blackColor.CGColor;
            [_pattern addSublayer:mark];
        }
    [self.layer addSublayer:_pattern];
    _bits = [NSMutableArray new];
    CGFloat unit = size.width / 64;
    // The recorder reads the middle of these 16 stripes, away from the title bar.
    for (int bit = 0; bit < 16; bit++) {
        CALayer *stripe = [CALayer layer];
        stripe.frame = NSMakeRect((24+bit)*unit, 240, unit, 220);
        [self.layer addSublayer:stripe];
        [_bits addObject:stripe];
    }
}
- (void)advance:(CADisplayLink *)link {
    _step = (_step + 5) % 32;
    ++_serial;
    [CATransaction begin];
    [CATransaction setDisableActions:YES];
    _pattern.position = CGPointMake(_pattern.position.x, _pattern.bounds.size.height/2 - 32 + _step);
    for (int bit = 0; bit < 16; bit++)
        _bits[bit].backgroundColor = ((_serial >> bit) & 1 ? NSColor.whiteColor : NSColor.blackColor).CGColor;
    [CATransaction commit];
    // Each callback gets a distinct number.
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
    [view build];
    [window center];
    [window makeKeyAndOrderFront:nil];
    [NSApp activate];
    CADisplayLink *link = [view displayLinkWithTarget:view selector:@selector(advance:)];
    link.preferredFrameRateRange = CAFrameRateRangeMake(120, 120, 120);
    [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
    [NSApp run];
} }
