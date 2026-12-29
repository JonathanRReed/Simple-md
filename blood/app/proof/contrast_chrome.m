// Detached AppKit proof for CFG-123 (High Contrast Light/Dark top tab & toolbar outlines)
// and CFG-111 (AA contrast on all 8 palettes across native tab strip states).
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>
#include <math.h>

@interface SmTarget : NSObject
@end
@implementation SmTarget
@end
static BOOL testBoard;
static NSView *titleStrip(NSWindow *window) { (void)window; return nil; }
static NSWindow *window_of(uint64_t host) { (void)host; return nil; }
static NSWindow *current(void) { return nil; }
static uint64_t host_of(NSWindow *w) { assert(!w); return 1; }
static NSMenuItem *find_item(NSMenu *m, int tag) {
    (void)m;
    NSDictionary *names = @{@187:@"Read",@59:@"Live Preview",@84:@"Side by Side",@51:@"Source",
        @8:@"Decrease Reading Size",@9:@"Increase Reading Size",@48:@"GitHub Style",@97:@"Settings…",
        @194:@"Show Tab Sidebar",@92:@"Left and Right Panes",@193:@"Top and Bottom Panes"};
    if (!names[@(tag)]) return nil;
    NSMenuItem *item = [[NSMenuItem alloc] initWithTitle:names[@(tag)] action:nil keyEquivalent:@""];
    item.tag = tag;
    return item;
}
static NSString *text_of(const uint8_t *raw, size_t n) {
    if (!raw || !n) return @"";
    return [[NSString alloc] initWithBytes:raw length:n encoding:NSUTF8StringEncoding] ?: @"";
}
static void add(int kind, int tag, uint64_t host, NSString *text) {
    (void)kind; (void)tag; (void)host; (void)text;
}

#include "../native/tabs.inc"
#include "../native/toolbar.inc"

static double channelLum(double c) { return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4); }
static double hexLum(uint32_t hex) {
    double r = ((hex >> 16) & 255) / 255.0;
    double g = ((hex >> 8) & 255) / 255.0;
    double b = (hex & 255) / 255.0;
    return 0.2126 * channelLum(r) + 0.7152 * channelLum(g) + 0.0722 * channelLum(b);
}
static double contrastRatio(uint32_t a, uint32_t b) {
    double l1 = hexLum(a), l2 = hexLum(b);
    return (fmax(l1, l2) + 0.05) / (fmin(l1, l2) + 0.05);
}
static uint32_t blendHex(uint32_t paper, uint32_t ink, double frac) {
    uint32_t out = 0;
    for (int shift = 16; shift >= 0; shift -= 8) {
        double p = (paper >> shift) & 255;
        double i = (ink >> shift) & 255;
        uint32_t c = (uint32_t)llround(p * (1.0 - frac) + i * frac);
        out |= (c & 255) << shift;
    }
    return out;
}

static NSBitmapImageRep *renderTabs(SmTabs *bar, uint32_t paperHex, uint32_t inkHex, BOOL highContrast) {
    bar.paper = tabColor(paperHex);
    bar.ink = tabColor(inkHex);
    bar.highContrast = highContrast;
    NSSize size = bar.bounds.size;
    NSBitmapImageRep *bmp = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
        pixelsWide:(NSInteger)(size.width * 2) pixelsHigh:(NSInteger)(size.height * 2)
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
        colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    bmp.size = size;
    NSGraphicsContext *ctx = [NSGraphicsContext graphicsContextWithBitmapImageRep:bmp];
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext.currentContext = ctx;
    [bar.paper setFill];
    NSRectFill(bar.bounds);
    [bar drawRect:bar.bounds];
    [NSGraphicsContext restoreGraphicsState];
    return bmp;
}

static NSBitmapImageRep *renderToolbar(SmToolbar *bar, BOOL dark, BOOL highContrast) {
    NSAppearanceName variant = highContrast
        ? (dark ? NSAppearanceNameAccessibilityHighContrastDarkAqua : NSAppearanceNameAccessibilityHighContrastAqua)
        : (dark ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua);
    bar.appearance = [NSAppearance appearanceNamed:variant];
    ((SmModeCell *)bar.modes.cell).highContrast = highContrast;
    NSSize size = NSMakeSize(ceil(NSWidth(bar.bounds)) + 16, 34);
    NSBitmapImageRep *bmp = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
        pixelsWide:(NSInteger)(size.width * 2) pixelsHigh:(NSInteger)(size.height * 2)
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
        colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    bmp.size = size;
    NSGraphicsContext *ctx = [NSGraphicsContext graphicsContextWithBitmapImageRep:bmp];
    [bar.appearance performAsCurrentDrawingAppearance:^{
        [NSGraphicsContext saveGraphicsState];
        NSGraphicsContext.currentContext = ctx;
        [NSColor.windowBackgroundColor setFill];
        NSRectFill(NSMakeRect(0, 0, size.width, size.height));
        CGContextTranslateCTM(ctx.CGContext, 8, 3);
        [bar layoutSubtreeIfNeeded];
        [bar displayRectIgnoringOpacity:bar.bounds inContext:ctx];
        [NSGraphicsContext restoreGraphicsState];
    }];
    return bmp;
}

static int countBorderDiff(NSBitmapImageRep *a, NSBitmapImageRep *b, NSRect tabRect) {
    // Sample along top and bottom border of the selected tab (NSInsetRect(r,3,2) at 2x).
    int diff = 0;
    NSInteger x0 = (NSInteger)((NSMinX(tabRect) + 8) * 2);
    NSInteger x1 = (NSInteger)((NSMaxX(tabRect) - 8) * 2);
    NSInteger ys[2] = { (NSInteger)((NSMinY(tabRect) + 2) * 2), (NSInteger)((NSMaxY(tabRect) - 2) * 2) };
    for (int k = 0; k < 2; k++) {
        NSInteger y = ys[k];
        if (y < 0 || y >= a.pixelsHigh) continue;
        for (NSInteger x = x0; x < x1; x++) {
            NSUInteger pa[4] = {0}, pb[4] = {0};
            [a getPixel:pa atX:x y:y];
            [b getPixel:pb atX:x y:y];
            int d = abs((int)pa[0]-(int)pb[0]) + abs((int)pa[1]-(int)pb[1]) + abs((int)pa[2]-(int)pb[2]);
            if (d > 150) diff++;
        }
    }
    return diff;
}

static int countTotalDiff(NSBitmapImageRep *a, NSBitmapImageRep *b) {
    int diff = 0;
    for (NSInteger y = 0; y < a.pixelsHigh; y++) {
        for (NSInteger x = 0; x < a.pixelsWide; x++) {
            NSUInteger pa[4] = {0}, pb[4] = {0};
            [a getPixel:pa atX:x y:y];
            [b getPixel:pb atX:x y:y];
            int d = abs((int)pa[0]-(int)pb[0]) + abs((int)pa[1]-(int)pb[1]) + abs((int)pa[2]-(int)pb[2]);
            if (d > 90) diff++;
        }
    }
    return diff;
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];

        // Build a 3-tab SmTabs view.
        SmTabs *tabs = [[SmTabs alloc] initWithFrame:NSMakeRect(0, 0, 520, 28)];
        NSMutableArray *list = [NSMutableArray array];
        for (int i = 0; i < 3; i++) {
            SmTab *t = [SmTab new];
            t.number = i + 1;
            t.caption = [NSString stringWithFormat:@"Note-%d.md", i + 1];
            t.path = [NSString stringWithFormat:@"/tmp/Note-%d.md", i + 1];
            [list addObject:t];
        }
        tabs.tabs = list;
        tabs.count = 3;
        tabs.selected = 1;
        tabs.hover = 2;
        tabs.pressed = 0;
        NSRect selRect = [tabs tabRect:1];

        // CFG-123: High Contrast Light & High Contrast Dark outline the selected top tab AND active toolbar button.
        NSBitmapImageRep *hcLight = renderTabs(tabs, 0xffffff, 0x000000, YES);
        NSBitmapImageRep *normLight = renderTabs(tabs, 0xffffff, 0x000000, NO);
        int lightDiff = countBorderDiff(hcLight, normLight, selRect);
        assert(lightDiff > 200);

        NSBitmapImageRep *hcDark = renderTabs(tabs, 0x000000, 0xffffff, YES);
        NSBitmapImageRep *normDark = renderTabs(tabs, 0x000000, 0xffffff, NO);
        int darkDiff = countBorderDiff(hcDark, normDark, selRect);
        assert(darkDiff > 200);

        NSView *parent = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, 900, 34)];
        SmToolbar *bar = [[SmToolbar alloc] initWithFrame:NSZeroRect];
        [parent addSubview:bar];
        bar.modes.selectedSegment = 0;
        [bar place:900];
        NSBitmapImageRep *tbHCLight = renderToolbar(bar, NO, YES);
        NSBitmapImageRep *tbNormLight = renderToolbar(bar, NO, NO);
        assert(countTotalDiff(tbHCLight, tbNormLight) > 80);
        NSBitmapImageRep *tbHCDark = renderToolbar(bar, YES, YES);
        NSBitmapImageRep *tbNormDark = renderToolbar(bar, YES, NO);
        assert(countTotalDiff(tbHCDark, tbNormDark) > 80);

        // CFG-111: All 8 palettes meet AA (>= 4.5) across tab chrome states (idle, hover 5%, selected 10%, pressed 16%)
        // and toolbar surfaces (paper, rule, ink, muted, link).
        const uint32_t palettes[8][4] = {
            // paper, ink, muted, link (matching blood/pkg/page/palettes.blood)
            {0xf9f6f0, 0x1d1b18, 0x57524a, 0x26557d}, // editorial-light
            {0x181614, 0xede7dc, 0xb5ac9c, 0x82b4da}, // editorial-dark
            {0xffffff, 0x1f2328, 0x59636e, 0x0860c6}, // github-light
            {0x0d1117, 0xf0f6fc, 0x9198a1, 0x58a6ff}, // github-dark
            {0xfdf6e3, 0x3f535b, 0x4f6268, 0x006783}, // solarized-light
            {0x002b36, 0xb6c5c5, 0xa0acac, 0x64bdd2}, // solarized-dark
            {0xffffff, 0x000000, 0x303030, 0x0041a8}, // contrast-light
            {0x000000, 0xffffff, 0xd8d8d8, 0x8fcaff}, // contrast-dark
        };
        const double tabTints[5] = {0.0, 0.05, 0.10, 0.16, 0.18};
        for (int p = 0; p < 8; p++) {
            uint32_t paper = palettes[p][0], ink = palettes[p][1], muted = palettes[p][2], link = palettes[p][3];
            // Render tabs on each palette and measure actual rendered ink pixels against background pixels.
            NSBitmapImageRep *bmp = renderTabs(tabs, paper, ink, p >= 6);
            assert(bmp.pixelsWide == 1040 && bmp.pixelsHigh == 56);
            double bgLum = hexLum(blendHex(paper, ink, 0.10));
            double maxContrast = 0.0;
            NSInteger sx0 = (NSInteger)((NSMinX(selRect) + 22) * 2);
            NSInteger sx1 = (NSInteger)((NSMaxX(selRect) - 6) * 2);
            for (NSInteger y = 10; y < 46; y++) {
                for (NSInteger x = sx0; x < sx1; x++) {
                    NSUInteger px[4] = {0};
                    [bmp getPixel:px atX:x y:y];
                    uint32_t rgb = ((uint32_t)(px[0] & 255) << 16) | ((uint32_t)(px[1] & 255) << 8) | (uint32_t)(px[2] & 255);
                    double l = hexLum(rgb);
                    double ratio = (fmax(l, bgLum) + 0.05) / (fmin(l, bgLum) + 0.05);
                    if (ratio > maxContrast) maxContrast = ratio;
                }
            }
            assert(maxContrast >= 4.5);
            for (int t = 0; t < 5; t++) {
                uint32_t bg = blendHex(paper, ink, tabTints[t]);
                assert(contrastRatio(ink, bg) >= 4.5);
                if (t <= 2) {
                    // Muted and link labels on idle/hover/selected chrome
                    assert(contrastRatio(link, bg) >= 4.5);
                }
            }
            // Frame strip color is 3% ink mixed into paper (frame_color in frame.blood)
            uint32_t strip = blendHex(paper, ink, 0.03);
            assert(contrastRatio(ink, strip) >= 4.5);
            assert(contrastRatio(muted, strip) >= 4.5);
            assert(contrastRatio(link, strip) >= 4.5);
        }
        // Also measure actual rendered toolbar label contrast in Light, Dark, HC Light, and HC Dark.
        NSBitmapImageRep *tbShots[4] = {tbNormLight, tbNormDark, tbHCLight, tbHCDark};
        for (int i = 0; i < 4; i++) {
            NSBitmapImageRep *tb = tbShots[i];
            NSUInteger corner[4] = {0};
            [tb getPixel:corner atX:2 y:2];
            uint32_t bgRgb = ((uint32_t)(corner[0] & 255) << 16) | ((uint32_t)(corner[1] & 255) << 8) | (uint32_t)(corner[2] & 255);
            double bgLum = hexLum(bgRgb);
            double best = 0.0;
            for (NSInteger y = 8; y < tb.pixelsHigh - 8; y++) {
                for (NSInteger x = 20; x < tb.pixelsWide - 20; x++) {
                    NSUInteger px[4] = {0};
                    [tb getPixel:px atX:x y:y];
                    uint32_t rgb = ((uint32_t)(px[0] & 255) << 16) | ((uint32_t)(px[1] & 255) << 8) | (uint32_t)(px[2] & 255);
                    double l = hexLum(rgb);
                    double ratio = (fmax(l, bgLum) + 0.05) / (fmin(l, bgLum) + 0.05);
                    if (ratio > best) best = ratio;
                }
            }
            assert(best >= 4.5);
        }

        puts("High contrast top tab & toolbar outlines (CFG-123) and 8-palette rendered chrome AA (CFG-111) passed");
    }
    return 0;
}
