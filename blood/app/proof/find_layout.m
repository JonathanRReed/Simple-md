// Exercise the production fields in a detached view. No field editor or window.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>

@interface FindHost : NSObject
@property NSView *contentView;
@end
@implementation FindHost
- (BOOL)makeFirstResponder:(id)sender { (void)sender; return NO; }
@end
static FindHost *hostView;
static NSPasteboard *testFindBoard,*testBoard;
static BOOL privateFind=YES;
static NSWindow *window_of(uint64_t host) { assert(host==1); return (id)hostView; }
static CGFloat sm_top(uint64_t host) { assert(host==1); return 0; }
static void sm_wake(void) { abort(); }
static void add(int a,int b,uint64_t c,NSString *s) { abort(); }
static NSString *text_of(const uint8_t *s,size_t n) { abort(); }
NSView *blood_ui_editor_view(uint64_t host) { abort(); }
#include "../native/find.inc"

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        hostView=[FindHost new];
        hostView.contentView=[[NSView alloc] initWithFrame:NSMakeRect(0,0,860,400)];
        sm_search(1,2);
        SmSearch *bar=barFor(1);
        assert(!bar.window && bar.selection.enabled && bar.subviews.count==12);
        for (NSNumber *n in @[@420,@480,@520,@620,@860,@1440,@420]) {
            [bar setFrameSize:NSMakeSize(n.doubleValue,64)];
            [bar layoutSubtreeIfNeeded];
            for (NSButton *button in @[bar.words,bar.selection,bar.pattern,bar.exact]) {
                CGFloat wanted=button.intrinsicContentSize.width;
                if (wanted>NSWidth(button.frame)) fprintf(stderr,"%s needs %.1f got %.1f\n",
                    button.title.UTF8String,wanted,NSWidth(button.frame));
                assert(wanted<=NSWidth(button.frame));
                for (NSView *other in bar.subviews)
                    if (other!=button) assert(!NSIntersectsRect(button.frame,other.frame));
            }
            assert(NSWidth(bar.query.frame)>=70 && NSWidth(bar.query.frame)==NSWidth(bar.replacement.frame));
        }
        puts("Find and Replace fields and options fit");
    }
}
