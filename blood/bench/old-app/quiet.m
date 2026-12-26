// Exit 0 only when nobody has touched the Mac for 15 minutes, the screen is on and not locked.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <IOKit/IOKitLib.h>
int main(void) {
    io_service_t s = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("IOHIDSystem"));
    NSNumber *n = CFBridgingRelease(IORegistryEntryCreateCFProperty(s, CFSTR("HIDIdleTime"), NULL, 0));
    double idle = n ? n.unsignedLongLongValue / 1e9 : 0;
    NSDictionary *d = CFBridgingRelease(CGSessionCopyCurrentDictionary());
    int asleep = CGDisplayIsAsleep(CGMainDisplayID()), locked = [d[@"CGSSessionScreenIsLocked"] boolValue];
    printf("idle %.0f s asleep %d locked %d\n", idle, asleep, locked);
    return !(n && d && idle >= 900 && !asleep && !locked);
}
