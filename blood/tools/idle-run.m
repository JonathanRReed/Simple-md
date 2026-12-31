// idle-run CMD...: runs CMD while nobody uses the Mac: no touch for 15 minutes, screen on, not locked.
// It holds the front without a window, so that test windows stay behind, and gives it back at the end.
// The first touch ends CMD and everything it started. Exit code 75: not run, or not to the end.
#import <Cocoa/Cocoa.h>
#import <IOKit/IOKitLib.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
static pid_t child, holder;
static BOOL quiet(void) {
    io_service_t s = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("IOHIDSystem"));
    NSNumber *n = CFBridgingRelease(IORegistryEntryCreateCFProperty(s, CFSTR("HIDIdleTime"), NULL, 0));
    IOObjectRelease(s);
    // Events our tools send to their own test app reset that time. With PERSON set, only what a keyboard,
    // mouse or trackpad really did counts: moves, drags, clicks, keys, modifiers, scrolling.
    if (getenv("PERSON")) {
        const int kinds[] = {1,2,3,4,5,6,7,10,11,12,22,25,26,27};
        double least = 1e9;
        for (int i = 0; i < 14; i++) least = MIN(least, CGEventSourceSecondsSinceLastEventType(kCGEventSourceStateHIDSystemState, kinds[i]));
        n = @((unsigned long long)(least * 1e9));
    }
    NSDictionary *d = CFBridgingRelease(CGSessionCopyCurrentDictionary());
    return n && d && n.unsignedLongLongValue >= 900000000000ull && !CGDisplayIsAsleep(CGMainDisplayID()) &&
        ![d[@"CGSSessionScreenIsLocked"] boolValue];
}
static void stop(int s) {
    if (child > 0) kill(-child, SIGKILL);
    if (holder > 0) kill(holder, SIGKILL);
    _exit(s ? 143 : 75);
}
// AppKit brings a test app forward when the app that started it is in front, so the front belongs to a second process.
static int hold(void) {
    pid_t parent = getppid();
    [NSApplication sharedApplication];
    NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    [NSApp finishLaunching];
    __block BOOL told = NO;
    [NSTimer scheduledTimerWithTimeInterval:.1 repeats:YES block:^(NSTimer *t) {
        if (getppid() != parent) _exit(0);
        if (told) return;
        if (NSApp.active) { told = YES; write(1, "1", 1); } else [NSApp activateIgnoringOtherApps:YES];
    }];
    [NSApp run];
    return 0;
}
static pid_t start(char **argv, int out, BOOL group) {
    pid_t p = 0;
    posix_spawnattr_t a; posix_spawnattr_init(&a);
    if (group) { posix_spawnattr_setflags(&a, POSIX_SPAWN_SETPGROUP); posix_spawnattr_setpgroup(&a, 0); }
    posix_spawn_file_actions_t f; posix_spawn_file_actions_init(&f);
    if (out >= 0) posix_spawn_file_actions_adddup2(&f, out, 1);
    if (posix_spawnp(&p, argv[0], &f, &a, argv, environ)) { perror(argv[0]); return -1; }
    return p;
}
int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc > 1 && !strcmp(argv[1], "--hold")) return hold();
        if (!quiet()) return 75;
        if (argc < 2) return 0;
        signal(SIGTERM, stop); signal(SIGINT, stop); signal(SIGHUP, stop);
        int ends[2]; char ready;
        if (pipe(ends)) return 75;
        fcntl(ends[0], F_SETFD, FD_CLOEXEC); fcntl(ends[1], F_SETFD, FD_CLOEXEC);
        holder = start((char *[]){argv[0], "--hold", NULL}, ends[1], NO);
        struct pollfd wait = {ends[0], POLLIN, 0};
        if (holder < 0 || poll(&wait, 1, 5000) != 1 || read(ends[0], &ready, 1) != 1) stop(0);
        child = start(argv + 1, -1, YES);
        if (child < 0) { kill(holder, SIGKILL); return 127; }
        int status;
        while (waitpid(child, &status, WNOHANG) != child) {
            if (!quiet()) { fputs("idle-run: someone is back, not run\n", stderr); stop(0); }
            usleep(200000);
        }
        kill(holder, SIGKILL);
        return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    }
}
