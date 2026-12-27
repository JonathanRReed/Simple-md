// A sibling of the drawing view. Orders identify a document, even after
// another tab becomes selected or moves to another window.
@class SmTabs;
@interface SmTab : NSAccessibilityElement
@property uint64_t number;
@property NSString *path;
@property BOOL edited, pinned;
@end

@interface SmTabs : NSView
@property NSMutableArray<SmTab *> *tabs;
@property NSUInteger count, selected, first, hover, pressed;
@property NSPoint start;
@property BOOL dragging;
@property NSColor *paper, *ink;
@property NSTrackingArea *tracking;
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

@implementation SmTabs
- (BOOL)isFlipped { return YES; }
- (BOOL)isAccessibilityElement { return !self.hidden; }
- (NSString *)accessibilityRole { return NSAccessibilityTabGroupRole; }
- (NSArray *)accessibilityTabs { return self.tabs; }
- (NSArray *)accessibilityChildren { return self.tabs; }
- (id)accessibilityValue { return self.selected < self.tabs.count ? self.tabs[self.selected] : nil; }
- (NSUInteger)capacity {
    return MAX(1,MIN((CGFloat)self.count,floor((NSWidth(self.bounds)-30)/112)));
}
- (CGFloat)width { return MAX(1,(NSWidth(self.bounds)-30)/self.capacity); }
- (void)resetCursorRects { [self addCursorRect:self.bounds cursor:NSCursor.arrowCursor]; }
- (void)reveal {
    if (self.selected < self.first) self.first = self.selected;
    if (self.selected >= self.first+self.capacity) self.first = self.selected+1-self.capacity;
    self.first = MIN(self.first,self.count-MIN(self.count,self.capacity));
    self.needsDisplay = YES;
}
- (void)setFrameSize:(NSSize)size { [super setFrameSize:size]; [self reveal]; }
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
    return MIN(self.count-1,self.first+(NSUInteger)(p.x/self.width));
}
- (void)mouseMoved:(NSEvent *)e {
    self.hover = [self index:[self convertPoint:e.locationInWindow fromView:nil]];
    self.needsDisplay = YES;
}
- (void)mouseEntered:(NSEvent *)e { [self mouseMoved:e]; }
- (void)mouseExited:(NSEvent *)e { (void)e; self.hover = NSNotFound; self.needsDisplay = YES; }
- (void)scrollWheel:(NSEvent *)e {
    CGFloat delta = fabs(e.scrollingDeltaX)>fabs(e.scrollingDeltaY) ? e.scrollingDeltaX : e.scrollingDeltaY;
    if (delta>0 && self.first) self.first--;
    if (delta<0 && self.first+self.capacity<self.count) self.first++;
    self.needsDisplay = YES;
}
- (void)otherMouseDown:(NSEvent *)e {
    NSUInteger i = [self index:[self convertPoint:e.locationInWindow fromView:nil]];
    if (e.buttonNumber==2 && i<self.count) add(11,(int32_t)self.tabs[i].number,0,nil);
}
- (void)mouseDown:(NSEvent *)e {
    self.start = [self convertPoint:e.locationInWindow fromView:nil];
    NSUInteger i = [self index:self.start];
    self.pressed = 0;
    self.dragging = NO;
    if (i==self.count) { add(1,3,host_of(self.window),nil); return; }
    if (i>=self.count) return;
    int32_t doc = (int32_t)self.tabs[i].number;
    if (self.start.x-(i-self.first)*self.width < 25) { add(11,doc,0,nil); return; }
    self.pressed = doc;
    add(10,doc,0,nil);
}
- (void)mouseDragged:(NSEvent *)e {
    NSPoint p = [self convertPoint:e.locationInWindow fromView:nil];
    if (!self.pressed || hypot(p.x-self.start.x,p.y-self.start.y)<5) return;
    self.dragging = YES;
    NSUInteger i = [self index:p];
    if (i<self.count && self.tabs[i].number!=self.pressed)
        add(12,(int32_t)self.pressed,host_of(self.window),@(self.tabs[i].number).stringValue);
}
- (void)mouseUp:(NSEvent *)e {
    if (!self.pressed || !self.dragging) return;
    self.dragging = NO;
    NSPoint p = [self.window convertPointToScreen:e.locationInWindow];
    if (NSPointInRect([self convertPoint:e.locationInWindow fromView:nil],self.bounds)) return;
    for (NSWindow *w in NSApp.orderedWindows) {
        if (w==self.window || !host_of(w) || !NSPointInRect(p,w.frame)) continue;
        SmTabs *bar = tabsFor(w);
        NSUInteger i = [bar index:[bar convertPoint:[w convertPointFromScreen:p] fromView:nil]];
        add(12,(int32_t)self.pressed,host_of(w),i<bar.count ? @(bar.tabs[i].number).stringValue : nil);
        return;
    }
    add(12,(int32_t)self.pressed,0,nil);
}
- (void)drawRect:(NSRect)dirty {
    (void)dirty;

    NSMutableParagraphStyle *style = [NSMutableParagraphStyle new];
    style.lineBreakMode = NSLineBreakByTruncatingMiddle;
    style.alignment = NSTextAlignmentCenter;
    NSDictionary *attrs = @{NSFontAttributeName:[NSFont systemFontOfSize:12],NSForegroundColorAttributeName:self.ink,
                            NSParagraphStyleAttributeName:style};
    [NSGraphicsContext saveGraphicsState];
    NSRectClip(NSMakeRect(0,0,NSWidth(self.bounds)-30,28));
    for (NSUInteger i=self.first;i<self.count && i<self.first+self.capacity;i++) {
        SmTab *tab = self.tabs[i];
        CGFloat x = (i-self.first)*self.width;
        NSRect r = NSMakeRect(x,0,self.width,28);
        tab.accessibilityFrameInParentSpace = r;
        if (i==self.selected || i==self.hover) {
            [self.paper setFill];
            [[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(r,2,1) xRadius:8 yRadius:8] fill];
        }
        [shortName(self,tab) drawInRect:NSInsetRect(r,25,6) withAttributes:attrs];
        if (i==self.hover) [@"×" drawInRect:NSMakeRect(x+3,4,22,20) withAttributes:attrs];
        else if (tab.edited) { [self.ink setFill]; [[NSBezierPath bezierPathWithOvalInRect:NSMakeRect(x+11,11,6,6)] fill]; }
        if (tab.pinned) [@"•" drawInRect:NSMakeRect(NSMaxX(r)-24,6,22,16) withAttributes:attrs];
    }
    [NSGraphicsContext restoreGraphicsState];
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
void sm_tabs(uint64_t host, uint64_t count, uint64_t selected, uint32_t back, uint32_t ink) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w) return;
        SmTabs *bar = tabsFor(w);
        if (!bar) {
            bar = [SmTabs new];
            bar.hover = NSNotFound;
            objc_setAssociatedObject(w,&TabsKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
        bar.tabs = [NSMutableArray new];
        bar.count = count;
        bar.selected = selected;
        bar.paper = tabColor(back);
        bar.ink = tabColor(ink);
        bar.hidden = count<2 || titleStrip(w).hidden;
        if (count<2) [bar removeFromSuperview];
        else if (!bar.superview) {
            NSView *parent = titleStrip(w) ?: w.contentView;
            CGFloat inset = NSMaxX([parent convertRect:[w standardWindowButton:NSWindowZoomButton].bounds
                                                  fromView:[w standardWindowButton:NSWindowZoomButton]]) + 12;
            bar.frame = NSMakeRect(inset,round((NSHeight(parent.bounds)-28)/2),MAX(1,NSWidth(parent.bounds)-inset-8),28);
            bar.autoresizingMask = NSViewWidthSizable|NSViewMinYMargin;
            [parent addSubview:bar positioned:NSWindowAbove relativeTo:nil];
        }
    }
}

void sm_tab(uint64_t host, uint64_t number, const uint8_t *path, size_t n, uint32_t flags) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        SmTabs *bar = tabsFor(w);
        if (!bar) return;
        SmTab *tab = [SmTab new];
        tab.number = number;
        tab.edited = flags&1;
        tab.pinned = !!(flags&2);
        tab.path = text_of(path,n);
        tab.accessibilityParent = bar;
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

void sm_select_tab(uint64_t host, uint64_t number) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        SmTabs *bar = tabsFor(w);
        for (SmTab *tab in bar.tabs) {
            if (tab.number!=number) continue;
            SmTab *old = bar.accessibilityValue;
            old.accessibilitySelected = NO;
            old.accessibilityValue = @NO;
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
