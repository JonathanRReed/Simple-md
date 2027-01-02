// hand size | click X Y | key CODE,MODS... | handler FILE | choose APP FILE | windows | raise TITLE: the mouse, the screen and the default app on GitHub's Mac. Used by walk.py only.
#import <Cocoa/Cocoa.h>
int main(int n, char **v) { @autoreleasepool {
    if (!getenv("GITHUB_ACTIONS")) return 1;
    NSString *what = @(v[1]);
    CGRect screen = CGDisplayBounds(CGMainDisplayID());
    if ([what isEqual:@"size"]) printf("%.0f %.0f\n", screen.size.width, screen.size.height);
    else if ([what isEqual:@"handler"]) {
        NSURL *app = [NSWorkspace.sharedWorkspace URLForApplicationToOpenURL:[NSURL fileURLWithPath:@(v[2])]];
        printf("%s\n", app ? app.path.UTF8String : "none");
    } else if ([what isEqual:@"choose"]) {
        // choose APP FILE: the app becomes the one that opens files of this kind.
        NSURL *file = [NSURL fileURLWithPath:@(v[3])];
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        [NSWorkspace.sharedWorkspace setDefaultApplicationAtURL:[NSURL fileURLWithPath:@(v[2])]
            toOpenContentTypeOfFileAtURL:file completionHandler:^(NSError *error) {
                printf("%s\n", error ? error.description.UTF8String : "chosen");
                dispatch_semaphore_signal(done);
            }];
        dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 15 * NSEC_PER_SEC));
    } else if ([what isEqual:@"raise"]) {
        // raise TITLE: brings the app's window with this title forward, as a click on it does.
        AXUIElementRef app = AXUIElementCreateApplication(NSWorkspace.sharedWorkspace.frontmostApplication.processIdentifier);
        CFTypeRef list = NULL;
        AXUIElementCopyAttributeValue(app, kAXWindowsAttribute, &list);
        int raised = 0;
        for (id w in (__bridge NSArray *)list) {
            CFTypeRef title = NULL;
            AXUIElementCopyAttributeValue((__bridge AXUIElementRef)w, kAXTitleAttribute, &title);
            if (!title || ![(__bridge NSString *)title isEqual:@(v[2])]) continue;
            AXUIElementSetAttributeValue((__bridge AXUIElementRef)w, kAXMainAttribute, kCFBooleanTrue);
            AXUIElementPerformAction((__bridge AXUIElementRef)w, kAXRaiseAction);
            raised = 1;
            break;
        }
        printf("%s\n", raised ? "raised" : "not there");
    } else if ([what isEqual:@"windows"]) {
        // The app's windows from front to back, and which one has the keyboard.
        for (NSDictionary *w in CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, kCGNullWindowID))) {
            if (![w[(id)kCGWindowOwnerName] isEqual:@"SimpleMD"] && ![w[(id)kCGWindowOwnerName] isEqual:@"simplemd-blood"]) continue;
            NSDictionary *b = w[(id)kCGWindowBounds];
            if ([b[@"Width"] intValue] < 100 || [b[@"Height"] intValue] < 100) continue;
            printf("%s pid %d layer %d at %d,%d %dx%d \"%s\"; ", w[(id)kCGWindowIsOnscreen] ? "shown" : "hidden", [w[(id)kCGWindowOwnerPID] intValue],
                [w[(id)kCGWindowLayer] intValue], [b[@"X"] intValue], [b[@"Y"] intValue], [b[@"Width"] intValue], [b[@"Height"] intValue], [w[(id)kCGWindowName] ?: @"" UTF8String]);
        }
        NSRunningApplication *front = NSWorkspace.sharedWorkspace.frontmostApplication;
        printf("| front app %s %d | ", front.localizedName.UTF8String, front.processIdentifier);
        AXUIElementRef app = AXUIElementCreateApplication(front.processIdentifier);
        for (NSString *name in @[@"AXFocusedWindow", @"AXMainWindow"]) {
            CFTypeRef w = NULL, title = NULL;
            AXError e = AXUIElementCopyAttributeValue(app, (__bridge CFStringRef)name, &w);
            if (!e && w) AXUIElementCopyAttributeValue(w, kAXTitleAttribute, &title);
            printf("%s \"%s\" (%d) ", name.UTF8String, title ? [(__bridge NSString *)title UTF8String] : "none", e);
        }
        printf("\n");
    } else if ([what isEqual:@"key"]) {
        // MODS: 1 Command, 2 Shift, 4 Option, pressed and let go like the keys on a keyboard.
        // Arrows and Page keys carry the flags a keyboard gives them.
        CGEventSourceRef keyboard = CGEventSourceCreate(kCGEventSourceStateHIDSystemState);
        const int held[3][3] = {{1, 55, kCGEventFlagMaskCommand | 0x8}, {2, 56, kCGEventFlagMaskShift | 0x2}, {4, 58, kCGEventFlagMaskAlternate | 0x20}};
        for (int i = 2; i < n; i++) {
            int code = 0, mods = 0;
            sscanf(v[i], "%d,%d", &code, &mods);
            __block CGEventFlags flags = kCGEventFlagMaskNonCoalesced;
            void (^send)(int, int) = ^(int key, int down) {
                CGEventRef e = CGEventCreateKeyboardEvent(keyboard, (CGKeyCode)key, down);
                CGEventSetFlags(e, (key == code ? CGEventGetFlags(e) & (kCGEventFlagMaskSecondaryFn | kCGEventFlagMaskNumericPad) : 0) | flags);
                CGEventPost(kCGHIDEventTap, e); CFRelease(e); usleep(12000);
            };
            for (int m = 0; m < 3; m++) if (mods & held[m][0]) { flags |= held[m][2]; send(held[m][1], 1); }
            send(code, 1); send(code, 0);
            for (int m = 2; m >= 0; m--) if (mods & held[m][0]) { flags &= ~(CGEventFlags)held[m][2]; send(held[m][1], 0); }
            usleep(20000);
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
