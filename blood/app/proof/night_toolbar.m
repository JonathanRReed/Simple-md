// Check the production controls on a detached view. No NSWindow, event loop,
// system menu installation or activation. The menu catalogue and command
// destination stand in for the rest of the application.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>

@interface SmTabs : NSView
- (void)reveal;
@property NSInteger count,pins;
@property (readonly) CGFloat leading;
@end
static NSWindow *window_of(uint64_t host) { (void)host; return nil; }
static uint64_t host_of(NSWindow *window) { assert(!window); return 1; }
static NSView *titleStrip(NSWindow *window) { (void)window; return nil; }
static SmTabs *tabsFor(NSWindow *window) { (void)window; return nil; }
static NSInteger selected;
static NSMutableDictionary<NSNumber *,NSMenuItem *> *catalogue;
static void add(uint32_t kind,int32_t tag,uint64_t host,NSString *text) {
    assert(kind==1 && host==1 && !text);
    selected=tag;
}

static NSMenuItem *find_item(NSMenu *menu,int32_t tag) {
    (void)menu;
    NSDictionary *names=@{@187:@"Read",@59:@"Live Preview",@84:@"Side by Side",@51:@"Source",
        @46:@"Export as PDF…",@47:@"Export as HTML…",@8:@"Decrease Reading Size",@9:@"Increase Reading Size",@48:@"GitHub Style",@97:@"Settings…",
        @194:@"Show Tab Sidebar",@92:@"Left and Right Panes",@193:@"Top and Bottom Panes"};
    if (!names[@(tag)]) return nil;
    if (!catalogue) catalogue=[NSMutableDictionary new];
    if (catalogue[@(tag)]) return catalogue[@(tag)];
    NSMenuItem *item=[[NSMenuItem alloc] initWithTitle:names[@(tag)] action:nil keyEquivalent:@""];
    catalogue[@(tag)]=item;
    item.tag=tag;
    return item;
}
#include "../native/toolbar.inc"

static void key(SmModes *modes,unsigned short code,NSInteger tag) {
    selected=-1;
    NSEvent *event=[NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:0
        windowNumber:0 context:nil characters:@"" charactersIgnoringModifiers:@"" isARepeat:NO keyCode:code];
    [modes keyDown:event];
    assert(selected==tag);
}

static void choose(NSPopUpButton *button,NSInteger tag) {
    NSMenuItem *item=[button.menu itemWithTag:tag];
    assert(item.enabled && item.action==@selector(choose:) && item.target==button.superview);
    selected=-1;
    [button.menu performActionForItemAtIndex:[button.menu indexOfItem:item]];
    assert(selected==tag);
}

static void render(SmToolbar *bar,NSString *folder,NSInteger width,BOOL dark,BOOL omit) {
    BOOL high=[(SmModeCell *)bar.modes.cell highContrast];
    NSAppearanceName variant=high ? (dark ? NSAppearanceNameAccessibilityHighContrastDarkAqua : NSAppearanceNameAccessibilityHighContrastAqua)
        : (dark ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua);
    bar.appearance=[NSAppearance appearanceNamed:variant];
    if (omit) ((SmModeCell *)bar.modes.cell).highContrast=NO;
    NSSize size=NSMakeSize(ceil(NSWidth(bar.bounds))+16,34);
    NSBitmapImageRep *bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:2*size.width
        pixelsHigh:2*size.height bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
        colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    bitmap.size=size;
    NSGraphicsContext *context=[NSGraphicsContext graphicsContextWithBitmapImageRep:bitmap];
    [bar.appearance performAsCurrentDrawingAppearance:^{
        [NSGraphicsContext saveGraphicsState];
        NSGraphicsContext.currentContext=context;
        [NSColor.windowBackgroundColor setFill];
        NSRectFill(NSMakeRect(0,0,size.width,size.height));
        CGContextTranslateCTM(context.CGContext,8,3);
        [bar layoutSubtreeIfNeeded];
        [bar displayRectIgnoringOpacity:bar.bounds inContext:context];
        [NSGraphicsContext restoreGraphicsState];
    }];
    NSString *name=[NSString stringWithFormat:@"detached-%ld-%@%@.png",(long)width,omit ? @"omitted-" : high ? @"contrast-" : @"",dark ? @"dark" : @"light"];
    NSData *png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    ((SmModeCell *)bar.modes.cell).highContrast=high;
    assert([png writeToFile:[folder stringByAppendingPathComponent:name] atomically:YES]);
}

int main(int argc,const char *argv[]) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        NSView *parent=[[NSView alloc] initWithFrame:NSMakeRect(0,0,900,34)];
        SmToolbar *bar=[[SmToolbar alloc] initWithFrame:NSZeroRect];
        [parent addSubview:bar];
        assert(!parent.window && !bar.window && bar.modes.segmentCount==4);
        assert(bar.folder.hidden);
        bar.folder.hidden=NO;
        bar.inset=80;
        [bar.gear performClick:nil];
        assert(selected==97 && [bar.gear.toolTip isEqual:@"Settings"] && [bar.gear.accessibilityLabel isEqual:@"Settings"]);
        [bar.folder performClick:nil];
        assert(selected==37 && [bar.folder.accessibilityLabel isEqual:@"Files in This Folder"]);
        bar.modes.selectedSegment=0;
        bar.compact.itemArray.firstObject.title=@"Read";
        for (NSNumber *n in @[@420,@514,@515,@679,@680,@900]) {
            CGFloat width=n.doubleValue;
            [parent setFrameSize:NSMakeSize(width,34)];
            [bar place:width];
            if (argc==2 && (width==514 || width==679 || width==900)) {
                for (NSNumber *dark in @[@NO,@YES]) render(bar,[NSString stringWithUTF8String:argv[1]],width,dark.boolValue,NO);
            }
            assert(bar.compact.hidden==(width>679) && bar.modes.hidden==(width<=679));
            assert(!bar.reading.hidden && !bar.gear.hidden);
            assert(NSHeight(bar.frame)==28 && NSMaxX(bar.frame)==width-8 && NSMinX(bar.frame)>80);
            for (NSNumber *tag in @[@46,@47]) {
                assert(![bar.reading.menu itemWithTag:tag.intValue].hidden);
                choose(bar.reading,tag.intValue);
            }
            NSRect active=bar.compact.hidden ? bar.modes.frame : bar.compact.frame;
            assert(!NSIntersectsRect(active,bar.gear.frame));
            assert(bar.folder.superview==parent && NSMinX(bar.folder.frame)==80);
            assert(NSMaxX(bar.folder.frame)<NSMinX(bar.frame) && NSMaxX(bar.gear.frame)==NSWidth(bar.bounds));
            if (!bar.reading.hidden) {
                assert(!NSIntersectsRect(bar.reading.frame,active));
                assert(!NSIntersectsRect(bar.reading.frame,bar.gear.frame));
            }
        }
        assert([bar.modes.cell isKindOfClass:SmModeCell.class]);
        ((SmModeCell *)bar.modes.cell).highContrast=YES;
        if (argc==2) for (NSNumber *dark in @[@NO,@YES]) {
            render(bar,[NSString stringWithUTF8String:argv[1]],900,dark.boolValue,NO);
            render(bar,[NSString stringWithUTF8String:argv[1]],900,dark.boolValue,YES);
        }
        assert(bar.modes.acceptsFirstResponder);
        bar.modes.selectedSegment=0;
        key(bar.modes,123,51);
        key(bar.modes,124,187);
        key(bar.modes,125,59);
        key(bar.modes,125,84);
        key(bar.modes,126,59);
        key(bar.modes,119,51);
        key(bar.modes,115,187);
        // The desk draws the toolbar before updating the File menu.
        // A menu opened after loading finishes must see the new commands
        // even if no other action has caused a redraw.
        for (NSNumber *ready in @[@NO,@YES,@NO,@YES]) {
            BOOL readerReady=ready.boolValue;
            for (NSNumber *tag in @[@46,@47]) catalogue[tag].enabled=readerReady;
            menuRevision++;
            for (NSPopUpButton *button in @[bar.reading]) {
                [button.menu update];
                for (NSNumber *tag in @[@46,@47]) {
                    NSMenuItem *item=[button.menu itemWithTag:tag.integerValue];
                    if (!item || item.enabled!=readerReady)
                        fprintf(stderr,"tag=%d expected enabled=%d actual=%d present=%d\n",
                                tag.intValue,readerReady,item.enabled,item!=nil);
                    assert(item && item.enabled==readerReady);
                }
            }
        }
        choose(bar.reading,8);
        choose(bar.reading,9);
        choose(bar.reading,48);
        choose(bar.reading,97);
        choose(bar.reading,194);
        choose(bar.reading,92);
        choose(bar.reading,193);
        bar.hasTabs=YES;
        // One or two tabs leave the four modes one click away in a normal window.
        for (NSNumber *n in @[@1,@2,@3]) {
            bar.tabRoom=120+27+112*n.doubleValue;
            for (NSNumber *w in @[@740,@860,@1440]) {
                [parent setFrameSize:NSMakeSize(w.doubleValue,34)];
                [bar place:w.doubleValue];
                BOOL open=NSMinX(bar.frame)-8>=bar.tabRoom;
                assert(bar.modes.hidden || open);
                if (w.intValue==1440 || (w.intValue==860 && n.intValue<3)) assert(!bar.modes.hidden);
                if (w.intValue==860 && n.intValue==3) assert(!bar.modes.hidden && open);
            }
        }
        for (NSNumber *n in @[@420,@514,@550,@740,@860,@1440,@740]) {
            CGFloat width=n.doubleValue;
            [parent setFrameSize:NSMakeSize(width,34)];
            [bar place:width];
            CGFloat strip=NSMinX(bar.frame)-90-8;
            assert(strip>=(width>=740 ? 392 : 194));
            assert(!NSIntersectsRect(bar.compact.frame,bar.gear.frame));
            assert((bar.compact.imagePosition==NSImageOnly)==(width<550));
            choose(bar.reading,194);
            choose(bar.compact,59);
        }
        bar.empty=YES;
        [bar place:420];
        assert(!bar.gear.hidden && bar.modes.hidden && bar.compact.hidden && bar.reading.hidden);
        bar.empty=NO;
        bar.hasTabs=NO;
        bar.shortTitle=YES;
        [bar place:900];
        assert(!bar.compact.hidden && !bar.gear.hidden);
        assert(!bar.window);
        puts("Detached toolbar geometry, mode arrows, Home and End, Settings and Layout dispatch passed");
    }
    return 0;
}
