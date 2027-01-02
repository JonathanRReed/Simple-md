// Check the production controls on a detached view. No NSWindow, event loop,
// system menu installation or activation. The menu catalogue and command
// destination stand in for the rest of the application.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>

@interface SmTabs : NSView
- (void)reveal;
@property NSInteger count,pins;
@property NSColor *ink;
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
    NSDictionary *names=@{@187:@"Read",@59:@"Write",@84:@"Split",@51:@"Source",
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
        choose(bar.gear,97);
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
            assert(bar.compact.hidden==(width>=550) && bar.modes.hidden==(width<550));
            assert(!bar.filename.hidden && !bar.gear.hidden);
            assert(NSHeight(bar.frame)==28 && NSMaxX(bar.frame)==width-12 && NSMinX(bar.frame)>80);
            for (NSNumber *tag in @[@46,@47]) {
                assert(![bar.gear.menu itemWithTag:tag.intValue].hidden);
                choose(bar.gear,tag.intValue);
            }
            NSRect active=bar.compact.hidden ? bar.modes.frame : bar.compact.frame;
            assert(!NSIntersectsRect(active,bar.gear.frame));
            assert(bar.folder.superview==parent && NSMinX(bar.folder.frame)==80);
            assert(NSMaxX(bar.folder.frame)<NSMinX(bar.frame) && NSMaxX(bar.gear.frame)==NSWidth(bar.bounds));
            assert(NSMidX(bar.filename.frame)==width/2);
            assert(NSMaxX(bar.filename.frame)+12<=NSMinX(bar.frame));
            assert(NSMaxX(bar.folder.frame)<NSMinX(bar.filename.frame));
            for (int i=0;i<4;i++) {
                assert([bar.modes imageForSegment:i]);
                NSString *title=[bar.modes labelForSegment:i];
                NSString *help=[NSString stringWithFormat:@"%@   ⌥⌘%d",title,i];
                assert([[bar.modes toolTipForSegment:i] isEqual:help]);
                assert([[bar.modes imageForSegment:i].accessibilityDescription isEqual:help]);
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
            for (NSPopUpButton *button in @[bar.gear]) {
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
        choose(bar.gear,8);
        choose(bar.gear,9);
        choose(bar.gear,48);
        choose(bar.gear,97);
        choose(bar.gear,194);
        choose(bar.gear,92);
        choose(bar.gear,193);

        // All widths, every view active once, with short and long filenames.
        // At >= 700 all four words show; at 550..699 only the active word shows; below 550 one menu.
        // Title centers in the window when it fits whole, else centers between sidebar and view controls.
        NSArray<NSNumber *> *widths=@[@420,@549,@550,@680,@700,@740,@800,@860,@1084,@1440];
        NSArray<NSString *> *titles=@[@"a.md",@"AGENTS.md",@"The height of the tide at the north pier after the storm.md"];
        for (NSString *name in titles) {
            [bar showName:name];
            CGFloat titleW=ceil([name sizeWithAttributes:@{NSFontAttributeName:bar.filename.font}].width)+4;
            for (int mode=0;mode<4;mode++) {
                bar.modes.selectedSegment=mode;
                for (NSNumber *w in widths) {
                    CGFloat width=w.doubleValue;
                    [parent setFrameSize:NSMakeSize(width,48)];
                    [bar place:width];
                    BOOL compact=width<550;
                    BOOL allNames=width>=700;
                    assert(bar.compact.hidden==!compact && bar.modes.hidden==compact);
                    assert(!bar.filename.hidden && !bar.gear.hidden && !bar.folder.hidden);
                    NSRect active=compact ? bar.compact.frame : bar.modes.frame;
                    assert(!NSIntersectsRect(active,bar.gear.frame));
                    assert(NSMaxX(bar.gear.frame)==NSWidth(bar.bounds));
                    assert(NSMaxX(bar.frame)==width-12 && NSHeight(bar.frame)==28);
                    if (!compact) {
                        CGFloat total=0;
                        for (int i=0;i<4;i++) {
                            CGFloat sw=[bar.modes widthForSegment:i];
                            if (allNames || i==mode) {
                                assert(sw>=32+bar->widths[i] && sw>60);
                            } else {
                                assert(sw==32);
                            }
                            total+=sw;
                        }
                        assert(NSWidth(bar.modes.frame)==total);
                    }
                    CGFloat leftBound=NSMaxX(bar.folder.frame)+24;
                    CGFloat rightBound=NSMinX(bar.frame)-24;
                    assert(NSMinX(bar.filename.frame)>=leftBound);
                    assert(NSMaxX(bar.filename.frame)<=rightBound);
                    assert(NSWidth(bar.filename.frame)>100);
                    CGFloat centeredHalf=MIN(width/2-leftBound,rightBound-width/2);
                    if (centeredHalf>50 && titleW<=2*centeredHalf) {
                        assert(fabs(NSMidX(bar.filename.frame)-width/2)<=0.5);
                    } else {
                        assert(fabs(NSMidX(bar.filename.frame)-(leftBound+rightBound)/2)<=0.5);
                    }
                }
            }
        }
        [bar showName:@"The height of the tide at the north pier after the storm.md"];
        for (NSNumber *n in @[@420,@514,@550,@700,@740,@860,@1440,@740]) {
            CGFloat width=n.doubleValue;
            [parent setFrameSize:NSMakeSize(width,34)];
            [bar place:width];
            CGFloat strip=NSMinX(bar.frame)-90-8;
            assert(strip>=(width>=700 ? width-460 : 194));
            assert(!NSIntersectsRect(bar.compact.frame,bar.gear.frame));
            assert(bar.compact.imagePosition==NSImageOnly && bar.compact.hidden==(width>=550));
            choose(bar.gear,194);
            choose(bar.compact,59);
        }
        bar.empty=YES;
        [bar place:420];
        assert(!bar.gear.hidden && bar.modes.hidden && bar.compact.hidden && bar.filename.hidden);
        bar.empty=NO;
        [parent setFrameSize:NSMakeSize(900,48)];
        [bar place:900];
        assert(!bar.modes.hidden && !bar.gear.hidden && !bar.filename.hidden);
        assert(!bar.window);
        puts("Detached toolbar geometry, mode arrows, Home and End, Settings and Layout dispatch passed");
    }
    return 0;
}
