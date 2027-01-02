// hand size | click X Y | handler FILE: the mouse, the screen and the default app on GitHub's Mac. Used by walk.py only.
#import <Cocoa/Cocoa.h>
int main(int n, char **v) { @autoreleasepool {
    if (!getenv("GITHUB_ACTIONS")) return 1;
    NSString *what = @(v[1]);
    CGRect screen = CGDisplayBounds(CGMainDisplayID());
    if ([what isEqual:@"size"]) printf("%.0f %.0f\n", screen.size.width, screen.size.height);
    else if ([what isEqual:@"handler"]) {
        NSURL *app = [NSWorkspace.sharedWorkspace URLForApplicationToOpenURL:[NSURL fileURLWithPath:@(v[2])]];
        printf("%s\n", app ? app.path.UTF8String : "none");
    } else {
        CGPoint p = CGPointMake(atof(v[2]), atof(v[3]));
        for (NSNumber *kind in @[@(kCGEventMouseMoved), @(kCGEventLeftMouseDown), @(kCGEventLeftMouseUp)]) {
            CGEventRef e = CGEventCreateMouseEvent(NULL, kind.intValue, p, kCGMouseButtonLeft);
            CGEventSetIntegerValueField(e, kCGMouseEventClickState, 1);
            CGEventPost(kCGHIDEventTap, e); CFRelease(e); usleep(90000);
        }
    }
    return 0;
} }
