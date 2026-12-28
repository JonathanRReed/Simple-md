// Retain the OS focus ring, keyboard navigation and dismissal of native menus.
__attribute__((visibility("hidden")))
@interface SmModeCell : NSSegmentedCell
@property BOOL highContrast;
@end
@implementation SmModeCell
- (void)drawSegment:(NSInteger)index inFrame:(NSRect)frame withView:(NSView *)view {
    [super drawSegment:index inFrame:frame withView:view];
    if (self.highContrast && [self isSelectedForSegment:index]) {
        [NSColor.labelColor setStroke];
        NSBezierPath *ring=[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(frame,1.5,1.5) xRadius:5 yRadius:5];
        ring.lineWidth=2;
        [ring stroke];
    }
}
@end

__attribute__((visibility("hidden")))
@interface SmModes : NSSegmentedControl
@end
@implementation SmModes
+ (Class)cellClass { return SmModeCell.class; }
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

__attribute__((visibility("hidden")))
@interface SmToolbar : NSView {
@public
    ToolbarState last;
}
@property SmModes *modes;
@property NSButton *folder;
@property NSPopUpButton *compact,*reading,*layout;
@property NSArray<NSNumber *> *commands;
@property BOOL hasTabs;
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
        NSMenuItem *base=find_item(NSApp.mainMenu,command.intValue);
        if (!base) continue;
        NSMenuItem *item=[button.menu addItemWithTitle:base.title action:@selector(choose:) keyEquivalent:@""];
        item.tag=command.integerValue;
        item.target=self;
    }
    [self addSubview:button];
    return button;
}
- (instancetype)initWithFrame:(NSRect)frame {
    if (!(self=[super initWithFrame:frame])) return nil;
    _commands=@[@187,@59,@84,@51];
    _modes=[[SmModes alloc] initWithFrame:NSZeroRect];
    _modes.segmentCount=4;
    _modes.controlSize=NSControlSizeSmall;
    _modes.trackingMode=NSSegmentSwitchTrackingSelectOne;
    _modes.target=self;
    _modes.action=@selector(chooseMode:);
    _modes.accessibilityLabel=@"Editing Mode";
    for (NSInteger i=0;i<4;i++) [_modes setLabel:find_item(NSApp.mainMenu,_commands[i].intValue).title forSegment:i];
    [_modes sizeToFit];
    [self addSubview:_modes];
    _compact=[self button:@"Mode" commands:_commands];
    _reading=[self button:@"Aa" commands:@[@8,@9,@48,@97]];
    _reading.accessibilityLabel=@"Reading Options";
    _folder=[NSButton buttonWithImage:[NSImage imageWithSystemSymbolName:@"folder" accessibilityDescription:nil]
        target:self action:@selector(choose:)];
    _folder.bordered=NO;
    _folder.tag=37;
    _folder.toolTip=_folder.accessibilityLabel=@"Files in This Folder";
    _folder.hidden=YES;
    [self addSubview:_folder];
    _layout=[self button:@"Layout" commands:@[@194,@92,@193]];
    return self;
}
- (void)place:(CGFloat)width {
    // One click changes the mode as long as the open tabs, up to three, keep
    // a readable name. Then the four modes fold into a menu with the same commands.
    CGFloat others=4+42+4+62+(_folder.hidden ? 0 : 30)+16;
    BOOL compact=width<=679 || (self.hasTabs && width<self.tabRoom+NSWidth(_modes.frame)+others);
    BOOL icons=self.hasTabs && width<550;
    if (icons!=(_compact.imagePosition==NSImageOnly)) {
        for (NSPopUpButton *button in @[_compact,_layout]) {
            NSString *symbol=button==_compact ? @"book" : @"rectangle.split.2x1";
            button.itemArray.firstObject.image=icons ? [NSImage imageWithSystemSymbolName:symbol accessibilityDescription:nil] : nil;
            button.imagePosition=icons ? NSImageOnly : NSNoImage;
        }
    }
    _modes.hidden=compact;
    _compact.hidden=!compact;
    _reading.hidden=width<=514;
    NSView *control=compact ? (NSView *)_compact : _modes;
    CGFloat size=icons ? 40 : compact ? (self.hasTabs ? 100 : 108) : NSWidth(_modes.frame);
    control.frame=NSMakeRect(0,round((28-control.fittingSize.height)/2),size,control.fittingSize.height);
    _reading.frame=NSMakeRect(size+4,2,42,24);
    _layout.frame=NSMakeRect(size+(_reading.hidden ? 4 : 50),2,icons ? 40 : self.hasTabs ? 62 : 68,24);
    NSView *parent=self.superview;
    _folder.frame=NSMakeRect(NSMaxX(_layout.frame)+4,2,26,24);
    CGFloat w=_folder.hidden ? NSMaxX(_layout.frame) : NSMaxX(_folder.frame);
    self.frame=NSMakeRect(NSWidth(parent.bounds)-w-8,round((NSHeight(parent.bounds)-28)/2),w,28);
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
        if (!bar) {
            if (!find_item(NSApp.mainMenu,187)) return;
            bar=[[SmToolbar alloc] initWithFrame:NSZeroRect];
            objc_setAssociatedObject(window,&toolbarKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            [parent addSubview:bar];
        } else if (!tabs.superview && !bar.hasTabs && bar.superview==parent) {
            // Typing changes the page without changing the controls. A visible
            // tab strip still needs room for its labels on each layout.
            ToolbarState last=bar->last;
            if (last.revision==menuRevision && last.ready==ready && last.writable==writable &&
                last.mode==mode && bar.modes.selectedSegment==mode && last.width==width &&
                NSEqualSizes(last.strip,parent.bounds.size)) return;
        }
        bar->last=(ToolbarState){parent.bounds.size,width,menuRevision,mode,writable,ready};
        bar.hidden=!(ready&1);
        bar.folder.hidden=!(ready&4);
        SmModeCell *cell=(SmModeCell *)bar.modes.cell;
        if ([cell isKindOfClass:SmModeCell.class] && cell.highContrast!=!!(ready&2)) {
            cell.highContrast=!!(ready&2);
            bar.modes.needsDisplay=YES;
        }
        bar.hasTabs=tabs.superview!=nil;
        bar.tabRoom=NSMinX(tabs.frame)+tabs.leading+27+112*MIN(3,(CGFloat)tabs.count-tabs.pins);
        [bar place:width];
        // A keystroke repaints the page but usually leaves every control alone.
        if (bar.modes.selectedSegment!=mode) bar.modes.selectedSegment=mode;
        NSString *title=[bar.modes labelForSegment:mode];
        if (![bar.compact.itemArray.firstObject.title isEqual:title]) bar.compact.itemArray.firstObject.title=title;
        for (NSInteger i=0;i<4;i++) {
            BOOL enabled=writable || !i;
            if ([bar.modes isEnabledForSegment:i]!=enabled) [bar.modes setEnabled:enabled forSegment:i];
            NSMenuItem *item=[bar.compact itemAtIndex:i+1];
            if (item.enabled!=enabled) item.enabled=enabled;
            NSControlStateValue state=i==mode ? NSControlStateValueOn : NSControlStateValueOff;
            if (item.state!=state) item.state=state;
        }
        for (NSPopUpButton *button in @[bar.layout,bar.reading]) {
            for (NSMenuItem *item in button.itemArray) {
                if (!item.tag) continue;
                NSMenuItem *base=find_item(NSApp.mainMenu,(int32_t)item.tag);
                if (item.enabled!=base.enabled) item.enabled=base.enabled;
                if (![item.title isEqual:base.title]) item.title=base.title;
                if (item.state!=base.state) item.state=base.state;
            }
        }
        if (tabs.superview) {
            CGFloat right=bar.hidden ? NSWidth(parent.bounds)-27 : NSMinX(bar.frame)-8;
            CGFloat width=MAX(1,right-NSMinX(tabs.frame));
            if (NSWidth(tabs.frame)!=width) {
                [tabs setFrameSize:NSMakeSize(width,28)];
                [tabs reveal];
            }
        }
    }
}
