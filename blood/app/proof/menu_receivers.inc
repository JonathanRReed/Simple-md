// Compiled only into mac_actions.py's disposable copy.
#undef NDEBUG
#include <assert.h>
@interface TestWindow : NSObject
@property id attachedSheet, delegate;
@property NSUInteger closes;
@end
@implementation TestWindow
- (instancetype)initWithContentRect:(NSRect)rect styleMask:(NSUInteger)mask backing:(NSBackingStoreType)store defer:(BOOL)defer { abort(); }
- (void)performClose:(id)sender { self.closes++; }
- (void)becomeKeyWindow {}
- (BOOL)performKeyEquivalent:(NSEvent *)event { return NO; }
@end

@interface TestDesktop : NSObject
@property NSMenu *mainMenu,*windowsMenu;
@property TestWindow *keyWindow,*modalWindow;
@property NSString *received;
@property NSArray *selection;
@property int settingsRequests;
@end
@implementation TestDesktop
- (void)postEvent:(NSEvent *)event atStart:(BOOL)first { assert(event.type==NSEventTypeApplicationDefined && !first); }
- (void)record:(SEL)action {
    assert(!self.received);
    self.received=NSStringFromSelector(action);
}
- (void)hide:(id)sender { [self record:_cmd]; }
- (void)hideOtherApplications:(id)sender { [self record:_cmd]; }
- (void)unhideAllApplications:(id)sender { [self record:_cmd]; }
- (void)toggleFullScreen:(id)sender { [self record:_cmd]; }
- (void)performMiniaturize:(id)sender { [self record:_cmd]; }
- (void)performZoom:(id)sender { [self record:_cmd]; }
- (void)arrangeInFront:(id)sender { [self record:_cmd]; }
- (void)orderFrontStandardAboutPanelWithOptions:(NSDictionary *)info {
    assert([info[NSAboutPanelOptionApplicationName] isEqual:@"SimpleMD Blood"]);
    [self record:_cmd];
}
- (void)activateFileViewerSelectingURLs:(NSArray *)urls { self.selection=urls; }
@end
@interface TestPanel : NSObject
@property BOOL allowsMultipleSelection;
@property NSArray *URLs;
@property NSModalResponse result;
@end
@implementation TestPanel
- (void)beginWithCompletionHandler:(void (^)(NSModalResponse))reply { reply(self.result); }
@end
static TestPanel *panel;
static TestDesktop *recorder;
#undef NSApp
#define NSApp ((NSApplication *)(id)recorder)
static NSMenu *g_edit_menu;
static NSMenuItem *g_close_menu_item;
static bool g_close_menu_tabbed,g_close_menu_desired;
#include "../native/standard.inc"
