// Retain the OS focus ring, keyboard navigation and dismissal of native menus.
// Draw segments directly with AppKit paths so macOS 26 does not build a SwiftUI
// ImageRenderer graph inside CATransaction flush on every mode change.
__attribute__((visibility("hidden")))
@interface SmModeCell : NSSegmentedCell
@property BOOL highContrast;
@property NSColor *accent;
@end
@implementation SmModeCell
- (void)drawWithFrame:(NSRect)cellFrame inView:(NSView *)controlView {
    NSRect track=NSInsetRect(cellFrame,0.5,1.5);
    [NSColor.quaternaryLabelColor setFill];
    [[NSBezierPath bezierPathWithRoundedRect:track xRadius:5.5 yRadius:5.5] fill];
    NSInteger count=self.segmentCount;
    if (count<=0) return;
    CGFloat total=0;
    for (NSInteger i=0;i<count;i++) total+=[self widthForSegment:i];
    CGFloat scale=total>0 ? NSWidth(cellFrame)/total : 0;
    CGFloat x=cellFrame.origin.x;
    for (NSInteger i=0;i<count;i++) {
        CGFloat w=scale>0 ? [self widthForSegment:i]*scale : NSWidth(cellFrame)/count;
        NSRect seg=NSMakeRect(x,cellFrame.origin.y,w,NSHeight(cellFrame));
        if (i>0 && ![self isSelectedForSegment:i] && ![self isSelectedForSegment:i-1]) {
            [NSColor.separatorColor setFill];
            NSRectFill(NSMakeRect(round(x),NSMinY(track)+4,1,MAX(0,NSHeight(track)-8)));
        }
        [self drawSegment:i inFrame:seg withView:controlView];
        x+=w;
    }
}
- (void)drawSegment:(NSInteger)index inFrame:(NSRect)frame withView:(NSView *)view {
    (void)view;
    BOOL selected=[self isSelectedForSegment:index];
    BOOL enabled=[self isEnabledForSegment:index];
    if (selected) {
        [(enabled ? (self.accent ?: NSColor.controlAccentColor) : NSColor.quaternaryLabelColor) setFill];
        [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(frame,0.5,1.5) xRadius:5.5 yRadius:5.5] fill];
        if (self.highContrast) {
            [NSColor.labelColor setStroke];
            NSBezierPath *ring=[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(frame,1.5,1.5) xRadius:5 yRadius:5];
            ring.lineWidth=2;
            [ring stroke];
        }
    }
    NSString *label=[self labelForSegment:index];
    if (!label.length) return;
    NSColor *ink=selected ? (enabled ? NSColor.whiteColor : NSColor.labelColor) : (enabled ? NSColor.labelColor : NSColor.disabledControlTextColor);
    NSDictionary *attrs=@{NSFontAttributeName:[NSFont systemFontOfSize:11],NSForegroundColorAttributeName:ink};
    NSSize sz=[label sizeWithAttributes:attrs];
    NSRect text=NSMakeRect(frame.origin.x+floor((NSWidth(frame)-sz.width)*0.5),
                           frame.origin.y+floor((NSHeight(frame)-sz.height)*0.5),
                           ceil(sz.width),ceil(sz.height));
    [label drawInRect:text withAttributes:attrs];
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
    CGFloat width, tabRoom, tabsMinX, tabsWidth;
    uint64_t revision;
    uint32_t mode, writable, ready;
    BOOL hasTabs;
} ToolbarState;

static void set_hidden(NSView *view, BOOL hidden) {
    if (view.hidden != hidden) view.hidden = hidden;
}
static void set_frame(NSView *view, NSRect frame) {
    if (!NSEqualRects(view.frame, frame)) view.frame = frame;
}

__attribute__((visibility("hidden")))
@interface SmToolbar : NSView {
@public
    ToolbarState last;
    uint64_t syncedRevision;
    CGFloat modesHeight, compactHeight;
}
@property SmModes *modes;
@property NSButton *folder,*gear;
@property NSPopUpButton *compact,*reading;
@property NSArray<NSNumber *> *commands;
@property BOOL hasTabs,empty,shortTitle;
@property CGFloat inset;
@property CGFloat tabRoom;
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
    _modes.controlSize=NSControlSizeSmall;
    _modes.trackingMode=NSSegmentSwitchTrackingSelectOne;
    _modes.target=self;
    _modes.action=@selector(chooseMode:);
    _modes.accessibilityLabel=@"Editing Mode";
    NSDictionary *attrs=@{NSFontAttributeName:[NSFont systemFontOfSize:11]};
    CGFloat total=0;
    for (NSInteger i=0;i<4;i++) {
        NSString *title=find_item(NSApp.mainMenu,_commands[i].intValue).title;
        [_modes setLabel:title forSegment:i];
        CGFloat w=ceil([title sizeWithAttributes:attrs].width)+16;
        [_modes setWidth:w forSegment:i];
        total+=w;
    }
    modesHeight=20;
    _modes.frame=NSMakeRect(0,0,total,modesHeight);
    [self addSubview:_modes];
    _compact=[self button:@"Mode" commands:_commands];
    compactHeight=_compact.fittingSize.height;
    _reading=[self button:@"Aa" commands:@[@8,@9,@48,@97,@0,@194,@92,@193,@0,@47,@46]];
    _reading.accessibilityLabel=@"Reading Options";
    _folder=[NSButton buttonWithImage:[NSImage imageWithSystemSymbolName:@"sidebar.left" accessibilityDescription:nil]
        target:self action:@selector(choose:)];
    _folder.bordered=NO;
    _folder.tag=37;
    _folder.toolTip=_folder.accessibilityLabel=@"Files in This Folder";
    _folder.hidden=YES;
    _gear=[NSButton buttonWithImage:[NSImage imageWithSystemSymbolName:@"gearshape" accessibilityDescription:nil]
        target:self action:@selector(choose:)];
    _gear.bordered=NO;
    _gear.tag=97;
    _gear.accessibilityLabel=_gear.toolTip=@"Settings";
    [self addSubview:_gear];
    return self;
}
- (void)place:(CGFloat)width {
    NSView *parent=self.superview;
    if (_folder.superview!=parent) [parent addSubview:_folder];
    set_frame(_folder,NSMakeRect(_inset,round((NSHeight(parent.bounds)-24)/2),26,24));
    BOOL compact=width<=679 || (self.hasTabs ? width<self.tabRoom+368 : self.shortTitle);
    BOOL icons=width<550;
    if (icons!=(_compact.imagePosition==NSImageOnly)) {
        _compact.itemArray.firstObject.image=icons ? [NSImage imageWithSystemSymbolName:@"book" accessibilityDescription:nil] : nil;
        _compact.imagePosition=icons ? NSImageOnly : NSNoImage;
    }
    set_hidden(_modes,_empty || compact);
    set_hidden(_compact,_empty || !compact);
    set_hidden(_reading,_empty);
    NSView *control=compact ? (NSView *)_compact : _modes;
    CGFloat ch=compact ? compactHeight : modesHeight;
    CGFloat size=compact ? (icons ? 40 : 108) : 276;
    set_frame(control,NSMakeRect(0,round((28-ch)/2),size,ch));
    set_frame(_reading,NSMakeRect(size+4,2,42,24));
    set_frame(_gear,NSMakeRect(_empty ? 0 : NSMaxX(_reading.frame)+4,2,26,24));
    CGFloat w=NSMaxX(_gear.frame);
    set_frame(self,NSMakeRect(NSWidth(parent.bounds)-w-8,round((NSHeight(parent.bounds)-28)/2),w,28));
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
        BOOL hasTabs=tabs.superview!=nil;
        CGFloat tabRoom=hasTabs ? NSMinX(tabs.frame)+tabs.leading+27+112*MIN(3,(CGFloat)tabs.count-tabs.pins) : 0;
        CGFloat tabsMinX=hasTabs ? NSMinX(tabs.frame) : 0;
        CGFloat tabsWidth=hasTabs ? NSWidth(tabs.frame) : 0;
        if (!bar) {
            if (!find_item(NSApp.mainMenu,187)) return;
            bar=[[SmToolbar alloc] initWithFrame:NSZeroRect];
            objc_setAssociatedObject(window,&toolbarKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            [parent addSubview:bar];
        } else if (bar.superview==parent) {
            // Typing or switching tabs leaves the toolbar unchanged when neither
            // the controls, the menus nor the tab strip's reserved space moved.
            ToolbarState last=bar->last;
            if (last.revision==menuRevision && last.ready==ready && last.writable==writable &&
                last.mode==mode && bar.modes.selectedSegment==mode && last.width==width &&
                last.hasTabs==hasTabs && last.tabRoom==tabRoom &&
                last.tabsMinX==tabsMinX && last.tabsWidth==tabsWidth &&
                NSEqualSizes(last.strip,parent.bounds.size)) return;
        }
        bar.empty=!(ready&1);
        bar.shortTitle=!!(ready&8);
        NSButton *zoom=[window standardWindowButton:NSWindowZoomButton];
        bar.inset=NSMaxX([parent convertRect:zoom.bounds fromView:zoom])+12;
        set_hidden(bar.folder,!(ready&4));
        SmModeCell *cell=(SmModeCell *)bar.modes.cell;
        if (bar->last.ready>>8 != ready>>8 || !cell.accent) {
            cell.accent=[NSColor colorWithSRGBRed:((ready>>24)&255)/255. green:((ready>>16)&255)/255.
                blue:((ready>>8)&255)/255. alpha:1];
            bar.modes.needsDisplay=YES;
        }
        if ([cell isKindOfClass:SmModeCell.class] && cell.highContrast!=!!(ready&2)) {
            cell.highContrast=!!(ready&2);
            bar.modes.needsDisplay=YES;
        }
        bar.hasTabs=hasTabs;
        if (hasTabs) {
            CGFloat start=bar.inset+(bar.folder.hidden ? 0 : 30);
            tabRoom+=start-tabsMinX;
            tabsMinX=start;
        }
        bar.tabRoom=tabRoom;
        [bar place:width];
        // A keystroke repaints the page but usually leaves every control alone.
        if (bar.modes.selectedSegment!=mode) bar.modes.selectedSegment=mode;
        if (!bar.compact.hidden) {
            NSString *title=[bar.modes labelForSegment:mode];
            if (![bar.compact.itemArray.firstObject.title isEqual:title]) bar.compact.itemArray.firstObject.title=title;
        }
        for (NSInteger i=0;i<4;i++) {
            BOOL enabled=writable || !i;
            if ([bar.modes isEnabledForSegment:i]!=enabled) [bar.modes setEnabled:enabled forSegment:i];
            NSMenuItem *item=[bar.compact itemAtIndex:i+1];
            if (item.enabled!=enabled) item.enabled=enabled;
            NSControlStateValue state=i==mode ? NSControlStateValueOn : NSControlStateValueOff;
            if (item.state!=state) item.state=state;
        }
        if (bar->syncedRevision!=menuRevision) {
            bar->syncedRevision=menuRevision;
            for (NSMenuItem *item in bar.reading.itemArray) {
                if (!item.tag) continue;
                NSMenuItem *base=find_item(NSApp.mainMenu,(int32_t)item.tag);
                if (![item.title isEqual:base.title]) item.title=base.title;
                if (item.state!=base.state) item.state=base.state;
            }
        }
        if (hasTabs) {
            CGFloat w=MAX(1,NSMinX(bar.frame)-8-tabsMinX);
            if (NSWidth(tabs.frame)!=w || NSMinX(tabs.frame)!=tabsMinX) {
                tabs.frame=NSMakeRect(tabsMinX,NSMinY(tabs.frame),w,28);
                [tabs reveal];
            }
            tabsWidth=NSWidth(tabs.frame);
        }
        bar->last=(ToolbarState){parent.bounds.size,width,tabRoom,tabsMinX,tabsWidth,menuRevision,mode,writable,ready,hasTabs};
    }
}
