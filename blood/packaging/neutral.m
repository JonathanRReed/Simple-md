// GitHub-only stand-in for SimpleMD. Launch AppKit without choosing a handler.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(void) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        [app setActivationPolicy:NSApplicationActivationPolicyRegular];
        [app finishLaunching];
        [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.5]];
        fprintf(stderr, "SimpleMD fixture launched, active=%d\n", app.isActive);
    }
    return 0;
}
