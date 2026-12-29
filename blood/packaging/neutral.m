// GitHub-only control. Let AppKit finish launching, then exit without
// reading documents, preferences or making any default-handler requests.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(void) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        [app setActivationPolicy:NSApplicationActivationPolicyRegular];
        [app finishLaunching];
        [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.25]];
        fprintf(stderr, "neutral launched\n");
    }
    return 0;
}
