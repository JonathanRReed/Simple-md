// The indices match Settings.show. Tests exercise the same controls and actions.
static double stepOffset(NSInteger value) {
    return value>=1000000000 ? (value-1000000000)/100000. : value;
}
static NSInteger settingValue(NSControl *c) {
    if ([c isKindOfClass:NSPopUpButton.class]) return ((NSPopUpButton *)c).indexOfSelectedItem;
    if ([c isKindOfClass:NSSegmentedControl.class]) return ((NSSegmentedControl *)c).selectedSegment;
    if ([c isKindOfClass:NSSwitch.class]) return ((NSSwitch *)c).state;
    if (c.doubleValue!=c.integerValue) return 1000000000+llround(c.doubleValue*100000.);
    return c.integerValue;
}
static void setSetting(NSControl *c, NSInteger value) {
    if ([c isKindOfClass:NSPopUpButton.class]) [(NSPopUpButton *)c selectItemAtIndex:value];
    else if ([c isKindOfClass:NSSegmentedControl.class]) ((NSSegmentedControl *)c).selectedSegment=value;
    else if ([c isKindOfClass:NSSwitch.class]) ((NSSwitch *)c).state=value;
    else c.doubleValue=stepOffset(value);
}

@interface SmTopClip : NSClipView
@end
@implementation SmTopClip
- (BOOL)isFlipped { return YES; }
@end

uint32_t sm_has_family(const uint8_t *bytes,size_t count) {
    @autoreleasepool {
        NSString *family=text_of(bytes,count);
        if ([@[@"system-ui",@"ui-serif",@"sans-serif",@"serif",@"ui-monospace"] containsObject:family]) return 1;
        if (privateFind && getenv("SIMPLEMD_BLOOD_TEST_FAMILIES")) {
            NSString *list=[NSString stringWithUTF8String:getenv("SIMPLEMD_BLOOD_TEST_FAMILIES")];
            return [[list componentsSeparatedByString:@"|"] containsObject:family];
        }
        NSFontDescriptor *query=[NSFontDescriptor fontDescriptorWithFontAttributes:@{NSFontFamilyAttribute:family}];
        return [query matchingFontDescriptorWithMandatoryKeys:[NSSet setWithObject:NSFontFamilyAttribute]]!=nil;
    }
}

static BOOL textFamily(NSString *name) {
    static NSRegularExpression *exclude;
    if (!exclude) exclude=[NSRegularExpression regularExpressionWithPattern:
        @"emoji|symbol|dingbat|wingding|webding|braille|last *resort|ornament|pictograph|music|engraver|segoe mdl2 assets|(^|[ -])(icons?|math|extras?)($|[ -])"
        options:NSRegularExpressionCaseInsensitive error:nil];
    return name.length && ![name hasPrefix:@"."] && [name lengthOfBytesUsingEncoding:NSUTF8StringEncoding]<=160 &&
        ![exclude firstMatchInString:name options:0 range:NSMakeRange(0,name.length)];
}

static void refitGeneral(void);
static NSButton *defaultButton;
@implementation SmTarget (Associations)
- (void)requestDefault:(id)sender {
    (void)sender;
    add(23,1,0,nil);
}
@end

static NSButton *registrationButton(void) {
    if (!defaultButton) {
        defaultButton=[NSButton buttonWithTitle:@"" target:target action:@selector(requestDefault:)];
        defaultButton.hidden=YES;
    }
    return defaultButton;
}

void sm_default_button(uint32_t status) {
    if (!defaultButton && !status) return;
    @autoreleasepool {
        registrationButton();
        if (defaultButton.tag==status && defaultButton.title.length) return;
        defaultButton.tag=status;
        BOOL changed=defaultButton.hidden!=(status==0);
        defaultButton.hidden=status==0;
        defaultButton.enabled=status==2;
        defaultButton.title=status==1 ? @"Default app for Markdown" :
            status==3 ? @"Setting default…" : @"Set Default for Markdown and MDX";
        if (changed) refitGeneral();
    }
}
uint32_t sm_default_action(uint32_t action) {
    if (!privateFind) return 0;
    if (action==4 && defaultButton.enabled) { [defaultButton performClick:nil]; return 1; }
    return defaultButton && defaultButton.tag==action && defaultButton.enabled==(action==2);
}

@interface SmSettingsWindow : NSWindow
@end
static double stepperIncrement(NSInteger i) {
    return (i==11 || i==23 || i==26) ? 5 : 1;
}
static double stepperMax(NSInteger i) {
    return (i==11 || i==23 || i==26) ? 150 : i==28 ? 5 : i==27 ? 160 : (i==12 || i==24) ? 120 : 30;
}

@implementation SmSettingsWindow
- (void)becomeKeyWindow {
    [super becomeKeyWindow];
    add(23,0,0,nil);
}
- (void)cancelOperation:(id)sender { [self performClose:sender]; }
- (BOOL)performKeyEquivalent:(NSEvent *)event {
    if ((event.modifierFlags & NSEventModifierFlagDeviceIndependentFlagsMask)==NSEventModifierFlagCommand &&
        [event.charactersIgnoringModifiers isEqual:@"w"]) {
        [self performClose:nil];
        return YES;
    }
    if (event.modifierFlags & NSEventModifierFlagCommand) {
        NSString *letter=event.charactersIgnoringModifiers.lowercaseString;
        if (![@[@"n",@"t",@",",@"q",@"h"] containsObject:letter]) return YES;
    }
    return [super performKeyEquivalent:event];
}
@end

@interface SmSections : NSSegmentedControl
@property BOOL highContrast;
@end
@implementation SmSections
- (void)drawRect:(NSRect)dirty {
    [super drawRect:dirty];
    if (!_highContrast || self.selectedSegment<0) return;
    CGFloat width=NSWidth(self.bounds)/self.segmentCount;
    NSRect segment=NSMakeRect(self.selectedSegment*width,0,width,NSHeight(self.bounds));
    NSBezierPath *ring=[NSBezierPath bezierPathWithRoundedRect:NSInsetRect(segment,2,2) xRadius:5 yRadius:5];
    ring.lineWidth=2;
    [NSColor.labelColor setStroke];
    [ring stroke];
}
- (BOOL)acceptsFirstResponder { return YES; }
- (void)keyDown:(NSEvent *)event {
    NSInteger selected = self.selectedSegment;
    switch (event.keyCode) {
        case 123: selected=(selected+3)%4; break;
        case 124: selected=(selected+1)%4; break;
        case 115: selected=0; break;
        case 119: selected=3; break;
        case 53: [self.window cancelOperation:self]; return;
        default: [super keyDown:event]; return;
    }
    self.selectedSegment = selected;
    [self sendAction:self.action to:self.target];
}
@end

static BOOL holdFonts;
@interface SmPreferences : NSObject
- (void)fitControls;
- (void)showIssues:(NSString *)issue;
@property BOOL fontsDone, opening;
@property NSTimeInterval duration;
@property NSString *fontError;
@property NSWindow *window;
@property SmSections *sections;
@property NSArray<NSStackView *> *groups;
@property NSTextField *config;
@property NSButton *openConfig, *revealConfig;
@property NSArray<NSControl *> *fields;
@property NSTextField *notice, *sample;
@property NSView *more;
@property NSLayoutConstraint *minimumBodyHeight, *belowNotice, *fullHeight;
@property NSButton *disclosure;
@property NSMutableDictionary<NSNumber *,NSTextField *> *values;
@end
static SmPreferences *preferences;
static void refitGeneral(void) {
    if (preferences && !preferences.groups.firstObject.hidden) [preferences fitControls];
}

@implementation SmPreferences
- (void)selectSection:(NSSegmentedControl *)sender {
    for (NSUInteger i=0;i<_groups.count;i++) _groups[i].hidden = i!=(NSUInteger)sender.selectedSegment;
    [self fitControls];
    [((NSScrollView *)_window.contentView.subviews.firstObject).contentView scrollToPoint:NSZeroPoint];
    add(9,20,(uint64_t)sender.selectedSegment,nil);
}
- (void)configAction:(NSButton *)sender {
    NSString *path = _config.stringValue;
    if (testBoard) {
        if (getenv("SIMPLEMD_BLOOD_TEST_OPEN_FAIL")) {
            [self showIssues:@"Could not open the config file."];
            [self fitControls];
            return;
        }
        fprintf(stderr,"config action %ld %s\n",(long)sender.tag,path.UTF8String);
        return;
    }
    NSURL *file = [NSURL fileURLWithPath:path];
    if (sender.tag==1 && [NSFileManager.defaultManager fileExistsAtPath:path]) {
        [NSWorkspace.sharedWorkspace activateFileViewerSelectingURLs:@[file]];
        return;
    }
    NSURL *editor = [NSWorkspace.sharedWorkspace URLForApplicationWithBundleIdentifier:@"com.apple.TextEdit"];
    if (sender.tag==0 && editor) {
        [NSWorkspace.sharedWorkspace openURLs:@[file] withApplicationAtURL:editor configuration:NSWorkspaceOpenConfiguration.configuration
            completionHandler:^(NSRunningApplication *app, NSError *error) {
                (void)app;
                if (!error) return;
                dispatch_async(dispatch_get_main_queue(),^{
                    [self showIssues:@"Could not open the config file."];
                    [self fitControls];
                });
            }];
        return;
    }
    [self showIssues:@"Could not open the config file."];
    [self fitControls];
}
- (void)change:(NSControl *)sender {
    if (!sender.enabled) return;
    NSString *name=nil;
    if (sender.tag==10 || sender.tag==18 || sender.tag==19) {
        name=((NSPopUpButton *)sender).titleOfSelectedItem;
        if ([name isEqual:@"System"]) name=@"system-ui";
    }
    add(9,sender.tag>=20 ? (int32_t)sender.tag+1 : (int32_t)sender.tag,(uint64_t)settingValue(sender),name);
}
- (void)fitControls {
    [_window.contentView layoutSubtreeIfNeeded];
    NSScrollView *scroll=_window.contentView.subviews.firstObject;
    CGFloat warning=_notice.hidden ? 0 : ceil(NSHeight(_notice.frame))+16;
    // The document is allowed to be shorter than the clip. Keep the title
    // bar in place unless the taller section would run below the screen.
    NSRect frame=_window.frame;
    NSRect screen=(_window.screen ?: NSScreen.mainScreen).visibleFrame;
    CGFloat chrome=NSHeight(frame)-NSHeight(_window.contentView.bounds);
    // Size the whole window, including its title bar. Keep General at
    // launch height and grow it by the disclosed config controls.
    CGFloat minimum=_groups.firstObject.hidden && !_opening ? 480 : 720;
    if (!_groups.firstObject.hidden && !_more.hidden) minimum+=ceil(_more.fittingSize.height);
    _minimumBodyHeight.constant=MAX(0,minimum-warning-chrome);
    // On first display scroll the controls inside the requested frame.
    // A wrapped notice or a remembered section can exceed that height.
    CGFloat wanted=_opening ? 720 : ceil([scroll.documentView fittingSize].height+warning+chrome);
    CGFloat height=MIN(NSHeight(screen),wanted);
    if (height>chrome && (fabs(height-NSHeight(frame))>=0.5 || (_opening && NSWidth(frame)!=540))) {
        if (_opening) frame.size.width=540;
        frame.origin.y=MAX(NSMinY(screen),NSMaxY(frame)-height);
        frame.size.height=height;
        if (_window.isVisible && _duration && !sm_reduce_motion()) {
            [NSAnimationContext runAnimationGroup:^(NSAnimationContext *context) {
                context.duration=self.duration;
                [[_window animator] setFrame:frame display:YES];
            } completionHandler:nil];
        } else [_window setFrame:frame display:NO];
    }
    [_window.contentView layoutSubtreeIfNeeded];
}
- (void)showIssues:(NSString *)issue {
    if (_fontError.length) {
        // Keep the font warning above the list so only config details can be truncated.
        issue = issue.length ? [_fontError stringByAppendingFormat:@"\n%@",issue] : _fontError;
    }
    _notice.maximumNumberOfLines = _fontError.length ? 5 : 3;
    _notice.stringValue = issue;
    _notice.hidden = !issue.length;
    _belowNotice.active = NO;
    _fullHeight.active = _notice.hidden;
    _belowNotice.active = !_notice.hidden;
}
// Core Text can enumerate without touching AppKit controls. Complete
// exactly once on the main thread, including when the deadline wins.
- (void)finishFonts:(NSArray<NSString *> *)names {
    if (_fontsDone) return;
    _fontsDone = YES;
    if (!names.count) {
        _fontError = @"Installed fonts could not be listed. System fonts are still available.";
        [self showIssues:_notice.hidden ? @"" : _notice.stringValue];
        [self fitControls];
        return;
    }
    for (NSNumber *i in @[@10,@18,@19]) {
        NSPopUpButton *menu = (NSPopUpButton *)_fields[i.integerValue];
        NSSet *known = [NSSet setWithArray:menu.itemTitles];
        for (NSString *name in names) if (![known containsObject:name]) [menu addItemWithTitle:name];
    }
}
static const int64_t FONT_TIMEOUT_SEC = 15;
static const NSUInteger FONT_BYTE_LIMIT = 16*1024*1024;
static NSArray<NSString *> *filterFonts(NSArray<NSString *> *all, NSUInteger byteLimit) {
    NSMutableArray *names = [NSMutableArray array];
    NSUInteger bytes = 0;
    for (NSString *name in all) {
        bytes += [name lengthOfBytesUsingEncoding:NSUTF8StringEncoding]+1;
        if (bytes > byteLimit) { [names removeAllObjects]; break; }
        if (textFamily(name)) [names addObject:name];
    }
    [names sortUsingSelector:@selector(localizedStandardCompare:)];
    return names;
}
- (void)loadFonts {
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,FONT_TIMEOUT_SEC*NSEC_PER_SEC),dispatch_get_main_queue(),^{
        [self finishFonts:nil];
    });
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{
        @autoreleasepool {
            NSArray *all = CFBridgingRelease(CTFontManagerCopyAvailableFontFamilyNames());
            NSArray *names = filterFonts(all, FONT_BYTE_LIMIT);
            dispatch_async(dispatch_get_main_queue(),^{ [self finishFonts:names]; });
        }
    });
}
- (void)expand:(NSButton *)sender {
    _more.hidden = sender.state==NSControlStateValueOff;
    sender.accessibilityExpanded = !_more.hidden;
    sender.title = _more.hidden ? @"Show Config File" : @"Hide Config File";
    [self fitControls];
    if (!_more.hidden) [_more scrollRectToVisible:_more.bounds];
    else [((NSScrollView *)_window.contentView.subviews.firstObject).contentView scrollToPoint:NSZeroPoint];
}
- (instancetype)init {
    if (!(self = [super init])) return nil;
    _window = [[SmSettingsWindow alloc] initWithContentRect:NSMakeRect(0,0,540,720)
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable
        backing:NSBackingStoreBuffered defer:NO];
    _window.title = @"Settings";
    _window.releasedWhenClosed = NO;
    CGFloat chrome=NSHeight(_window.frame)-NSHeight(_window.contentView.bounds);
    _window.contentMinSize = NSMakeSize(440,480-chrome);
    _window.collectionBehavior = NSWindowCollectionBehaviorFullScreenNone;
    _window.tabbingMode = NSWindowTabbingModeDisallowed;
    [_window standardWindowButton:NSWindowZoomButton].enabled = NO;

    NSArray *labels = @[@"Appearance",@"Light theme",@"Dark theme",@"Reading style",@"Size",
        @"Wrap source lines",@"Line numbers",@"Check spelling",@"Edit in",@"Paper size",
        @"Font",@"Line height",@"Column width",@"Open files in",@"Files in this folder",
        @"Autosave",@"Open Quickly",@"Always show document info",@"Writing font",@"Code font",@"Always load remote pictures",@"Show in menu bar",
        @"Writing size",@"Writing line height",@"Writing width",@"Code size",@"Code line height",@"Code width",@"Outline depth",@"Tab position"];
    NSArray *themes = @[@"Editorial",@"GitHub",@"Solarized",@"Contrast"];
    NSMutableArray *prose=[@[@"Charter",@"System",@"Georgia",@"Times New Roman",@"Helvetica"] mutableCopy];
    NSMutableArray *code=[@[@"ui-monospace",@"Menlo",@"Monaco",@"Courier New",@"Courier"] mutableCopy];
    for (NSString *name in @[@"system-ui",@"ui-serif",@"serif",@"sans-serif",@"ui-monospace",@"New York"]) {
        if (!textFamily(name)) continue;
        if (![prose containsObject:name]) [prose addObject:name];
        if (![code containsObject:name]) [code addObject:name];
    }
    NSDictionary *choices = @{@0:@[@"System",@"Light",@"Dark"],@1:themes,@2:themes,@3:@[@"Editorial",@"GitHub"],
        @8:@[@"Live Preview",@"Side by Side",@"Source"],@9:@[@"Automatic",@"A4",@"Letter"],
        @10:prose,@18:prose,@19:code,
        @13:@[@"Tabs",@"Windows"],@16:@[@"This project",@"Everywhere"],@29:@[@"Top",@"Sidebar"]};
    NSMutableArray *fields = [NSMutableArray array];
    _values = [NSMutableDictionary dictionary];
    NSStackView *body = [NSStackView stackViewWithViews:@[]];
    body.orientation = NSUserInterfaceLayoutOrientationVertical;
    body.spacing = 6;
    body.edgeInsets = NSEdgeInsetsMake(18,0,20,0);
    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:_window.contentView.bounds];
    scroll.contentView=[SmTopClip new];
    scroll.translatesAutoresizingMaskIntoConstraints = NO;
    scroll.hasVerticalScroller = YES;
    scroll.drawsBackground = NO;
    [_window.contentView addSubview:scroll];
    scroll.documentView = body;
    body.translatesAutoresizingMaskIntoConstraints = NO;
    _minimumBodyHeight=[body.heightAnchor constraintGreaterThanOrEqualToConstant:0];
    _minimumBodyHeight.active=YES;
    [body.widthAnchor constraintEqualToAnchor:scroll.contentView.widthAnchor].active = YES;
    [body.topAnchor constraintEqualToAnchor:scroll.contentView.topAnchor].active = YES;
    [body.centerXAnchor constraintEqualToAnchor:scroll.contentView.centerXAnchor].active = YES;
    _sections = [[SmSections alloc] initWithFrame:NSZeroRect];
    _sections.accessibilityLabel = @"Settings sections";
    _sections.segmentCount = 4;
    _sections.trackingMode = NSSegmentSwitchTrackingSelectOne;
    _sections.target = self;
    _sections.action = @selector(selectSection:);
    NSMutableArray *groups = [NSMutableArray new];
    for (NSString *name in @[@"General",@"Appearance",@"Text",@"Editing"]) {
        [_sections setLabel:name forSegment:groups.count];
        [_sections setWidth:96 forSegment:groups.count];
        NSStackView *group = [NSStackView stackViewWithViews:@[]];
        group.orientation = NSUserInterfaceLayoutOrientationVertical;
        group.spacing = 6;
        group.hidden = groups.count!=0;
        [groups addObject:group];
    }
    _sections.selectedSegment = 0;
    [body addArrangedSubview:_sections];
    [body setCustomSpacing:16 afterView:_sections];
    _notice = [NSTextField wrappingLabelWithString:@""];
    _notice.accessibilityLabel = @"Settings notice";
    _notice.cell.truncatesLastVisibleLine = YES;
    _belowNotice=[scroll.topAnchor constraintEqualToAnchor:_notice.bottomAnchor constant:8];
    _fullHeight=[scroll.topAnchor constraintEqualToAnchor:_window.contentView.topAnchor];
    _notice.translatesAutoresizingMaskIntoConstraints=NO;
    [_window.contentView addSubview:_notice];
    [NSLayoutConstraint activateConstraints:@[
        [scroll.leadingAnchor constraintEqualToAnchor:_window.contentView.leadingAnchor],
        [scroll.trailingAnchor constraintEqualToAnchor:_window.contentView.trailingAnchor],
        [scroll.bottomAnchor constraintEqualToAnchor:_window.contentView.bottomAnchor],
        _fullHeight,
        [_notice.leadingAnchor constraintEqualToAnchor:_window.contentView.leadingAnchor constant:24],
        [_notice.trailingAnchor constraintEqualToAnchor:_window.contentView.trailingAnchor constant:-24],
        [_notice.topAnchor constraintEqualToAnchor:_window.contentView.topAnchor constant:8]
    ]];
    _groups = groups;
    for (NSStackView *group in _groups) [body addArrangedSubview:group];
    const int section[] = {1,1,1,1,2,3,3,3,3,0,2,2,2,0,0,3,0,0,2,2,0,0,2,2,2,2,2,2,0,0};
    for (NSNumber *key in @[@0,@1,@2,@3,@10,@4,@11,@12,@8,@15,@5,@18,@22,@23,@24,@19,@25,@26,@27,@6,@7,@17,@13,@29,@14,@16,@28,@9,@21,@20]) {
        NSInteger i=key.integerValue;
        NSStackView *group = _groups[section[i]];
        NSControl *field;
        NSTextField *label = [NSTextField labelWithString:labels[i]];
        NSStackView *row = [NSStackView stackViewWithViews:@[label,[NSView new]]];
        [row.heightAnchor constraintEqualToConstant:i==1 || i==2 ? 38 : 29].active = YES;
        if (i<=3 || i==8 || i==13 || i==29) {
            field = [NSSegmentedControl segmentedControlWithLabels:choices[key] trackingMode:NSSegmentSwitchTrackingSelectOne target:nil action:nil];
            field.controlSize=NSControlSizeSmall;
            [field.widthAnchor constraintLessThanOrEqualToConstant:346].active = YES;
        } else if (i==4 || i==11 || i==12 || i>=22) {
            NSStepper *step = [NSStepper new];
            step.maxValue = stepperMax(i);
            step.increment = stepperIncrement(i);
            step.valueWraps = NO;
            field = step;
            _values[key] = [NSTextField labelWithString:@""];
            [row addArrangedSubview:_values[key]];
        } else if (choices[key]) {
            NSPopUpButton *menu = [[NSPopUpButton alloc] initWithFrame:NSZeroRect pullsDown:NO];
            [menu addItemsWithTitles:choices[key]];
            [menu.widthAnchor constraintEqualToConstant:180].active = YES;
            field = menu;
        } else field = [NSSwitch new];
        field.tag=i;
        field.accessibilityLabel=labels[i];
        field.target=self;
        field.action=@selector(change:);
        [fields addObject:field];
        [row addArrangedSubview:field];
        if (i<=3 || i==8 || i==13 || i==29) {
            NSLayoutConstraint *width=[field.widthAnchor constraintEqualToAnchor:row.widthAnchor multiplier:0.70];
            // Below the priority of the window's own size, or the choices
            // push the window wider than its frame.
            width.priority=NSLayoutPriorityDragThatCannotResizeWindow-10;
            width.active=YES;
            [field setContentCompressionResistancePriority:width.priority forOrientation:NSLayoutConstraintOrientationHorizontal];
        }
        [group addArrangedSubview:row];
        [row.widthAnchor constraintEqualToAnchor:body.widthAnchor constant:-48].active = YES;
        if (i==12) [group setCustomSpacing:10 afterView:row];
        if (i==24) [group setCustomSpacing:16 afterView:row];
        if (i==20) {
            NSTextField *warning = [NSTextField labelWithString:@"Websites can see when you open a note with their pictures."];
            warning.textColor = NSColor.secondaryLabelColor;
            warning.font = [NSFont systemFontOfSize:12];
            [group addArrangedSubview:warning];
            [warning.widthAnchor constraintEqualToAnchor:body.widthAnchor constant:-48].active=YES;
            [group setCustomSpacing:16 afterView:warning];
        }
        if (i==12) {
            _sample = [NSTextField wrappingLabelWithString:@""];
            [_sample.heightAnchor constraintEqualToConstant:76].active=YES;
            [group addArrangedSubview:_sample];
            [group setCustomSpacing:16 afterView:_sample];
        }
    }
    _fields=[fields sortedArrayUsingDescriptors:@[[NSSortDescriptor sortDescriptorWithKey:@"tag" ascending:YES]]];
    _disclosure = [NSButton buttonWithTitle:@"Show Config File" target:self action:@selector(expand:)];
    [_disclosure setButtonType:NSButtonTypePushOnPushOff];
    _disclosure.accessibilityLabel = @"Config file";
    _disclosure.accessibilityExpanded = NO;
    [_groups[0] addArrangedSubview:_disclosure];
    _config = [NSTextField wrappingLabelWithString:@""];
    _config.selectable = YES;
    _config.lineBreakMode = NSLineBreakByCharWrapping;
    _openConfig = [NSButton buttonWithTitle:@"Open Config File" target:self action:@selector(configAction:)];
    _revealConfig = [NSButton buttonWithTitle:@"Reveal in Finder" target:self action:@selector(configAction:)];
    _openConfig.tag = 0;
    _revealConfig.tag = 1;
    NSStackView *buttons = [NSStackView stackViewWithViews:@[_openConfig,_revealConfig]];
    NSStackView *extra = [NSStackView stackViewWithViews:@[_config,buttons]];
    extra.orientation = NSUserInterfaceLayoutOrientationVertical;
    _more = extra;
    extra.hidden = YES;
    [_groups[0] addArrangedSubview:extra];
    [_groups[0] addArrangedSubview:registrationButton()];
    [_config.widthAnchor constraintEqualToAnchor:body.widthAnchor constant:-48].active = YES;
    _window.initialFirstResponder=_sections;
    if (!holdFonts) [self loadFonts];
    return self;
}
@end

static NSImage *swatch(const uint32_t *colors) {
    NSColor *paper=tabColor(colors[0]), *ink=tabColor(colors[1]), *accent=tabColor(colors[2]);
    return [NSImage imageWithSize:NSMakeSize(18,16) flipped:NO drawingHandler:^BOOL(NSRect r) {
        [paper setFill];
        [[NSBezierPath bezierPathWithRoundedRect:r xRadius:3 yRadius:3] fill];
        [ink setFill]; NSRectFill(NSMakeRect(3,9,12,2));
        [accent setFill]; NSRectFill(NSMakeRect(3,5,8,2));
        return YES;
    }];
}

void sm_service_notice(const uint8_t *message,size_t length) {
    @autoreleasepool {
        if (!preferences || (!testBoard && !preferences.window.isKeyWindow)) return;
        [preferences showIssues:text_of(message,length)];
        [preferences fitControls];
    }
}

void sm_preferences(uint32_t open, const uint32_t *v, size_t count, const uint32_t *colors, size_t length,
                    const uint8_t *issue, size_t n, const uint8_t *names, size_t sizeNames, const uint8_t *config, size_t pathLen, uint32_t section, uint32_t motion_ms) {
    @autoreleasepool {
        BOOL first=open && !preferences;
        if (first) preferences = [SmPreferences new];
        SmPreferences *p=preferences;
        if (!p) return;
        if (count!=p.fields.count || length!=24) {
            if (open) {
                [p showIssues:@"Couldn’t load settings. Close this window and open it again."];
                [p fitControls];
                if (first) [p.window center];
                if (!testBoard) [p.window makeKeyAndOrderFront:nil];
            }
            return;
        }
        p.opening=first;
        p.duration=motion_ms/1000.;
        if (open) {
            p.config.stringValue = text_of(config,pathLen);
            p.sections.selectedSegment = section;
            [p selectSection:p.sections];
            [p.window makeFirstResponder:p.sections];
        }
        for (NSUInteger i=0;i<count;i++) setSetting(p.fields[i],v[i]);
        NSArray *custom=[text_of(names,sizeNames) componentsSeparatedByString:@"\n"];
        for (NSUInteger i=0;i<MIN(3,custom.count);i++) {
            NSString *name=custom[i];
            if (!name.length) continue;
            NSPopUpButton *field=(NSPopUpButton *)p.fields[i==0 ? 10 : 17+i];
            if (![field itemWithTitle:name]) [field addItemWithTitle:name];
            [field selectItemWithTitle:name];
        }
        for (NSNumber *i in @[@4,@10,@11,@12]) p.fields[i.unsignedIntegerValue].enabled = !v[3];
        for (NSInteger i=0;i<8;i++)
            [(NSSegmentedControl *)p.fields[1+i/4] setImage:swatch(colors+3*i) forSegment:i%4];
        [p showIssues:n ? text_of(issue,n) : @""];
        BOOL dark=v[0]==0 ? sm_dark() : v[0]==2;
        const uint32_t *theme=colors+3*(dark ? 4+v[2] : v[1]);
        p.window.appearance=[NSAppearance appearanceNamed:dark ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua];
        p.sections.highContrast=(dark ? v[2] : v[1])==3 || NSWorkspace.sharedWorkspace.accessibilityDisplayShouldIncreaseContrast;
        p.sections.needsDisplay=YES;
        p.window.backgroundColor=tabColor(theme[0]);
        p.notice.textColor=tabColor(theme[1]);
        p.values[@4].stringValue=[NSString stringWithFormat:@"%.8g px",10+stepOffset(v[4])];
        p.values[@11].stringValue=[NSString stringWithFormat:@"%.2f",1+v[11]/100.];
        p.values[@12].stringValue=[NSString stringWithFormat:@"%.8g characters",40+stepOffset(v[12])];
        for (NSNumber *key in @[@22,@25]) p.values[key].stringValue=[NSString stringWithFormat:@"%.8g px",10+stepOffset(v[key.integerValue])];
        for (NSNumber *key in @[@23,@26]) p.values[key].stringValue=[NSString stringWithFormat:@"%.2f",1+v[key.integerValue]/100.];
        for (NSNumber *key in @[@24,@27]) p.values[key].stringValue=[NSString stringWithFormat:@"%.8g characters",40+stepOffset(v[key.integerValue])];
        p.values[@28].stringValue=[NSString stringWithFormat:@"%u",1+v[28]];
        CGFloat size=v[3] ? 16 : 10+stepOffset(v[4]);
        CGFloat pitch=size*(v[3] ? 1.5 : 1+v[11]/100.);
        NSString *face=((NSPopUpButton *)p.fields[10]).titleOfSelectedItem;
        NSFont *font=(!v[3] ? [NSFont fontWithName:face size:size] : nil) ?: [NSFont systemFontOfSize:size];
        NSMutableParagraphStyle *style=[NSMutableParagraphStyle new];
        style.minimumLineHeight=style.maximumLineHeight=pitch;
        p.sample.preferredMaxLayoutWidth=v[3] ? 472 : MIN(472, (40+stepOffset(v[12]))*size*.36);
        p.sample.attributedStringValue=[[NSAttributedString alloc] initWithString:@"We crossed the footbridge at dawn. Across the lake, the first ferry pulled away from the pier."
            attributes:@{NSFontAttributeName:font,NSForegroundColorAttributeName:tabColor(theme[1]),NSParagraphStyleAttributeName:style}];
        [p fitControls];
        if (first) [p.window center];
        p.opening=NO;
        if (open && !testBoard) [p.window makeKeyAndOrderFront:nil];
    }
}

// Keep the link in place. Neither a dangling link nor a loop is a new profile.
uint64_t sm_config_target(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        if (!n || n >= PATH_MAX || path[0] != '/' || memchr(path,0,n)) return 0;
        NSString *entry = text_of(path,n);
        struct stat st;
        const char *name = entry.fileSystemRepresentation;
        if (!name) return 0;
        int found = !lstat(name,&st);
        if (!found && errno != ENOENT) return 0;
        char physical[PATH_MAX];
        if (found) {
            if (!realpath(name,physical)) return 0;
            NSString *target = [NSString stringWithUTF8String:physical];
            if (!target) return 0;
            NSString *home = NSHomeDirectory().lowercaseString;
            for (NSString *folder in @[@".config/simplemd", @"library/application support/simplemd"]) {
                NSString *old = [home stringByAppendingPathComponent:folder];
                if ([target.lowercaseString isEqual:old] ||
                    [target.lowercaseString hasPrefix:[old stringByAppendingString:@"/"]]) return 0;
            }
            if (S_ISLNK(st.st_mode)) entry = target;
        }
        NSData *data = [entry dataUsingEncoding:NSUTF8StringEncoding];
        if (data.length > cap) return 0;
        [data getBytes:out length:data.length];
        return data.length;
    }
}

// 0 asks before closing, 1 before reverting, 2 before moving, 3 before sharing.
uint32_t sm_close_choice(const uint8_t *path, size_t n, uint32_t kind) {
    @autoreleasepool {
        if (testBoard) {
            NSArray *answers = [panelPath componentsSeparatedByString:@" "];
            NSString *answer = answers.firstObject;
            panelPath = answers.count > 1 ? [panelPath substringFromIndex:answer.length+1] : nil;
            return [answer isEqual:@"save"] ? 1 : [answer isEqual:@"discard"] ? 2 : 0;
        }
        NSAlert *alert = [NSAlert new];
        NSString *name = n ? text_of(path,n).lastPathComponent : @"Untitled";
        if (kind == 1) {
            alert.messageText = [NSString stringWithFormat:@"Revert “%@” to the version on disk?",name];
            [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
            [alert addButtonWithTitle:@"Revert"];
            return showSheet(alert,current(),nil) == NSAlertSecondButtonReturn ? 2 : 0;
        }
        if (kind) {
            alert.messageText = [NSString stringWithFormat:kind == 2 ? @"Save “%@” before moving?" : @"Save “%@” before sharing?",name];
            [alert addButtonWithTitle:@"Save"].keyEquivalent = @"\r";
            [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
            return showSheet(alert,current(),nil) == NSAlertFirstButtonReturn ? 1 : 0;
        }
        alert.messageText = [NSString stringWithFormat:@"Save changes to “%@”?",name];
        alert.informativeText = (n && [text_of(path,n) containsString:@"/"]) ? text_of(path,n) : @"Your changes will be lost if you don’t save them.";
        [alert addButtonWithTitle:@"Save"].keyEquivalent = @"\r";
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:@"Don't Save"].keyEquivalent = @"";
        NSModalResponse choice = showSheet(alert,current(),nil);
        return choice == NSAlertFirstButtonReturn ? 1 : choice == NSAlertThirdButtonReturn ? 2 : 0;
    }
}

// Search for fixed marker names only. Never load a project configuration.
uint64_t sm_project(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        if (!n || n >= PATH_MAX || path[0] != '/' || memchr(path,0,n)) return 0;
        NSString *folder = text_of(path,n);
        NSString *guard = NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_EDIT_ONLY"];
        if (!guard.length && NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_HOME"]) {
            // A disposable profile must never expand a search into its host checkout.
            guard = [NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_HOME"] stringByDeletingLastPathComponent];
        }
        NSString *home = NSHomeDirectory();
        // A CLI can have a different HOME from the account directory.
        // A marker in either directory must not grant a project root.
        NSString *configured = NSProcessInfo.processInfo.environment[@"HOME"];
        BOOL alternate = configured.isAbsolutePath && ![configured isEqual:home];
        dev_t device = 0;
        for (int level = 0; level < 32 && folder.length > 1; level++) {
            struct stat st;
            if (lstat(folder.fileSystemRepresentation,&st) || !S_ISDIR(st.st_mode) ||
                (level && st.st_dev != device)) break;
            device = st.st_dev;
            NSString *real = folder.stringByResolvingSymlinksInPath;
            if (!nearbyRoot(real,home) || (alternate && !nearbyRoot(real,configured))) break;
            if (guard.length && ![real isEqual:guard.stringByResolvingSymlinksInPath] &&
                ![real hasPrefix:[guard.stringByResolvingSymlinksInPath stringByAppendingString:@"/"]]) break;
            for (NSString *marker in @[@"astro.config.mjs",@"astro.config.ts",@"astro.config.js",
                    @"astro.config.cjs",@"astro.config.mts",@"astro.config.cts",@".git",@"package.json",
                    @"mkdocs.yml",@"hugo.toml",@"_config.yml"]) {
                NSString *file = [folder stringByAppendingPathComponent:marker];
                if (lstat(file.fileSystemRepresentation,&st) || st.st_dev != device ||
                    !(S_ISREG(st.st_mode) || ([marker isEqual:@".git"] && S_ISDIR(st.st_mode)))) continue;
                NSData *data = [folder dataUsingEncoding:NSUTF8StringEncoding];
                if (data.length+1 > cap) return 0;
                out[0] = [marker hasPrefix:@"astro."];
                [data getBytes:out+1 length:data.length];
                return data.length+1;
            }
            folder = folder.stringByDeletingLastPathComponent;
        }
        return 0;
    }
}

uint32_t sm_save_problem(const uint8_t *path, size_t n, const uint8_t *reason, size_t m, uint32_t kind) {
    @autoreleasepool {
        if (testBoard) {
            NSString *answer = [panelPath componentsSeparatedByString:@" "].firstObject;
            panelPath = panelPath.length > answer.length ? [panelPath substringFromIndex:answer.length+1] : nil;
            return [answer isEqual:@"retry"] ? 1 : [answer isEqual:@"copy"] ? 2 : [answer isEqual:@"discard"] ? 3 : 0;
        }
        NSAlert *alert = [NSAlert new];
        NSString *name = n ? text_of(path,n).lastPathComponent : @"Untitled";
        BOOL missing = kind == 1;
        alert.messageText = [NSString stringWithFormat:kind == 2 ? @"Close “%@”?" : @"Could not save “%@”",name];
        alert.informativeText = n ? [NSString stringWithFormat:@"%@\n%@",text_of(reason,m),text_of(path,n)] : text_of(reason,m);
        if (kind == 2) {
            [alert addButtonWithTitle:@"Close"];
            [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
            return showSheet(alert,current(),nil) == NSAlertFirstButtonReturn;
        }
        [alert addButtonWithTitle:@"Save As…"];
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:missing ? @"Recreate File" : @"Retry"];
        if (missing) [alert addButtonWithTitle:@"Discard Changes"];
        NSInteger choice = showSheet(alert,current(),nil) - NSAlertFirstButtonReturn;
        return choice == 0 ? 2 : choice == 2 ? 1 : choice == 3 ? 3 : 0;
    }
}

uint64_t sm_relative(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        NSString *file = text_of(path,n), *dir = file.stringByDeletingLastPathComponent;
        NSString *guard = NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_EDIT_ONLY"];
        while (dir.length > 1) {
            struct stat st;
            if (!lstat([dir stringByAppendingPathComponent:@".git"].fileSystemRepresentation,&st)
                && (S_ISDIR(st.st_mode) || S_ISREG(st.st_mode))) {
                NSData *data = [[file substringFromIndex:dir.length+1] dataUsingEncoding:NSUTF8StringEncoding];
                if (data.length > cap) return 0;
                [data getBytes:out length:data.length];
                return data.length;
            }
            if ([dir isEqual:guard]) break;
            dir = dir.stringByDeletingLastPathComponent;
        }
        return 0;
    }
}
