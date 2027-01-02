// Retain the OS focus ring, keyboard navigation and dismissal of native menus.
// Draw segments directly with AppKit paths so macOS 26 does not build a SwiftUI
// ImageRenderer graph inside CATransaction flush on every mode change.
__attribute__((visibility("hidden")))
@interface SmModeCell : NSSegmentedCell
@property BOOL highContrast;
@property NSColor *accent, *ink, *paper;
@end
@implementation SmModeCell
- (void)drawWithFrame:(NSRect)cellFrame inView:(NSView *)controlView {
    NSInteger count=self.segmentCount;
    if (count<=0) return;
    CGFloat total=0;
    for (NSInteger i=0;i<count;i++) total+=[self widthForSegment:i];
    CGFloat scale=total>0 ? NSWidth(cellFrame)/total : 0;
    CGFloat x=cellFrame.origin.x;
    for (NSInteger i=0;i<count;i++) {
        CGFloat w=scale>0 ? [self widthForSegment:i]*scale : NSWidth(cellFrame)/count;
        NSRect seg=NSMakeRect(x,cellFrame.origin.y,w,NSHeight(cellFrame));
        [self drawSegment:i inFrame:seg withView:controlView];
        x+=w;
    }
}
- (void)drawSegment:(NSInteger)index inFrame:(NSRect)frame withView:(NSView *)view {
    (void)view;
    BOOL selected=[self isSelectedForSegment:index];
    BOOL enabled=[self isEnabledForSegment:index];
    NSColor *ink=self.ink ?: NSColor.labelColor;
    NSColor *accent=self.accent ?: NSColor.controlAccentColor;
    if (!enabled) ink=NSColor.disabledControlTextColor;
    if (selected) {
        NSBezierPath *path=[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(frame,1,1) xRadius:7 yRadius:7];
        [(self.paper ?: NSColor.controlBackgroundColor) setFill];
        [path fill];
        if (self.highContrast) {
            [ink setStroke];
            path.lineWidth=2;
            [path stroke];
        }
    }
    BOOL named=NSWidth(frame)>34;
    NSImage *image=[self imageForSegment:index];
    if (selected && enabled) {
        ink=accent;
        if (@available(macOS 12.0,*)) image=[image imageWithSymbolConfiguration:
            [NSImageSymbolConfiguration configurationWithPaletteColors:@[accent]]];
    }
    NSPoint center=NSMakePoint(NSMinX(frame)+16,NSMidY(frame));
    NSRect icon=NSMakeRect(center.x-image.size.width/2,center.y-image.size.height/2,image.size.width,image.size.height);
    [image drawInRect:icon fromRect:NSZeroRect operation:NSCompositingOperationSourceOver
        fraction:enabled?1:.4 respectFlipped:YES hints:nil];
    if (!named) return;
    NSString *label=[self labelForSegment:index];
    NSDictionary *attrs=@{NSFontAttributeName:[NSFont systemFontOfSize:13 weight:NSFontWeightMedium],
                          NSForegroundColorAttributeName:ink};
    NSSize sz=[label sizeWithAttributes:attrs];
    [label drawAtPoint:NSMakePoint(NSMinX(frame)+29,round(NSMidY(frame)-sz.height/2)) withAttributes:attrs];
}
- (void)drawFocusRingMaskWithFrame:(NSRect)cellFrame inView:(NSView *)controlView {
    (void)controlView;
    [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(cellFrame,0.5,1.5) xRadius:5.5 yRadius:5.5] fill];
}
@end

__attribute__((visibility("hidden")))
@interface SmModes : NSSegmentedControl
@end
@implementation SmModes
+ (Class)cellClass { return SmModeCell.class; }
- (BOOL)wantsUpdateLayer { return NO; }
- (BOOL)acceptsFirstResponder { return YES; }
- (void)keyDown:(NSEvent *)key {
    NSInteger i=self.selectedSegment;
    switch (key.keyCode) {
        case 123: case 126: i=(i+3)%4; break;
        case 124: case 125: i=(i+1)%4; break;
        case 115: i=0; break;
        case 119: i=3; break;
        default: [super keyDown:key]; return;
    }
    if ([self isEnabledForSegment:i]) {
        self.selectedSegment=i;
        [self sendAction:self.action to:self.target];
        [self.window makeFirstResponder:self];
    }
}
@end

static uint64_t menuRevision;
typedef struct {
    NSSize strip;
    CGFloat width;
    uint64_t revision;
    uint32_t mode, writable, ready;
} ToolbarState;

static void set_hidden(NSView *view, BOOL hidden) {
    if (view.hidden != hidden) view.hidden = hidden;
}
static void set_frame(NSView *view, NSRect frame) {
    if (!NSEqualRects(view.frame, frame)) view.frame = frame;
}

__attribute__((visibility("hidden")))
@interface SmSidebarButton : NSButton
@property NSColor *paper;
@end
@implementation SmSidebarButton
- (void)drawRect:(NSRect)dirty {
    if (_paper) {
        [_paper setFill];
        [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(self.bounds,1,1) xRadius:7 yRadius:7] fill];
    }
    [super drawRect:dirty];
}
@end

__attribute__((visibility("hidden")))
@interface SmToolbar : NSView {
@public
    ToolbarState last;
    uint64_t syncedRevision;
    CGFloat widths[4];
}
@property SmModes *modes;
@property SmSidebarButton *folder;
@property NSPopUpButton *compact,*gear;
@property NSTextField *filename;
@property NSArray<NSNumber *> *commands;
@property BOOL empty;
@property CGFloat inset;
- (void)showName:(NSString *)name;
- (void)applyInk:(NSColor *)ink accent:(NSColor *)accent;
@end

@implementation SmToolbar
- (void)chooseMode:(SmModes *)sender {
    add(1,self.commands[sender.selectedSegment].intValue,host_of(self.window),nil);
}
- (void)choose:(NSControl *)sender {
    add(1,(int32_t)sender.tag,host_of(self.window),nil);
}
- (NSPopUpButton *)button:(NSString *)label commands:(NSArray<NSNumber *> *)commands {
    NSPopUpButton *button=[[NSPopUpButton alloc] initWithFrame:NSZeroRect pullsDown:YES];
    button.bordered=NO;
    button.controlSize=NSControlSizeSmall;
    button.accessibilityLabel=label;
    button.menu.autoenablesItems=NO;
    [button addItemWithTitle:label];
    for (NSNumber *command in commands) {
        if (!command.intValue) { [button.menu addItem:NSMenuItem.separatorItem]; continue; }
        NSMenuItem *base=find_item(NSApp.mainMenu,command.intValue);
        if (!base) continue;
        NSMenuItem *item=[button.menu addItemWithTitle:base.title action:@selector(choose:) keyEquivalent:@""];
        item.tag=command.integerValue;
        item.target=self;
        // The desk publishes menu state after drawing the toolbar. Track the
        // actual command even when the document needs no further redraw.
        // The compact mode picker uses this window's writable state instead.
        if (commands!=_commands)
            [item bind:NSEnabledBinding toObject:base withKeyPath:@"enabled" options:nil];
    }
    [self addSubview:button];
    return button;
}
- (instancetype)initWithFrame:(NSRect)frame {
    if (!(self=[super initWithFrame:frame])) return nil;
    syncedRevision=UINT64_MAX;
    _commands=@[@187,@59,@84,@51];
    _modes=[[SmModes alloc] initWithFrame:NSZeroRect];
    _modes.segmentCount=4;
    _modes.controlSize=NSControlSizeRegular;
    _modes.trackingMode=NSSegmentSwitchTrackingSelectOne;
    _modes.target=self;
    _modes.action=@selector(chooseMode:);
    _modes.accessibilityLabel=@"View";
    NSDictionary *attrs=@{NSFontAttributeName:[NSFont systemFontOfSize:13 weight:NSFontWeightMedium]};
    for (NSInteger i=0;i<4;i++) {
        NSString *title=find_item(NSApp.mainMenu,_commands[i].intValue).title;
        [_modes setLabel:title forSegment:i];
        widths[i]=ceil([title sizeWithAttributes:attrs].width)+8;
        [_modes setToolTip:[NSString stringWithFormat:@"%@   ⌥⌘%ld",title,(long)i] forSegment:i];
    }
    [self addSubview:_modes];
    _compact=[self button:@"View" commands:_commands];
    _compact.imagePosition=NSImageOnly;
    _gear=[self button:@"Settings" commands:@[@97,@0,@8,@9,@48,@0,@194,@92,@193,@0,@47,@46]];
    _gear.imagePosition=NSImageOnly;
    ((NSPopUpButtonCell *)_gear.cell).arrowPosition=NSPopUpNoArrow;
    _gear.toolTip=@"Settings";
    _filename=[NSTextField labelWithString:@""];
    _filename.alignment=NSTextAlignmentCenter;
    _filename.font=[NSFont systemFontOfSize:13 weight:NSFontWeightSemibold];
    _filename.lineBreakMode=NSLineBreakByTruncatingMiddle;
    _filename.usesSingleLineMode=YES;
    _folder=[[SmSidebarButton alloc] initWithFrame:NSZeroRect];
    _folder.image=[NSImage imageWithSystemSymbolName:@"sidebar.left" accessibilityDescription:nil];
    _folder.imagePosition=NSImageOnly;
    _folder.target=self;
    _folder.action=@selector(choose:);
    _folder.bordered=NO;
    _folder.tag=37;
    _folder.toolTip=_folder.accessibilityLabel=@"Files in This Folder";
    _folder.hidden=YES;
    [self applyInk:NSColor.labelColor accent:NSColor.controlAccentColor];
    return self;
}
- (void)showName:(NSString *)name {
    NSString *next=name ?: @"";
    if (![_filename.stringValue isEqual:next]) {
        _filename.stringValue=next;
        _filename.toolTip=name;
        if (self.superview && NSWidth(self.superview.bounds)>0) [self place:NSWidth(self.superview.bounds)];
    }
}
- (void)applyInk:(NSColor *)ink accent:(NSColor *)accent {
    SmModeCell *cell=(SmModeCell *)_modes.cell;
    cell.ink=ink;
    cell.accent=accent;
    _filename.textColor=ink;
    _folder.contentTintColor=ink;
    NSArray *icons=@[@"book",@"pencil.line",@"rectangle.split.2x1",@"chevron.left.forwardslash.chevron.right"];
    NSImageSymbolConfiguration *config=[NSImageSymbolConfiguration configurationWithPointSize:14 weight:NSFontWeightRegular];
    if (@available(macOS 12.0,*)) {
        config=[config configurationByApplyingConfiguration:[NSImageSymbolConfiguration configurationWithPaletteColors:@[ink]]];
    }
    for (NSInteger i=0;i<4;i++) {
        NSString *help=[_modes toolTipForSegment:i];
        NSImage *icon=[NSImage imageWithSystemSymbolName:icons[i] accessibilityDescription:help];
        [_modes setImage:[icon imageWithSymbolConfiguration:config] forSegment:i];
    }
    _gear.itemArray.firstObject.image=[[NSImage imageWithSystemSymbolName:@"gearshape" accessibilityDescription:@"Settings"]
        imageWithSymbolConfiguration:config];
    _modes.needsDisplay=YES;
}
- (void)place:(CGFloat)width {
    NSView *parent=self.superview;
    if (_folder.superview!=parent) [parent addSubview:_folder];
    if (_filename.superview!=parent) [parent addSubview:_filename];
    CGFloat y=round((NSHeight(parent.bounds)-28)/2);
    set_frame(_folder,NSMakeRect(_inset,y,32,28));
    BOOL compact=width<550;
    BOOL allNames=width>=700;
    set_hidden(_modes,_empty || compact);
    set_hidden(_compact,_empty || !compact);
    set_hidden(_filename,_empty);
    CGFloat size=0;
    NSInteger mode=MAX(0,_modes.selectedSegment);
    for (NSInteger i=0;i<4;i++) {
        CGFloat segment=32+((allNames || i==mode)?widths[i]:0);
        if ([_modes widthForSegment:i]!=segment) [_modes setWidth:segment forSegment:i];
        size+=segment;
    }
    set_frame(_modes,NSMakeRect(0,0,size,28));
    set_frame(_compact,NSMakeRect(0,0,44,28));
    if (compact && !_empty) {
        _compact.itemArray.firstObject.image=[_modes imageForSegment:mode];
        _compact.toolTip=_compact.accessibilityLabel=[_modes toolTipForSegment:mode];
    }
    set_frame(_gear,NSMakeRect(_empty ? 0 : (compact?44:size)+8,0,32,28));
    CGFloat w=NSMaxX(_gear.frame);
    set_frame(self,NSMakeRect(width-w-12,y,w,28));
    // Center the title in the window when it fits whole; otherwise center it
    // in the free space between the sidebar button and the view controls.
    CGFloat leftBound=_inset+32+24;
    CGFloat rightBound=NSMinX(self.frame)-24;
    CGFloat available=MAX(0,rightBound-leftBound);
    CGFloat titleW=ceil([_filename.stringValue sizeWithAttributes:@{NSFontAttributeName:_filename.font}].width)+4;
    CGFloat centeredHalf=MIN(width/2-leftBound,rightBound-width/2);
    if (centeredHalf>50 && titleW<=2*centeredHalf) {
        set_frame(_filename,NSMakeRect(width/2-centeredHalf,y+5,2*centeredHalf,18));
    } else {
        set_frame(_filename,NSMakeRect(leftBound,y+5,available,18));
    }
}
@end

static char toolbarKey;
void sm_toolbar(uint64_t host,uint32_t mode,uint32_t writable,uint32_t ready) {
    @autoreleasepool {
        NSWindow *window=window_of(host);
        NSView *parent=titleStrip(window);
        if (!parent) return;
        SmToolbar *bar=objc_getAssociatedObject(window,&toolbarKey);
        SmTabs *tabs=tabsFor(window);
        CGFloat width=NSWidth(window.contentView.bounds);
        if (!bar || bar.superview!=parent) {
            if (!find_item(NSApp.mainMenu,187)) return;
            if (!bar) {
                bar=[[SmToolbar alloc] initWithFrame:NSZeroRect];
                objc_setAssociatedObject(window,&toolbarKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            }
            [parent addSubview:bar];
            [bar showName:window.representedURL.lastPathComponent ?: window.title];
        } else {
            ToolbarState last=bar->last;
            if (last.revision==menuRevision && last.ready==ready && last.writable==writable &&
                last.mode==mode && bar.modes.selectedSegment==mode && last.width==width &&
                NSEqualSizes(last.strip,parent.bounds.size) && [bar.filename.textColor isEqual:tabs.ink]) return;
        }
        bar.empty=!(ready&1);
        NSButton *zoom=[window standardWindowButton:NSWindowZoomButton];
        bar.inset=NSMaxX([parent convertRect:zoom.bounds fromView:zoom])+12;
        set_hidden(bar.folder,bar.empty);
        bar.folder.tag=(ready&64)?334:(ready&32)?34:37;
        bar.folder.toolTip=bar.folder.accessibilityLabel=(ready&16)?@"Hide Sidebar":@"Show Sidebar";
        SmModeCell *cell=(SmModeCell *)bar.modes.cell;
        if (bar->last.ready>>8 != ready>>8 || ![bar.filename.textColor isEqual:tabs.ink]) {
            NSColor *accent=[NSColor colorWithSRGBRed:((ready>>24)&255)/255. green:((ready>>16)&255)/255.
                blue:((ready>>8)&255)/255. alpha:1];
            [bar applyInk:tabs.ink ?: NSColor.labelColor accent:accent];
        }
        if (!cell.paper || bar->last.writable>>8!=writable>>8) {
            cell.paper=[NSColor colorWithSRGBRed:((writable>>24)&255)/255. green:((writable>>16)&255)/255.
                blue:((writable>>8)&255)/255. alpha:1];
            bar.modes.needsDisplay=YES;
        }
        bar.folder.paper=(ready&16)?cell.paper:nil;
        bar.folder.contentTintColor=(ready&16)?cell.accent:cell.ink;
        bar.folder.needsDisplay=YES;
        cell.highContrast=!!(ready&2);
        if (bar.modes.selectedSegment!=mode) bar.modes.selectedSegment=mode;
        [bar place:width];
        for (NSInteger i=0;i<4;i++) {
            BOOL enabled=(writable&1) || !i;
            if ([bar.modes isEnabledForSegment:i]!=enabled) [bar.modes setEnabled:enabled forSegment:i];
            NSMenuItem *item=[bar.compact itemAtIndex:i+1];
            if (item.enabled!=enabled) item.enabled=enabled;
            NSControlStateValue state=i==mode ? NSControlStateValueOn : NSControlStateValueOff;
            if (item.state!=state) item.state=state;
        }
        if (bar->syncedRevision!=menuRevision) {
            bar->syncedRevision=menuRevision;
            for (NSMenuItem *item in bar.gear.itemArray) {
                if (!item.tag) continue;
                NSMenuItem *base=find_item(NSApp.mainMenu,(int32_t)item.tag);
                if (![item.title isEqual:base.title]) item.title=base.title;
                if (item.state!=base.state) item.state=base.state;
            }
        }
        bar->last=(ToolbarState){parent.bounds.size,width,menuRevision,mode,writable,ready};
    }
}
