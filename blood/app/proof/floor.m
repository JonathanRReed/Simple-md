// Smallest comparison window. Keep the reader's inactive launch policy and clock.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#include <mach/mach_time.h>
#include <mach-o/dyld.h>

static uint64_t now(void) {
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    return (uint64_t)((__uint128_t)mach_absolute_time()*tb.numer/tb.denom);
}

int main(void) {
    @autoreleasepool {
        uint64_t entry=now();
        [NSApplication sharedApplication];
        uint64_t app=now();
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        [NSNotificationCenter.defaultCenter addObserverForName:NSApplicationDidBecomeActiveNotification
            object:nil queue:nil usingBlock:^(NSNotification *note) {
                (void)note;
                fprintf(stderr,"Drive stopped: active 1\n");
                exit(1);
            }];
        if (getenv("SMD_MENU")) {
            NSMenu *menu = [NSMenu new];
            NSMenuItem *item = [menu addItemWithTitle:@"File" action:NULL keyEquivalent:@""];
            item.submenu = [[NSMenu alloc] initWithTitle:@"File"];
            [item.submenu addItemWithTitle:@"Close" action:@selector(performClose:) keyEquivalent:@"w"];
            NSApp.mainMenu = menu;
        }
        [NSApp finishLaunching];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        uint64_t ready=now();
        NSWindow *w=[[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,900,820)
            styleMask:getenv("SMD_TITLE") ? NSWindowStyleMaskTitled | NSWindowStyleMaskClosable |
                NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable | NSWindowStyleMaskFullSizeContentView :
                NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
        uint64_t window=now();
        w.level=NSNormalWindowLevel-1;
        CATextLayer *text=[CATextLayer layer];
        text.frame=w.contentView.bounds;
        text.contentsScale=w.backingScaleFactor;
        text.backgroundColor=NSColor.whiteColor.CGColor;
        text.foregroundColor=NSColor.blackColor.CGColor;
        text.fontSize=19;
        text.string=@"The cabin stood at the far side of the lake.";
        w.contentView.layer=text;
        w.contentView.wantsLayer=YES;
        [w orderBack:nil];
        [text display];
        [CATransaction flush];
        fprintf(stderr,"floor %llu %llu %llu %llu\nreadable %llu\n",entry,app,ready,window,now());
        for (uint32_t i=0;i<_dyld_image_count();i++) {
            const char *file=_dyld_get_image_name(i);
            if (file && strstr(file,"/Metal.framework/")) fprintf(stderr,"framework %s\n",file);
        }
        return NSApp.active;
    }
}
