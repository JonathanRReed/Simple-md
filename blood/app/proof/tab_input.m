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
static int received, activations, closes, lastClosed;
static void add(int kind,int tag,uint64_t host,NSString *text) {
    (void)host;
    if (kind==10) activations++;
    if (kind==11) { closes++; lastClosed=tag; }
    if (kind==21 || kind==22) { assert(tag==1 && [text isEqual:@"2"]); received=kind; }
}
#include "../native/tabs.inc"
@interface Mouse : NSObject
@property NSPoint locationInWindow;
@property CGFloat scrollingDeltaX,scrollingDeltaY;
@property BOOL hasPreciseScrollingDeltas;
@property NSInteger buttonNumber;
@property NSEventModifierFlags modifierFlags;
@end
@implementation Mouse
@end
@interface Detached : SmTabs
@end
@implementation Detached
- (NSPoint)convertPoint:(NSPoint)p fromView:(NSView *)v { (void)v;return p; }
@end
// A folder may share a long prefix with its neighbours. Read the actual
// caption passed to AppKit, including after widening and narrowing again.
static void captions(Detached *bar) {
    bar.pins=1;
    bar.tabs[0].pinned=YES;
    bar.tabs[0].caption=@"Pin";
    bar.selected=9;
    bar.hover=NSNotFound;
    bar.ink=NSColor.blackColor;
    bar.paper=NSColor.whiteColor;
    NSBitmapImageRep *image=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:2000 pixelsHigh:56
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    image.size=NSMakeSize(1000,28);
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:image];
    for (NSString *prefix in @[@"",@"The same long folder prefix "]) {
        for (NSUInteger j=0;j<bar.count;j++) {
            SmTab *tab=bar.tabs[j];
            tab.path=[NSString stringWithFormat:@"/tmp/%@%lu/Plans/Day/Crossing schedule.md",prefix,j];
            tab.accessibilityLabel=tab.path;
        }
        for (NSNumber *width in @[@392,@374,@375,@380,@386,@512,@899,@200,@194]) {
            [bar setFrameSize:NSMakeSize(width.doubleValue,28)];
            assert(NSEqualRects([bar tabRect:9],[bar visibleTab:9]));
            [bar drawRect:bar.bounds];
            NSUInteger seen=0;
            for (NSUInteger j=1;j<bar.count;j++) {
                if (NSWidth([bar visibleTab:j])<bar.width-1) continue;
                NSString *caption=bar.tabs[j].caption;
                if (!prefix.length && ![caption hasSuffix:@"dule.md"]) fprintf(stderr,"strip %g tab %g %s\n",width.doubleValue,bar.width,caption.UTF8String);
                assert([caption containsString:@(j).stringValue]);
                if (!prefix.length && width.integerValue>=374) assert([caption hasSuffix:@"dule.md"]);
                seen++;
            }
            assert(seen>=(width.integerValue>=374 ? 3 : 1));
        }
    }
    [NSGraphicsContext restoreGraphicsState];
}

static NSData *paint(Detached *bar) {
    NSBitmapImageRep *image=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:(NSInteger)(2*NSWidth(bar.bounds)) pixelsHigh:56
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    image.size=bar.bounds.size;
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:image];
    [bar.paper setFill];
    NSRectFill(bar.bounds);
    [bar drawRect:bar.bounds];
    [NSGraphicsContext restoreGraphicsState];
    return [NSData dataWithBytes:image.bitmapData length:image.bytesPerRow*image.pixelsHigh];
}

// The inactive strip sends exactly one close request, even for a pin.
// The desk decides whether that request can close the document.
static void middleClick(Detached *bar, Mouse *mouse) {
    bar.selected=2;
    bar.pins=1;
    bar.tabs[0].pinned=YES;
    mouse.buttonNumber=2;
    for (NSUInteger i=0;i<2;i++) {
        activations=closes=0;
        mouse.locationInWindow=NSMakePoint(NSMidX([bar tabRect:i]),14);
        [bar otherMouseDown:(id)mouse];
        assert(!activations && closes==1 && lastClosed==(int)bar.tabs[i].number && bar.selected==2);
    }
    mouse.buttonNumber=0;
    bar.pins=0;
    bar.tabs[0].pinned=NO;
    bar.selected=0;
}

static void insideSlot(NSData *blank, NSData *painted, NSRect slot) {
    const uint32_t *a=blank.bytes,*b=painted.bytes;
    NSUInteger changed=0;
    for (NSUInteger i=0;i<760*56;i++) {
        if (a[i]==b[i]) continue;
        assert(NSPointInRect(NSMakePoint((i%760+0.5)/2,(i/760+0.5)/2),slot));
        changed++;
    }
    assert(changed>12);
}

// Draw at 90 points per tab. A full-size name and the production caption
// must paint identical pixels once we replace the file with that caption.
static void ordinaryNames(Detached *bar) {
    SmTab *tab=bar.tabs[0];
    bar.pins=0;
    bar.selected=0;
    bar.hover=NSNotFound;
    bar.offset=0;
    bar.highContrast=NO;
    NSFont *font=[NSFont systemFontOfSize:12];
    NSDictionary *style=@{NSFontAttributeName:font};
    for (NSString *name in @[@"WWWWiii.md",@"WWWWWiii.md",@"miss-13-ceiling.md",
                             @"Cabin under the hill.md",@"WW🐋Wiii.md",@"Ferry schedules e\u0301abc.md"]) {
        tab.path=[@"/Generated" stringByAppendingPathComponent:name];
        tab.accessibilityLabel=name;
        [bar setFrameSize:NSMakeSize(300,28)];
        assert(bar.width==90);
        NSData *actual=paint(bar);
        NSString *caption=tab.caption;
        assert([name sizeWithAttributes:style].width>66);
        if (name.length<=10) { assert([caption isEqual:name]); continue; }
        NSRange gap=[caption rangeOfString:@"…"];
        assert(gap.location!=NSNotFound);
        assert([name hasPrefix:[caption substringToIndex:gap.location]]);
        NSString *tail=[caption substringFromIndex:NSMaxRange(gap)];
        assert([name hasSuffix:tail] && tail.length>=7);
        assert([name rangeOfComposedCharacterSequenceAtIndex:name.length-tail.length].location==name.length-tail.length);
        assert([caption sizeWithAttributes:style].width<=66);
        assert([tab.accessibilityLabel isEqual:name]);
        tab.path=[@"/Generated" stringByAppendingPathComponent:caption];
        tab.accessibilityLabel=caption;
        assert([actual isEqual:paint(bar)]);
        tab.path=[@"/Generated" stringByAppendingPathComponent:name];
        tab.accessibilityLabel=name;
        [bar setFrameSize:NSMakeSize(2280,28)];
        (void)paint(bar);
        assert([tab.caption isEqual:name]);
    }
    [bar setFrameSize:NSMakeSize(380,28)];
}

static void targets(Detached *bar, Mouse *mouse) {
    for (int i=0;i<4;i++) {
        bar.highContrast=i>=2;
        bar.ink=i%2 ? NSColor.whiteColor : NSColor.blackColor;
        bar.paper=i%2 ? NSColor.blackColor : NSColor.whiteColor;
        [bar mouseExited:(id)mouse];
        NSData *rest=paint(bar);
        NSRect slot=[bar actionSlot:0];
        assert(NSEqualRects(slot,NSMakeRect(3,5,18,18)));
        bar.tabs[0].edited=YES;
        NSData *dot=paint(bar);
        insideSlot(rest,dot,slot);
        mouse.locationInWindow=NSMakePoint(40,14);
        [bar mouseMoved:(id)mouse];
        NSData *close=paint(bar);
        insideSlot(rest,close,slot);
        assert(![dot isEqual:close]);
        bar.tabs[0].edited=NO;
        assert([close isEqual:paint(bar)]);
        mouse.locationInWindow=NSMakePoint(365,14);
        [bar mouseMoved:(id)mouse];
        assert(![rest isEqual:paint(bar)]);
        mouse.locationInWindow=NSMakePoint(40,14);
        [bar mouseMoved:(id)mouse];
        NSData *body=paint(bar);
        mouse.locationInWindow=NSMakePoint(12,14);
        [bar mouseMoved:(id)mouse];
        assert(![body isEqual:paint(bar)]);
        [bar mouseExited:(id)mouse];
        assert(!bar.toolTip && [rest isEqual:paint(bar)]);
    }
}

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
            mouse.locationInWindow=NSMakePoint(NSMidX([bar tabRect:1])-(action==1),14);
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
        middleClick(bar,mouse);
        targets(bar,mouse);
        ordinaryNames(bar);
        captions(bar);
        puts("Dominant axis, Control, exact midpoint, Escape and release passed.");
    }
}
