#import "probe.h"
#import <mach/mach.h>
#import <sys/resource.h>

static double init, entry, start[6], elapsed[6], keyTime, previousTick;
static int retry, turns, sent, shown, ticks, full, keys;
static bool first = true, hold, waitTick;
static CADisplayLink *pulseLink;
static NSEvent *pending;
static NSWindow *window;

__attribute__((constructor)) static void loaded(void) { init = CACurrentMediaTime(); }
void probe_begin(int i) { start[i] = CACurrentMediaTime(); }
void probe_end(int i) { elapsed[i] += CACurrentMediaTime() - start[i]; }

static void memory(const char *stage) {
    task_vm_info_data_t vm = {};
    mach_msg_type_number_t n = TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, (task_info_t)&vm, &n)) exit(3);
    printf("mem %s %llu %llu %llu\n", stage, vm.phys_footprint, vm.resident_size, vm.ledger_phys_footprint_peak);
}
int probe_mode(void) {
    entry = CACurrentMediaTime();
    setbuf(stdout, NULL);
    keys = getenv("KEYS") ? atoi(getenv("KEYS")) : 0;
    hold = getenv("HOLD") != NULL;
    waitTick = getenv("WAIT") != NULL;
    if (getenv("MEM")) memory("entry");
    return getenv("HEADLESS") ? 0 : getenv("TWO") ? 2 : 1;
}

void probe_resources(id<MTLDevice> dev, size_t target, size_t atlas, size_t buffers, size_t host) {
    static bool logged;
    if (!logged && getenv("MEM")) {
        logged = true;
        printf("resources %lu %zu %zu %zu %zu\n", dev.currentAllocatedSize, target, atlas, buffers, host);
    }
}

static void sample(void) {
    memory("ready");
    if (getenv("INSPECT")) {
        // Wait for the parent to finish inspecting this process.
        alarm(4);
        (void)getchar();
    }
    exit(0);
}

static uint64_t wakes(void) {
    task_power_info_data_t p = {};
    mach_msg_type_number_t n = TASK_POWER_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_POWER_INFO, (task_info_t)&p, &n)) exit(4);
    return p.task_interrupt_wakeups;
}
static void after(double delay, dispatch_block_t block) {
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, delay * NSEC_PER_SEC), dispatch_get_main_queue(), block);
}
void probe_turn(void) {
    turns++;
    if (getenv("HEADLESS")) sample();
    if (turns == 1 && getenv("IDLE")) after(.35, ^{
        int before = turns;
        uint64_t w = wakes();
        double t = CACurrentMediaTime();
        after(1, ^{
            printf("idle %.6f %d %llu\n", CACurrentMediaTime()-t, turns-before, wakes()-w);
            exit(0);
        });
    });
}

@interface Pulse : NSObject
@end
@implementation Pulse
- (void)tick:(CADisplayLink *)sender {
    double t = sender.targetTimestamp;
    if (previousTick && fabs(t-previousTick-1./120) < .0006) full++;
    previousTick = t;
    ticks++;
    if (pending) {
        [NSApp postEvent:pending atStart:NO];
        pending = nil;
        if (!hold) sender.paused = YES;
    }
}
@end

static NSEvent *home(double stamp) {
    return [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint
        modifierFlags:0 timestamp:stamp windowNumber:window.windowNumber context:nil
        characters:@"\uf729" charactersIgnoringModifiers:@"\uf729" isARepeat:NO keyCode:115];
}
static void nextKey(void) {
    // Vary arrival phase even on a fixed refresh display.
    after(.001 + ((sent * 7919 + 1877) % 10427) / 1e6, ^{
        sent++;
        keyTime = CACurrentMediaTime();
        NSEvent *e = home(keyTime);
        if (waitTick) { pending = e; pulseLink.paused = NO; }
        else [NSApp postEvent:e atStart:NO];
    });
}

static void presented(double t, int seq, double key) {
    if (first) {
        window = NSApp.keyWindow ?: NSApp.orderedWindows.firstObject;
        if (getenv("TWO") && keys) {
            window = nil;
            for (NSWindow *w in NSApp.windows) if ([w.title isEqual:@"Second"]) window = w;
            if (!window) exit(8);
        }
        // A layer submitted while hidden can be discarded. Ask for a fresh
        // line via the normal event path. Exclude the retry from the key run.
        if (t <= 0 && !getenv("MEM") && !getenv("IDLE")) {
            if (++retry > 4) exit(6);
            printf("discard %d\n", retry);
            [NSApp postEvent:home(CACurrentMediaTime()) atStart:NO];
            return;
        }
        first = false;
        double origin = atof(getenv("START") ?: "0");
        printf(t > 0 ? "start %.4f %.4f %.4f" : "hidden %.4f %.4f %.4f", (t-origin)*1000, (init-origin)*1000, (entry-init)*1000);
        for (int i=0;i<6;i++) printf(" %.4f", elapsed[i]*1000);
        printf("\n");
        if (getenv("MEM")) { after(.15, ^{ sample(); }); return; }
        if (getenv("IDLE")) return;
        if (!keys) exit(t > 0 ? 0 : 5);
        printf("display %ld\n", (long)window.screen.maximumFramesPerSecond);
        if (waitTick || hold) {
            pulseLink = [window displayLinkWithTarget:[Pulse new] selector:@selector(tick:)];
            pulseLink.preferredFrameRateRange = CAFrameRateRangeMake(120,120,120);
            pulseLink.paused = !hold;
            [pulseLink addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
        }
        nextKey();
    } else if (seq && seq == shown+1) {
        shown = seq;
        printf("key %d %.6f %.6f\n", seq, (t-key)*1000, t);
        if (shown < keys) nextKey();
        else {
            printf("ticks %d %d\n", ticks, full);
            if (!hold) exit(0);
            after(fmax(0, key+1-CACurrentMediaTime()), ^{ [pulseLink invalidate]; exit(0); });
        }
    }
}
void probe_frame(id<CAMetalDrawable> d, int letter) {
    if (letter != 'A' && letter != 'B') return;
    int seq = sent;
    if (letter != 'A'+((seq+retry) & 1)) return;
    double key = keyTime;
    [d addPresentedHandler:^(id<MTLDrawable> frame) {
        double t = frame.presentedTime;
        dispatch_async(dispatch_get_main_queue(), ^{ presented(t, seq, key); });
    }];
}
