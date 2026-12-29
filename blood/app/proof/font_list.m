// Zero-window CoreText/Foundation proof for CFG-131:
// Locale ordering, symbol/emoji/braille exclusion, 16 MiB cutoff, and 15-second timeout constant.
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
static void add(uint32_t k, int32_t t, uint64_t v, NSString *s) { (void)k;(void)t;(void)v;(void)s; }
static NSString *text_of(const uint8_t *b, size_t n) { return b && n ? [[NSString alloc] initWithBytes:b length:n encoding:NSUTF8StringEncoding] ?: @"" : @""; }
static NSColor *tabColor(uint32_t rgb) { (void)rgb; return NSColor.blackColor; }
static uint32_t sm_dark(void) { return 0; }
static uint32_t sm_reduce_motion(void) { return 1; }
static NSWindow *current(void) { return nil; }
static NSModalResponse showSheet(NSAlert *a, NSWindow *w, id b) { (void)a;(void)w;(void)b; return 0; }
static BOOL nearbyRoot(NSString *r, NSString *h) { (void)r;(void)h; return YES; }

#include "../native/settings.inc"

int main(void) {
    @autoreleasepool {
        assert(FONT_TIMEOUT_SEC == 15);
        assert(FONT_BYTE_LIMIT == 16 * 1024 * 1024);

        // Locale ordering + exclusion of symbol, emoji, braille, dingbat and hidden dot-prefixed families.
        NSArray<NSString *> *sample = @[
            @"Zebra Sans", @"Apple Color Emoji", @"Symbol", @"Webdings", @"Apple Braille",
            @".SF NS", @"Zapf Dingbats", @"alpha 10", @"alpha 2", @"Charter", @"Ärger Serif"
        ];
        NSArray<NSString *> *filtered = filterFonts(sample, FONT_BYTE_LIMIT);
        NSArray<NSString *> *expected = [@[@"alpha 2", @"alpha 10", @"Ärger Serif", @"Charter", @"Zebra Sans"]
            sortedArrayUsingSelector:@selector(localizedStandardCompare:)];
        assert([filtered isEqualToArray:expected]);

        // 16 MiB byte limit cutoff: exceeding byteLimit discards the list so system choices survive.
        assert(filterFonts(@[@"Charter", @"Georgia"], 10).count == 0);
        assert(filterFonts(@[@"Charter", @"Georgia"], 100).count == 2);

        // Real system fonts stay well under 16 MiB and include standard text fonts.
        NSArray *sysAll = CFBridgingRelease(CTFontManagerCopyAvailableFontFamilyNames());
        NSArray<NSString *> *sysFiltered = filterFonts(sysAll, FONT_BYTE_LIMIT);
        assert(sysFiltered.count > 10);
        assert(![sysFiltered containsObject:@"Apple Color Emoji"]);
        assert(![sysFiltered containsObject:@"Symbol"]);
        for (NSUInteger i = 1; i < sysFiltered.count; i++) {
            assert([sysFiltered[i - 1] localizedStandardCompare:sysFiltered[i]] != NSOrderedDescending);
        }
        puts("Font locale ordering, exclusions, 16 MiB limit and 15s timeout constant passed (CFG-131)");

        // CFG-133: Verify stepper increments (1 for sizes/widths/outline depth; 5 hundredths = 0.05 for line heights).
        for (NSNumber *k in @[@4, @12, @22, @24, @25, @27, @28]) {
            assert(stepperIncrement(k.integerValue) == 1.0);
        }
        for (NSNumber *k in @[@11, @23, @26]) {
            assert(stepperIncrement(k.integerValue) == 5.0);
            assert(stepperMax(k.integerValue) == 150.0);
        }
        assert(stepperMax(28) == 5.0);
        puts("Stepper increments (1 for sizes/widths/depth, 0.05 for line heights) passed (CFG-133)");
    }
    return 0;
}
