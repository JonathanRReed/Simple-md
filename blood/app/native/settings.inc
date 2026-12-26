// The indices match the preferences sent by Settings.show.
@interface SmPreferences : NSObject
@property NSWindow *window;
@property NSArray<NSPopUpButton *> *fields;
@property NSTextField *notice;
@end

static SmPreferences *preferences;

@implementation SmPreferences
- (void)change:(NSPopUpButton *)sender {
    add(9, (int32_t)sender.tag, (uint64_t)sender.indexOfSelectedItem, nil);
}

- (instancetype)init {
    if (!(self = [super init])) return nil;
    _window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,540,720)
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable
        backing:NSBackingStoreBuffered defer:NO];
    _window.title = @"Settings";
    _window.releasedWhenClosed = NO;
    _window.contentMinSize = NSMakeSize(440,480);
    _window.collectionBehavior = NSWindowCollectionBehaviorFullScreenNone;
    _window.tabbingMode = NSWindowTabbingModeDisallowed;
    [_window standardWindowButton:NSWindowZoomButton].enabled = NO;
    [_window center];

    NSArray *labels = @[@"Appearance", @"Light theme", @"Dark theme", @"Reading style",
        @"Reading size", @"Wrap source lines", @"Line numbers", @"Check spelling",
        @"Edit in", @"Paper size"];
    NSArray *themes = @[@"Editorial", @"GitHub", @"Solarized", @"High Contrast"];
    NSArray *toggle = @[@"Off", @"On"];
    NSMutableArray *sizes = [NSMutableArray array];
    for (int n = 10; n <= 40; ++n) [sizes addObject:[NSString stringWithFormat:@"%d px",n]];
    NSArray *options = @[@[@"System", @"Light", @"Dark"], themes, themes, @[@"Editorial", @"GitHub"],
        sizes, toggle, toggle, toggle, @[@"Live Preview", @"Side by Side", @"Source"],
        @[@"Automatic", @"A4", @"Letter"]];
    NSMutableArray *fields = [NSMutableArray array], *rows = [NSMutableArray array];
    for (NSUInteger i = 0; i < labels.count; ++i) {
        NSPopUpButton *button = [[NSPopUpButton alloc] initWithFrame:NSZeroRect pullsDown:NO];
        [button addItemsWithTitles:options[i]];
        button.accessibilityLabel = labels[i];
        button.tag = i;
        button.target = self;
        button.action = @selector(change:);
        [button.widthAnchor constraintEqualToConstant:208].active = YES;
        [fields addObject:button];
        [rows addObject:@[[NSTextField labelWithString:labels[i]], button]];
    }
    _fields = fields;
    NSGridView *grid = [NSGridView gridViewWithViews:rows];
    grid.rowAlignment = NSGridRowAlignmentFirstBaseline;
    grid.rowSpacing = 10;
    grid.columnSpacing = 16;
    [grid columnAtIndex:0].xPlacement = NSGridCellPlacementTrailing;
    for (NSInteger row = 3; row <= 9; row += 3) [grid rowAtIndex:row].topPadding = 10;
    _notice = [NSTextField wrappingLabelWithString:@""];
    _notice.textColor = NSColor.systemRedColor;
    _notice.maximumNumberOfLines = 3;
    NSView *view = _window.contentView;
    for (NSView *child in @[grid, _notice]) {
        child.translatesAutoresizingMaskIntoConstraints = NO;
        [view addSubview:child];
        [child.centerXAnchor constraintEqualToAnchor:view.centerXAnchor].active = YES;
    }
    [grid.topAnchor constraintEqualToAnchor:view.topAnchor constant:28].active = YES;
    [_notice.topAnchor constraintEqualToAnchor:grid.bottomAnchor constant:14].active = YES;
    [_notice.widthAnchor constraintEqualToAnchor:view.widthAnchor constant:-48].active = YES;
    return self;
}
@end

void sm_preferences(uint32_t open, const uint32_t *values, size_t count, const uint8_t *issue, size_t n) {
    @autoreleasepool {
        if (open && !preferences) preferences = [SmPreferences new];
        if (!preferences || count != preferences.fields.count) return;
        for (NSUInteger i = 0; i < count; i++) [preferences.fields[i] selectItemAtIndex:values[i]];
        preferences.fields[4].enabled = values[3] == 0;
        preferences.notice.stringValue = text_of(issue,n);
        preferences.window.appearance = values[0] == 0 ? nil :
            [NSAppearance appearanceNamed:values[0] == 2 ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua];
        if (open && !testBoard) [preferences.window makeKeyAndOrderFront:nil];
    }
}
