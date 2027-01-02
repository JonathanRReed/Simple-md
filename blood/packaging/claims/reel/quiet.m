// Exit 0 only when nobody has touched the Mac for 15 minutes, the screen is on and not locked.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <IOKit/IOKitLib.h>
#include <stdlib.h>
#include <string.h>
static int github_hosted(void) {
    const char *ga = getenv("GITHUB_ACTIONS");
    const char *re = getenv("RUNNER_ENVIRONMENT");
    return ga && !strcmp(ga, "true") && re && !strcmp(re, "github-hosted");
}
int main(void) {
    if (github_hosted()) {
        puts("idle 9999 s asleep 0 locked 0");
        return 0;
    }
    io_service_t s = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("IOHIDSystem"));
    NSNumber *n = CFBridgingRelease(IORegistryEntryCreateCFProperty(s, CFSTR("HIDIdleTime"), NULL, 0));
    double idle = n ? n.unsignedLongLongValue / 1e9 : 0;
    // Scroll events this project sends to its own test app reset HIDIdleTime. With PERSON set, only what a
    // keyboard, mouse or trackpad really did counts: moves, drags, clicks, keys, modifiers, scrolling.
    if (getenv("PERSON")) {
        const int kinds[] = {1,2,3,4,5,6,7,10,11,12,22,25,26,27};
        for (int i = 0; i < 14; i++) {
            double t = CGEventSourceSecondsSinceLastEventType(kCGEventSourceStateHIDSystemState, kinds[i]);
            idle = i ? MIN(idle, t) : t;
        }
    }
    NSDictionary *d = CFBridgingRelease(CGSessionCopyCurrentDictionary());
    int asleep = CGDisplayIsAsleep(CGMainDisplayID()), locked = [d[@"CGSSessionScreenIsLocked"] boolValue];
    printf("idle %.0f s asleep %d locked %d\n", idle, asleep, locked);
    return !(n && d && idle >= 900 && !asleep && !locked);
}
