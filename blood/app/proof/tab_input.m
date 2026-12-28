// Detached NSView. No application, window, menus, or monitor installation.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>
@interface SmTarget : NSObject
@end
@implementation SmTarget
@end
static BOOL testBoard;
static NSView *titleStrip(NSWindow *window) { (void)window; return nil; }
static NSWindow *window_of(uint64_t host) { (void)host; return nil; }
static NSWindow *current(void) { return nil; }
static uint64_t host_of(NSWindow *w) { assert(!w); return 1; }
static NSMenuItem *find_item(NSMenu *m,int tag) { (void)m;(void)tag;return nil; }
static NSString *text_of(const uint8_t *raw,size_t n) { (void)raw;(void)n;return @""; }
static int received;
static void add(int kind,int tag,uint64_t host,NSString *text) {
    (void)host;
    if (kind==21 || kind==22) { assert(tag==1 && [text isEqual:@"2"]); received=kind; }
}
#include "../native/tabs.inc"
@interface Mouse : NSObject
@property NSPoint locationInWindow;
@property CGFloat scrollingDeltaX,scrollingDeltaY;
@property BOOL hasPreciseScrollingDeltas;
@property NSEventModifierFlags modifierFlags;
@end
@implementation Mouse
@end
@interface Detached : SmTabs
@end
@implementation Detached
- (NSPoint)convertPoint:(NSPoint)p fromView:(NSView *)v { (void)v;return p; }
@end
int main(void) {
    @autoreleasepool {
        (void)titleHeight;
        Detached *bar=[[Detached alloc] initWithFrame:NSMakeRect(0,0,380,28)];
        bar.tabs=[NSMutableArray new];
        for (NSUInteger i=1;i<=10;i++) {
            SmTab *t=[SmTab new];
            t.number=i;
            [bar.tabs addObject:t];
        }
        bar.count=bar.tabs.count;
        Mouse *mouse=[Mouse new];
        mouse.scrollingDeltaX=-3;
        mouse.scrollingDeltaY=-1;
        [bar scrollWheel:(id)mouse];
        assert(bar.offset==84);
        mouse.hasPreciseScrollingDeltas=YES;
        mouse.scrollingDeltaY=12;
        [bar scrollWheel:(id)mouse];
        assert(bar.offset==72);
        mouse.modifierFlags=NSEventModifierFlagControl;
        [bar scrollWheel:(id)mouse];
        assert(bar.offset==72);
        bar.offset=0;
        for (int action=0;action<3;action++) {
            received=0;
            mouse.locationInWindow=NSMakePoint(50,14);
            [bar mouseDown:(id)mouse];
            mouse.locationInWindow=NSMakePoint(168-(action==1),14);
            [bar mouseDragged:(id)mouse];
            assert(bar.dragging && bar.dropIndex==1 && bar.after==(action!=1));
            if (action==0) {
                NSEvent *escape=[NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint
                    modifierFlags:0 timestamp:0 windowNumber:0 context:nil characters:@"\033"
                    charactersIgnoringModifiers:@"\033" isARepeat:NO keyCode:53];
                assert([bar cancelDrag:escape]);
                [bar mouseDragged:(id)mouse];
            }
            [bar mouseUp:(id)mouse];
            assert(!bar.dragging && !bar.pressed && received==(action==0 ? 0 : action==1 ? 21 : 22));
        }
        puts("Dominant axis, Control, exact midpoint, Escape and release passed.");
    }
}
