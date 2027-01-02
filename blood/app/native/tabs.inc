// A sibling of the drawing view. Orders identify a document, even after
// another tab becomes selected or moves to another window.
@class SmTabs;
@interface SmTab : NSAccessibilityElement
@property uint64_t number;
@property NSString *path, *caption;
@property BOOL edited, pinned;
@end

@interface SmTabs : NSView
@property NSMutableArray<SmTab *> *tabs;
@property NSUInteger count, selected, pins, hover, pressed;
@property CGFloat offset;
@property NSRect previousMarker;
@property NSTimeInterval markerStart;
@property NSTimer *markerTimer;
@property uint64_t focus;
@property NSPoint start;
@property BOOL dragging, after, highContrast, overClose;
@property id escapeMonitor;
@property NSUInteger dropIndex;
@property NSColor *paper, *ink, *accent;
@property NSTrackingArea *tracking;
@property NSButton *search;
- (void)reveal;
@end

static char TabsKey;
static SmTabs *tabsFor(NSWindow *w) { return objc_getAssociatedObject(w,&TabsKey); }
static CGFloat titleHeight(NSWindow *w) { return MAX(0,w.contentView.bounds.size.height-NSMaxY(w.contentLayoutRect)); }

@implementation SmTab
- (BOOL)accessibilityPerformPress {
    add(10,(int32_t)self.number,0,nil);
    return YES;
}
- (NSArray *)accessibilityCustomActions {
    if (!self.number) return @[];
    uint64_t number = self.number;
    return @[[[NSAccessibilityCustomAction alloc] initWithName:@"Close Tab" handler:^BOOL(void) {
        add(11,(int32_t)number,0,nil);
        return YES;
    }]];
}
- (void)choose:(id)sender { (void)sender; [self accessibilityPerformPress]; }
@end

// Same names get the nearest folders that tell them apart. VoiceOver and the Window menu say the whole path.
static NSString *shortName(SmTabs *bar, SmTab *tab) {
    NSArray<NSString *> *parts = tab.path.pathComponents;
    NSString *name = parts.lastObject;
    if (!name || [tab.accessibilityLabel isEqual:name]) return tab.accessibilityLabel;
    for (NSUInteger n=2;n<=parts.count;n++) {
        NSString *end = [NSString pathWithComponents:[parts subarrayWithRange:NSMakeRange(parts.count-n,n)]];
        NSUInteger same = 0;
        for (SmTab *other in bar.tabs) same += [other.path isEqual:end] || [other.path hasSuffix:[@"/" stringByAppendingString:end]];
        if (same<2) return [NSString stringWithFormat:@"%@ — %@",name,end.stringByDeletingLastPathComponent];
    }
    return tab.accessibilityLabel;
}

// Keep the distinguishing folder, if any, and the last seven UTF-16 units.
// Round outward to whole characters when an ending contains an emoji or accent.
static NSString *fileCaption(SmTabs *bar, SmTab *tab, NSString *folder, NSString *file,
                             CGFloat width, NSDictionary *style) {
    NSString *head=folder ? [folder stringByAppendingString:@" · "] : @"";
    NSString *label=folder ? [head stringByAppendingString:file] : file;
    if ([label sizeWithAttributes:style].width<=width) return label;
    NSString *prefix=[head stringByAppendingString:@"…"];
    if (folder && ([prefix sizeWithAttributes:style].width>width || width<52)) {
        NSUInteger shared=0;
        for (SmTab *other in bar.tabs) {
            if (other==tab || ![other.path.lastPathComponent isEqual:file]) continue;
            NSString *name=shortName(bar,other);
            if (name.length<=file.length+3) continue;
            NSString *peer=[name substringFromIndex:file.length+3];
            shared=MAX(shared,[folder commonPrefixWithString:peer options:NSLiteralSearch].length);
        }
        if (shared && shared<folder.length) {
            NSUInteger start=[folder rangeOfComposedCharacterSequenceAtIndex:shared].location;
            folder=[@"…" stringByAppendingString:[folder substringFromIndex:start]];
        }
        return folder;
    }
    NSUInteger cut=file.length>7 ? [file rangeOfComposedCharacterSequenceAtIndex:file.length-7].location : 0;
    while (cut<file.length && [[prefix stringByAppendingString:[file substringFromIndex:cut]] sizeWithAttributes:style].width>width) {
        cut=NSMaxRange([file rangeOfComposedCharacterSequenceAtIndex:cut]);
    }
    NSString *tail=[@"…" stringByAppendingString:[file substringFromIndex:cut]];
    for (NSUInteger i=0;i<cut;) {
        NSRange cluster=[file rangeOfComposedCharacterSequenceAtIndex:i];
        NSString *next=[head stringByAppendingString:[file substringWithRange:cluster]];
        if ([[next stringByAppendingString:tail] sizeWithAttributes:style].width>width) break;
        head=next;
        i=NSMaxRange(cluster);
    }
    return [head stringByAppendingString:tail];
}

@implementation SmTabs
- (BOOL)isFlipped { return YES; }
- (BOOL)isAccessibilityElement { return !self.hidden; }
- (NSString *)accessibilityRole { return NSAccessibilityTabGroupRole; }
- (NSArray *)accessibilityTabs { return self.tabs; }
- (NSArray *)accessibilityChildren {
    return !self.search || self.search.hidden ? self.tabs : [(NSArray *)self.tabs arrayByAddingObject:self.search];
}
- (id)accessibilityValue { return self.selected < self.tabs.count ? self.tabs[self.selected] : nil; }
- (CGFloat)available { return MAX(1,NSWidth(self.bounds)-(NSWidth(self.bounds)>=440 ? 58 : 30)); }
- (CGFloat)pinWidth {
    if (!self.pins) return 0;
    return MIN(62,MAX(1,self.available-(self.pins<self.count ? 92 : 0))/self.pins);
}
- (CGFloat)leading { return self.pins ? self.pins*self.pinWidth+12 : 0; }
- (CGFloat)lane { return MAX(1,self.available-self.leading); }
- (CGFloat)width {
    CGFloat share = self.lane/MAX(1,self.count-self.pins);
    if (share>=112) return MIN(225,floor(share*2)/2);
    // Fill the lane with whole tabs at rest. Allow three compact tabs on
    // smaller windows, keeping the close target clear of the folder name.
    CGFloat slots=MAX(self.lane>=270 ? 3 : 1,floor(self.lane/112));
    // Snap to a 2x pixel, including when the lane does not divide evenly.
    return floor(self.lane*2/slots)/2;
}
- (CGFloat)limit { return MAX(0,(self.count-self.pins)*self.width-self.lane); }
- (NSRect)tabRect:(NSUInteger)i {
    if (i<self.pins) return NSMakeRect(i*self.pinWidth,0,self.pinWidth,28);
    return NSMakeRect(self.leading+(i-self.pins)*self.width-self.offset,0,self.width,28);
}
- (NSRect)actionSlot:(NSUInteger)i {
    return NSMakeRect(NSMinX([self tabRect:i])+3,5,18,18);
}
- (NSRect)visibleTab:(NSUInteger)i {
    NSRect lane = i<self.pins ? self.bounds : NSMakeRect(self.leading,0,self.lane,28);
    return NSIntersectionRect([self tabRect:i],lane);
}
// Only the fill travels. Keyboard focus, accessibility and mouse targets
// switch documents immediately, even on a second press during the glide.
- (NSTimeInterval)markerTime { return NSProcessInfo.processInfo.systemUptime; }
- (BOOL)reduceMotion { return NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceMotion; }
- (void)stopMarker {
    [_markerTimer invalidate];
    _markerTimer=nil;
    _previousMarker=NSZeroRect;
}
- (NSRect)marker {
    NSRect goal=self.selected<self.count ? [self visibleTab:self.selected] : NSZeroRect;
    if (!_markerTimer) return goal;
    CGFloat left=1-([self markerTime]-_markerStart)/0.160;
    if (left<=0 || [self reduceMotion] || NSIsEmptyRect(goal)) {
        [self stopMarker];
        return goal;
    }
    CGFloat mix=left*left*left;
    goal.origin.x+=mix*(NSMinX(_previousMarker)-NSMinX(goal));
    goal.size.width+=mix*(NSWidth(_previousMarker)-NSWidth(goal));
    return goal;
}
- (void)moveMarker {
    if (NSIsEmptyRect(_previousMarker) || _markerTimer || self.selected>=self.count) return;
    if (NSEqualRects(_previousMarker,[self visibleTab:self.selected]) || [self reduceMotion]) {
        [self stopMarker];
        return;
    }
    _markerStart=[self markerTime];
    __weak SmTabs *bar=self;
    _markerTimer=[NSTimer timerWithTimeInterval:1./60 repeats:YES block:^(NSTimer *timer) {
        SmTabs *view=bar;
        if (!view || !view.window || view.hidden) { [timer invalidate]; [view stopMarker]; return; }
        [view marker];
        view.needsDisplay=YES;
    }];
    [NSRunLoop.mainRunLoop addTimer:_markerTimer forMode:NSRunLoopCommonModes];
}
- (void)resetCursorRects { [self addCursorRect:self.bounds cursor:NSCursor.arrowCursor]; }
- (void)reveal {
    NSUInteger i = self.selected;
    if (self.focus) for (SmTab *t in self.tabs)
        if (t.number==self.focus) { i=[self.tabs indexOfObjectIdenticalTo:t]; break; }
    if (i>=self.pins && i<self.count) {
        CGFloat x=(i-self.pins)*self.width;
        self.offset=MIN(x,MAX(self.offset,x+self.width-self.lane));
    }
    self.offset=MIN(self.limit,MAX(0,self.offset));
    self.needsDisplay = YES;
}
- (void)openQuickly:(id)sender {
    (void)sender;
    add(1,35,host_of(self.window),nil);
}
- (void)setFrameSize:(NSSize)size {
    [self stopMarker];
    [super setFrameSize:size];
    if (size.width>=440 && !self.search) {
        self.search=[NSButton buttonWithImage:[NSImage imageWithSystemSymbolName:@"magnifyingglass" accessibilityDescription:nil]
            target:self action:@selector(openQuickly:)];
        self.search.bordered=NO;
        self.search.toolTip=self.search.accessibilityLabel=@"Open Quickly";
        [self addSubview:self.search];
    }
    self.search.hidden=size.width<440;
    if (size.width>=440) self.search.frame=NSMakeRect(size.width-58,2,28,24);
    [self reveal];
}
- (void)updateTrackingAreas {
    [super updateTrackingAreas];
    if (self.tracking) [self removeTrackingArea:self.tracking];
    self.tracking = [[NSTrackingArea alloc] initWithRect:NSZeroRect options:NSTrackingInVisibleRect |
        NSTrackingActiveInKeyWindow | NSTrackingMouseMoved | NSTrackingMouseEnteredAndExited owner:self userInfo:nil];
    [self addTrackingArea:self.tracking];
}
- (NSUInteger)index:(NSPoint)p {
    if (!NSPointInRect(p,self.bounds)) return NSNotFound;
    if (p.x>=NSWidth(self.bounds)-30) return self.count;
    if (p.x>=self.available) return NSNotFound;
    if (p.x<self.pins*self.pinWidth) return (NSUInteger)(p.x/self.pinWidth);
    if (p.x<self.leading) return NSNotFound;
    NSUInteger i = self.pins+(NSUInteger)((p.x-self.leading+self.offset)/self.width);
    return i<self.count ? i : NSNotFound;
}
- (void)mouseMoved:(NSEvent *)e {
    NSPoint point=[self convertPoint:e.locationInWindow fromView:nil];
    self.hover = [self index:point];
    self.overClose = self.hover<self.tabs.count && NSPointInRect(point,[self actionSlot:self.hover]);
    self.toolTip = self.hover<self.tabs.count ? self.tabs[self.hover].path : nil;
    self.needsDisplay = YES;
}
- (void)mouseEntered:(NSEvent *)e { [self mouseMoved:e]; }
- (void)clearHover {
    self.hover=NSNotFound;
    self.overClose=NO;
    self.toolTip=nil;
    self.needsDisplay=YES;
}
- (void)mouseExited:(NSEvent *)e { (void)e; [self clearHover]; }
- (void)scrollWheel:(NSEvent *)e {
    if (e.modifierFlags & NSEventModifierFlagControl) return;
    [self stopMarker];
    CGFloat delta = fabs(e.scrollingDeltaX)>fabs(e.scrollingDeltaY) ? e.scrollingDeltaX : e.scrollingDeltaY;
    self.offset=MIN(self.limit,MAX(0,self.offset-delta*(e.hasPreciseScrollingDeltas ? 1 : 28)));
    [self clearHover];
}
// Keep the target document stable while AppKit tracks the menu.
- (void)tabAction:(NSMenuItem *)item {
    add(14,(int32_t)item.tag,[item.representedObject unsignedLongLongValue],nil);
}
- (NSMenu *)menuForEvent:(NSEvent *)event {
    NSUInteger index = [self index:[self convertPoint:event.locationInWindow fromView:nil]];
    if (index>=self.tabs.count) return nil;
    SmTab *tab = self.tabs[index];
    NSMenu *menu = [NSMenu new];
    menu.autoenablesItems = NO;
    for (NSNumber *number in @[@117,@118,@5,@74,@75,@39,@104,@184,@185,tab.pinned ? @192 : @101]) {
        NSInteger tag = number.integerValue;
        NSMenuItem *base = find_item(NSApp.mainMenu,(int32_t)tag);
        if (!base && tag!=101) continue;
        NSString *label = tag==39 ? (tab.pinned ? @"Unpin Tab" : @"Pin Tab") : tag==101 ? @"Close Tab" : base.title;
        NSMenuItem *item = [menu addItemWithTitle:label action:@selector(tabAction:) keyEquivalent:@""];
        item.tag = tag;
        item.target = self;
        item.representedObject = @(tab.number);
        item.enabled = tag==104 || tag==184 || tag==185 || tag==101 || tag==192 || tab.path.isAbsolutePath;
    }
    return menu;
}
- (void)otherMouseDown:(NSEvent *)e {
    NSUInteger i = [self index:[self convertPoint:e.locationInWindow fromView:nil]];
    if (e.buttonNumber==2 && i<self.count) add(11,(int32_t)self.tabs[i].number,0,nil);
}
- (void)endDrag {
    if (_escapeMonitor) [NSEvent removeMonitor:_escapeMonitor];
    _escapeMonitor=nil;
    self.dragging=NO;
    self.pressed=0;
    self.needsDisplay=YES;
}
- (void)viewWillMoveToWindow:(NSWindow *)next {
    if (!next) { [self endDrag]; [self stopMarker]; }
    [super viewWillMoveToWindow:next];
}
- (BOOL)cancelDrag:(NSEvent *)key {
    if (!self.dragging || key.keyCode!=53 || key.window!=self.window) return NO;
    [self endDrag];
    return YES;
}
- (void)mouseDown:(NSEvent *)e {
    [self endDrag];
    self.start = [self convertPoint:e.locationInWindow fromView:nil];
    NSUInteger i = [self index:self.start];
    if (i==self.count) { add(1,3,host_of(self.window),nil); return; }
    if (i>=self.count) return;
    int32_t doc = (int32_t)self.tabs[i].number;
    if (NSPointInRect(self.start,[self actionSlot:i])) { add(11,doc,0,nil); return; }
    self.pressed = doc;
    add(10,doc,0,nil);
}
- (void)mouseDragged:(NSEvent *)e {
    NSPoint p = [self convertPoint:e.locationInWindow fromView:nil];
    if (!self.pressed || hypot(p.x-self.start.x,p.y-self.start.y)<5) return;
    if (!self.dragging && self.window) {
        __weak SmTabs *strip=self;
        self.escapeMonitor=[NSEvent addLocalMonitorForEventsMatchingMask:NSEventMaskKeyDown handler:^NSEvent *(NSEvent *key) {
            return [strip cancelDrag:key] ? nil : key;
        }];
    }
    self.dragging=YES;
    self.dropIndex=[self index:p];
    if (self.dropIndex<self.count) self.after=p.x>=NSMidX([self tabRect:self.dropIndex]);
    self.needsDisplay=YES;
}
- (void)mouseUp:(NSEvent *)e {
    NSUInteger pressed=self.pressed;
    BOOL dropping=pressed && self.dragging;
    [self endDrag];
    if (!dropping) return;
    NSPoint p = [self.window convertPointToScreen:e.locationInWindow];
    self.needsDisplay=YES;
    NSPoint local=[self convertPoint:e.locationInWindow fromView:nil];
    if (NSPointInRect(local,self.bounds)) {
        NSUInteger i=[self index:local];
        if (i<self.tabs.count && self.tabs[i].number!=pressed)
            add(local.x>=NSMidX([self tabRect:i]) ? 22 : 21,(int32_t)pressed,host_of(self.window),@(self.tabs[i].number).stringValue);
        return;
    }
    for (NSWindow *w in NSApp.orderedWindows) {
        if (w==self.window || !host_of(w) || !NSPointInRect(p,w.frame)) continue;
        SmTabs *bar = tabsFor(w);
        NSUInteger i = [bar index:[bar convertPoint:[w convertPointFromScreen:p] fromView:nil]];
        add(12,(int32_t)pressed,host_of(w),i<bar.count ? @(bar.tabs[i].number).stringValue : nil);
        return;
    }
    add(12,(int32_t)pressed,0,nil);
}
- (void)highlightButton:(NSRect)rect {
    [[self.paper blendedColorWithFraction:0.18 ofColor:self.ink] setFill];
    NSBezierPath *button=[NSBezierPath bezierPathWithRoundedRect:rect xRadius:5 yRadius:5];
    [button fill];
    if (self.highContrast) { [self.ink setStroke]; [button stroke]; }
}
- (void)drawRect:(NSRect)dirty {
    (void)dirty;

    NSMutableParagraphStyle *style = [NSMutableParagraphStyle new];
    style.lineBreakMode = NSLineBreakByTruncatingMiddle;
    style.alignment = NSTextAlignmentCenter;
    NSDictionary *attrs = @{NSFontAttributeName:[NSFont systemFontOfSize:12],NSForegroundColorAttributeName:self.ink,
                            NSParagraphStyleAttributeName:style};
    [NSGraphicsContext saveGraphicsState];
    NSRectClip(NSMakeRect(0,0,self.available,28));
    NSRect marker=[self marker];
    if (!NSIsEmptyRect(marker)) {
        CGFloat tint=self.selected<self.tabs.count && self.pressed==self.tabs[self.selected].number ? 0.16 : 0.10;
        [[self.paper blendedColorWithFraction:tint ofColor:self.ink] setFill];
        [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(marker,2,1) xRadius:8 yRadius:8] fill];
    }
    for (NSUInteger i=0;i<self.tabs.count;i++) {
        SmTab *tab = self.tabs[i];
        NSRect r = [self tabRect:i], visible = [self visibleTab:i];
        tab.accessibilityFrameInParentSpace = visible;
        if (NSIsEmptyRect(visible)) continue;
        [NSGraphicsContext saveGraphicsState];
        NSRectClip(visible);
        if (i!=self.selected && i==self.hover) {
            CGFloat tint=self.pressed==tab.number ? 0.16 : 0.05;
            [[self.paper blendedColorWithFraction:tint ofColor:self.ink] setFill];
            [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(r,2,1) xRadius:8 yRadius:8] fill];
        }
        if (self.highContrast && i==self.selected) {
            [self.ink setStroke];
            NSBezierPath *outline=[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(r,3,2) xRadius:7 yRadius:7];
            outline.lineWidth=2;
            [outline stroke];
        }
        if (self.focus==tab.number) {
            [(self.accent ?: NSColor.keyboardFocusIndicatorColor) setStroke];
            [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(r,2,1) xRadius:7 yRadius:7] stroke];
        }
        NSRect title=NSInsetRect(r,0,6);
        title.origin.x+=21;
        title.size.width=MAX(0,NSWidth(r)-(tab.pinned ? 23 : NSWidth(r)<104 ? 24 : 28));
        NSString *label=tab.pinned ? tab.caption : shortName(self,tab);
        NSString *file=tab.path.lastPathComponent;
        BOOL duplicate=!tab.pinned && file.length && label.length>file.length+3 && [label hasPrefix:file];
        CGFloat size=12;
        if (tab.pinned && [label sizeWithAttributes:attrs].width>NSWidth(title)) size=9;
        if (duplicate && NSWidth(title)<76) size=NSWidth(title)<68 ? 10.5 : 11;
        NSDictionary *textStyle=size==12 ? attrs : @{NSFontAttributeName:[NSFont systemFontOfSize:size],
            NSForegroundColorAttributeName:self.ink,NSParagraphStyleAttributeName:style};
        if (duplicate) {
            NSString *folder=[[label substringFromIndex:file.length+3] componentsSeparatedByString:@"/"].firstObject;
            label=fileCaption(self,tab,folder,file,NSWidth(title),textStyle);
        } else if (!tab.pinned && label.length>10) {
            label=fileCaption(self,tab,nil,label,NSWidth(title),textStyle);
        }
        if (!tab.pinned) tab.caption=label;
        [label drawInRect:title withAttributes:textStyle];
        NSRect slot = [self actionSlot:i];
        if (i==self.hover) {
            if (self.overClose) [self highlightButton:slot];
            [@"×" drawInRect:NSOffsetRect(slot,0,1) withAttributes:attrs];
        }
        else if (tab.edited) { [self.ink setFill]; [[NSBezierPath bezierPathWithOvalInRect:NSInsetRect(slot,6,6)] fill]; }
        else if (tab.pinned) [@"•" drawInRect:slot withAttributes:attrs];
        [NSGraphicsContext restoreGraphicsState];
    }
    [NSGraphicsContext restoreGraphicsState];
    if (self.dragging && self.dropIndex<self.tabs.count && self.tabs[self.dropIndex].number!=self.pressed) {
        NSRect tab=[self visibleTab:self.dropIndex];
        [(self.accent ?: NSColor.controlAccentColor) setFill];
        NSRectFill(NSMakeRect((self.after ? NSMaxX(tab) : NSMinX(tab))-1,3,2,22));
    }
    if (self.hover==self.count) [self highlightButton:NSMakeRect(NSWidth(self.bounds)-26,3,22,22)];
    [@"+" drawInRect:NSMakeRect(NSWidth(self.bounds)-30,4,30,20)
       withAttributes:@{NSFontAttributeName:[NSFont systemFontOfSize:16],NSForegroundColorAttributeName:self.ink,
                        NSParagraphStyleAttributeName:style}];
}
@end

static NSColor *tabColor(uint32_t rgb) {
    return [NSColor colorWithSRGBRed:(rgb>>16)/255. green:((rgb>>8)&255)/255. blue:(rgb&255)/255. alpha:1];
}
static NSWindowUserTabbingPreference testPreference = NSWindowUserTabbingPreferenceAlways;
uint32_t sm_prefer(uint64_t host) {
    switch (testBoard ? testPreference : NSWindow.userTabbingPreference) {
        case NSWindowUserTabbingPreferenceManual: return 0;
        case NSWindowUserTabbingPreferenceInFullScreen: return !!(window_of(host).styleMask & NSWindowStyleMaskFullScreen);
        default: return 1;
    }
}
void sm_tabs(uint64_t host, uint64_t count, uint64_t selected, uint32_t back, uint32_t ink, uint32_t sidebar) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w) return;
        SmTabs *bar = tabsFor(w);
        if (!bar) {
            bar = [SmTabs new];
            bar.hover = NSNotFound;
            objc_setAssociatedObject(w,&TabsKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
        if (!(sidebar&4) || (sidebar&1) || bar.count!=count || bar.hidden) [bar stopMarker];
        else if (bar.selected<bar.tabs.count && bar.tabs[bar.selected].number!=selected) {
            NSRect current=[bar marker];
            [bar stopMarker];
            bar.previousMarker=current;
        }
        if (bar.count!=count && bar.hover!=NSNotFound) [bar clearHover];
        bar.tabs = [NSMutableArray new];
        bar.pins = 0;
        bar.count = count;
        bar.selected = selected;
        bar.paper = tabColor(back);
        bar.accent = tabColor(sidebar>>8);
        bar.ink = tabColor(ink);
        bar.hidden = count<2 || titleStrip(w).hidden;
        bar.highContrast=!!(sidebar&2);
        if (count<2 || (sidebar&1)) [bar removeFromSuperview];
        else if (!bar.superview) {
            NSView *parent = titleStrip(w) ?: w.contentView;
            CGFloat inset = NSMaxX([parent convertRect:[w standardWindowButton:NSWindowZoomButton].bounds
                                                  fromView:[w standardWindowButton:NSWindowZoomButton]]) + 12;
            bar.frame = NSMakeRect(inset,round((NSHeight(parent.bounds)-28)/2),MAX(1,NSWidth(parent.bounds)-inset-27),28);
            bar.autoresizingMask = NSViewWidthSizable|NSViewMinYMargin;
            [parent addSubview:bar positioned:NSWindowAbove relativeTo:nil];
        }
    }
}

void sm_tab(uint64_t host, uint64_t number, const uint8_t *path, size_t n, uint32_t flags, const uint8_t *label, size_t length) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        SmTabs *bar = tabsFor(w);
        if (!bar) return;
        SmTab *tab = [SmTab new];
        tab.number = number;
        tab.edited = flags&1;
        tab.pinned = !!(flags&2);
        if (tab.pinned) { bar.pins++; tab.caption=text_of(label,length); }
        tab.path = text_of(path,n);
        tab.accessibilityParent = bar;
        tab.accessibilityHelp = [NSString stringWithFormat:@"%@%@%lu of %lu, %@",
            tab.pinned ? @"Pinned, " : @"",tab.edited ? @"Edited, " : @"",bar.tabs.count+1,bar.count,tab.path];
        NSString *position=flags&4 ? @"Left pane" : flags&8 ? @"Right pane" : flags&16 ? @"Top pane" : flags&32 ? @"Bottom pane" : nil;
        if (position) tab.accessibilityHelp=[NSString stringWithFormat:@"%@, %@",position,tab.accessibilityHelp];
        tab.accessibilityRole = NSAccessibilityRadioButtonRole;
        tab.accessibilitySubrole = NSAccessibilityTabButtonSubrole;
        tab.accessibilityLabel = n ? tab.path.lastPathComponent : @"Untitled";
        tab.accessibilitySelected = number==bar.selected;
        tab.accessibilityValue = @(tab.accessibilitySelected);
        [bar.tabs addObject:tab];
        if (bar.tabs.count!=bar.count) return;
        NSCountedSet *names = [NSCountedSet new];
        for (SmTab *item in bar.tabs) [names addObject:item.accessibilityLabel];
        for (SmTab *item in bar.tabs) {
            if ([names countForObject:item.accessibilityLabel]>1)
                item.accessibilityLabel = [NSString stringWithFormat:@"%@ (%@)",item.accessibilityLabel,
                    item.path.length ? item.path.stringByDeletingLastPathComponent : @(item.number)];
            if (item.accessibilitySelected) {
                bar.selected = [bar.tabs indexOfObjectIdenticalTo:item];
                if (w.documentEdited != item.edited) w.documentEdited = item.edited;
            }
        }
        [bar reveal];
        [bar moveMarker];
    }
}

@implementation SmTarget (WindowList)
- (void)menuNeedsUpdate:(NSMenu *)list {
    for (NSMenuItem *i in list.itemArray) if (i.action==@selector(choose:)) [list removeItem:i];
    for (NSWindow *w in NSApp.windows) {
        if (!host_of(w)) continue;
        for (SmTab *tab in tabsFor(w).tabs) {
            NSMenuItem *i = [list addItemWithTitle:tab.accessibilityLabel action:@selector(choose:) keyEquivalent:@""];
            i.target = tab;
            i.representedObject = tab;
            i.state = tab.accessibilitySelected && w==current() ? NSControlStateValueOn : NSControlStateValueOff;
        }
    }
}
@end

void sm_tab_focus(uint64_t host, uint64_t number) {
    SmTabs *bar=tabsFor(window_of(host));
    bar.focus=number;
    [bar reveal];
}

void sm_select_tab(uint64_t host, uint64_t number) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        SmTabs *bar = tabsFor(w);
        for (SmTab *tab in bar.tabs) {
            if (tab.number!=number) continue;
            SmTab *old = bar.accessibilityValue;
            old.accessibilitySelected = NO;
            old.accessibilityValue = @NO;
            bar.focus=0;
            bar.selected = [bar.tabs indexOfObjectIdenticalTo:tab];
            tab.accessibilitySelected = YES;
            tab.accessibilityValue = @YES;
            if (w.documentEdited!=tab.edited) w.documentEdited = tab.edited;
            [bar reveal];
            NSAccessibilityPostNotification(bar,NSAccessibilityValueChangedNotification);
            return;
        }
    }
}
