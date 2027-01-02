// What the app asks of AppKit besides a window: menus, files that the system opens, drops, panels,
// tabs, light and dark, and changes of files. Everything the user does arrives as an order in one list,
// which the main loop empties. No document is read here.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#import <QuartzCore/QuartzCore.h>
#include "window_frame.h"
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <objc/runtime.h>
#include <stdatomic.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>

// The shared Mac host also serves clients that do not link the rasterizer.
bool ui_cpu_documents(void) {
    const char *choice = getenv("SIMPLEMD_BLOOD_DRAW");
    return !choice || strcmp(choice, "metal") != 0;
}

extern void blood_ui_prepare_documents(bool);
extern void blood_ui_document_menus(void);
extern void blood_ui_document_shortcuts(int (*)(NSMenu *, NSEvent *));
extern void blood_ui_suspend_document(uint64_t, bool);
extern void blood_ui_capture_document(uint64_t);
extern NSView *blood_ui_editor_view(uint64_t host);
extern void *blood_mac_nswindow(uint64_t host);

typedef struct {
    uint32_t kind; // 1 menu, 2 open a path, 3 light or dark, 4 the Dock icon, 5 a file changed
    int32_t tag;
    uint64_t host;
    uint64_t len; // Of the text that comes with it.
} SmOrder;

@interface SmItem : NSObject { @public SmOrder order; NSString *text; }
@end
@implementation SmItem
@end

@interface SmTarget : NSObject <NSMenuDelegate>
@end

static char HostKey;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static NSMutableArray<SmItem *> *orders;
static SmTarget *target;
static NSMenu *menu; // The one that items are added to.
static NSMenu *recent;
static NSPasteboard *testBoard, *testFindBoard;
static BOOL privateFind;
static __weak NSWindow *testWindow;
static BOOL keysWait; // Set by the step `keys`: only a window's own check may take a key.
static BOOL screensAsleep;
static NSString *panelPath;
static BOOL panelApproved, replacementConfirmed;
static NSInteger popupTag;
static void releaseBoard(void) { @autoreleasepool { [testBoard releaseGlobally]; [testFindBoard releaseGlobally]; } }
static NSWindow *current(void) { return testBoard ? testWindow : NSApp.keyWindow; }
// When a dialog or a window closes, AppKit leaves the keyboard with no window, and typing would go nowhere until a click.
static NSModalResponse keepKeys(NSModalResponse (^dialog)(void)) {
    NSWindow *before = NSApp.keyWindow;
    NSResponder *field = before.firstResponder;
    // A text field types through a view that AppKit takes away again.
    if ([field isKindOfClass:NSTextView.class] && [(NSTextView *)field isFieldEditor])
        field = (NSResponder *)[(NSTextView *)field delegate];
    NSModalResponse answer = dialog();
    if (before.visible && before.onActiveSpace) {
        [before makeKeyWindow];
        if (before.firstResponder == before && field) [before makeFirstResponder:field];
    }
    return answer;
}
static NSMutableDictionary<NSNumber *, NSArray *> *watches;

// Before the first attachment the main thread will drain both queues
// without sleeping. Do not post to NSApp while it is being initialized.
static atomic_bool attached;
void sm_wake(void) {
    if (!atomic_load(&attached)) return;
    @autoreleasepool {
        NSEvent *e = [NSEvent otherEventWithType:NSEventTypeApplicationDefined location:NSZeroPoint modifierFlags:0
            timestamp:0 windowNumber:0 context:nil subtype:0 data1:0 data2:0];
        [NSApp postEvent:e atStart:NO];
    }
}

static void add(uint32_t kind, int32_t tag, uint64_t host, NSString *text) {
    SmItem *i = [SmItem new];
    i->order = (SmOrder){ .kind = kind, .tag = tag, .host = host };
    i->text = text;
    pthread_mutex_lock(&lock);
    if (kind == 5) {
        for (SmItem *pending in orders) {
            if (pending->order.kind == kind && pending->order.tag == tag) {
                pthread_mutex_unlock(&lock);
                return;
            }
        }
    }
    if (!orders) orders = [NSMutableArray new];
    [orders addObject:i];
    pthread_mutex_unlock(&lock);
    sm_wake();
}

static NSString *testNextOpen;
uint32_t sm_take(SmOrder *out, uint8_t *text, size_t cap) {
    @autoreleasepool {
        pthread_mutex_lock(&lock);
        SmItem *i = orders.firstObject;
        if (i) [orders removeObjectAtIndex:0];
        pthread_mutex_unlock(&lock);
        if (!i) return 0;
        *out = i->order;
        if (privateFind && out->kind==2 && testNextOpen) {
            add(2,0,0,testNextOpen);
            testNextOpen=nil;
        }
        const char *s = i->text.UTF8String;
        size_t n = s ? strlen(s) : 0;
        if (n <= cap) { if (n) memcpy(text, s, n); out->len = n; }
        return 1;
    }
}

static NSWindow *window_of(uint64_t host) { return host ? (__bridge NSWindow *)blood_mac_nswindow(host) : nil; }

static uint64_t host_of(NSWindow *w) {
    // A closed window can remain in NSApp.windows until its autorelease
    // pool drains. The shell clears its delegate before closing it.
    return w.delegate ? [objc_getAssociatedObject(w, &HostKey) unsignedLongLongValue] : 0;
}

static NSString *text_of(const uint8_t *s, size_t n) {
    return [[NSString alloc] initWithBytes:s ?: (const uint8_t *)"" length:n encoding:NSUTF8StringEncoding] ?: @"";
}

void sm_test_open(const uint8_t *first,size_t n,const uint8_t *second,size_t m) {
    if (!privateFind || !n) return;
    testNextOpen=m ? text_of(second,m) : nil;
    add(2,0,0,text_of(first,n));
}

static void installCommandDialog(void);
@implementation SmTarget
- (void)visibility:(NSNotification *)note {
    if (host_of(note.object)) sm_wake();
}
- (void)closeTab:(NSMenuItem *)sender {
    NSWindow *w=current();
    if (NSApp.modalWindow || w.attachedSheet) return;
    if ([w isKindOfClass:NSClassFromString(@"SmSettingsWindow")]) { [w performClose:sender]; return; }
    add(1,101,host_of(w),nil);
}
- (BOOL)validateMenuItem:(NSMenuItem *)item {
    if (item.action != @selector(closeTab:)) return item.enabled;
    NSWindow *w = current();
    return w && !NSApp.modalWindow && !w.attachedSheet && (w.styleMask & NSWindowStyleMaskClosable);
}
- (void)pick:(NSMenuItem *)sender {
    NSWindow *w=current();
    if (NSApp.modalWindow || w.attachedSheet) return;
    if ([w isKindOfClass:NSClassFromString(@"SmSettingsWindow")] && ![@[@309,@3,@97,@7,@311,@331,@332] containsObject:@(sender.tag)]) return;
    if (host_of(w) && [(id<NSTextInputClient>)blood_ui_editor_view(host_of(w)) hasMarkedText]) return;
    if (sender.tag == -6) {
        if (!privateFind) installCommandDialog();
        return;
    }
    if (sender.representedObject) add(2, 0, host_of(current()), sender.representedObject);
    else add(1, (int32_t)sender.tag, host_of(current()), nil);
}
- (void)observeValueForKeyPath:(NSString *)path ofObject:(id)o change:(NSDictionary *)c context:(void *)x {
    (void)path; (void)o; (void)c; (void)x;
    add(3, 0, 0, nil);
}
@end

#include "services.inc"
#include "app_menus.inc"

// When macOS starts the app to open a file, it holds back every window that shows before the start is over, for about
// five seconds. Ordering those windows once more afterwards puts them on the screen at once. Until then AppKit doesn't
// know which one is in front, so they go in the order they were opened, and the one with the keyboard goes last.
static BOOL started, startedWithFile;
static void finished(void) {
    started = YES;
    if (!startedWithFile) return;
    dispatch_async(dispatch_get_main_queue(), ^{
        NSArray<NSSortDescriptor *> *opened = @[[NSSortDescriptor sortDescriptorWithKey:@"windowNumber" ascending:YES]];
        for (NSWindow *w in [NSApp.windows sortedArrayUsingDescriptors:opened]) if (w.visible && w.canBecomeMainWindow) [w orderFront:nil];
        [NSApp.keyWindow orderFront:nil];
    });
}

static void open_urls(id me, SEL what, NSApplication *app, NSArray<NSURL *> *urls) {
    (void)me; (void)what; (void)app;
    if (!started) startedWithFile = YES;
    for (NSURL *u in urls) {
        if (u.isFileURL) add(2,0,0,u.path);
        else if ([u.scheme.lowercaseString isEqual:@"simplemd-blood"]) add(27,0,0,u.absoluteString);
    }
}

static BOOL reopen(id me, SEL what, NSApplication *app, BOOL seen) {
    (void)me; (void)what; (void)app;
    if (!seen) add(4, 0, 0, nil);
    return YES;
}

static NSArray<NSURL *> *dropped(id<NSDraggingInfo> info) {
    return [info.draggingPasteboard readObjectsForClasses:@[NSURL.class] options:@{NSPasteboardURLReadingFileURLsOnlyKey: @YES}];
}

static NSDragOperation drag_in(id me, SEL what, id<NSDraggingInfo> info) {
    (void)me; (void)what;
    return dropped(info).count ? NSDragOperationCopy : NSDragOperationNone;
}

static NSDragOperation drag_position(NSView *view, SEL action, id<NSDraggingInfo> info) {
    (void)action;
    if (![info respondsToSelector:@selector(draggingLocation)]) return NSDragOperationCopy;
    NSPoint point=[view convertPoint:info.draggingLocation fromView:nil];
    add(20,(int32_t)lround(point.x*16),host_of(view.window),@((int32_t)lround(point.y*16)).stringValue);
    return NSDragOperationCopy;
}
static void drag_exit(NSView *view, SEL action, id<NSDraggingInfo> info) {
    (void)action; (void)info;
    add(20,-1,host_of(view.window),nil);
}

static BOOL drop(NSView *me, SEL what, id<NSDraggingInfo> info) {
    (void)what;
    NSArray<NSURL *> *urls = dropped(info);
    drag_position(me,what,info);
    for (NSURL *u in urls) {
        if (u.hasDirectoryPath) {
            add(8,1,host_of(me.window),u.path);
            continue;
        }
        NSString *ext = u.pathExtension;
        if (ext.length && [[UTType typeWithFilenameExtension:ext] conformsToType:UTTypeImage]) {
            add(8,2,host_of(me.window),u.path);
            continue;
        }
        add(8,0,host_of(me.window),u.path);
    }
    drag_exit(me,what,info);
    return urls.count > 0;
}

// Add missing methods only. An editor that accepts a drop owns that action.
static void installDropHandlers(Class view) {
    class_addMethod(view, @selector(draggingEntered:), (IMP)drag_in, "Q@:@");
    class_addMethod(view, @selector(draggingUpdated:), (IMP)drag_position, "Q@:@");
    class_addMethod(view, @selector(draggingExited:), (IMP)drag_exit, "v@:@");
    class_addMethod(view, @selector(performDragOperation:), (IMP)drop, "c@:@");
}

// AppKit can wait for a previous menu flash before dispatching a shortcut.
// Route exact matches for Open, tab numbers and views to the same target.
// Keep AppKit's menu order, layout fallbacks and responder-chain actions.
// Command with Up or Down moves the cursor in order with the letters around it, so it stays out of the menu's queue.
static int documentShortcut(NSMenu *menu, NSEvent *event) {
    NSEventModifierFlags mods=event.modifierFlags & NSEventModifierFlagDeviceIndependentFlagsMask;
    NSString *key=event.charactersIgnoringModifiers;
    if (key.length!=1) return 0;
    unichar c=[key characterAtIndex:0];
    if ((c==NSUpArrowFunctionKey || c==NSDownArrowFunctionKey) &&
        (mods & ~(NSEventModifierFlagFunction|NSEventModifierFlagNumericPad|NSEventModifierFlagCapsLock))==NSEventModifierFlagCommand) return 2;
    if (!(mods==NSEventModifierFlagCommand && (c=='o' || (c>='1' && c<='9'))) &&
        !(mods==(NSEventModifierFlagCommand|NSEventModifierFlagOption) && c>='0' && c<='3')) return 0;
    for (NSMenuItem *item in menu.itemArray) {
        if (item.keyEquivalentModifierMask!=mods || ![item.keyEquivalent isEqual:key]) continue;
        if (item.target!=target || item.action!=@selector(pick:) || !item.enabled ||
            (item.hidden && !item.allowsKeyEquivalentWhenHidden)) return 0;
        [target pick:item];
        return 1;
    }
    return 0;
}

// Before the first window: files that Finder opens arrive while the app starts.
void sm_start(uint32_t testing) {
    @autoreleasepool {
        // Let the defaults service connect while we read the profile.
        // sm_dark still reads the current appearance before the first layout.
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
            @autoreleasepool { (void)[NSUserDefaults.standardUserDefaults stringForKey:@"AppleInterfaceStyle"]; }
        });
        // Initialize CoreText without guessing the user's font or sharing
        // the main thread's shaper, glyph cache or layout.
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
            @autoreleasepool {
                CTFontRef system = CTFontCreateUIFontForLanguage(kCTFontUIFontSystem, 0, NULL);
                if (system) CFRelease(system);
            }
        });
        blood_ui_prepare_documents(testing == 1);
        privateFind = testing != 0;
        if (privateFind) atexit(releaseBoard);
        if (testing == 1) {
            testBoard = [NSPasteboard pasteboardWithUniqueName];
            // Catch even a brief activation between scripted steps.
            [NSNotificationCenter.defaultCenter addObserverForName:NSApplicationDidBecomeActiveNotification
                object:nil queue:nil usingBlock:^(NSNotification *note) {
                    (void)note;
                    fprintf(stderr, "Drive stopped: active 1\n");
                    exit(1);
                }];
        }
        target = [SmTarget new];
        blood_ui_document_shortcuts(documentShortcut);
        if (desktopServices()) {
            [NSNotificationCenter.defaultCenter addObserverForName:NSApplicationDidBecomeActiveNotification
                object:nil queue:nil usingBlock:^(NSNotification *note) { (void)note; add(26,0,0,nil); }];
        }
        listenForWindows();
        if (!privateFind) [NSNotificationCenter.defaultCenter addObserverForName:NSApplicationDidFinishLaunchingNotification
            object:nil queue:nil usingBlock:^(NSNotification *note) { (void)note; finished(); }];
        Class c = objc_getClass("UiAppDelegate");
        class_replaceMethod(c,@selector(applicationDockMenu:),(IMP)dockForApp,"@@:@");
        class_addMethod(c, @selector(application:openURLs:), (IMP)open_urls, "v@:@@");
        class_replaceMethod(c, @selector(applicationShouldHandleReopen:hasVisibleWindows:), (IMP)reopen, "c@:@c");
    }
}

uint32_t sm_increase_contrast(void) {
    if (privateFind && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && getenv("SIMPLEMD_BLOOD_TEST_CONTRAST")) return 1;
    return NSWorkspace.sharedWorkspace.accessibilityDisplayShouldIncreaseContrast;
}

uint32_t sm_always_scroll(void) { return NSScroller.preferredScrollerStyle==NSScrollerStyleLegacy; }
uint32_t sm_reduce_motion(void) {
    const char *setting=getenv("SIMPLEMD_BLOOD_TEST_REDUCE");
    if (privateFind && setting && getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) return !strcmp(setting,"1");
    return NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceMotion;
}

uint64_t sm_seconds(void) { return (uint64_t)time(NULL); }

uint32_t sm_accent(void) {
    if (privateFind && getenv("SIMPLEMD_BLOOD_TEST_ACCENT")) return 0xc04012;
    NSColor *c = [NSColor.controlAccentColor colorUsingColorSpace:NSColorSpace.sRGBColorSpace];
    if (!c) return 0x007aff;
    return (uint32_t)round(c.redComponent*255)<<16 | (uint32_t)round(c.greenComponent*255)<<8 |
           (uint32_t)round(c.blueComponent*255);
}

uint32_t sm_dark(void) {
    @autoreleasepool {
        if (!NSApp) return [[NSUserDefaults.standardUserDefaults stringForKey:@"AppleInterfaceStyle"] isEqualToString:@"Dark"];
        NSString *n = [NSApp.effectiveAppearance bestMatchFromAppearancesWithNames:@[NSAppearanceNameAqua, NSAppearanceNameDarkAqua]];
        return [n isEqualToString:NSAppearanceNameDarkAqua];
    }
}

// A window that the shell opened: it takes drops, shows its title, and can become a tab of another.
static void fitDocument(NSWindow *w);
static void updateFilename(NSWindow *w);
void sm_attach(uint64_t host) {
    atomic_store(&attached, true);
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w) return;
        objc_setAssociatedObject(w, &HostKey, @(host), OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        static BOOL once;
        NSView *v = blood_ui_editor_view(host);
        if (!once) {
            once = YES;
            [NSNotificationCenter.defaultCenter addObserver:target selector:@selector(visibility:)
                name:NSWindowDidChangeOcclusionStateNotification object:nil];
            [NSNotificationCenter.defaultCenter addObserverForName:NSWindowDidResignKeyNotification
                object:nil queue:nil usingBlock:^(NSNotification *note) {
                    NSWindow *left = note.object;
                    dispatch_async(dispatch_get_main_queue(),^{
                        // Spotlight and the like take the keyboard too, but then the window is still there.
                        if (left.visible || !NSApp.active || NSApp.keyWindow || NSApp.modalWindow) return;
                        for (NSWindow *window in NSApp.orderedWindows) {
                            // Never a note on another desktop: words would land where nobody sees them.
                            if (!window.visible || !window.onActiveSpace || !window.canBecomeMainWindow) continue;
                            [window makeKeyWindow];
                            return;
                        }
                    });
                }];
            for (NSString *event in @[NSWindowDidEnterFullScreenNotification,NSWindowDidExitFullScreenNotification]) {
                [NSNotificationCenter.defaultCenter addObserverForName:event object:nil queue:nil usingBlock:^(NSNotification *note) {
                    if (host_of(note.object)) fitDocument(note.object);
                }];
            }
            installDropHandlers(v.class);
            NSNotificationCenter *workspace = NSWorkspace.sharedWorkspace.notificationCenter;
            [workspace addObserverForName:NSWorkspaceAccessibilityDisplayOptionsDidChangeNotification
                object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
                    (void)note;
                    add(3,0,0,nil);
                }];
            [workspace addObserverForName:NSWorkspaceScreensDidSleepNotification object:nil
                queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
                    (void)note;
                    screensAsleep = YES;
                    sm_wake();
                }];
            [workspace addObserverForName:NSWorkspaceScreensDidWakeNotification object:nil
                queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
                    (void)note;
                    screensAsleep = NO;
                    sm_wake();
                }];
            [NSApp addObserver:target forKeyPath:@"effectiveAppearance" options:0 context:NULL];
        }
        [v registerForDraggedTypes:@[NSPasteboardTypeFileURL]];
        w.titleVisibility = NSWindowTitleHidden;
        w.titlebarAppearsTransparent = YES;
        w.titlebarSeparatorStyle = NSTitlebarSeparatorStyleNone;
        w.tabbingMode = NSWindowTabbingModeDisallowed;
        w.excludedFromWindowsMenu = YES;
        fitDocument(w);
    }
}

void sm_show_follow(uint64_t host) {
    if (privateFind) { fprintf(stderr,"follow: show without activation\n"); return; }
    [window_of(host) orderFront:nil];
}

void sm_front(uint64_t host) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (testBoard) {
            testWindow = w;
            w.level = NSNormalWindowLevel - 1;
            [w orderBack:nil];
        } else [w makeKeyAndOrderFront:nil];
    }
}

// macOS calls a new window visible only some frames after it shows. Until then,
// for a second at most, it counts as visible: its page is already drawn.
static BOOL on_screen(NSWindow *w) {
    static char ShownKey;
    if (!w.isVisible) return NO;
    NSNumber *since = objc_getAssociatedObject(w, &ShownKey);
    BOOL seen = (w.occlusionState & NSWindowOcclusionStateVisible) != 0;
    double now = NSProcessInfo.processInfo.systemUptime;
    if (!since || (seen && since.doubleValue)) {
        since = @(seen ? 0.0 : now);
        objc_setAssociatedObject(w, &ShownKey, since, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
    return seen || (since.doubleValue && now - since.doubleValue < 1);
}

// The inactive test window is deliberately behind other applications.
uint32_t sm_visible(uint64_t host) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w) return 1;
        // macOS ignores the first try while a test app still changes its policy.
        // "Hide Others" also hides a test app, which must go on drawing.
        BOOL hidden = NSApp.hidden && !testBoard;
        BOOL awake = !screensAsleep && !hidden && !w.isMiniaturized;
        if (awake && testBoard && w == testWindow && !w.visible) [w orderBack:nil];
        BOOL visible = awake && (testBoard ? (!testWindow || w == testWindow) :
            on_screen(w));
        blood_ui_suspend_document(host, !visible);
        return visible;
    }
}

void sm_capture(uint64_t host) { blood_ui_capture_document(host); }

// The window that has the keyboard, or 0.
uint64_t sm_key(void) { return host_of(current()); }

void sm_title(uint64_t host, const uint8_t *title, size_t n, const uint8_t *path, size_t m) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        w.title = text_of(title, n);
        w.representedURL = m ? [NSURL fileURLWithPath:text_of(path, m)] : nil;
        updateFilename(w);
    }
}

// The reader already fills the window. Hide only the title strip that
// contains its close button. Never detach a tab or hide the content view.
static NSView *titleStrip(NSWindow *w) {
    NSView *frame = w.contentView.superview;
    NSView *strip = [w standardWindowButton:NSWindowCloseButton];
    while (strip && strip.superview != frame) strip = strip.superview;
    if (!frame || !strip || strip == w.contentView || strip.frame.size.height > 160) return nil;
    return strip;
}

static NSMenuItem *find_item(NSMenu *m, int32_t tag);
// Probe stored pins without opening their documents or blocking the first frame.
void sm_probe_pin(uint64_t host,int32_t index,const uint8_t *raw,size_t n) {
    @autoreleasepool {
        NSString *path=text_of(raw,n);
        static NSOperationQueue *queue;
        if (!queue) { queue=[NSOperationQueue new]; queue.maxConcurrentOperationCount=4; }
        [queue addOperationWithBlock:^{
            int fd=open(path.fileSystemRepresentation,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOCTTY);
            struct stat st;
            BOOL ok=fd>=0 && !fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size<=64*1024*1024;
            if (fd>=0) close(fd);
            add(16,index,host,ok ? path : nil);
        }];
    }
}

#include "tabs.inc"

void sm_zen(uint64_t host, uint32_t enabled) {
    NSWindow *w = window_of(host);
    if (!w) return;

    titleStrip(w).hidden = enabled;
    tabsFor(w).hidden = enabled || tabsFor(w).count<2;
    fitDocument(w);
}

static CGFloat sheetTop(NSWindow *w) {
    if (!w || (w.styleMask & NSWindowStyleMaskFullScreen) || titleStrip(w).hidden) return 0;
    SmTabs *tabs=tabsFor(w);
    return titleHeight(w)+(tabs.superview && tabs.count>=2 ? 32 : 0);
}

static void fitDocument(NSWindow *w) {
    if (!w) return;
    CGFloat top=sheetTop(w);
    SmTabs *tabs=tabsFor(w);
    if (tabs.superview) {
        tabs.hidden=top==0 || tabs.count<2;
        if (!tabs.hidden) {
            NSRect bounds=w.contentView.bounds;
            tabs.frame=NSMakeRect(8,w.contentView.isFlipped?top-32:NSHeight(bounds)-top+4,NSWidth(bounds)-16,28);
            [tabs reveal];
        }
    }
    layoutDocument(blood_ui_editor_view(host_of(w)),top);
}

// Unlike hosts with painted controls, AppKit places the entire title
// strip above the document view, outside the reader's coordinates.
float sm_top(uint64_t host) {
    fitDocument(window_of(host));
    return 0;
}

void sm_frame(uint64_t host, float *f, size_t n) {
    NSWindow *w = window_of(host);
    if (!w || n < 4) return;
    NSRect r = w.frame;
    f[0] = (float)r.origin.x; f[1] = (float)r.origin.y; f[2] = (float)r.size.width; f[3] = (float)r.size.height;
}

// Puts a window where one was, if that is still on a screen.
void sm_place(uint64_t host, const float *f, size_t n) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w || n < 4) return;
        NSRect r = NSMakeRect(f[0], f[1], f[2], f[3]);
        for (NSScreen *s in NSScreen.screens) {
            if (usablePosition(r,s.visibleFrame)) { [w setFrame:r display:NO]; return; }
        }
    }
}

// A menu in the bar, made or emptied, to add items to. With `under` it is a submenu of the last one.
void sm_menu(const uint8_t *title, size_t n, int32_t at, uint32_t under) {
    @autoreleasepool {
        NSString *t = text_of(title, n);
        NSMenu *bar = under ? menu : NSApp.mainMenu;
        NSMenu *m = [[NSMenu alloc] initWithTitle:t];
        m.autoenablesItems = NO;
        NSMenuItem *old = nil;
        for (NSMenuItem *i in bar.itemArray) if ([i.submenu.title isEqualToString:t]) old = i;
        if (!old) {
            old = [[NSMenuItem alloc] initWithTitle:t action:NULL keyEquivalent:@""];
            [bar insertItem:old atIndex:at < 0 || at > bar.numberOfItems ? bar.numberOfItems : at];
        }
        old.submenu = m;
        menu = m;
        if (under == 2) recent = m;
    }
}

// Goes on with a menu that is there already, like the one of windows.
void sm_menu_again(const uint8_t *title, size_t n) {
    @autoreleasepool {
        blood_ui_document_menus();
        NSString *t = text_of(title, n);
        for (NSMenuItem *i in NSApp.mainMenu.itemArray) if ([i.submenu.title isEqualToString:t]) menu = i.submenu;
        if (menu == NSApp.windowsMenu) {
            menu.delegate = target;
            for (NSMenuItem *item in menu.itemArray) {
                if (item.action != @selector(performClose:) || ![item.keyEquivalent isEqual:@"w"]) continue;
                item.title = @"Close Tab";
                item.action = @selector(closeTab:);
                item.target = target;
            }
        }
    }
}

// Bits of `keys`: 1 Command, 2 Shift, 4 Option, 8 Control. No title is a line. A tag below 0 is an
// action of AppKit's own.
void sm_item(int32_t tag, const uint8_t *title, size_t n, const uint8_t *key, size_t m, uint32_t keys) {
    @autoreleasepool {
        if (!n) { [menu addItem:NSMenuItem.separatorItem]; return; }
        SEL own = tag == -1 ? @selector(about:) : tag == -4 ? @selector(toggleFullScreen:) :
            tag == -5 ? @selector(arrangeInFront:) : @selector(pick:);
        NSMenuItem *i = [[NSMenuItem alloc] initWithTitle:text_of(title, n) action:own keyEquivalent:text_of(key, m)];
        i.keyEquivalentModifierMask = (keys & 1 ? NSEventModifierFlagCommand : 0) | (keys & 2 ? NSEventModifierFlagShift : 0) |
            (keys & 4 ? NSEventModifierFlagOption : 0) | (keys & 8 ? NSEventModifierFlagControl : 0);
        if (keys & 16) { i.hidden = YES; i.allowsKeyEquivalentWhenHidden = YES; }
        if (keys & 32) i.enabled = NO;
        i.tag = tag;
        i.target = tag == -5 ? NSApp : (tag >= 0 || tag == -1 || tag == -6) ? target : nil;
        // The shell sends Quit only to open windows. Keep it available after the last close.
        if (own == @selector(pick:) && [i.keyEquivalent isEqual:@"q"]) {
            for (NSMenuItem *old in menu.itemArray) if ([old.keyEquivalent isEqual:@"q"]) [menu removeItem:old];
        }
        if (tag == -1) [menu insertItem:i atIndex:0]; else [menu addItem:i];
    }
}

static NSMenuItem *find_item(NSMenu *m, int32_t tag) {
    for (NSMenuItem *i in m.itemArray) {
        if (i.tag == tag && !i.submenu && !i.separatorItem) return i;
        NSMenuItem *in = i.submenu ? find_item(i.submenu, tag) : nil;
        if (in) return in;
    }
    return nil;
}

#include "toolbar.inc"
static void updateFilename(NSWindow *w) {
    SmToolbar *bar=objc_getAssociatedObject(w,&toolbarKey);
    if (bar) [bar showName:w.representedURL.lastPathComponent ?: w.title];
}

// A hidden group must not leave a leading, trailing or second separator.
static void menuSeparators(NSMenu *list) {
    NSMenuItem *gap = nil;
    BOOL hasItem = NO;
    for (NSMenuItem *row in list.itemArray) {
        if (row.separatorItem) {
            row.hidden = YES;
            if (hasItem) gap = row;
        } else if (!row.hidden) {
            gap.hidden = NO;
            gap = nil;
            hasItem = YES;
        }
    }
}

void sm_state(int32_t tag, uint32_t enabled, uint32_t on) {
    menuRevision++;
    @autoreleasepool {
        NSMenuItem *i = find_item(NSApp.mainMenu, tag);
        if (tag == 194) {
            i.title = on ? @"Hide Tab Sidebar" : @"Show Tab Sidebar";
            find_item(NSApp.mainMenu,185).title = on ? @"Close Tabs Below" : @"Close Tabs to the Right";
        }
        if (tag == 44) i.title = on ? @"Unlock Tab" : @"Lock for Review";
        if (tag == 39) i.title = on ? @"Unpin Tab" : @"Pin Tab";
        if (i && i.hidden != (enabled == 2)) {
            i.hidden = enabled == 2;
            menuSeparators(i.menu);
        }
        i.enabled = enabled == 1;
        i.state = on ? NSControlStateValueOn : NSControlStateValueOff;
    }
}

// A menu at a point of a window, filled with `sm_item`.
void sm_popup(void) {
    @autoreleasepool {
        menu = [[NSMenu alloc] initWithTitle:@""];
        menu.autoenablesItems = NO;
    }
}

uint32_t sm_context_item(int32_t tag) {
    if (!privateFind || !menu) return 0;
    NSMenuItem *item=[menu itemWithTag:tag];
    return item && item.enabled && item.target==target;
}

void sm_popup_show(uint64_t host, float x, float y) {
    if (privateFind && !testBoard) return;
    @autoreleasepool {
        NSView *v = blood_ui_editor_view(host);
        if (testBoard) {
            NSInteger index = [menu indexOfItemWithTag:popupTag];
            if (popupTag && index >= 0 && [menu itemAtIndex:index].enabled) [menu performActionForItemAtIndex:index];
            popupTag = 0;
            return;
        }
        if (v) [menu popUpMenuPositioningItem:nil atLocation:NSMakePoint(x, v.flipped ? y : v.bounds.size.height - y) inView:v];
    }
}

static void openSelection(NSArray<NSURL *> *urls) {
    for (NSURL *url in urls) if (url.isFileURL) add(2,0,0,url.path);
}

void sm_open_panel(void) {
    @autoreleasepool {
        if (testBoard) {
            if (panelPath) add(2, 0, 0, panelPath);
            panelPath = nil;
            return;
        }
        if (privateFind) {
            NSDictionary *env=NSProcessInfo.processInfo.environment;
            NSString *root=env[@"SIMPLEMD_BLOOD_EDIT_ONLY"];
            if (![root.lastPathComponent isEqual:@"session-proof"]) return;
            NSMutableArray *files=[NSMutableArray new];
            for (NSString *name in [env[@"SIMPLEMD_BLOOD_TEST_PANEL"] componentsSeparatedByString:@"\n"]) {
                if (!name.length || ![name.lastPathComponent isEqual:name] || [name hasPrefix:@"."]) continue;
                [files addObject:[NSURL fileURLWithPath:[root stringByAppendingPathComponent:name]]];
            }
            openSelection(files);
            return;
        }
        NSOpenPanel *p = NSOpenPanel.openPanel;
        p.allowsMultipleSelection = YES;
        [p beginWithCompletionHandler:^(NSModalResponse r) {
            if (r == NSModalResponseOK) openSelection(p.URLs);
        }];
    }
}

// The browser or the mail program. Nothing else is ever opened.
uint32_t sm_open_link(const uint8_t *url, size_t n) {
    @autoreleasepool {
        NSURL *u = [NSURL URLWithString:text_of(url, n)];
        NSString *s = u.scheme.lowercaseString;
        if (!([s isEqualToString:@"https"] || [s isEqualToString:@"http"] || [s isEqualToString:@"mailto"])) return 0;
        return [NSWorkspace.sharedWorkspace openURL:u];
    }
}

void sm_reveal(const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSArray *urls=@[[NSURL fileURLWithPath:text_of(path,n)]];
        if (privateFind) { fprintf(stderr,"reveal: %s\n",[urls.firstObject path].UTF8String); return; }
        [NSWorkspace.sharedWorkspace activateFileViewerSelectingURLs:urls];
    }
}

uint64_t sm_file_url(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        NSData *data = [[NSURL fileURLWithPath:text_of(path,n)].absoluteString dataUsingEncoding:NSUTF8StringEncoding];
        if (data.length > cap) return 0;
        [data getBytes:out length:data.length];
        return data.length;
    }
}

void sm_look_up(uint64_t host, const uint8_t *word, size_t n, float x, float y) {
    @autoreleasepool {
        NSView *v = blood_ui_editor_view(host);
        NSAttributedString *s = [[NSAttributedString alloc] initWithString:text_of(word, n) attributes:@{NSFontAttributeName: [NSFont systemFontOfSize:17]}];
        [v showDefinitionForAttributedString:s atPoint:NSMakePoint(x, v.flipped ? y : v.bounds.size.height - y)];
    }
}

static void invalidateFolder(NSString *folder);
static dispatch_source_t source_of(const char *path, int32_t id, unsigned long what, NSString *invalidate) {
    int fd = open(path, O_EVTONLY | O_CLOEXEC);
    if (fd < 0) return nil;
    dispatch_source_t s = dispatch_source_create(DISPATCH_SOURCE_TYPE_VNODE, (uintptr_t)fd, what, dispatch_get_global_queue(QOS_CLASS_UTILITY, 0));
    dispatch_source_set_event_handler(s, ^{ @autoreleasepool { if (invalidate) invalidateFolder(invalidate); add(5, id, 0, nil); } });
    dispatch_source_set_cancel_handler(s, ^{ close(fd); });
    dispatch_resume(s);
    return s;
}

uint64_t smd_look(int32_t id, const char *path, size_t n, const void *known, void (*changed)(int32_t));
void smd_look_away(int32_t id);
int smd_silent(const char *path, size_t n);

static void looked(int32_t id) { @autoreleasepool { add(5, id, 0, nil); } }
uint64_t sm_look(int32_t id, const uint8_t *path, size_t n, const void *known) { return smd_look(id, (const char *)path, n, known, looked); }

static void drop_sources(int32_t id, dispatch_source_t kept) {
    for (dispatch_source_t source in watches[@(id)]) if (source != kept) dispatch_source_cancel(source);
    [watches removeObjectForKey:@(id)];
}

void sm_unwatch(int32_t id) {
    smd_look_away(id);
    drop_sources(id, nil);
}

static char DirectName;

// Every document is closed by now. Only a read or a comparison can still be waiting.
void sm_leave_after(uint32_t seconds) {
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)seconds*NSEC_PER_SEC),
        dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{ _exit(0); });
}

int smd_share(const char *path);
int smd_renamed(const char *old, uint64_t inode, int64_t created, char *out);

// The old name must be gone and both the descriptor and new name must
// refer to the exact inode the reader opened. Never follow a backup to Trash.
uint64_t sm_moved(int32_t id, const uint8_t *old, size_t n, uint64_t dev, uint64_t ino, int64_t created, uint8_t *out, size_t cap) {
    @autoreleasepool {
        dispatch_source_t file = watches[@(id)].firstObject;
        struct stat st;
        char path[PATH_MAX];
        NSString *name = text_of(old,n);
        if (!lstat(name.fileSystemRepresentation,&st) || errno != ENOENT) return 0;
        if (file && [objc_getAssociatedObject(file,&DirectName) isEqual:name]) {
            int fd = (int)dispatch_source_get_handle(file);
            if (fstat(fd,&st) || (uint64_t)st.st_dev != dev || st.st_ino != ino || fcntl(fd,F_GETPATH,path)) return 0;
        } else if (smd_renamed(name.fileSystemRepresentation,ino,created,path)) return 0;
        if (lstat(path,&st) || !S_ISREG(st.st_mode) || st.st_nlink != 1 || (uint64_t)st.st_dev != dev || st.st_ino != ino) return 0;
        size_t size = strlen(path);
        if (size > cap || strstr(path,"/.Trash") || strstr(path,"/.Trashes") || strrchr(path,'/')[1] == '.') return 0;
        memcpy(out,path,size);
        return size;
    }
}

int smd_answers(const char *path, size_t n, int whole);

// 1: this drive may not tell what happens on it. 2: a watcher could not start. Then the app looks itself.
int32_t sm_watch(int32_t id, const uint8_t *path, size_t n) {
    @autoreleasepool {
        if (!smd_answers((const char *)path, n, 0)) {
            // When the drive answers, have the note read and watched as after any change.
            NSString *later = text_of(path, n);
            dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY, 0), ^{
                struct stat st;
                if (!stat(later.fileSystemRepresentation, &st)) add(5, id, 0, nil);
            });
            return 1;
        }
        int32_t doubt = smd_silent((const char *)path, n);
        if (!watches) watches = [NSMutableDictionary new];
        NSString *p = text_of(path, n);
        // A watched note counts as open, and then a file share answers every read from memory. There
        // the folder and the app's own looks have to do.
        BOOL share = smd_share(p.fileSystemRepresentation);
        dispatch_source_t file = share ? nil : source_of(p.fileSystemRepresentation, id, DISPATCH_VNODE_WRITE | DISPATCH_VNODE_EXTEND | DISPATCH_VNODE_ATTRIB | DISPATCH_VNODE_DELETE | DISPATCH_VNODE_RENAME, nil);
        // A read can finish after a rename. Keep the old descriptor until
        // we can either follow that inode or watch a replacement at its name.
        dispatch_source_t previous = watches[@(id)].firstObject;
        struct stat named;
        BOOL follow = !file && id > 0 && previous && [objc_getAssociatedObject(previous,&DirectName) isEqual:p];
        if (!file && !share && !stat(p.fileSystemRepresentation,&named)) doubt |= 2;
        if (file && !lstat(p.fileSystemRepresentation,&named) && S_ISREG(named.st_mode))
            objc_setAssociatedObject(file,&DirectName,p,OBJC_ASSOCIATION_COPY_NONATOMIC);
        NSString *dir = p.stringByDeletingLastPathComponent;
        dispatch_source_t folder = source_of(dir.fileSystemRepresentation, id, DISPATCH_VNODE_WRITE | DISPATCH_VNODE_DELETE | DISPATCH_VNODE_RENAME, id > 0 ? dir : nil);
        if (!folder) doubt |= 2;
        if (follow) {
            // The folder can be another one by now, under the same name.
            drop_sources(id, previous);
            watches[@(id)] = folder ? @[previous, folder] : @[previous];
            return doubt;
        }
        dispatch_source_t target_folder = nil;
        if (file) {
            char resolved[PATH_MAX];
            if (!fcntl((int)dispatch_source_get_handle(file), F_GETPATH, resolved)) {
                NSString *rp = [NSString stringWithUTF8String:resolved];
                NSString *rdir = rp.stringByDeletingLastPathComponent;
                if (rdir.length && ![rdir isEqual:dir]) {
                    target_folder = source_of(rdir.fileSystemRepresentation, id, DISPATCH_VNODE_WRITE | DISPATCH_VNODE_DELETE | DISPATCH_VNODE_RENAME, id > 0 ? rdir : nil);
                    if (!target_folder) doubt |= 2;
                }
            }
        } else if (!lstat(p.fileSystemRepresentation, &named) && S_ISLNK(named.st_mode)) {
            char linkbuf[PATH_MAX];
            ssize_t llen = readlink(p.fileSystemRepresentation, linkbuf, sizeof(linkbuf) - 1);
            if (llen > 0) {
                linkbuf[llen] = 0;
                NSString *raw = [NSString stringWithUTF8String:linkbuf];
                if (raw.length) {
                    NSString *joined = [raw hasPrefix:@"/"] ? raw : [dir stringByAppendingPathComponent:raw];
                    NSString *ldir = joined.stringByDeletingLastPathComponent;
                    char resolved[PATH_MAX];
                    if (ldir.length && realpath(ldir.fileSystemRepresentation, resolved)) {
                        NSString *rdir = [NSString stringWithUTF8String:resolved];
                        if (rdir.length && ![rdir isEqual:dir]) {
                            target_folder = source_of(rdir.fileSystemRepresentation, id, DISPATCH_VNODE_WRITE | DISPATCH_VNODE_DELETE | DISPATCH_VNODE_RENAME, id > 0 ? rdir : nil);
                        }
                    }
                }
            }
        }
        NSMutableArray *sources = [NSMutableArray new];
        if (file) [sources addObject:file];
        if (folder) [sources addObject:folder];
        if (target_folder) [sources addObject:target_folder];
        drop_sources(id, nil);
        watches[@(id)] = sources;
        return doubt;
    }
}

// Watch before reading. A missing file needs only its directory.
// Bit 0 means present. Bit 1 asks the loop to retry a failed watch.
int32_t sm_config_watch(const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSString *file = text_of(path,n);
        struct stat st;
        sm_unwatch(-1);
        if (!file.isAbsolutePath || memchr(path,0,n)) return -1;
        if (!lstat(file.stringByDeletingLastPathComponent.fileSystemRepresentation,&st) && !S_ISDIR(st.st_mode)) return -1;
        int found = !lstat(file.fileSystemRepresentation,&st);
        if (found ? (!S_ISREG(st.st_mode) || st.st_nlink != 1 || st.st_size >= 1000000) : errno != ENOENT) return -1;
        sm_watch(-1,path,n);
        return found | (watches[@(-1)].count == (NSUInteger)(1+found) ? 0 : 2);
    }
}

// Waits for something to happen while no window is open.
void sm_pump(double seconds) {
    // A headless run has no events to wait for. A short rest leaves the processor to others.
    if (!NSApp) { if (seconds > 0) [NSThread sleepForTimeInterval:MIN(seconds, .0002)]; return; }
    @autoreleasepool {
        NSDate *until = seconds > 0 ? [NSDate dateWithTimeIntervalSinceNow:seconds] : NSDate.distantPast;
        NSMutableArray<NSEvent *> *keys = [NSMutableArray new];
        for (NSEvent *e; (e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:until inMode:NSDefaultRunLoopMode dequeue:YES]); until = NSDate.distantPast) {
            if (keysWait && e.type == NSEventTypeKeyDown) [keys addObject:e];
            else [NSApp sendEvent:e];
        }
        for (NSEvent *e in keys) [NSApp postEvent:e atStart:NO];
    }
}

static BOOL pressCheckbox(NSArray *nodes, NSString *title) {
    for (id<NSAccessibility> node in nodes) {
        if ([node.accessibilityRole isEqual:NSAccessibilityCheckBoxRole] &&
            [node.accessibilityTitle isEqual:title]) return [node accessibilityPerformPress];
        if (pressCheckbox(node.accessibilityChildren,title)) return YES;
    }
    return NO;
}

static void read_tree(NSArray *nodes) {
    for (id<NSAccessibility> node in nodes) {
        NSString *role = node.accessibilityRole;
        id label = node.accessibilityLabel ?: node.accessibilityValue ?: node.accessibilityTitle;
        NSNumber *level = [role isEqual:@"AXHeading"] ? [(id)node valueForKey:@"accessibilityHeadingLevel"] : nil;
        fprintf(stderr, "%s %d %s\n", role.UTF8String, level.intValue, [[label description] UTF8String] ?: "");
        if ([role isEqual:NSAccessibilityCheckBoxRole] && node.accessibilityTitle.length)
            fprintf(stderr, "AXCheckBox 0 %d %s\n", [node.accessibilityValue intValue], node.accessibilityTitle.UTF8String);
        read_tree(node.accessibilityChildren);
    }
}

// --window-drive uses the app's event queue. No global events, clipboard or modal UI.
@interface SmDrop : NSObject
@end
@implementation SmDrop
- (NSPasteboard *)draggingPasteboard { return testBoard; }
@end

void sm_test_copy(const uint8_t *s, size_t n) {
    @autoreleasepool {
        [testBoard clearContents];
        [testBoard setString:text_of(s, n) forType:NSPasteboardTypeString];
    }
}

#include "rich.inc"
#include "find.inc"
#include "test_tabs.inc"
#include "picker.inc"
#include "sheet.inc"
#include "settings.inc"

void sm_about(const uint8_t *version, size_t n) {
    (void)version; (void)n; // AppKit reads the version from the bundle.
    if (!privateFind) [NSApp orderFrontStandardAboutPanelWithOptions:aboutText()];
}
uint64_t sm_licenses(uint32_t show) {
    @autoreleasepool {
        // The command in the terminal is a link to the program, and a link has no bundle around it.
        NSURL *program = NSBundle.mainBundle.executableURL.URLByResolvingSymlinksInPath;
        NSURL *url = [NSURL URLWithString:@"../Resources/THIRD-PARTY.txt" relativeToURL:program];
        if (!url) return 0;
        NSString *words = [NSString stringWithContentsOfURL:url encoding:NSUTF8StringEncoding error:NULL];
        if (!words.length) return 0;
        if (show && !privateFind) {
            NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:NSMakeRect(0,0,580,380)];
            scroll.hasVerticalScroller = YES;
            NSTextView *text = [[NSTextView alloc] initWithFrame:scroll.bounds];
            text.editable = NO;
            text.richText = NO;
            text.automaticLinkDetectionEnabled = NO;
            text.font = [NSFont monospacedSystemFontOfSize:12 weight:NSFontWeightRegular];
            text.textContainerInset = NSMakeSize(8,8);
            text.string = words;
            scroll.documentView = text;
            NSAlert *panel = [NSAlert new];
            panel.messageText = @"Licenses";
            panel.accessoryView = scroll;
            [panel addButtonWithTitle:@"OK"];
            showSheet(panel, current(), nil);
        }
        return [words lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
    }
}

static BOOL checkLease(void);
uint32_t sm_test_step(uint64_t host, const uint8_t *a, size_t n, const uint8_t *b, size_t m, float x, float y) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!testBoard || NSApp.active) {
            fprintf(stderr, "Drive stopped: board %d, active %d, key %d, front %d, policy %ld\n", testBoard != nil, NSApp.active, w.isKeyWindow, NSWorkspace.sharedWorkspace.frontmostApplication.processIdentifier == getpid(), (long)NSApp.activationPolicy);
            return 0;
        }
        NSView *v = blood_ui_editor_view(host);
        NSString *step = text_of(a, n), *value = text_of(b, m);
        if ([step isEqual:@"mode-contrast"]) {
            SmToolbar *bar=objc_getAssociatedObject(w,&toolbarKey);
            SmModeCell *cell=(SmModeCell *)bar.modes.cell;
            return cell && cell.highContrast && !bar.modes.hidden && bar.modes.selectedSegment==value.integerValue;
        }
        if ([step isEqual:@"mode-key"] || [step isEqual:@"mode-focus"]) {
            SmToolbar *bar=objc_getAssociatedObject(w,&toolbarKey);
            SmModes *modes=bar.modes;
            if (!modes || modes.hidden || bar.hidden) return 0;
            if ([step isEqual:@"mode-focus"])
                return w.firstResponder==modes && modes.selectedSegment==value.integerValue;
            if (![w makeFirstResponder:modes]) return 0;
            [modes keyDown:[NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:0
                windowNumber:w.windowNumber context:nil characters:@"" charactersIgnoringModifiers:@"" isARepeat:NO keyCode:value.intValue]];
            return 1;
        }
        if ([step isEqual:@"ax-choice"] || [step isEqual:@"ax-task"]) {
            id<NSAccessibility> focus=[v accessibilityFocusedUIElement];
            if (!focus || !focus.accessibilityFocused) return 0;
            if ([step isEqual:@"ax-choice"]) return [focus.accessibilityRole isEqual:NSAccessibilityRowRole] &&
                focus.accessibilitySelected && [focus.accessibilityLabel isEqual:value];
            return [focus.accessibilityRole isEqual:NSAccessibilityCheckBoxRole] && [focus.accessibilityTitle isEqual:value];
        }
        if ([step isEqual:@"toolbar"]) {
            SmToolbar *bar=objc_getAssociatedObject(w,&toolbarKey);
            NSInteger width=value.integerValue;
            return bar && !bar.hidden && bar.modes.hidden==(width<550) && bar.compact.hidden!=bar.modes.hidden &&
                !bar.gear.hidden && !bar.filename.hidden && [bar.gear.menu itemWithTag:97] &&
                [bar.gear.menu itemWithTag:194] && [bar.gear.menu itemWithTag:193] && [bar.gear.menu itemWithTag:92] &&
                bar.modes.selectedSegment==0 && bar.modes.segmentCount==4;
        }
        if ([step isEqual:@"expire-copy"]) return checkLease();
        if ([step isEqual:@"frame-picture"]) return framePicture(w,value,YES);
        if ([step isEqual:@"swatches"]) {
            for (NSInteger i=1;i<=2;i++) {
                NSSegmentedControl *control = (NSSegmentedControl *)preferences.fields[i];
                if (control.segmentCount!=4) return NO;
                NSArray *names = @[@"Editorial",@"GitHub",@"Solarized",@"Contrast"];
                for (NSInteger j=0;j<4;j++) {
                    if (![[control labelForSegment:j] isEqual:names[j]] || ![control imageForSegment:j]) return NO;
                }
            }
            return YES;
        }
        if ([step isEqual:@"settings-key"]) {
            NSEvent *event = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:0
                windowNumber:preferences.window.windowNumber context:nil characters:@"" charactersIgnoringModifiers:@""
                isARepeat:NO keyCode:value.intValue];
            [preferences.sections keyDown:event];
            return preferences!=nil;
        }
        if ([step isEqual:@"section"]) {
            NSInteger index=preferences.sections.selectedSegment;
            return preferences && [[preferences.sections labelForSegment:index] isEqual:value] &&
                !preferences.groups[index].hidden && preferences.window.firstResponder==preferences.sections;
        }
        if ([step isEqual:@"config-actions"]) {
            if (!preferences.disclosure.isAccessibilityExpanded || preferences.more.hidden ||
                ![preferences.config.stringValue isEqual:value]) return NO;
            [preferences.openConfig performClick:nil];
            [preferences.revealConfig performClick:nil];
            return YES;
        }
        if ([step isEqual:@"settings-step"]) {
            NSStepper *field=(NSStepper *)preferences.fields[value.integerValue];
            field.doubleValue+=field.increment;
            return [field sendAction:field.action to:field.target];
        }
        if ([step isEqual:@"settings-toggle"]) {
            [preferences.disclosure performClick:nil];
            return preferences.more.hidden == [value isEqual:@"More"];
        }
        if ([step isEqual:@"settings-fit"]) {
            NSWindow *panel = preferences.window;
            NSScrollView *scroll = panel.contentView.subviews.firstObject;
            CGFloat gap = NSHeight(scroll.contentView.bounds)-[scroll.documentView fittingSize].height;
            return panel && gap<=1 && (gap>=-1 || NSHeight(panel.frame)>=NSHeight((panel.screen ?: NSScreen.mainScreen).visibleFrame)-1);
        }
        if ([step isEqual:@"settings-picture"]) return framePicture(preferences.window,value,NO);
        if ([step isEqual:@"locked-routes"]) {
            if (![find_item(NSApp.mainMenu,44).title isEqual:@"Unlock Tab"]) return 0;
            for (NSNumber *tag in @[@50,@51,@52,@53,@54,@55,@57,@59,@60,@61,@62,@67,@68,@69,@71,@72,@73,@74,@75,@84,@99,@120,@130,@162]) {
                NSMenuItem *item = find_item(NSApp.mainMenu,tag.intValue);
                if (!item || item.enabled) { fprintf(stderr,"enabled or absent %d\n",tag.intValue); return 0; }
            }
            if ([v validRequestorForSendType:nil returnType:NSPasteboardTypeString]) return 0;
            [testBoard clearContents];
            [testBoard setString:@"pasted" forType:NSPasteboardTypeString];
            return [v draggingEntered:(id)[SmDrop new]] == NSDragOperationNone;
        }
        if ([step isEqual:@"rich-board"] && testBoard) {
            NSString *html = [testBoard stringForType:NSPasteboardTypeHTML];
            return [html isEqual:[@"<meta charset=\"utf-8\">" stringByAppendingString:value]] &&
                [testBoard dataForType:NSPasteboardTypeRTF].length > 0;
        }
        if ([step isEqual:@"html-board"] && testBoard) {
            [testBoard clearContents];
            return [testBoard setString:value forType:NSPasteboardTypeHTML];
        }
        if ([step isEqual:@"popup-pick"]) {
            NSInteger i = [menu indexOfItemWithTitle:value];
            if (i < 0 || ![menu itemAtIndex:i].enabled) return 0;
            [menu performActionForItemAtIndex:i];
            return 1;
        }
        if ([step isEqual:@"popup-absent"]) return !find_item(menu,value.intValue);
        if ([step isEqual:@"popup-check"]) {
            NSMenuItem *item = find_item(menu,value.intValue);
            NSString *got = [NSString stringWithFormat:@"%ld %d %@",(long)item.tag,item.enabled,item.title];
            if (![got isEqual:value]) fprintf(stderr,"popup got %s\n",got.UTF8String);
            return item && [got isEqual:value];
        }
        if ([step isEqual:@"menu-check"]) {
            NSMenuItem *item = find_item(NSApp.mainMenu,value.intValue);
            NSString *got = [NSString stringWithFormat:@"%ld %d %d %d %@",(long)item.tag,item.enabled,item.hidden,item.state==NSControlStateValueOn,item.title];
            if (![got isEqual:value]) fprintf(stderr,"got %s\n",got.UTF8String);
            return [got isEqual:value];
        }
        if ([step isEqual:@"tabs"]) return tabStep(w,value);
        if ([step isEqual:@"shown"]) {
            SmTabs *bar = tabsFor(w);
            SmTab *tab = bar.accessibilityValue;
            return w==current() && tab && tab.accessibilitySelected && [tab.path isEqual:value] &&
                (value.length ? [w.representedURL.path isEqual:value] : !w.representedURL) &&
                w.documentEdited==tab.edited && (bar.hidden==(bar.count<2 || titleStrip(w).hidden));
        }
        if ([step isEqual:@"nearby-roots"]) {
            NSString *home = @"/Users/Proof";
            for (NSString *name in @[@"/",@"/Users",home,@"/Users/Proof/Library",@"/users/proof/library/Notes"])
                if (nearbyRoot(name,home)) return 0;
            return nearbyRoot(@"/Users/Proof/Docs",home) && nearbyRoot(@"/tmp/project",home);
        }
        if ([step isEqual:@"hold-fonts"]) { holdFonts=YES; return !preferences; }
        if ([step isEqual:@"font-pending"]) {
            NSPopUpButton *font=(NSPopUpButton *)preferences.fields[10];
            return !preferences.fontsDone && [font itemWithTitle:@"New York"] && ![font itemWithTitle:@"Arial"];
        }
        if ([step isEqual:@"release-fonts"]) {
            if (value.length) [preferences finishFonts:nil]; else [preferences loadFonts];
            return YES;
        }
        if ([step isEqual:@"font-list"]) {
            NSPopUpButton *font=(NSPopUpButton *)preferences.fields[10];
            if (![font.titleOfSelectedItem isEqual:value]) return NO;
            for (NSString *name in @[@"Apple Color Emoji",@"Apple Symbols",@"Symbol",@"Zapf Dingbats",@"Wingdings 2",
                                     @"Webdings",@"Apple Braille",@"LastResort",@"Segoe MDL2 Assets",@"Noto Sans Math"])
                if (textFamily(name) || [font itemWithTitle:name]) return NO;
            for (NSString *name in @[@"New York",@"Charter",@"Noto Sans",@"Arial",@"Lexicon",@"STIX Two Text",@"ui-serif",@"SF Pro Text"])
                if (!textFamily(name)) return NO;
            for (NSString *name in @[@"system-ui",@"ui-serif",@"serif",@"sans-serif",@"ui-monospace",@"New York",@"Arial"])
                if (![font itemWithTitle:name]) return NO;
            return YES;
        }
        if ([step isEqual:@"setting"] || [step isEqual:@"setting-is"]) {
            NSArray *parts = [value componentsSeparatedByString:@" "];
            if (!preferences || parts.count != 2) return 0;
            NSControl *button = preferences.fields[[parts[0] integerValue]];
            if ([step isEqual:@"setting-is"]) return settingValue(button) == [parts[1] integerValue];
            if (!button.enabled) return 0;
            setSetting(button,[parts[1] integerValue]);
            return [button sendAction:button.action to:button.target];
        } else if ([step isEqual:@"settings-issue"]) {
            return preferences && [preferences.notice.stringValue containsString:value];
        } else if ([step isEqual:@"chrome"]) {
            NSView *strip = titleStrip(w);
            BOOL hidden = value.boolValue;
            fprintf(stderr, "chrome height %.1f top %.1f tabs %lu hidden %d\n",
                strip.frame.size.height,sheetTop(w),tabsFor(w).count,strip.hidden);
            return strip && strip.hidden == hidden && tabsFor(w).count == 2 &&
                !w.contentView.hidden && (sheetTop(w) == 0) == hidden &&
                w.titleVisibility == NSWindowTitleHidden &&
                [w standardWindowButton:NSWindowCloseButton].hiddenOrHasHiddenAncestor == hidden;
        } else if ([step isEqual:@"find-option"]) {
            SmSearch *bar = barFor(host);
            NSButton *button = [value isEqual:@"words"] ? bar.words : [value isEqual:@"case"] ? bar.exact : bar.selection;
            if (!button.enabled) return 0;
            [button performClick:nil];
        } else if ([step isEqual:@"pattern"] || [step isEqual:@"literal"]) {
            SmSearch *bar = barFor(host);
            if (!bar) return 0;
            bar.query.stringValue = value;
            bar.pattern.state = [step isEqual:@"pattern"];
            add(1,Preview,host,nil);
        } else if ([step isEqual:@"field-value"] || [step isEqual:@"field-insert"]) {
            NSTextView *field = (NSTextView *)barFor(host).query.currentEditor;
            if (!field || field!=w.firstResponder) return 0;
            if ([step isEqual:@"field-value"]) return [field.string isEqual:value];
            [field insertText:value replacementRange:NSMakeRange(NSNotFound,0)];
        } else if ([step isEqual:@"matches"]) {
            NSString *shown = barFor(host).count.stringValue;
            if (![shown isEqual:value]) fprintf(stderr,"The search bar says %s\n",shown.UTF8String);
            return [shown isEqual:value];
        } else if ([step isEqual:@"replace-all"] || [step isEqual:@"replace-one"]) {
            barFor(host).replacement.stringValue = value;
            add(1,[step isEqual:@"replace-all"] ? ReplaceAll : Replace,host,nil);
        } else if ([step isEqual:@"stroke"]) {
            NSArray *parts = [value componentsSeparatedByString:@" "];
            if (parts.count != 2) return 0;
            NSEvent *e = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0
                timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil
                characters:parts[1] charactersIgnoringModifiers:parts[1] isARepeat:NO keyCode:[parts[0] intValue]];
            [NSApp postEvent:e atStart:NO];
        } else if ([step isEqual:@"keys"]) {
            // All of them are waiting before Blood looks again, as when it was busy.
            // Each is CODE:CHARACTER, or CODE:CHARACTER:cmd with Command held.
            keysWait = YES;
            for (NSString *key in [value componentsSeparatedByString:@" "]) {
                NSArray<NSString *> *parts = [key componentsSeparatedByString:@":"];
                if (parts.count < 2) return 0;
                NSEvent *e = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint
                    modifierFlags:parts.count > 2 ? NSEventModifierFlagCommand : 0
                    timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil
                    characters:parts[1] charactersIgnoringModifiers:parts[1] isARepeat:NO keyCode:parts[0].intValue];
                [NSApp postEvent:e atStart:NO];
            }
        } else if ([step isEqual:@"commit"]) {
            [(id<NSTextInputClient>)v insertText:value replacementRange:NSMakeRange(NSNotFound,0)];
        } else if ([step isEqual:@"mark"]) {
            [(id<NSTextInputClient>)v setMarkedText:value selectedRange:NSMakeRange(value.length,0) replacementRange:NSMakeRange(NSNotFound,0)];
        } else if ([step isEqual:@"editor-value"]) {
            return [[v accessibilityValue] isEqual:value];
        } else if ([step isEqual:@"cmd"] || [step isEqual:@"cmd-control"] || [step isEqual:@"cmd-shift"] || [step isEqual:@"cmd-option"]) {
            BOOL quick = [value isEqual:@"quick"];
            if (quick) value = @"O";
            NSEvent *e = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:NSEventModifierFlagCommand | ([step isEqual:@"cmd-control"] ? NSEventModifierFlagControl : [step isEqual:@"cmd-option"] ? NSEventModifierFlagOption : quick || [step isEqual:@"cmd-shift"] ? NSEventModifierFlagShift : [value isEqual:@"O"] ? NSEventModifierFlagShift | NSEventModifierFlagOption : ([value isEqual:@"P"] || [value isEqual:@"B"] || [value isEqual:@"C"] || [value isEqual:@"J"] || [value isEqual:@"T"] || [value isEqual:@"{"] || [value isEqual:@"}"]) ? NSEventModifierFlagShift : 0)
                timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil
                characters:value charactersIgnoringModifiers:value isARepeat:NO keyCode:0];
            if (!w) return [NSApp.mainMenu performKeyEquivalent:e];
            [NSApp postEvent:e atStart:YES];
        } else if ([step isEqual:@"close"]) {
            [w performClose:nil];
        } else if ([step isEqual:@"right"]) {
            popupTag = value.integerValue;
            for (NSUInteger t = NSEventTypeRightMouseDown; t <= NSEventTypeRightMouseUp; ++t) {
                NSEvent *e = [NSEvent mouseEventWithType:t location:[v convertPoint:NSMakePoint(x, y) toView:nil]
                    modifierFlags:0 timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber
                    context:nil eventNumber:1 clickCount:1 pressure:1];
                // AppKit's mouse factory sets button zero even for a right press.
                CGEventRef event = e.CGEvent;
                CGEventSetIntegerValueField(event, kCGMouseEventButtonNumber, kCGMouseButtonRight);
                e = [NSEvent eventWithCGEvent:event];
                if (e.buttonNumber != 1 || e.window != w) return 0;
                [NSApp postEvent:e atStart:NO];
            }
        } else if ([step isEqual:@"board"]) {
            return [[testBoard stringForType:NSPasteboardTypeString] isEqual:value];
        } else if ([step isEqual:@"panel"] || [step isEqual:@"approved-panel"]) {
            panelApproved = [step isEqual:@"approved-panel"];
            panelPath = value;
        } else if ([step isEqual:@"finder"]) {
            [NSApp.delegate application:NSApp openURLs:@[[NSURL fileURLWithPath:value]]];
        } else if ([step isEqual:@"drop"]) {
            [testBoard clearContents];
            [testBoard writeObjects:@[[NSURL fileURLWithPath:value]]];
            id info = [SmDrop new];
            return [v draggingEntered:info] == NSDragOperationCopy && [v performDragOperation:info];
        } else if ([step isEqual:@"invoke"]) {
            NSMenuItem *item = find_item(NSApp.mainMenu,value.integerValue);
            if (!item.enabled || item.target != target) return 0;
            [item.menu performActionForItemAtIndex:[item.menu indexOfItem:item]];
        } else if ([step isEqual:@"recent-count"]) {
            NSInteger count = 0;
            for (NSMenuItem *row in recent.itemArray) if (row.representedObject) count++;
            return count == value.integerValue;
        } else if ([step isEqual:@"recent"]) {
            NSInteger index = [recent indexOfItemWithTitle:value];
            if (index < 0) return 0;
            [recent performActionForItemAtIndex:index];
        } else if ([step isEqual:@"resize"]) {
            NSRect frame = w.frame;
            frame.size = NSSizeFromString(value);
            [w setFrame:frame display:YES];
        } else if ([step isEqual:@"appearance"]) {
            NSApp.appearance = [NSAppearance appearanceNamed:[value isEqual:@"dark"] ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua];
        } else if ([step isEqual:@"pause"]) {
            [NSThread sleepForTimeInterval:0.15];
        } else if ([step isEqual:@"press-checkbox"]) {
            return pressCheckbox(v.accessibilityChildren,value);
        } else if ([step isEqual:@"tree"]) {
            read_tree(v.accessibilityChildren);
        } else if ([step isEqual:@"state"]) {
            fprintf(stderr, "frame %s tabs %lu visible %d\n", NSStringFromRect(w.frame).UTF8String,
                (unsigned long)tabsFor(w).count, w.visible);
        } else return 0;
        return 1;
    }
}

// Save As always asks store.create for an unused name. The guard compares
// physical parents, so a directory symlink cannot take a write outside.
uint32_t sm_allowed(const uint8_t *root, size_t n, const uint8_t *path, size_t m) {
    @autoreleasepool {
        NSString *base = text_of(root,n), *name = text_of(path,m);
        if (!base.isAbsolutePath || !name.isAbsolutePath || [base isEqual:@"/"]) return 0;
        char a[PATH_MAX], b[PATH_MAX];
        if (!realpath(base.fileSystemRepresentation,a) ||
            !realpath(name.stringByDeletingLastPathComponent.fileSystemRepresentation,b)) return 0;
        if (!strcmp(a,"/") || (strcmp(a,b) && (strncmp(a,b,strlen(a)) || b[strlen(a)] != '/'))) return 0;
        return ![name.lastPathComponent isEqual:@"."] && ![name.lastPathComponent isEqual:@".."];
    }
}

// A URL can be claimed after AppKit accepted it. Blood reads a snapshot
// before asking this question and the worker compares it again at publication.
uint32_t sm_confirm_replace(const uint8_t *path, size_t n, uint64_t bytes) {
    @autoreleasepool {
        if (testBoard) return replacementConfirmed;
        NSAlert *alert = [NSAlert new];
        alert.messageText = [NSString stringWithFormat:@"Replace “%@”?",text_of(path,n).lastPathComponent];
        alert.informativeText = [NSString stringWithFormat:@"The file now contains %llu bytes. This will replace its contents.",bytes];
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:@"Replace"];
        return showSheet(alert,current(),nil) == NSAlertSecondButtonReturn;
    }
}

static uint64_t savePanel(const uint8_t *root, size_t n, NSString *name, uint8_t *out, size_t cap) {
    @autoreleasepool {
        NSString *path = nil;
        replacementConfirmed = panelApproved;
        BOOL approved = !testBoard || panelApproved;
        panelApproved = NO;
        if (testBoard) { path = panelPath; panelPath = nil; }
        else {
            NSSavePanel *panel = NSSavePanel.savePanel;
            if (n) panel.directoryURL = [NSURL fileURLWithPath:text_of(root,n) isDirectory:YES];
            panel.nameFieldStringValue = name;
            if ([name.pathExtension.lowercaseString isEqual:@"md"] ||
                [name.pathExtension.lowercaseString isEqual:@"mdx"] ||
                [name.pathExtension.lowercaseString isEqual:@"markdown"]) {
                NSMutableArray *types = [NSMutableArray array];
                for (NSString *ext in @[@"md",@"markdown",@"mdx"]) {
                    UTType *type = [UTType typeWithFilenameExtension:ext];
                    if (type) [types addObject:type];
                }
                panel.allowedContentTypes = types;
            }
            if (keepKeys(^{ return [panel runModal]; }) == NSModalResponseOK) path = panel.URL.path;
        }
        NSData *data = [path dataUsingEncoding:NSUTF8StringEncoding];
        if (!data.length || data.length > cap) return 0;
        memcpy(out,data.bytes,data.length);
        // A test result must explicitly simulate accepting Replace.
        BOOL existing = approved && [NSFileManager.defaultManager fileExistsAtPath:path];
        return data.length + (existing ? cap : 0);
    }
}

uint64_t sm_save_panel(const uint8_t *root, size_t n, const uint8_t *name, size_t m, uint8_t *out, size_t cap) {
    @autoreleasepool { return savePanel(root,n,text_of(name,m),out,cap); }
}

#include "export.inc"

// Values return to Blood, which owns the edit and the undo step.
uint64_t sm_edit_prompt(uint32_t kind, uint8_t *out, size_t cap) {
    @autoreleasepool {
        if (kind != 70) return 0;
        NSString *value = nil;
        if (testBoard) { value = panelPath; panelPath = nil; }
        else {
            NSAlert *alert = [NSAlert new];
            alert.messageText = @"Go to Line";
            NSTextField *field = [[NSTextField alloc] initWithFrame:NSMakeRect(0,0,320,24)];
            field.placeholderString = @"Line number";
            alert.accessoryView = field;
            [alert addButtonWithTitle:@"Go"];
            [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
            alert.window.initialFirstResponder = field;
            if (showSheet(alert,current(),nil) == NSAlertFirstButtonReturn) value = field.stringValue;
        }
        NSData *data = [value dataUsingEncoding:NSUTF8StringEncoding];
        if (!data.length || data.length > cap) return 0;
        memcpy(out,data.bytes,data.length);
        return data.length;
    }
}

uint64_t sm_table_html(uint8_t *out, size_t cap) {
    @autoreleasepool {
        NSPasteboard *board = testBoard ?: NSPasteboard.generalPasteboard;
        NSData *data = [[board stringForType:NSPasteboardTypeHTML] dataUsingEncoding:NSUTF8StringEncoding];
        if (!data.length || !cap) return data.length;
        if (data.length > cap) return 0;
        memcpy(out,data.bytes,data.length);
        return data.length;
    }
}

#include "assets.inc"
uint64_t sm_image_path(const uint8_t *folder, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        NSString *path;
        NSString *base = text_of(folder,n);
        if (privateFind) { path = panelPath; panelPath = nil; }
        else {
            NSOpenPanel *panel = NSOpenPanel.openPanel;
            NSMutableArray *types=[NSMutableArray new];
            for (NSString *ext in insertTypes()) {
                UTType *type=[UTType typeWithFilenameExtension:ext];
                if (type) [types addObject:type];
            }
            panel.allowedContentTypes=types;
            if (n) panel.directoryURL = [NSURL fileURLWithPath:base isDirectory:YES];
            if (keepKeys(^{ return [panel runModal]; }) != NSModalResponseOK) return 0;
            path = panel.URL.path;
        }
        if (!path || ![assetTypes() containsObject:path.pathExtension.lowercaseString]) return 0;
        NSData *data = [path dataUsingEncoding:NSUTF8StringEncoding];
        if (!data.length || data.length > cap) return 0;
        memcpy(out,data.bytes,data.length);
        return data.length;
    }
}

#include "review.inc"
#include "web.inc"

// Install the app's read-only providers before CLI, headless and window startup.
extern void smt_image_sources(NSData *(*)(NSString *,BOOL *),
                              uint64_t (*)(const uint8_t *,size_t,uint8_t *,size_t));
static uint64_t pictureRoot(const uint8_t *folder,size_t len,uint8_t *out,size_t cap) {
    uint64_t n=sm_project(folder,len,out,cap);
    if (n>1 && !out[0]) {
        // A package manifest alone is not a grant to embed sibling files.
        @autoreleasepool {
            NSString *git=[text_of(out+1,n-1) stringByAppendingPathComponent:@".git"];
            struct stat info;
            if (lstat(git.fileSystemRepresentation,&info) || !(S_ISDIR(info.st_mode) || S_ISREG(info.st_mode))) return 0;
        }
    }
    return n;
}
__attribute__((constructor)) static void installImageSources(void) {
    smt_image_sources(sm_picture_data,pictureRoot);
}
#include "paper.inc"
#include "links.inc"

extern uint64_t blood_ui_editor_park(uint64_t);
extern void blood_ui_editor_resume(uint64_t,uint64_t,uint64_t);
uint64_t sm_park(uint64_t host) { return blood_ui_editor_park(host); }
void sm_resume(uint64_t host,uint64_t key,uint64_t box) { blood_ui_editor_resume(host,key,box); }
#include "cli.inc"
#include "install.inc"

#include "../shared/update.h"
