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
    _window.contentMinSize = NSMakeSize(450,650);
    _window.collectionBehavior = NSWindowCollectionBehaviorFullScreenNone;
    _window.tabbingMode = NSWindowTabbingModeDisallowed;
    [_window standardWindowButton:NSWindowZoomButton].enabled = NO;
    [_window center];

    NSArray *labels = @[@"Appearance", @"Light theme", @"Dark theme", @"Reading style",
        @"Reading size", @"Wrap source lines", @"Line numbers", @"Check spelling",
        @"Edit in", @"Paper size", @"Reading font", @"Line height", @"Column width",
        @"Open files in", @"Files in this folder", @"Autosave", @"Open Quickly", @"Always show document info"];
    NSArray *themes = @[@"Editorial", @"GitHub", @"Solarized", @"High Contrast"];
    NSArray *toggle = @[@"Off", @"On"];
    NSMutableArray *sizes = [NSMutableArray array];
    for (int n = 10; n <= 40; ++n) [sizes addObject:[NSString stringWithFormat:@"%d px",n]];
    NSMutableArray *heights = [NSMutableArray array], *widths = [NSMutableArray array];
    for (int n = 100; n <= 250; ++n) [heights addObject:[NSString stringWithFormat:@"%.2f",n/100.0]];
    for (int n = 40; n <= 160; ++n) [widths addObject:[NSString stringWithFormat:@"%d characters",n]];
    NSArray *options = @[@[@"System", @"Light", @"Dark"], themes, themes, @[@"Editorial", @"GitHub"],
        sizes, toggle, toggle, toggle, @[@"Live Preview", @"Side by Side", @"Source"],
        @[@"Automatic", @"A4", @"Letter"], @[@"Charter", @"System", @"Georgia", @"Times New Roman", @"Helvetica"],
        heights, widths, @[@"Tabs", @"Windows"], toggle, toggle, @[@"This project", @"All open folders"], toggle];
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
    }
    for (NSNumber *index in @[@0,@1,@2,@3,@10,@4,@11,@12,@17,@8,@5,@6,@7,@15,@13,@14,@16,@9]) {
        NSUInteger i = index.unsignedIntegerValue;
        [rows addObject:@[[NSTextField labelWithString:labels[i]], fields[i]]];
    }
    _fields = fields;
    NSGridView *grid = [NSGridView gridViewWithViews:rows];
    grid.rowAlignment = NSGridRowAlignmentFirstBaseline;
    grid.rowSpacing = 4;
    grid.columnSpacing = 16;
    [grid columnAtIndex:0].xPlacement = NSGridCellPlacementTrailing;
    for (NSNumber *row in @[@3,@9,@14]) [grid rowAtIndex:row.integerValue].topPadding = 8;
    for (NSUInteger i = 0; i < rows.count; i++) {
        NSView *button = rows[i][1];
        button.nextKeyView = rows[(i+1)%rows.count][1];
    }
    _window.initialFirstResponder = fields[0];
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
        for (NSNumber *i in @[@4,@10,@11,@12])
            preferences.fields[i.unsignedIntegerValue].enabled = values[3] == 0;
        preferences.notice.stringValue = text_of(issue,n);
        preferences.window.appearance = values[0] == 0 ? nil :
            [NSAppearance appearanceNamed:values[0] == 2 ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua];
        if (open && !testBoard) [preferences.window makeKeyAndOrderFront:nil];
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

uint32_t sm_close_choice(const uint8_t *path, size_t n, uint32_t revert) {
    @autoreleasepool {
        if (testBoard) {
            NSArray *answers = [panelPath componentsSeparatedByString:@" "];
            NSString *answer = answers.firstObject;
            panelPath = answers.count > 1 ? [panelPath substringFromIndex:answer.length+1] : nil;
            return [answer isEqual:@"save"] ? 1 : [answer isEqual:@"discard"] ? 2 : 0;
        }
        NSAlert *alert = [NSAlert new];
        NSString *name = n ? text_of(path,n).lastPathComponent : @"Untitled";
        if (revert) {
            alert.messageText = [NSString stringWithFormat:@"Revert “%@” to the version on disk?",name];
            [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
            [alert addButtonWithTitle:@"Revert"];
            return [alert runModal] == NSAlertSecondButtonReturn ? 2 : 0;
        }
        alert.messageText = [NSString stringWithFormat:@"Save changes to “%@”?",name];
        alert.informativeText = n ? text_of(path,n) : @"";
        [alert addButtonWithTitle:@"Save"].keyEquivalent = @"\r";
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:@"Don't Save"].keyEquivalent = @"";
        NSModalResponse choice = [alert runModal];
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
        dev_t device = 0;
        for (int level = 0; level < 32 && folder.length > 1; level++) {
            struct stat st;
            if (lstat(folder.fileSystemRepresentation,&st) || !S_ISDIR(st.st_mode) ||
                (level && st.st_dev != device)) break;
            device = st.st_dev;
            NSString *real = folder.stringByResolvingSymlinksInPath;
            if (!nearbyRoot(real,home)) break;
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

uint32_t sm_save_problem(const uint8_t *path, size_t n, const uint8_t *reason, size_t m, uint32_t missing) {
    @autoreleasepool {
        if (testBoard) {
            NSString *answer = [panelPath componentsSeparatedByString:@" "].firstObject;
            panelPath = panelPath.length > answer.length ? [panelPath substringFromIndex:answer.length+1] : nil;
            return [answer isEqual:@"retry"] ? 1 : [answer isEqual:@"copy"] ? 2 : [answer isEqual:@"discard"] ? 3 : 0;
        }
        NSAlert *alert = [NSAlert new];
        NSString *name = n ? text_of(path,n).lastPathComponent : @"Untitled";
        alert.messageText = [NSString stringWithFormat:@"Could not save “%@”",name];
        alert.informativeText = n ? [NSString stringWithFormat:@"%@\n%@",text_of(reason,m),text_of(path,n)] : text_of(reason,m);
        [alert addButtonWithTitle:@"Save As…"];
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:missing ? @"Recreate File" : @"Retry"];
        if (missing) [alert addButtonWithTitle:@"Discard Changes"];
        NSInteger choice = [alert runModal] - NSAlertFirstButtonReturn;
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
