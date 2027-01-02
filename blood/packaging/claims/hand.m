// hand size | click X Y | key CODE,MODS... | handler FILE: the mouse, the screen and the default app on GitHub's Mac. Used by walk.py only.
#import <Cocoa/Cocoa.h>
int main(int n, char **v) { @autoreleasepool {
    if (!getenv("GITHUB_ACTIONS")) return 1;
    NSString *what = @(v[1]);
    CGRect screen = CGDisplayBounds(CGMainDisplayID());
    if ([what isEqual:@"size"]) printf("%.0f %.0f\n", screen.size.width, screen.size.height);
    else if ([what isEqual:@"handler"]) {
        NSURL *app = [NSWorkspace.sharedWorkspace URLForApplicationToOpenURL:[NSURL fileURLWithPath:@(v[2])]];
        printf("%s\n", app ? app.path.UTF8String : "none");
    } else if ([what isEqual:@"key"]) {
        // MODS: 1 Command, 2 Shift, 4 Option. Arrows and Page keys carry the flags a keyboard gives them.
        for (int i = 2; i < n; i++) {
            int code = 0, mods = 0;
            sscanf(v[i], "%d,%d", &code, &mods);
            CGEventFlags flags = (mods & 1 ? kCGEventFlagMaskCommand : 0) | (mods & 2 ? kCGEventFlagMaskShift : 0) | (mods & 4 ? kCGEventFlagMaskAlternate : 0);
            for (int down = 1; down >= 0; down--) {
                CGEventRef e = CGEventCreateKeyboardEvent(NULL, (CGKeyCode)code, down);
                CGEventSetFlags(e, (CGEventGetFlags(e) & (kCGEventFlagMaskSecondaryFn | kCGEventFlagMaskNumericPad)) | flags);
                CGEventPost(kCGHIDEventTap, e); CFRelease(e); usleep(18000);
            }
            usleep(25000);
        }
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
