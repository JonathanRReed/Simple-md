// Exercise production settings.inc without activating or showing a real window.
// Covers CFG-10, CFG-17, CFG-21, CFG-106, CFG-131, CFG-132, CFG-133, CFG-137, CFG-138.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#include <assert.h>
#include <sys/stat.h>

static BOOL testBoard = YES;
static BOOL privateFind = YES;
static NSString *panelPath;

@interface SmTarget : NSObject
@end
@implementation SmTarget
@end
static SmTarget *target;

typedef struct { uint32_t kind; int32_t tag; uint64_t value; char text[128]; } Event;
static Event events[256];
static int eventCount;
static void add(uint32_t kind, int32_t tag, uint64_t value, NSString *text) {
    assert(eventCount < 256);
    Event *e = &events[eventCount++];
    e->kind = kind;
    e->tag = tag;
    e->value = value;
    e->text[0] = 0;
    if (text) strlcpy(e->text, text.UTF8String, sizeof(e->text));
}

static NSString *text_of(const uint8_t *bytes, size_t count) {
    if (!bytes || !count) return @"";
    return [[NSString alloc] initWithBytes:bytes length:count encoding:NSUTF8StringEncoding] ?: @"";
}
static NSColor *tabColor(uint32_t rgb) {
    return [NSColor colorWithSRGBRed:((rgb>>16)&255)/255. green:((rgb>>8)&255)/255. blue:(rgb&255)/255. alpha:1];
}
static uint32_t sm_dark(void) { return 0; }
static uint32_t sm_reduce_motion(void) { return 1; }
static NSWindow *current(void) { return nil; }
static NSModalResponse showSheet(NSAlert *alert, NSWindow *w, id block) { (void)alert; (void)w; (void)block; return NSAlertFirstButtonReturn; }
static BOOL nearbyRoot(NSString *real, NSString *home) { (void)real; (void)home; return YES; }

#include "../native/settings.inc"

static void assertFitted(SmPreferences *p) {
    NSView *body=p.window.contentView;
    NSScrollView *scroll=body.subviews.firstObject;
    CGFloat chrome=NSHeight(p.window.frame)-NSHeight(body.bounds);
    CGFloat warning=p.notice.hidden ? 0 : ceil(NSHeight(p.notice.frame))+16;
    CGFloat h=ceil(scroll.documentView.fittingSize.height+warning+chrome);
    assert(NSHeight(p.window.frame)==MIN(h,NSHeight(NSScreen.mainScreen.visibleFrame)));
}

static void sendKey(SmSections *sections, unsigned short code) {
    NSEvent *ev = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:0
        windowNumber:0 context:nil characters:@"" charactersIgnoringModifiers:@"" isARepeat:NO keyCode:code];
    [sections keyDown:ev];
    assertFitted(preferences);
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        target = [SmTarget new];
        holdFonts = YES;

        uint32_t colors[24] = {
            0xf9f6f0,0x1d1b18,0x26557d, 0xffffff,0x1f2328,0x0860c6,
            0xfdf6e3,0x3f535b,0x006783, 0xffffff,0x000000,0x0041a8,
            0x181614,0xede7dc,0x82b4da, 0x0d1117,0xf0f6fc,0x58a6ff,
            0x002b36,0xb6c5c5,0x64bdd2, 0x000000,0xffffff,0x8fcaff
        };
        // 30 fields matching Settings.show (including tab-position)
        uint32_t v[30] = {
            0,0,0,0, 9, // appearance, light, dark, github=0, reading_size=19 (9+10)
            1,0,1,0,0,  // wrap, numbers, spelling, mode, paper
            2,95,42,    // reading face=Georgia(2), height=1.95(95), width=82(42)
            0,1,1,0,0,  // open-in, folders, autosave, scope, keep-info
            0,0,0,0,    // writing_face, code_face, remote, menu_bar
            9,68,18,    // writing size=19, height=1.68, width=58
            4,55,60,    // code size=14, height=1.55, width=100
            2,0         // outline depth=3 (2+1), tab_side=0 (top)
        };
        const char *cfgPath = "/tmp/fake-profile/config";
        const char *issue = "3 config problems. Line 1: Unknown setting: a.\nLine 3: Expected key = value.\nLine 7: Expected true or false for vim.";
        const char *names = "\n\n";

        // CFG-21: Settings is a separate NSWindow distinct from any document window.
        NSWindow *docWindow = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,800,600)
            styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        sm_preferences(1, v, 30, colors, 24, (const uint8_t *)issue, strlen(issue),
            (const uint8_t *)names, strlen(names), (const uint8_t *)cfgPath, strlen(cfgPath), 0, 0);
        assert(preferences != nil && preferences.window != nil);
        assert(preferences.window != docWindow);
        assert([preferences.window.title isEqual:@"Settings"]);
        NSWindow *firstWindow = preferences.window;
        assert(NSEqualSizes(firstWindow.minSize, NSMakeSize(440,152)));
        assert(NSWidth(firstWindow.frame)==540);
        assertFitted(preferences);

        // CFG-138: Reuse one Settings window; disable minimize, maximize, full screen.
        assert((firstWindow.styleMask & NSWindowStyleMaskMiniaturizable) == 0);
        assert([firstWindow standardWindowButton:NSWindowZoomButton].enabled == NO);
        assert(firstWindow.collectionBehavior == NSWindowCollectionBehaviorFullScreenNone);
        sm_preferences(1, v, 30, colors, 24, (const uint8_t *)issue, strlen(issue),
            (const uint8_t *)names, strlen(names), (const uint8_t *)cfgPath, strlen(cfgPath), 1, 0);
        assert(preferences.window == firstWindow);
        assert(preferences.sections.selectedSegment == 1);
        assert(events[eventCount-1].kind==9 && events[eventCount-1].tag==20 && events[eventCount-1].value==1);

        // CFG-10: Multi-line config errors show every invalid line with line numbers.
        assert(!preferences.notice.hidden);
        assert([preferences.notice.stringValue containsString:@"Line 1:"]);
        assert([preferences.notice.stringValue containsString:@"Line 3:"]);
        assert([preferences.notice.stringValue containsString:@"Line 7:"]);

        // CFG-106: While font enumeration is pending (!fontsDone), every Settings action responds immediately.
        assert(!preferences.fontsDone);
        eventCount = 0;
        for (NSControl *field in preferences.fields) {
            assert(field.enabled);
            int sent=eventCount;
            [field sendAction:field.action to:field.target];
            assert(eventCount==sent+1 && events[sent].kind==9);
            assert(events[sent].tag==field.tag+(field.tag>=20));
            assert(events[sent].value==(uint64_t)settingValue(field));
            assert(!preferences.fontsDone);
        }

        // CFG-132: Cycle sections with Left, Right, Home, End; accessibility labels; notice stays visible while scrolling.
        assert([preferences.sections.accessibilityLabel isEqual:@"Settings sections"]);
        assert([preferences.notice.accessibilityLabel isEqual:@"Settings notice"]);
        preferences.sections.selectedSegment = 0;
        [preferences selectSection:preferences.sections];
        sendKey(preferences.sections, 123); // Left wraps General -> Editing (3)
        assert(preferences.sections.selectedSegment == 3);
        sendKey(preferences.sections, 124); // Right wraps Editing -> General (0)
        assert(preferences.sections.selectedSegment == 0);
        sendKey(preferences.sections, 119); // End -> Editing (3)
        assert(preferences.sections.selectedSegment == 3);
        sendKey(preferences.sections, 115); // Home -> General (0)
        assert(preferences.sections.selectedSegment == 0);
        sendKey(preferences.sections, 124); // Appearance (1)
        assert(preferences.sections.selectedSegment == 1);
        sendKey(preferences.sections, 124); // Text (2)
        assert(preferences.sections.selectedSegment == 2);
        NSScrollView *scroll = (NSScrollView *)preferences.window.contentView.subviews.firstObject;
        assert(![preferences.notice isDescendantOf:scroll]);
        [scroll.contentView scrollToPoint:NSMakePoint(0, 260)];
        [preferences.window.contentView layoutSubtreeIfNeeded];
        assert(!preferences.notice.hidden);
        assert(NSContainsRect(preferences.window.contentView.bounds, preferences.notice.frame));
        assert(NSMinY(preferences.notice.frame) >= NSMaxY(scroll.frame) - 1.0);

        // CFG-17: Disable reading typography controls (4, 10, 11, 12) in GitHub style without losing values.
        for (NSNumber *idx in @[@4, @10, @11, @12]) assert(preferences.fields[idx.integerValue].enabled);
        v[3] = 1; // GitHub style ON
        sm_preferences(0, v, 30, colors, 24, NULL, 0, (const uint8_t *)names, strlen(names),
            (const uint8_t *)cfgPath, strlen(cfgPath), 2, 0);
        for (NSNumber *idx in @[@4, @10, @11, @12]) {
            NSControl *ctl = preferences.fields[idx.integerValue];
            assert(!ctl.enabled);
            NSInteger before = settingValue(ctl);
            int sent=eventCount;
            [ctl performClick:nil];
            [ctl sendAction:ctl.action to:ctl.target];
            assert(eventCount==sent);
            assert(settingValue(ctl) == before);
        }
        v[3] = 0; // Leave GitHub style -> re-enabled and original values intact
        sm_preferences(0, v, 30, colors, 24, NULL, 0, (const uint8_t *)names, strlen(names),
            (const uint8_t *)cfgPath, strlen(cfgPath), 2, 0);
        for (NSNumber *idx in @[@4, @10, @11, @12]) assert(preferences.fields[idx.integerValue].enabled);
        assert(settingValue(preferences.fields[4]) == 9);
        assert(settingValue(preferences.fields[10]) == 2);
        assert(settingValue(preferences.fields[11]) == 95);
        assert(settingValue(preferences.fields[12]) == 42);

        for (NSNumber *idx in @[@5,@6,@7,@14,@15,@17,@20,@21])
            assert([preferences.fields[idx.integerValue] isKindOfClass:NSSwitch.class]);
        for (int mode=1;mode<=2;mode++) {
            v[0]=mode;
            v[mode]=3;
            sm_preferences(0,v,30,colors,24,NULL,0,NULL,0,NULL,0,2,0);
            assert(preferences.sections.highContrast);
            v[mode]=0;
        }

        // CFG-133: Verify every stepper's physical increment and step dispatch.
        NSDictionary *expectedInc = @{@4:@1, @11:@5, @12:@1, @22:@1, @23:@5, @24:@1, @25:@1, @26:@5, @27:@1, @28:@1};
        for (NSNumber *key in expectedInc) {
            NSStepper *step = (NSStepper *)preferences.fields[key.integerValue];
            assert([step isKindOfClass:NSStepper.class]);
            assert(step.increment == [expectedInc[key] doubleValue]);
            NSInteger start = step.integerValue;
            step.integerValue = start + (NSInteger)step.increment;
            int beforeCount = eventCount;
            [step sendAction:step.action to:step.target];
            assert(eventCount == beforeCount + 1);
            assert(events[beforeCount].kind == 9);
            assert(events[beforeCount].value == (uint64_t)(start + (NSInteger)step.increment));
        }

        v[4]=1000850000;
        v[12]=1003250000;
        sm_preferences(0,v,30,colors,24,NULL,0,NULL,0,NULL,0,2,0);
        assert([preferences.values[@4].stringValue isEqual:@"18.5 px"]);
        assert([preferences.values[@12].stringValue isEqual:@"72.5 characters"]);
        NSStepper *sizeStep=(NSStepper *)preferences.fields[4];
        sizeStep.doubleValue+=sizeStep.increment;
        [sizeStep sendAction:sizeStep.action to:sizeStep.target];
        assert(events[eventCount-1].value==1000950000);
        v[4]=9;
        v[12]=42;

        // CFG-135: With scroll bars that always take room, every section still fits
        // the smallest and the first width. The window must not grow to its controls.
        if ([firstWindow isKindOfClass:NSWindow.class]) {
            scroll.scrollerStyle=NSScrollerStyleLegacy;
            for (NSNumber *wide in @[@440,@540]) for (NSInteger section=0;section<4;section++) {
                preferences.sections.selectedSegment=section;
                [preferences selectSection:preferences.sections];
                NSRect frame=firstWindow.frame;
                frame.size.width=wide.doubleValue;
                [firstWindow setFrame:frame display:NO];
                [firstWindow layoutIfNeeded];
                [firstWindow updateConstraintsIfNeeded];
                NSRect all=[scroll.contentView convertRect:scroll.contentView.bounds toView:nil];
                fprintf(stderr,"section %ld at %s: window %.1f controls %.1f\n",(long)section,wide.stringValue.UTF8String,
                    NSWidth(firstWindow.frame),NSWidth(all));
                assert(NSWidth(firstWindow.frame)==wide.doubleValue && NSWidth(all)<wide.doubleValue);
                for (NSView *field in preferences.fields) {
                    if (field.hiddenOrHasHiddenAncestor) continue;
                    NSRect r=[field convertRect:field.bounds toView:nil];
                    assert(NSMinX(r)>=NSMinX(all)+20 && NSMaxX(r)<=NSMaxX(all)-20);
                    NSView *label=((NSStackView *)field.superview).arrangedSubviews.firstObject;
                    assert(NSMaxX([label convertRect:label.bounds toView:nil])<=NSMinX(r));
                }
                if (getenv("SETTINGS_SHOTS")) {
                    NSView *v=firstWindow.contentView;
                    NSBitmapImageRep *image=[v bitmapImageRepForCachingDisplayInRect:v.bounds];
                    [v cacheDisplayInRect:v.bounds toBitmapImageRep:image];
                    [[image representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:
                        [NSString stringWithFormat:@"%s/%@-%ld.png",getenv("SETTINGS_SHOTS"),wide,(long)section] atomically:YES];
                }
            }
        }

        // CFG-137: Config path, Open Config File, Reveal in Finder, open failure, default app refresh & registration failure.
        preferences.sections.selectedSegment = 0;
        [preferences selectSection:preferences.sections];
        assert(preferences.more.hidden && !preferences.disclosure.isAccessibilityExpanded);
        [preferences.disclosure performClick:nil];
        assert(!preferences.more.hidden && preferences.disclosure.isAccessibilityExpanded);
        assert([preferences.config.stringValue isEqual:@"/tmp/fake-profile/config"]);
        [preferences.openConfig performClick:nil];
        [preferences.revealConfig performClick:nil];
        setenv("SIMPLEMD_BLOOD_TEST_OPEN_FAIL", "1", 1);
        [preferences.openConfig performClick:nil];
        unsetenv("SIMPLEMD_BLOOD_TEST_OPEN_FAIL");
        assert(!preferences.notice.hidden && [preferences.notice.stringValue isEqual:@"Could not open the config file."]);

        sm_default_button(2); // Available
        assert(!defaultButton.hidden && defaultButton.enabled);
        assert([defaultButton.title isEqual:@"Set Default for Markdown and MDX"]);
        int beforeDef = eventCount;
        [defaultButton performClick:nil];
        assert(eventCount == beforeDef + 1 && events[beforeDef].kind == 23 && events[beforeDef].tag == 1);
        sm_default_button(3); // Pending
        assert(!defaultButton.enabled && [defaultButton.title isEqual:@"Setting default…"]);
        const char *regErr = "macOS declined .md.";
        sm_service_notice((const uint8_t *)regErr, strlen(regErr));
        assert(!preferences.notice.hidden && [preferences.notice.stringValue isEqual:@"macOS declined .md."]);
        sm_default_button(1); // Refreshed to Default
        assert(!defaultButton.enabled && defaultButton.hidden);
        assert(!preferences.fontsDone); // All of the above completed while fonts were still pending!

        // CFG-131: Locale sorting, exclusions, 16 MiB cutoff, and 15s timeout notice while retaining system choices.
        assert(FONT_TIMEOUT_SEC == 15);
        assert(FONT_BYTE_LIMIT == 16*1024*1024);
        NSArray *sample = @[@"Zebra", @"äpfel", @"Apple", @"Apple Color Emoji", @".SFNS", @"Wingdings", @"Font 10", @"Font 2"];
        NSArray *sorted = filterFonts(sample, FONT_BYTE_LIMIT);
        NSArray *expected = [@[@"Zebra", @"äpfel", @"Apple", @"Font 10", @"Font 2"]
            sortedArrayUsingSelector:@selector(localizedStandardCompare:)];
        assert([sorted isEqualToArray:expected]);
        // Force > 16 MiB output -> empty result -> error notice, system choices retained.
        NSMutableArray *huge = [NSMutableArray arrayWithCapacity:200000];
        NSString *longName = [@"" stringByPaddingToLength:100 withString:@"A" startingAtIndex:0];
        for (int i = 0; i < 170000; i++) [huge addObject:longName]; // > 17 MB
        NSArray *overflowed = filterFonts(huge, FONT_BYTE_LIMIT);
        assert(overflowed.count == 0);
        // Clear notice first so finishFonts error becomes visible
        preferences.notice.stringValue = @"";
        preferences.notice.hidden = YES;
        [preferences finishFonts:overflowed];
        assert(preferences.fontsDone);
        assert(!preferences.notice.hidden);
        assert([preferences.notice.stringValue containsString:@"Installed fonts could not be listed"]);
        for (NSNumber *i in @[@10, @18, @19]) {
            NSPopUpButton *menu = (NSPopUpButton *)preferences.fields[i.integerValue];
            assert(menu.numberOfItems >= 5);
        }
        // Test 15s timeout callback path on a fresh SmPreferences instance: finishFonts:nil sets notice and ignores late load.
        SmPreferences *second = [SmPreferences new];
        second.notice.hidden = YES;
        [second finishFonts:nil];
        assert(second.fontsDone && !second.notice.hidden);
        assert([second.notice.stringValue containsString:@"Installed fonts could not be listed"]);
        NSInteger countBefore = ((NSPopUpButton *)second.fields[10]).numberOfItems;
        [second finishFonts:@[@"LateFont"]];
        assert(((NSPopUpButton *)second.fields[10]).numberOfItems == countBefore);

        // A config error and a failed font listing can arrive in either order.
        SmPreferences *both = [SmPreferences new];
        both.notice.stringValue = @(issue);
        both.notice.hidden = NO;
        [both finishFonts:nil];
        assert([both.notice.stringValue containsString:@(issue)]);
        assert([both.notice.stringValue containsString:both.fontError]);
        for (int i=0; i<2; ++i) {
            sm_preferences(0,v,30,colors,24,(const uint8_t *)issue,strlen(issue),NULL,0,NULL,0,0,0);
            assert([preferences.notice.stringValue containsString:@(issue)]);
            assert([preferences.notice.stringValue componentsSeparatedByString:preferences.fontError].count==2);
        }

        // Both messages must fit at the minimum width, including in dark contrast.
        [preferences.window setFrame:NSMakeRect(0,0,440,480) display:NO];
        preferences.notice.font=[NSFont systemFontOfSize:16];
        for (int appearance=1;appearance<=2;appearance++) {
            v[0]=appearance;
            v[1]=v[2]=3;
            sm_preferences(0,v,30,colors,24,(const uint8_t *)issue,strlen(issue),NULL,0,NULL,0,0,0);
            assert(preferences.sections.highContrast);
            assert([preferences.notice.accessibilityValue isEqual:preferences.notice.stringValue]);
            assert([preferences.notice.stringValue containsString:preferences.fontError]);
            assert([preferences.notice.stringValue containsString:@(issue)]);
            assert(NSContainsRect(preferences.window.contentView.bounds,preferences.notice.frame));
            assert(!NSIntersectsRect(scroll.frame,preferences.notice.frame));
        }

        // Keep the full message accessible even when only a few lines fit.
        NSMutableString *many=[NSMutableString stringWithString:@"50 config problems. Line 1: Expected true or false for vim."];
        for (int i=2;i<=50;i++) [many appendFormat:@"\nLine %d: Expected key = value.",i];
        for (int dark=0;dark<2;dark++) {
            v[0]=1+dark;
            v[1]=v[2]=0;
            sm_preferences(0,v,30,colors,24,(const uint8_t *)many.UTF8String,strlen(many.UTF8String),NULL,0,NULL,0,0,0);
            for (int width=720;width>=440;width-=140) {
                [preferences.window setFrame:NSMakeRect(0,0,width,480) display:NO];
                NSView *view=preferences.window.contentView;
                view.appearance=preferences.window.appearance;
                [view layoutSubtreeIfNeeded];
                NSTextField *notice=preferences.notice;
                fprintf(stderr,"Width %d notice %s scroll %s\n",width,NSStringFromRect(notice.frame).UTF8String,NSStringFromRect(scroll.frame).UTF8String);
                if (getenv("SETTINGS_PICTURES") && width==440) {
                    NSBitmapImageRep *rep=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
                        pixelsWide:width*2 pixelsHigh:NSHeight(view.bounds)*2 bitsPerSample:8 samplesPerPixel:4
                        hasAlpha:YES isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
                    rep.size=view.bounds.size;
                    [view.appearance performAsCurrentDrawingAppearance:^{
                        [NSGraphicsContext saveGraphicsState];
                        NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:rep];
                        [preferences.window.backgroundColor setFill];
                        NSRectFill(view.bounds);
                        [view displayRectIgnoringOpacity:view.bounds inContext:NSGraphicsContext.currentContext];
                        [NSGraphicsContext restoreGraphicsState];
                    }];
                    NSString *path=[NSString stringWithFormat:@"%s-%@.png",getenv("SETTINGS_PICTURES"),dark?@"dark":@"light"];
                    assert([[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:path atomically:YES]);
                }
                assert([notice.accessibilityValue containsString:many]);
                assert([notice.accessibilityValue hasPrefix:preferences.fontError]);
                assert(notice.cell.truncatesLastVisibleLine && notice.maximumNumberOfLines==5);
                assert(!notice.hidden && NSHeight(notice.frame)>=80);
                assert(NSContainsRect(view.bounds,notice.frame) && !NSIntersectsRect(scroll.frame,notice.frame));
                assert(NSHeight(scroll.frame)>280 && NSHeight(notice.frame)<=125);
            }
        }
        sm_preferences(0,v,30,colors,24,NULL,0,NULL,0,NULL,0,0,0);
        assert([preferences.notice.stringValue isEqual:preferences.fontError]);
        [both showIssues:@""];
        assert([both.notice.stringValue isEqual:both.fontError]);

        // A failed Open or default-app request must not hide the font warning.
        setenv("SIMPLEMD_BLOOD_TEST_OPEN_FAIL", "1", 1);
        [preferences configAction:preferences.openConfig];
        unsetenv("SIMPLEMD_BLOOD_TEST_OPEN_FAIL");
        assert([preferences.notice.stringValue containsString:@"Could not open the config file."]);
        assert([preferences.notice.stringValue containsString:preferences.fontError]);
        sm_service_notice((const uint8_t *)regErr, strlen(regErr));
        assert([preferences.notice.stringValue containsString:@(regErr)]);
        assert([preferences.notice.stringValue containsString:preferences.fontError]);
        assert([preferences.notice.accessibilityValue isEqual:preferences.notice.stringValue]);

        // CFG-138: Load failure displays recovery instructions on how to reopen Settings.
        preferences.notice.stringValue = @"";
        preferences.notice.hidden = YES;
        sm_preferences(1, v, 5, colors, 24, NULL, 0, NULL, 0, NULL, 0, 0, 0);
        assert(!preferences.notice.hidden);
        assert([preferences.notice.stringValue containsString:@"Close this window and open it again"]);
        assert([preferences.notice.stringValue containsString:preferences.fontError]);
        sm_preferences(1,v,30,colors,24,NULL,0,NULL,0,(const uint8_t *)cfgPath,strlen(cfgPath),0,0);
        assert(preferences.window==firstWindow);
        assert(![preferences.notice.stringValue containsString:@"Couldn’t load settings"]);

        puts("Settings panel detached proof passed (CFG-10, 17, 21, 106, 131, 132, 133, 137, 138)");
    }
    return 0;
}
