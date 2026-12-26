#import <AppKit/AppKit.h>
#include <fcntl.h>
#import <objc/runtime.h>
#include <unistd.h>
#include "menus.h"

// Declared by pkg/ui/mac/ui_abi.h. All calls and callbacks run on the main thread.
extern void *blood_mac_nswindow(uint64_t host);
@interface MenuTarget : NSObject <NSMenuDelegate>
@end
static MenuTarget *target;
static __weak NSWindow *windows[3];
static NSMenu *menus[8];
static id monitor;
static int channel[2];
static MenuEvent popup;
static BOOL testing;

int32_t sm_menu_key(void) {
    NSWindow *w = NSApp.keyWindow;
    return !w ? 0 : w == windows[1] ? 1 : w == windows[2] ? 2 : 0;
}

int32_t sm_menu_start(const char *name) {
    NSProcessInfo.processInfo.processName = @(name);
    if (pipe(channel)) return -1;
    for (int i = 0; i < 2; i++) {
        if (fcntl(channel[i], F_SETFL, O_NONBLOCK) || fcntl(channel[i], F_SETFD, FD_CLOEXEC)) {
            close(channel[0]); close(channel[1]);
            return -1;
        }
    }
    return channel[0];
}

static void sendEventToBlood(MenuEvent e) {
    e.stamp = clock_gettime_nsec_np(CLOCK_MONOTONIC);
    if (write(channel[1], &e, sizeof e) != sizeof e) perror("menu pipe");
}

MenuEvent sm_menu_take(void) {
    MenuEvent e;
    return read(channel[0], &e, sizeof e) == sizeof e ? e : (MenuEvent){0};
}

void sm_menu_attach(uint64_t a, uint64_t b, int32_t test) {
    @autoreleasepool {
        testing = test;
        windows[1] = (__bridge NSWindow *)blood_mac_nswindow(a);
        windows[2] = (__bridge NSWindow *)blood_mac_nswindow(b);
        target = [MenuTarget new];
        menus[0] = NSApp.mainMenu;
        for (NSMenuItem *i in menus[0].itemArray) if (i.submenu) i.title = i.submenu.title;
        menus[5] = [menus[0] itemWithTitle:@"View"].submenu;
        monitor = [NSEvent addLocalMonitorForEventsMatchingMask:NSEventMaskRightMouseDown | NSEventMaskLeftMouseDown
            handler:^NSEvent *(NSEvent *e) {
                if (e.type == NSEventTypeLeftMouseDown && !(e.modifierFlags & NSEventModifierFlagControl)) return e;
                NSWindow *w = e.window;
                int win = w == windows[1] ? 1 : w == windows[2] ? 2 : 0;
                if (!win || !w) return e;
                NSView *v = w.contentView;
                NSPoint p = [v convertPoint:e.locationInWindow fromView:nil];
                if (!NSPointInRect(p, v.bounds)) return e;
                sendEventToBlood((MenuEvent){0, win, 0, p.x, v.flipped ? p.y : NSMaxY(v.bounds) - p.y});
                return nil;
            }];
    }
}

void sm_menu_begin(int32_t parent, int32_t slot, const char *title, int32_t index) {
    @autoreleasepool {
        NSMenu *m = menus[slot];
        if (!m || parent != 0) {
            NSString *name = @(title);
            m = menus[slot] = [[NSMenu alloc] initWithTitle:name];
            m.autoenablesItems = NO;
            if (index >= 0)
                [menus[parent] insertItemWithTitle:name action:NULL keyEquivalent:@"" atIndex:index].submenu = m;
        }
        [m removeAllItems];
    }
}

void sm_menu_item(int32_t parent, int32_t tag, const char *title, const char *key, int32_t state) {
    @autoreleasepool {
        NSMenu *m = menus[parent];
        NSMenuItem *item = [m itemWithTag:tag] ?: [m addItemWithTitle:@(title) action:@selector(selectCommand:) keyEquivalent:@(key)];
        item.target = target;
        item.tag = tag;
        item.enabled = state >= 0;
        item.state = state > 0 ? NSControlStateValueOn : NSControlStateValueOff;
    }
}

void sm_menu_popup(const MenuEvent *e) {
    @autoreleasepool {
        NSView *v = windows[e->win].contentView;
        if (!v) return;
        popup = *e;
        menus[7].delegate = testing ? target : nil;
        NSPoint p = NSMakePoint(e->x, v.flipped ? e->y : NSMaxY(v.bounds) - e->y);
        [menus[7] popUpMenuPositioningItem:nil atLocation:p inView:v];
    }
}

void sm_menu_stop(void) {
    if (monitor) [NSEvent removeMonitor:monitor];
    monitor = nil;
    close(channel[0]); close(channel[1]);
}

@implementation MenuTarget
- (void)selectCommand:(NSMenuItem *)sender {
    MenuEvent e = sender.menu == menus[7] ? popup : (MenuEvent){.win = sm_menu_key()};
    e.tag = (int32_t)sender.tag;
    if (e.win) sendEventToBlood(e);
}

// In-process driver only. AppKit enters a nested event-tracking loop here.
- (void)menuWillOpen:(NSMenu *)m {
    uint64_t start = clock_gettime_nsec_np(CLOCK_MONOTONIC);
    fprintf(stderr, "tracking %s at w%d %.1f %.1f animation=%d\n",
        [m itemAtIndex:0].title.UTF8String, popup.win, popup.x, popup.y, popup.win == 1);
    NSTimer *timer = [NSTimer timerWithTimeInterval:0.12 repeats:NO block:^(NSTimer *unused) {
        (void)unused;
        if (popup.win == 1) [m cancelTracking];
        else [m cancelTrackingWithoutAnimation];
        [m performActionForItemAtIndex:0];
        fprintf(stderr, "tracking timer %.2f ms\n", (clock_gettime_nsec_np(CLOCK_MONOTONIC)-start)/1e6);
    }];
    [NSRunLoop.mainRunLoop addTimer:timer forMode:NSEventTrackingRunLoopMode];
    [NSRunLoop.mainRunLoop addTimer:timer forMode:NSRunLoopCommonModes];
}
@end

static void dump(FILE *out, NSMenu *menu, int depth) {
    for (NSMenuItem *i in menu.itemArray) {
        fprintf(out, "%*s%s", 2*depth, "", i.separatorItem ? "---" : i.title.UTF8String);
        if (i.keyEquivalent.length) fprintf(out, " [%s%s%s%s%s]",
            i.keyEquivalentModifierMask & NSEventModifierFlagCommand ? "Cmd+" : "",
            i.keyEquivalentModifierMask & NSEventModifierFlagControl ? "Ctrl+" : "",
            i.keyEquivalentModifierMask & NSEventModifierFlagShift ? "Shift+" : "",
            i.keyEquivalentModifierMask & NSEventModifierFlagOption ? "Opt+" : "", i.keyEquivalent.UTF8String);
        fprintf(out, "%s%s\n", i.enabled ? "" : " disabled", i.state == NSControlStateValueOn ? " checked" : "");
        if (i.submenu) dump(out, i.submenu, depth+1);
    }
}

static void probes(void) {
    NSView *view = [NSView new];
    [view registerForDraggedTypes:@[NSPasteboardTypeFileURL]];
    NSRange miss = [NSSpellChecker.sharedSpellChecker checkSpellingOfString:@"zxqvvzz" startingAt:0];
    fprintf(stderr, "status=%d openURLs=%d fileTypes=%zu tabAPI=%d autoTabs=%d share=%d print=%d spellLength=%zu dark=%s services=%d sparkle=%d\n",
        [NSStatusBar.systemStatusBar respondsToSelector:@selector(statusItemWithLength:)],
        [NSApp.delegate respondsToSelector:@selector(application:openURLs:)], view.registeredDraggedTypes.count,
        [windows[1] respondsToSelector:@selector(addTabbedWindow:ordered:)], NSWindow.allowsAutomaticWindowTabbing,
        [[NSSharingServicePicker alloc] initWithItems:@[@"sample"]] != nil,
        [NSPrintOperation printOperationWithView:view] != nil, miss.length, NSApp.effectiveAppearance.name.UTF8String,
        [NSApp respondsToSelector:@selector(setServicesMenu:)], NSClassFromString(@"SPUStandardUpdaterController") != nil);
}

static void choose(NSMenu *m, NSString *title) {
    NSInteger i = [m indexOfItemWithTitle:title];
    if (i < 0) { fprintf(stderr, "missing %s\n", title.UTF8String); exit(3); }
    [m performActionForItemAtIndex:i];
}

static void click(int win, int x, int y, BOOL ctrl) {
    NSWindow *w = windows[win];
    NSPoint p = [w.contentView convertPoint:NSMakePoint(x, NSHeight(w.contentView.bounds)-y) toView:nil];
    [NSApp postEvent:[NSEvent mouseEventWithType:ctrl ? NSEventTypeLeftMouseDown : NSEventTypeRightMouseDown
        location:p modifierFlags:ctrl ? NSEventModifierFlagControl : 0 timestamp:NSProcessInfo.processInfo.systemUptime
        windowNumber:w.windowNumber context:nil eventNumber:1 clickCount:1 pressure:1] atStart:NO];
}

void sm_menu_report(const MenuEvent *e, int32_t ticks) {
    fprintf(stderr, "update w%d tag=%d delay=%.3f ms ticks=%d\n", e->win, e->tag,
        (clock_gettime_nsec_np(CLOCK_MONOTONIC)-e->stamp)/1e6, ticks);
}

static void snapshot(const char *name) {
    FILE *out = fopen(name, "w");
    if (!out) exit(4);
    NSArray *tops = [NSApp.mainMenu.itemArray valueForKey:@"title"];
    if (![tops isEqual:@[@"SimpleMD Blood", @"File", @"Edit", @"Format", @"View", @"Window", @"Help"]] ||
        ![[NSApp.mainMenu itemWithTitle:@"Format"].submenu itemWithTitle:@"Table"].submenu) exit(9);
    dump(out, NSApp.mainMenu, 0);
    fclose(out);
}

#include <mach/mach.h>
static task_power_info_data_t power(void) {
    task_power_info_data_t info;
    mach_msg_type_number_t n = TASK_POWER_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_POWER_INFO, (task_info_t)&info, &n) != KERN_SUCCESS) exit(10);
    return info;
}

static void idleSample(void) {
    task_power_info_data_t before = power();
    clock_t cpu = clock();
    uint64_t start = clock_gettime_nsec_np(CLOCK_MONOTONIC);
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 60*NSEC_PER_SEC), dispatch_get_main_queue(), ^{
        double span = (clock_gettime_nsec_np(CLOCK_MONOTONIC)-start)/1e9;
        task_power_info_data_t after = power();
        fprintf(stderr, "single idle %.3f s cpu %.4f%% interrupt_wakes=%llu platform_idle_wakes=%llu\n",
            span, 100.0*(clock()-cpu)/CLOCKS_PER_SEC/span, after.task_interrupt_wakeups-before.task_interrupt_wakeups,
            after.task_platform_idle_wakeups-before.task_platform_idle_wakeups);
        sendEventToBlood((MenuEvent){.win=1, .tag=-1});
    });
}

void sm_menu_drive(int32_t step) {
    @autoreleasepool {
        NSMenu *bar = NSApp.mainMenu;
        NSMenu *file = [bar itemWithTitle:@"File"].submenu;
        NSMenu *recent = [file itemWithTitle:@"Open Recent"].submenu;
        NSMenu *view = [bar itemWithTitle:@"View"].submenu;
        switch (step) {
        case -4:
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC), dispatch_get_main_queue(), ^{ idleSample(); });
            break;
        case -3: {
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 20*NSEC_PER_MSEC), dispatch_get_main_queue(), ^{
                choose(file, @"Open…");
            });
            break;
        }
        case -2:
            [NSNotificationCenter.defaultCenter addObserverForName:NSApplicationWillFinishLaunchingNotification
                object:nil queue:nil usingBlock:^(NSNotification *note) {
                    (void)note;
                    fprintf(stderr, "willFinish delegate=%s openURLs=%d\n", object_getClassName(NSApp.delegate),
                        [NSApp.delegate respondsToSelector:@selector(application:openURLs:)]);
                }];
            break;
        case -1:
            snapshot("build/initial.txt");
            [windows[2] makeKeyAndOrderFront:nil];
            for (NSString *name in @[@"Select All", @"Copy", @"Cut", @"Paste", @"Undo"])
                choose([bar itemWithTitle:@"Edit"].submenu, name);
            break;
        case 0:
            probes();
            fprintf(stderr, "key=%d scale=%.1f\n", sm_menu_key(), windows[2].backingScaleFactor);
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 250*NSEC_PER_MSEC), dispatch_get_main_queue(), ^{
                clock_t cpu = clock();
                uint64_t start = clock_gettime_nsec_np(CLOCK_MONOTONIC);
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC), dispatch_get_main_queue(), ^{
                    double span = (clock_gettime_nsec_np(CLOCK_MONOTONIC)-start)/1e9;
                    fprintf(stderr, "idle %.3f s cpu %.3f%%\n", span, 100.0*(clock()-cpu)/CLOCKS_PER_SEC/span);
                    [NSApp postEvent:[NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint
                        modifierFlags:NSEventModifierFlagCommand timestamp:NSProcessInfo.processInfo.systemUptime
                        windowNumber:windows[2].windowNumber context:nil characters:@"l" charactersIgnoringModifiers:@"l"
                        isARepeat:NO keyCode:37] atStart:NO];
                });
            });
            break;
        case 1:
            if (![file itemWithTitle:@"Unlock Tab"] || [file itemWithTitle:@"Save"].enabled ||
                ![recent itemWithTitle:@"No Recent Files"]) exit(5);
            choose(file, @"Open…");
            break;
        case 2:
            if (![recent itemWithTitle:@"Field notes.md"]) exit(6);
            choose(view, @"Wrap Source Lines");
            break;
        case 3:
            if ([view itemWithTitle:@"Wrap Source Lines"].state != NSControlStateValueOn) exit(7);
            snapshot("build/changed.txt");
            [windows[1] makeKeyAndOrderFront:nil];
            click(1, 50, 86, NO);
            break;
        case 4:
            if (![file itemWithTitle:@"Lock for Review"] || ![file itemWithTitle:@"Save"].enabled) exit(8);
            click(2, 50, 130, YES);
            break;
        case 5: click(1, 300, 130, NO); break;
        case 6:
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 200*NSEC_PER_MSEC), dispatch_get_main_queue(), ^{
                click(2, 50, 130, NO);
            });
            break;
        }
    }
}
