// Exercise the production menu bar button with inert AppKit receivers.
// No status item, application activation, window or global input.
#import <AppKit/AppKit.h>
#include <assert.h>
#include <unistd.h>
#include <stdatomic.h>
static atomic_bool attached;

@interface Document : NSObject
@property BOOL visible, document;
@property int hidden, shown;
@end
@implementation Document
- (BOOL)isVisible { return self.visible; }
- (void)orderOut:(id)sender { assert(!sender); self.hidden++; self.visible=NO; }
- (void)makeKeyAndOrderFront:(id)sender { assert(!sender); self.shown++; self.visible=YES; }
@end

@interface Desktop : NSObject
@property BOOL active;
@property Document *keyWindow;
@property NSArray *orderedWindows, *windows;
@property int activations;
@property NSApplicationActivationPolicy policy;
@end
@implementation Desktop
- (BOOL)setActivationPolicy:(NSApplicationActivationPolicy)policy { self.policy=policy; return YES; }
- (BOOL)isActive { return self.active; }
- (NSEvent *)currentEvent { return nil; }
- (void)activateIgnoringOtherApps:(BOOL)flag { assert(flag); self.activations++; }
@end

@interface Button : NSObject
@property id target;
@property SEL action;
@property NSImage *image;
@property NSString *toolTip;
@property NSEventMask events;
@end
static Button *button;
@implementation Button
+ (instancetype)systemStatusBar { return button; }
- (void)removeStatusItem:(NSStatusItem *)item {
    assert((id)item==self);
    self.target=nil;
}
- (NSStatusItem *)statusItemWithLength:(CGFloat)length {
    assert(length==NSSquareStatusItemLength);
    return (id)self;
}
- (NSStatusBarButton *)button { return (id)self; }
- (NSInteger)sendActionOn:(NSEventMask)events { self.events=events; return 0; }
@end

@interface SmTarget : NSObject
@end
@implementation SmTarget
- (void)pick:(NSMenuItem *)item { (void)item; abort(); }
@end
static SmTarget *target;
static Desktop *desktop;
static BOOL privateFind;
static NSMenu *recent, *menu;
static int newWindows;
static void add(int kind,int tag,uint64_t host,NSString *text) {
    assert(kind==1 && tag==2 && !host && !text);
    newWindows++;
}
static NSWindow *current(void) { return (id)desktop.keyWindow; }
static uint64_t host_of(NSWindow *window) { return ((Document *)(id)window).document; }
static BOOL desktopServices(void) { return NO; }
static NSWindow *window_of(uint64_t host) { (void)host; abort(); }
static NSView *blood_ui_editor_view(uint64_t host) { (void)host; abort(); }
static NSString *text_of(const uint8_t *bytes,size_t n) { (void)bytes; (void)n; abort(); }

#undef NSApp
#define NSApp ((NSApplication *)(id)desktop)
#define NSStatusBar Button
#include "../native/app_menus.inc"
#undef NSStatusBar
#undef NSApp

static void click(void) {
    assert(button.target==target && button.action==@selector(showStatus:));
    assert(button.events & NSEventMaskLeftMouseUp);
    [target showStatus:(id)button];
}

int main(void) {
    @autoreleasepool {
        (void)dockForApp;
        (void)listenForWindows;
        desktop=[Desktop new];
        button=[Button new];
        target=[SmTarget new];
        assert(!atomic_load(&attached));
        sm_background(1);
        assert(atomic_load(&attached));
        assert(desktop.policy==NSApplicationActivationPolicyAccessory);
        sm_background(0);
        assert(desktop.policy==NSApplicationActivationPolicyRegular);
        sm_status_menu(1,0,0,0);
        Document *note=[Document new], *settings=[Document new], *other=[Document new];
        note.document=other.document=YES;
        desktop.active=note.visible=YES;
        desktop.keyWindow=note;
        desktop.windows=@[settings,note];
        click();
        assert(note.hidden==1 && !note.visible && !note.shown && !desktop.activations);
        desktop.keyWindow=nil;
        click();
        assert(note.shown==1 && note.visible && desktop.activations==1);
        desktop.keyWindow=note;
        desktop.active=NO;
        click();
        assert(note.shown==2 && note.hidden==1 && note.visible && desktop.activations==2);
        desktop.active=settings.visible=YES;
        desktop.keyWindow=settings;
        desktop.orderedWindows=@[settings,other,note];
        click();
        assert(other.shown==1 && !settings.hidden && !settings.shown && note.shown==2 && !newWindows);
        desktop.windows=desktop.orderedWindows=@[settings];
        click();
        assert(newWindows==1 && !settings.hidden && !settings.shown);
        sm_status_menu(0,0,0,0);
        assert(!button.target);
        puts("Menu bar click hides the focused document, restores a hidden one and skips Settings.");
    }
}
