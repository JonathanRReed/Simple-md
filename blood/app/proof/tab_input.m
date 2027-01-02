// Detached NSView. No window or monitor installation.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>
@interface SmTarget : NSObject
@end
@implementation SmTarget
@end
static BOOL testBoard;
static NSView *titleStrip(NSWindow *window) { (void)window; return nil; }
@interface TabWindow : NSObject
@property (getter=isDocumentEdited) BOOL documentEdited;
@property NSColor *backgroundColor;
@end
@implementation TabWindow
@end
static TabWindow *owner;
static NSWindow *window_of(uint64_t host) { assert(host==1); return (id)owner; }
static NSWindow *current(void) { return nil; }
static uint64_t host_of(NSWindow *w) { assert(!w); return 1; }
static NSMenuItem *find_item(NSMenu *m,int tag) {
    (void)m;
    return [[NSMenuItem alloc] initWithTitle:@(tag).stringValue action:nil keyEquivalent:@""];
}
static NSString *text_of(const uint8_t *raw,size_t n) {
    return [[NSString alloc] initWithBytes:raw length:n encoding:NSUTF8StringEncoding];
}
static int contextTag,contextTab;
static int received, activations, closes, lastClosed, searches;
static void add(int kind,int tag,uint64_t host,NSString *text) {
    if (kind==14) { contextTag=tag; contextTab=(int)host; }
    if (kind==1 && tag==35 && host==1) searches++;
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
@property NSTimeInterval now;
@property BOOL reduced;
@end
@implementation Detached
- (NSTimeInterval)markerTime { return self.now; }
- (BOOL)reduceMotion { return self.reduced; }
- (NSPoint)convertPoint:(NSPoint)p fromView:(NSView *)v { (void)v;return p; }
@end
// Keep the right-click target even if selection changes while the menu is open.
static void contextMenu(Detached *bar, Mouse *mouse) {
    mouse.locationInWindow=NSMakePoint(NSMidX([bar tabRect:1]),14);
    SmTab *tab=bar.tabs[1];
    for (int mode=0;mode<3;mode++) {
        tab.path=mode ? @"/Generated/Pier.md" : @"Untitled";
        tab.pinned=mode==2;
        bar.selected=0;
        NSMenu *menu=[bar menuForEvent:(id)mouse];
        assert(menu.numberOfItems==10);
        bar.selected=2;
        for (NSNumber *tag in @[@117,@118,@5,@74,@75,@39,@104,@184,@185,tab.pinned ? @192 : @101]) {
            NSMenuItem *item=[menu itemWithTag:tag.intValue];
            BOOL needsFile=[@[@117,@118,@5,@74,@75,@39] containsObject:tag];
            assert(item && item.enabled==(!needsFile || mode!=0));
            if (!item.enabled) continue;
            contextTag=contextTab=0;
            [menu performActionForItemAtIndex:[menu indexOfItem:item]];
            assert(contextTag==tag.intValue && contextTab==(int)tab.number);
        }
    }
    tab.path=nil;
    tab.pinned=NO;
    bar.selected=0;
}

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

// Check duplicate names and the four split positions on the native tab children.
static void accessibility(void) {
    owner=[TabWindow new];
    for (NSUInteger side=0;side<4;side++) {
        NSString *position=@[@"Left pane",@"Right pane",@"Top pane",@"Bottom pane"][side];
        sm_tabs(1,3,42,0xffffff,0,1);
        for (NSNumber *number in @[@7,@42,@8]) {
            NSString *path=[NSString stringWithFormat:@"/Generated/%@/Day.md",number];
            unsigned flags=number.intValue==7 ? 2 : number.intValue==42 ? (4u<<side)|1 : 0;
            sm_tab(1,number.intValue,(const uint8_t *)path.UTF8String,strlen(path.UTF8String),flags,(const uint8_t *)"Day",3);
        }
        SmTabs *bar=tabsFor((id)owner);
        assert([owner.backgroundColor isEqual:bar.paper]);
        assert(bar.accessibilityTabs.count==3 && bar.accessibilityValue==bar.tabs[1] && owner.documentEdited);
        assert([bar.tabs[0].accessibilityHelp hasPrefix:@"Pinned, 1 of 3, "]);
        for (NSUInteger i=0;i<3;i++) {
            SmTab *tab=bar.tabs[i];
            assert(tab.accessibilitySelected==(i==1));
            NSString *label=[NSString stringWithFormat:@"Day.md (/Generated/%@)",@(tab.number)];
            assert([tab.accessibilityLabel isEqual:label]);
            assert([tab.accessibilityHelp hasSuffix:tab.path]);
            assert(tab.number==((i==0) ? 7 : i==1 ? 42 : 8));
        }
        assert([bar.tabs[1].accessibilityHelp isEqual:[position stringByAppendingString:@", Edited, 2 of 3, /Generated/42/Day.md"]]);
        closes=0;
        assert(bar.tabs[1].accessibilityCustomActions.firstObject.handler());
        assert(closes==1 && lastClosed==42);
    }
    owner=nil;
}

// Exercise the same two-phase updates that Blood sends. At y=3 the
// indicator is the only ink for these empty, unedited labels.
static void selectTab(NSUInteger number,BOOL enabled) {
    sm_tabs(1,3,number,0xffffff,0,enabled ? 4 : 0);
    for (NSUInteger i=1;i<=3;i++) sm_tab(1,i,(const uint8_t *)"",0,0,NULL,0);
}
static void markerFrames(void) {
    owner=[TabWindow new];
    Detached *bar=[[Detached alloc] initWithFrame:NSMakeRect(0,0,380,28)];
    NSView *parent=[[NSView alloc] initWithFrame:bar.bounds];
    [parent addSubview:bar];
    objc_setAssociatedObject(owner,&TabsKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    bar.hover=NSNotFound;
    selectTab(1,YES);
    selectTab(3,YES);
    assert(bar.selected==2 && bar.accessibilityValue==bar.tabs[2]);
    CGFloat last=-1;
    for (NSNumber *ms in @[@0,@40,@80,@120,@160]) {
        bar.now=ms.doubleValue/1000;
        NSData *pixels=paint(bar);
        CGFloat x=NSMinX([bar marker]);
        assert(x>last && (ms.integerValue==160)==(bar.markerTimer==nil));
        const uint8_t *row=(const uint8_t *)pixels.bytes+6*760*4;
        int left=0;
        while (left<696 && row[4*left]>240) left++;
        assert(fabs(left*.5-x)<10);
        last=x;
    }
    assert(last==NSMinX([bar tabRect:2]));
    selectTab(1,YES);
    bar.now=.20;
    NSRect midway=[bar marker];
    selectTab(2,YES);
    assert(bar.selected==1 && NSEqualRects([bar marker],midway));
    bar.reduced=YES;
    assert(NSEqualRects([bar marker],[bar tabRect:1]) && !bar.markerTimer);
    selectTab(3,YES);
    assert(!bar.markerTimer && NSEqualRects([bar marker],[bar tabRect:2]));
    bar.reduced=NO;
    selectTab(1,NO);
    assert(!bar.markerTimer && NSEqualRects([bar marker],[bar tabRect:0]));
    owner=nil;
}

int main(void) {
    @autoreleasepool {
        (void)titleHeight;
        [NSApplication.sharedApplication setActivationPolicy:NSApplicationActivationPolicyProhibited];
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
        mouse.modifierFlags=0;
        bar.pins=1;
        NSRect pin=[bar tabRect:0];
        mouse.scrollingDeltaY=-bar.lane;
        [bar scrollWheel:(id)mouse];
        assert(bar.offset==72+bar.lane && NSEqualRects(pin,[bar tabRect:0]));
        mouse.scrollingDeltaY=-10000;
        [bar scrollWheel:(id)mouse];
        assert(bar.offset==bar.limit && NSEqualRects(pin,[bar tabRect:0]));
        mouse.scrollingDeltaY=10000;
        [bar scrollWheel:(id)mouse];
        assert(!bar.offset);
        bar.pins=0;
        contextMenu(bar,mouse);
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
        accessibility();
        markerFrames();
        targets(bar,mouse);
        ordinaryNames(bar);
        captions(bar);
        [bar setFrameSize:NSMakeSize(440,28)];
        assert(bar.search && !bar.search.hidden && NSMinX(bar.search.frame)==bar.available);
        assert([bar.accessibilityChildren containsObject:bar.search]);
        assert([bar.search.accessibilityLabel isEqual:@"Open Quickly"]);
        assert([bar index:NSMakePoint(396,12)]==NSNotFound);
        [bar.search performClick:nil];
        assert(searches==1);
        [bar setFrameSize:NSMakeSize(439,28)];
        assert(bar.search.hidden && bar.available==409 && ![bar.accessibilityChildren containsObject:bar.search]);
        puts("Dominant axis, Control, exact midpoint, Escape and release passed.");
    }
}
