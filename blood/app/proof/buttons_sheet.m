// Render the production SmToolbar at 1440, 1100, 800, 680 and 420 pt, light and dark,
// with every view (Read, Write, Split, Source) active once. No NSWindow is created.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#include <assert.h>
#define main checkToolbar
#include "night_toolbar.m"
#undef main

static NSColor *rgb(uint32_t c) {
    return [NSColor colorWithSRGBRed:((c>>16)&255)/255. green:((c>>8)&255)/255. blue:(c&255)/255. alpha:1];
}

static NSBitmapImageRep *drawBar(CGFloat width, BOOL dark, NSInteger mode, NSString *filename) {
    CGFloat top = 48, body = 20, height = top + body;
    NSColor *rim = rgb(dark ? 0x100e0c : 0xe8e0d5);
    NSColor *page = rgb(dark ? 0x181614 : 0xf9f6f0);
    NSColor *paper = rgb(dark ? 0x322f2c : 0xf9f6f0);
    NSColor *ink = rgb(dark ? 0xede7dc : 0x1d1b18);
    NSColor *accent = rgb(dark ? 0xcb603a : 0xc04012);

    NSView *root = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, width, height)];
    NSView *strip = [[NSView alloc] initWithFrame:NSMakeRect(0, body, width, top)];
    [root addSubview:strip];
    for (int i = 0; i < 3; i++) {
        NSButton *button = [NSWindow standardWindowButton:i forStyleMask:NSWindowStyleMaskTitled |
            NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable];
        [button setFrameOrigin:NSMakePoint(13 + i * 20, round((top - NSHeight(button.frame)) / 2))];
        [strip addSubview:button];
    }
    SmToolbar *bar = [[SmToolbar alloc] initWithFrame:NSZeroRect];
    [strip addSubview:bar];
    [bar applyInk:ink accent:accent];
    bar.inset = 82;
    bar.folder.hidden = NO;
    ((SmModeCell *)bar.modes.cell).paper = paper;
    bar.modes.selectedSegment = mode;
    [bar showName:filename];
    [bar place:width];
    assert(!root.window && !bar.window && !NSApp.windows.count);

    root.appearance = [NSAppearance appearanceNamed:dark ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua];
    NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
        pixelsWide:(NSInteger)(width * 2) pixelsHigh:(NSInteger)(height * 2)
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
        colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    rep = [rep bitmapImageRepByRetaggingWithColorSpace:NSColorSpace.sRGBColorSpace];
    rep.size = root.bounds.size;
    [root.appearance performAsCurrentDrawingAppearance:^{
        [NSGraphicsContext saveGraphicsState];
        NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithBitmapImageRep:rep];
        [rim setFill];
        NSBezierPath *outer = [NSBezierPath bezierPathWithRoundedRect:root.bounds xRadius:15 yRadius:15];
        [outer fill];
        [outer addClip];
        [page setFill];
        [[NSBezierPath bezierPathWithRoundedRect:NSMakeRect(8, -14, width - 16, body + 14) xRadius:13 yRadius:13] fill];
        [root layoutSubtreeIfNeeded];
        [root displayRectIgnoringOpacity:root.bounds inContext:NSGraphicsContext.currentContext];
        [NSGraphicsContext restoreGraphicsState];
    }];
    return rep;
}

int main(int argc, const char **argv) {
    @autoreleasepool {
        assert(argc == 2);
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        NSString *dir = @(argv[1]);
        NSArray<NSArray *> *cases = @[
            @[@1440, @0, @"read",   @"AGENTS.md"],
            @[@1100, @1, @"write",  @"AGENTS.md"],
            @[@800,  @2, @"split",  @"AGENTS.md"],
            @[@680,  @1, @"write",  @"AGENTS.md"],
            @[@420,  @3, @"source", @"AGENTS.md"],
            @[@1100, @3, @"source", @"The height of the tide at the north pier after the storm.md"],
            @[@800,  @0, @"read",   @"The height of the tide at the north pier after the storm.md"],
        ];
        for (int d = 0; d < 2; d++) {
            BOOL dark = d != 0;
            NSString *modeTag = dark ? @"dark" : @"light";
            CGFloat pad = 16, rowH = 68, maxW = 1440;
            CGFloat sheetW = maxW + pad * 2;
            CGFloat sheetH = cases.count * rowH + (cases.count + 1) * pad;
            NSBitmapImageRep *sheet = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
                pixelsWide:(NSInteger)(sheetW * 2) pixelsHigh:(NSInteger)(sheetH * 2)
                bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
                colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
            sheet = [sheet bitmapImageRepByRetaggingWithColorSpace:NSColorSpace.sRGBColorSpace];
            sheet.size = NSMakeSize(sheetW, sheetH);
            [NSGraphicsContext saveGraphicsState];
            NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithBitmapImageRep:sheet];
            [rgb(dark ? 0x050505 : 0xd0cbc4) setFill];
            NSRectFill(NSMakeRect(0, 0, sheetW, sheetH));
            for (NSUInteger i = 0; i < cases.count; i++) {
                NSArray *c = cases[i];
                CGFloat w = [c[0] doubleValue];
                NSInteger m = [c[1] integerValue];
                NSString *vname = c[2], *fname = c[3];
                NSBitmapImageRep *bar = drawBar(w, dark, m, fname);
                if (i < 5) {
                    NSString *name = [NSString stringWithFormat:@"%@-%d-%@.png", modeTag, (int)w, vname];
                    NSData *png = [bar representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
                    assert([png writeToFile:[dir stringByAppendingPathComponent:name] atomically:YES]);
                }
                CGFloat y = sheetH - (i + 1) * (rowH + pad);
                [bar drawInRect:NSMakeRect(pad, y, w, rowH)];
            }
            [NSGraphicsContext restoreGraphicsState];
            NSString *sheetName = [NSString stringWithFormat:@"buttons-%@.png", modeTag];
            NSData *png = [sheet representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
            assert([png writeToFile:[dir stringByAppendingPathComponent:sheetName] atomically:YES]);
        }
        assert(!NSApp.windows.count);
        puts("Rendered view button bars and sheets (light and dark).");
    }
    return 0;
}
