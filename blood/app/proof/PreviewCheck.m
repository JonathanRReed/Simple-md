// Headless unit, pixel, performance, equivalence, no-vanished-text, and TSan proof
// for the Objective-C BloodPreview extension. Never opens a window or registers an extension.
#import <AppKit/AppKit.h>
#import <ImageIO/ImageIO.h>
#import "../native/preview/BloodPreview.h"
#import "../native/preview/PreviewColors.h"
#import "../native/preview/PreviewMarkdown.h"
#import "../native/preview/PreviewPictures.h"
#import "../native/preview/PreviewSource.h"
#include <math.h>
#include <stdint.h>
#include <sys/stat.h>

static void die(NSString *msg) {
    fprintf(stderr, "FAIL: %s\n", msg.UTF8String);
    exit(1);
}

#define CHECK(cond, fmt, ...) do { \
    if (!(cond)) die([NSString stringWithFormat:(fmt), ##__VA_ARGS__]); \
} while (0)

// Deterministic PRNG for reproducible 500-note fuzzing & cut checks.
static uint64_t gRng = 0x51a9c3d7e4b2f081ULL;
static uint32_t nextRand(uint32_t bound) {
    uint64_t x = gRng;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    gRng = x;
    return bound ? (uint32_t)((x * 2685821657736338717ULL) % bound) : 0;
}

static void writeCGImage(CGImageRef img, NSURL *url, CFStringRef uti) {
    CGImageDestinationRef dst = CGImageDestinationCreateWithURL((__bridge CFURLRef)url, uti, 1, NULL);
    CHECK(dst != NULL, @"CGImageDestinationCreateWithURL failed for %@", uti);
    CGImageDestinationAddImage(dst, img, NULL);
    CHECK(CGImageDestinationFinalize(dst), @"CGImageDestinationFinalize failed for %@", uti);
    CFRelease(dst);
}

static void createImageFixtures(NSURL *folder) {
    size_t w = 360, h = 72;
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef ctx = CGBitmapContextCreate(NULL, w, h, 8, w * 4, cs,
                                             (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    CHECK(ctx != NULL, @"CGBitmapContextCreate swatches");
    const uint32_t cols[3] = { 0x72a4ce, 0x9abc95, 0xe1b470 };
    for (int i = 0; i < 3; i++) {
        CGContextSetRGBFillColor(ctx, ((cols[i] >> 16) & 255) / 255.0,
                                 ((cols[i] >> 8) & 255) / 255.0,
                                 (cols[i] & 255) / 255.0, 1.0);
        CGContextFillRect(ctx, CGRectMake(i * 120, 0, 120, 72));
    }
    CGImageRef sw = CGBitmapContextCreateImage(ctx);
    CGContextRelease(ctx);
    writeCGImage(sw, [folder URLByAppendingPathComponent:@"png"], CFSTR("public.png"));
    writeCGImage(sw, [folder URLByAppendingPathComponent:@"jpeg"], CFSTR("public.jpeg"));
    writeCGImage(sw, [folder URLByAppendingPathComponent:@"gif"], CFSTR("com.compuserve.gif"));
    CGImageRelease(sw);

    static const uint8_t webp1x1[] = {
        'R','I','F','F', 0x1A,0x00,0x00,0x00, 'W','E','B','P',
        'V','P','8','L', 0x0D,0x00,0x00,0x00, 0x2F,0x00,0x00,0x00,
        0x10,0x07,0x10,0x11, 0x11,0x88,0x88,0xFE, 0x07,0x00
    };
    CHECK([[NSData dataWithBytes:webp1x1 length:sizeof(webp1x1)]
           writeToURL:[folder URLByAppendingPathComponent:@"webp"] atomically:YES], @"write webp");

    CGColorSpaceRef gray = CGColorSpaceCreateDeviceGray();
    CGContextRef lctx = CGBitmapContextCreate(NULL, 4096, 4096, 8, 4096, gray,
                                              (CGBitmapInfo)kCGImageAlphaNone);
    CHECK(lctx != NULL, @"CGBitmapContextCreate large");
    CGImageRef lg = CGBitmapContextCreateImage(lctx);
    CGContextRelease(lctx);
    CGColorSpaceRelease(gray);
    writeCGImage(lg, [folder URLByAppendingPathComponent:@"large"], CFSTR("public.png"));
    CGImageRelease(lg);
    CGColorSpaceRelease(cs);
}

static double luminance(uint32_t hex) {
    double c[3] = {
        ((hex >> 16) & 255) / 255.0,
        ((hex >> 8) & 255) / 255.0,
        (hex & 255) / 255.0,
    };
    for (int i = 0; i < 3; i++) {
        c[i] = c[i] <= 0.04045 ? c[i] / 12.92 : pow((c[i] + 0.055) / 1.055, 2.4);
    }
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}

static double contrastRatio(uint32_t a, uint32_t b) {
    double l1 = luminance(a), l2 = luminance(b);
    return (fmax(l1, l2) + 0.05) / (fmin(l1, l2) + 0.05);
}

static void saveBitmap(NSBitmapImageRep *rep, NSString *path) {
    NSData *png = [rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    CHECK(png && [png writeToFile:path atomically:YES], @"could not write %@", path);
}

// Exact attribute-for-attribute equality (comparing NSTextTableBlock & NSTextAttachment by value).
static BOOL paraStylesEqual(NSParagraphStyle *a, NSParagraphStyle *b) {
    if (a == b) return YES;
    if (!a || !b) return NO;
    if (a.alignment != b.alignment ||
        fabs(a.paragraphSpacing - b.paragraphSpacing) > 0.01 ||
        fabs(a.paragraphSpacingBefore - b.paragraphSpacingBefore) > 0.01 ||
        fabs(a.lineHeightMultiple - b.lineHeightMultiple) > 0.01 ||
        fabs(a.headIndent - b.headIndent) > 0.01 ||
        fabs(a.firstLineHeadIndent - b.firstLineHeadIndent) > 0.01) {
        return NO;
    }
    NSArray<NSTextBlock *> *ta = a.textBlocks ?: @[];
    NSArray<NSTextBlock *> *tb = b.textBlocks ?: @[];
    if (ta.count != tb.count) return NO;
    for (NSUInteger i = 0; i < ta.count; i++) {
        NSTextBlock *ba = ta[i], *bb = tb[i];
        if ([ba class] != [bb class]) return NO;
        if ([ba isKindOfClass:NSTextTableBlock.class]) {
            NSTextTableBlock *tba = (NSTextTableBlock *)ba, *tbb = (NSTextTableBlock *)bb;
            if (tba.startingRow != tbb.startingRow || tba.rowSpan != tbb.rowSpan ||
                tba.startingColumn != tbb.startingColumn || tba.columnSpan != tbb.columnSpan ||
                tba.table.numberOfColumns != tbb.table.numberOfColumns) {
                return NO;
            }
            if (tba.backgroundColor != tbb.backgroundColor &&
                ![tba.backgroundColor isEqual:tbb.backgroundColor]) {
                return NO;
            }
        }
    }
    return YES;
}

static BOOL attrValuesEqual(id a, id b) {
    if (a == b) return YES;
    if (!a || !b) return NO;
    if ([a isKindOfClass:NSParagraphStyle.class] && [b isKindOfClass:NSParagraphStyle.class]) {
        return paraStylesEqual(a, b);
    }
    if ([a isKindOfClass:NSTextAttachment.class] && [b isKindOfClass:NSTextAttachment.class]) {
        NSTextAttachment *aa = a, *ab = b;
        return NSEqualRects(aa.bounds, ab.bounds) && NSEqualSizes(aa.image.size, ab.image.size);
    }
    return [a isEqual:b];
}

static void assertAttributedStringsEqual(NSAttributedString *a, NSAttributedString *b, NSString *context) {
    CHECK([a.string isEqualToString:b.string], @"String mismatch in %@ (len %lu vs %lu)",
          context, (unsigned long)a.length, (unsigned long)b.length);
    NSUInteger len = a.length;
    NSUInteger idx = 0;
    while (idx < len) {
        NSRange ra, rb;
        NSDictionary *da = [a attributesAtIndex:idx effectiveRange:&ra];
        NSDictionary *db = [b attributesAtIndex:idx effectiveRange:&rb];
        CHECK(da.count == db.count, @"Attr count mismatch at %lu in %@ (%lu vs %lu)",
              (unsigned long)idx, context, (unsigned long)da.count, (unsigned long)db.count);
        for (NSAttributedStringKey k in da) {
            CHECK(attrValuesEqual(da[k], db[k]), @"Attr %@ mismatch at %lu in %@", k, (unsigned long)idx, context);
        }
        NSUInteger step = MIN(NSMaxRange(ra), NSMaxRange(rb));
        idx = (step > idx) ? step : (idx + 1);
    }
}

// MARK: - 1. Linear Inline Parsing Check (256 KB lines < 100 ms, ~2x scaling)

static NSString *repeatPatternToBytes(NSString *pat, NSUInteger targetBytes) {
    NSMutableString *s = [NSMutableString stringWithCapacity:targetBytes + 16];
    while (s.length < targetBytes) [s appendString:pat];
    return [s substringToIndex:targetBytes];
}

static double timePrepareFile(BloodPreview *vc, NSURL *url) {
    double t0 = SMPreviewNowMs();
    __block BOOL done = NO;
    __block NSError *err = nil;
    [vc preparePreviewOfFileAtURL:url completionHandler:^(NSError *e) { err = e; done = YES; }];
    double dt = SMPreviewNowMs() - t0;
    CHECK(done && !err, @"preparePreview failed on %@: %@", url.lastPathComponent, err);
    return dt;
}

static void testLinearInlinePerformance(NSURL *folder) {
    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    // Warm up style cache once before timing linear scaling.
    NSURL *warmURL = [folder URLByAppendingPathComponent:@"warm.md"];
    CHECK([@"# Warm\n\nBody.\n" writeToURL:warmURL atomically:YES encoding:NSUTF8StringEncoding error:nil], @"write warm");
    timePrepareFile(vc, warmURL);

    // Every single pathological delimiter on a 256 KB single line + mixed line must prepare in < 100 ms.
    // The best of three runs counts, since other programs can only make a run slower.
    NSArray<NSArray<NSString *> *> *cases = @[
        @[@"star", @"*a ", @"md"],
        @[@"under", @"_a ", @"md"],
        @[@"tilde", @"~a ", @"md"],
        @[@"tilde2", @"~~a ", @"md"],
        @[@"bracket", @"[a ", @"md"],
        @[@"angle", @"<a ", @"md"],
        @[@"brace", @"{a ", @"mdx"],
        @[@"tick", @"`a ", @"md"],
        @[@"mix", @"*a _b ~~c [d <e {f `g ", @"mdx"],
    ];

    double worst256 = 0.0;
    for (NSArray<NSString *> *spec in cases) {
        NSString *name = spec[0], *pat = spec[1], *ext = spec[2];
        NSURL *url = [folder URLByAppendingPathComponent:[NSString stringWithFormat:@"lin_%@.%@", name, ext]];
        NSString *line256 = repeatPatternToBytes(pat, 256 * 1024);
        CHECK([line256 writeToURL:url atomically:YES encoding:NSUTF8StringEncoding error:nil], @"write 256K %@", name);
        double ms = timePrepareFile(vc, url);
        for (int rep = 1; rep < 3; rep++) ms = fmin(ms, timePrepareFile(vc, url));
        if (ms > worst256) worst256 = ms;
        printf("  256KB %-8s: %.1f ms\n", name.UTF8String, ms);
        CHECK(ms < 100.0, @"256 KB line of %@ took %.1f ms (limit 100 ms)", name, ms);
    }

    // Verify ~2x linear scaling (128 KB -> 256 KB) for every delimiter and the mix.
    // Measure pure parser time (independent of NSTextView wrapping) to confirm O(N) scaling.
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:NO];
    for (NSArray<NSString *> *spec in cases) {
        NSString *pat = spec[1];
        NSString *s64 = repeatPatternToBytes(pat, 64 * 1024);
        NSString *s128 = repeatPatternToBytes(pat, 128 * 1024);
        NSString *s256 = repeatPatternToBytes(pat, 256 * 1024);
        double t64 = INFINITY, t128 = INFINITY, t256 = INFINITY;
        for (int rep = 0; rep < 3; rep++) {
            double a0 = SMPreviewNowMs();
            SMMarkdownParser *p64 = [[SMMarkdownParser alloc] initWithBody:s64 isMDX:YES truncated:NO contentWidth:620 styles:styles pictures:nil];
            [p64 parseNextWithCharBudget:NSUIntegerMax deadlineMs:a0 + 1000 timedOut:nil];
            t64 = fmin(t64, SMPreviewNowMs() - a0);

            double b0 = SMPreviewNowMs();
            SMMarkdownParser *p128 = [[SMMarkdownParser alloc] initWithBody:s128 isMDX:YES truncated:NO contentWidth:620 styles:styles pictures:nil];
            [p128 parseNextWithCharBudget:NSUIntegerMax deadlineMs:b0 + 1000 timedOut:nil];
            t128 = fmin(t128, SMPreviewNowMs() - b0);

            double c0 = SMPreviewNowMs();
            SMMarkdownParser *p256 = [[SMMarkdownParser alloc] initWithBody:s256 isMDX:YES truncated:NO contentWidth:620 styles:styles pictures:nil];
            [p256 parseNextWithCharBudget:NSUIntegerMax deadlineMs:c0 + 1000 timedOut:nil];
            t256 = fmin(t256, SMPreviewNowMs() - c0);
        }
        double ratio = t256 / fmax(t128, 0.5);
        CHECK(t256 < 60.0 && ratio < 2.8,
              @"Non-linear scaling for '%@': 64K=%.1fms 128K=%.1fms 256K=%.1fms ratio=%.2fx",
              pat, t64, t128, t256, ratio);
    }

    printf("Linear 256 KB lines passed (worst 256 KB prepare: %.1f ms, < 100 ms limit)\n", worst256);
}

// MARK: - 3 & 4. 500 Generated Notes: Two-Step == One-Step & Zero Vanished Text

typedef struct {
    __unsafe_unretained NSString *body;
    BOOL isMDX;
    __unsafe_unretained NSArray<NSString *> *mustContainWords;
    __unsafe_unretained NSArray<NSString *> *mustHideWords;
} SMGeneratedNote;

static void generateNote(int seedIdx, NSString **bodyOut, BOOL *isMDXOut,
                         NSArray<NSString *> **visibleWordsOut, NSArray<NSString *> **hiddenWordsOut) {
    BOOL isMDX = (seedIdx % 3 == 0);
    NSMutableString *doc = [NSMutableString new];
    NSMutableArray<NSString *> *visible = [NSMutableArray new];
    NSMutableArray<NSString *> *hidden = [NSMutableArray new];

    int blocks = 8 + (int)nextRand(14);
    for (int b = 0; b < blocks; b++) {
        NSString *tok = [NSString stringWithFormat:@"W%dB%d", seedIdx, b];
        uint32_t kind = nextRand(12);
        if (kind == 0) {
            int lvl = 1 + (int)nextRand(6);
            NSString *hashes = [@"######" substringToIndex:(NSUInteger)lvl];
            [doc appendFormat:@"%@ Heading %@ **bold** `code`\n\n", hashes, tok];
            [visible addObject:tok];
        } else if (kind == 1) {
            // Multi-line code block containing fake `# headings`, `| tables |`, and `<script>`!
            NSString *fence = (nextRand(2) == 0) ? @"```" : @"~~~";
            [doc appendFormat:@"%@python\n# comment %@ inside code\n| not | a | table |\ndef f_%@(x):\n    return x + 1\n%@\n\n",
             fence, tok, tok, fence];
            [visible addObject:tok];
        } else if (kind == 2) {
            // GFM table with 3..15 columns
            int cols = 3 + (int)nextRand(13);
            NSMutableArray<NSString *> *h = [NSMutableArray new], *d = [NSMutableArray new], *r = [NSMutableArray new];
            for (int c = 0; c < cols; c++) {
                NSString *ct = [NSString stringWithFormat:@"%@C%d", tok, c];
                [h addObject:[NSString stringWithFormat:@"H%d", c]];
                [d addObject:(c % 3 == 0) ? @"---" : (c % 3 == 1 ? @":---:" : @"---:")];
                [r addObject:ct];
                [visible addObject:ct];
            }
            [doc appendFormat:@"| %@ |\n| %@ |\n| %@ |\n\n",
             [h componentsJoinedByString:@" | "],
             [d componentsJoinedByString:@" | "],
             [r componentsJoinedByString:@" | "]];
        } else if (kind == 3) {
            // Blockquote / alert
            [doc appendFormat:@"> Quote %@ with *italic* text\n> second line %@B\n\n", tok, tok];
            [visible addObject:tok];
        } else if (kind == 4) {
            // Lists including tab-indented & tick boxes
            [doc appendFormat:@"- [x] Done %@\n\t- Tabbed %@T\n\t- [ ] Open %@O\n1. First %@N\n\n", tok, tok, tok, tok];
            [visible addObject:tok];
            [visible addObject:[tok stringByAppendingString:@"T"]];
            [visible addObject:[tok stringByAppendingString:@"O"]];
        } else if (kind == 5) {
            // Self-closing <script /> + <scripture> + closed <script>...</script>
            NSString *sec = [NSString stringWithFormat:@"SEC%dB%d", seedIdx, b];
            [doc appendFormat:@"<script src=\"app.js\" />\n\nRead <scripture>%@</scripture> and <script>%@</script> after %@A.\n\n",
             tok, sec, tok];
            [visible addObject:tok];
            [visible addObject:[tok stringByAppendingString:@"A"]];
            [hidden addObject:sec];
        } else if (kind == 6) {
            // Closed comment + closed style + visible text
            NSString *hc = [NSString stringWithFormat:@"CMT%dB%d", seedIdx, b];
            NSString *hs = [NSString stringWithFormat:@"STY%dB%d", seedIdx, b];
            [doc appendFormat:@"<!-- %@ -->\n<style>.x { content: '%@'; }</style>\nVisible %@ after hidden.\n\n",
             hc, hs, tok];
            [visible addObject:tok];
            [hidden addObject:hc];
            [hidden addObject:hs];
        } else if (kind == 7 && isMDX) {
            // Empty <Callout></Callout> + filled <Callout> + self-closing <Weather />
            [doc appendFormat:@"<Callout></Callout>\n\n<Callout type=\"tip\">Inside %@</Callout>\n\n<Weather city=\"Oslo\" />\n\nAfter %@M.\n\n",
             tok, tok];
            [visible addObject:tok];
            [visible addObject:[tok stringByAppendingString:@"M"]];
        } else if (kind == 8) {
            // Setext heading + horizontal rule
            [doc appendFormat:@"Setext %@\n---\n\n***\n\n", tok];
            [visible addObject:tok];
        } else if (kind == 9) {
            // Paragraph with links, unmatched delimiters, entities
            [doc appendFormat:@"See [link %@](https://example.invalid) with *unmatched and %@ &amp; safe.\n\n", tok, tok];
            [visible addObject:tok];
        } else if (kind == 10) {
            // Remote image + paragraph (tok is visible prose, not image alt attribute)
            [doc appendFormat:@"![Remote pic](https://example.invalid/pic.png)\n\nCaption %@.\n\n", tok];
            [visible addObject:tok];
        } else {
            // Long paragraph to cross the 4 KiB Phase 1 boundary cleanly
            [doc appendFormat:@"Paragraph %@ ", tok];
            for (int w = 0; w < 45; w++) [doc appendString:@"harbour lantern timber pier "];
            [doc appendFormat:@"end_%@.\n\n", tok];
            [visible addObject:tok];
            [visible addObject:[NSString stringWithFormat:@"end_%@", tok]];
        }
    }

    *bodyOut = doc;
    *isMDXOut = isMDX;
    *visibleWordsOut = visible;
    *hiddenWordsOut = hidden;
}

static void checkTwoStepMatchesOneStep(NSString *body, BOOL isMDX, BOOL truncated,
                                       NSUInteger budget, SMPreviewStyleCache *styles, NSString *label) {
    double dl = SMPreviewNowMs() + 5000.0;
    SMMarkdownParser *one = [[SMMarkdownParser alloc] initWithBody:body isMDX:isMDX truncated:truncated
                                                      contentWidth:620.0 styles:styles pictures:nil];
    NSAttributedString *full = [one parseNextWithCharBudget:NSUIntegerMax deadlineMs:dl timedOut:nil];
    CHECK(one.isFinished, @"one-step did not finish: %@", label);

    SMMarkdownParser *two = [[SMMarkdownParser alloc] initWithBody:body isMDX:isMDX truncated:truncated
                                                      contentWidth:620.0 styles:styles pictures:nil];
    NSMutableAttributedString *joined = [NSMutableAttributedString new];
    [joined appendAttributedString:[two parseNextWithCharBudget:budget deadlineMs:dl timedOut:nil]];
    if (!two.isFinished) {
        [joined appendAttributedString:[two parseNextWithCharBudget:NSUIntegerMax deadlineMs:dl timedOut:nil]];
    }
    CHECK(two.isFinished, @"two-step did not finish: %@", label);
    assertAttributedStringsEqual(joined, full, label);
}

static void testTwoStepAndNoVanishedText(NSURL *repoRoot) {
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:NO];

    // A. Explicit vanished-text regressions (all failed on 37323318).
    {
        NSString *s1 = @"<script src=\"app.js\" />\n\nAfter self-closing script.\n";
        SMMarkdownParser *p1 = [[SMMarkdownParser alloc] initWithBody:s1 isMDX:NO truncated:NO contentWidth:620 styles:styles pictures:nil];
        NSString *out1 = [p1 parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 500 timedOut:nil].string;
        CHECK([out1 containsString:@"After self-closing script."], @"self-closing <script /> swallowed text: %@", out1);

        NSString *s2 = @"Read <scripture>sacred words</scripture> here.\n";
        SMMarkdownParser *p2 = [[SMMarkdownParser alloc] initWithBody:s2 isMDX:NO truncated:NO contentWidth:620 styles:styles pictures:nil];
        NSString *out2 = [p2 parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 500 timedOut:nil].string;
        CHECK([out2 containsString:@"Read sacred words here."], @"<scripture> swallowed paragraph: %@", out2);

        NSString *s3 = @"<Callout></Callout>\n\n# Following Section\n\nStill visible.\n";
        SMMarkdownParser *p3 = [[SMMarkdownParser alloc] initWithBody:s3 isMDX:YES truncated:NO contentWidth:620 styles:styles pictures:nil];
        NSString *out3 = [p3 parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 500 timedOut:nil].string;
        CHECK([out3 containsString:@"Following Section"] && [out3 containsString:@"Still visible."],
              @"empty <Callout></Callout> swallowed sections: %@", out3);

        // Unclosed tags must NOT swallow following content.
        for (NSString *unclosed in @[
            @"<script>never closed\n\nSurvivorOne.\n",
            @"<style>never closed\n\nSurvivorOne.\n",
            @"<!-- never closed\n\nSurvivorOne.\n",
            @"<Callout>never closed\n\nSurvivorOne.\n",
        ]) {
            SMMarkdownParser *pu = [[SMMarkdownParser alloc] initWithBody:unclosed isMDX:YES truncated:NO contentWidth:620 styles:styles pictures:nil];
            NSString *ou = [pu parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 500 timedOut:nil].string;
            CHECK([ou containsString:@"SurvivorOne."], @"unclosed tag swallowed text: %@ -> %@", unclosed, ou);
        }
    }

    // B. 500 generated notes: exact two-step == one-step + every visible word present + random cuts!
    for (int idx = 0; idx < 500; idx++) {
        NSString *body = nil;
        BOOL isMDX = NO;
        NSArray<NSString *> *visible = nil, *hidden = nil;
        generateNote(idx, &body, &isMDX, &visible, &hidden);

        // Check two-step == one-step at both a tight 512-char cut and the real 4096-char budget.
        NSUInteger budget = (idx % 2 == 0) ? 512 : SMPreviewInitialCharBudget;
        checkTwoStepMatchesOneStep(body, isMDX, (idx % 5 == 0), budget, styles,
                                   [NSString stringWithFormat:@"gen-%d", idx]);

        // Check every visible word is present and closed script/style/comments are hidden.
        SMMarkdownParser *p = [[SMMarkdownParser alloc] initWithBody:body isMDX:isMDX truncated:NO
                                                        contentWidth:620.0 styles:styles pictures:nil];
        NSString *rendered = [p parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 2000 timedOut:nil].string;
        for (NSString *w in visible) {
            CHECK([rendered containsString:w], @"Vanished visible word %@ in gen-%d", w, idx);
        }
        for (NSString *h in hidden) {
            CHECK(![rendered containsString:h], @"Hidden script/style/comment %@ leaked in gen-%d", h, idx);
        }

        // Random prefix cut (often cuts mid-<script>, mid-<Callout>, mid-<!--, mid-code, mid-table):
        // every visible word placed well before the cut MUST still survive!
        if (body.length > 120) {
            NSUInteger cutAt = 40 + nextRand((uint32_t)(body.length - 60));
            NSString *cut = [body substringToIndex:cutAt];
            SMMarkdownParser *pc = [[SMMarkdownParser alloc] initWithBody:cut isMDX:isMDX truncated:YES
                                                             contentWidth:620.0 styles:styles pictures:nil];
            NSString *cutRendered = [pc parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 2000 timedOut:nil].string;
            for (NSString *w in visible) {
                NSRange wr = [cut rangeOfString:w];
                // Ensure the word lies cleanly before the cut (at least 16 chars before cut so not mid-tag/line end).
                if (wr.location != NSNotFound && NSMaxRange(wr) + 16 < cut.length) {
                    if (![cutRendered containsString:w]) {
                        NSUInteger s0 = wr.location > 80 ? wr.location - 80 : 0;
                        NSString *ctx = [cut substringWithRange:NSMakeRange(s0, cut.length - s0)];
                        die([NSString stringWithFormat:@"Vanished word %@ after random cut at %lu in gen-%d\n---CUT TAIL---\n%@\n---RENDERED TAIL---\n%@",
                             w, (unsigned long)cutAt, idx, ctx, cutRendered.length > 300 ? [cutRendered substringFromIndex:cutRendered.length - 300] : cutRendered]);
                    }
                }
            }
            // Also verify two-step == one-step on the cut note!
            if (idx < 100) {
                checkTwoStepMatchesOneStep(cut, isMDX, YES, 512, styles,
                                           [NSString stringWithFormat:@"gen-cut-%d", idx]);
            }
        }
    }

    // C. Every .md and .mdx note in the repository's test folders.
    NSArray<NSString *> *dirs = @[
        @"blood/app/proof",
        @"blood/pkg/markdown/examples",
        @"blood/pkg/page/proof",
    ];
    NSInteger repoFilesChecked = 0;
    NSFileManager *fm = NSFileManager.defaultManager;
    for (NSString *rel in dirs) {
        NSURL *dirURL = [repoRoot URLByAppendingPathComponent:rel];
        NSDirectoryEnumerator *en = [fm enumeratorAtURL:dirURL
                             includingPropertiesForKeys:@[NSURLIsRegularFileKey]
                                                options:NSDirectoryEnumerationSkipsHiddenFiles
                                           errorHandler:nil];
        for (NSURL *u in en) {
            NSString *ext = u.pathExtension.lowercaseString;
            if (![ext isEqualToString:@"md"] && ![ext isEqualToString:@"mdx"]) continue;
            SMPreviewSource *src = [SMPreviewSource readURL:u limit:SMPreviewByteLimit error:nil];
            if (!src || src.invalidUtf8) continue;
            BOOL isMDX = [ext isEqualToString:@"mdx"];
            NSString *body = [src bodyForMDX:isMDX];
            checkTwoStepMatchesOneStep(body, isMDX, src.truncated, 512, styles, u.lastPathComponent);
            repoFilesChecked++;
        }
    }
    CHECK(repoFilesChecked >= 3, @"Expected repo test notes, found %ld", (long)repoFilesChecked);
    printf("Two-step == one-step (500 generated + 100 cuts + %ld repo notes) and zero vanished text passed\n",
           (long)repoFilesChecked);
}

// MARK: - 5. Small Fixes: Wide Tables (13+ cols), Tab-Indented Lists, Failed-Read Token Bump

static void testSmallFixes(NSURL *folder) {
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:NO];

    // 5a. 16-column and 20-column tables preserve every single column.
    for (NSNumber *colCount in @[@16, @20]) {
        int cols = colCount.intValue;
        NSMutableArray *h = [NSMutableArray new], *d = [NSMutableArray new], *r = [NSMutableArray new];
        for (int c = 1; c <= cols; c++) {
            [h addObject:[NSString stringWithFormat:@"Col%d", c]];
            [d addObject:@"---"];
            [r addObject:[NSString stringWithFormat:@"Val%d", c]];
        }
        NSString *md = [NSString stringWithFormat:@"| %@ |\n| %@ |\n| %@ |\n",
                        [h componentsJoinedByString:@" | "],
                        [d componentsJoinedByString:@" | "],
                        [r componentsJoinedByString:@" | "]];
        SMMarkdownParser *p = [[SMMarkdownParser alloc] initWithBody:md isMDX:NO truncated:NO contentWidth:620 styles:styles pictures:nil];
        NSAttributedString *attr = [p parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 500 timedOut:nil];
        for (int c = 1; c <= cols; c++) {
            NSString *ch = [NSString stringWithFormat:@"Col%d", c];
            NSString *cv = [NSString stringWithFormat:@"Val%d", c];
            CHECK([attr.string containsString:ch], @"Missing header Col%d", c);
            CHECK([attr.string containsString:cv], @"Missing cell Val%d", c);
        }
        __block NSUInteger tableCols = 0;
        [attr enumerateAttribute:NSParagraphStyleAttributeName inRange:NSMakeRange(0, attr.length) options:0
                      usingBlock:^(NSParagraphStyle *ps, NSRange range, BOOL *stop) {
            for (NSTextBlock *tb in ps.textBlocks) {
                if ([tb isKindOfClass:NSTextTableBlock.class]) {
                    tableCols = ((NSTextTableBlock *)tb).table.numberOfColumns;
                    *stop = YES;
                }
            }
        }];
        CHECK(tableCols == (NSUInteger)cols, @"Expected %d table columns, got %lu", cols, (unsigned long)tableCols);
    }

    // 5b. Tab-indented list items remain real lists (not plain text).
    NSString *tabList = @"\t- Tabbed bullet\n\t\t1. Tabbed ordered\n\t- [x] Tabbed task\n";
    SMMarkdownParser *tp = [[SMMarkdownParser alloc] initWithBody:tabList isMDX:NO truncated:NO contentWidth:620 styles:styles pictures:nil];
    NSAttributedString *tattr = [tp parseNextWithCharBudget:NSUIntegerMax deadlineMs:SMPreviewNowMs() + 500 timedOut:nil];
    CHECK([tattr.string containsString:@"•  Tabbed bullet"], @"Tab-indented bullet lost marker: %@", tattr.string);
    CHECK([tattr.string containsString:@"1.  Tabbed ordered"], @"Tab-indented ordered lost marker: %@", tattr.string);
    CHECK([tattr.string containsString:@"Tabbed task"], @"Tab-indented task lost text: %@", tattr.string);
    __block BOOL sawTaskAttachment = NO;
    [tattr enumerateAttribute:NSAttachmentAttributeName inRange:NSMakeRange(0, tattr.length) options:0
                   usingBlock:^(id v, NSRange r, BOOL *stop) { if (v) sawTaskAttachment = YES; }];
    CHECK(sawTaskAttachment, @"Tab-indented task list missing checkbox attachment");

    // 5c. Failed read bumps requestToken so a late Phase 2 cannot land after a failed read.
    NSURL *bigURL = [folder URLByAppendingPathComponent:@"stale_source.md"];
    NSMutableString *big = [NSMutableString stringWithCapacity:80000];
    [big appendString:@"# First File\n\n"];
    for (int i = 0; i < 600; i++) [big appendFormat:@"## Section %d\n\nLateTailMarker_%d beside the pier.\n\n", i, i];
    CHECK([big writeToURL:bigURL atomically:YES encoding:NSUTF8StringEncoding error:nil], @"write big");

    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    __block BOOL ok1 = NO;
    [vc preparePreviewOfFileAtURL:bigURL completionHandler:^(NSError *e) { ok1 = (e == nil); }];
    CHECK(ok1, @"first prepare failed");
    // Immediately trigger a failed read on a missing file BEFORE Phase 2 completes.
    NSURL *missing = [folder URLByAppendingPathComponent:@"does_not_exist.md"];
    __block NSError *failErr = nil;
    [vc preparePreviewOfFileAtURL:missing completionHandler:^(NSError *e) { failErr = e; }];
    CHECK(failErr != nil, @"missing file must error");
    [vc waitForBackgroundWorkForTesting];
    NSString *after = [vc currentRenderedStringForTesting];
    CHECK(after.length == 0 && ![after containsString:@"LateTailMarker_"],
          @"Late Phase 2 landed after failed read (len=%lu)", (unsigned long)after.length);

    printf("Wide tables (16/20 cols), tab-indented lists, and failed-read token bump passed\n");
}

// MARK: - 2. ThreadSanitizer Stress Test: 200 Files Prepared Back to Back

static void testTSan200Files(NSURL *folder) {
    // Prepare 10 distinct multi-chunk files (MD + MDX, tables, code, checkboxes, images).
    NSMutableArray<NSURL *> *files = [NSMutableArray new];
    for (int f = 0; f < 10; f++) {
        NSString *body = nil;
        BOOL isMDX = NO;
        NSArray<NSString *> *v = nil, *h = nil;
        generateNote(700 + f, &body, &isMDX, &v, &h);
        // Repeat body so every file triggers async Phase 2 on bgQueue!
        NSString *longDoc = [NSString stringWithFormat:@"%@\n\n%@\n\n%@", body, body, body];
        NSURL *u = [folder URLByAppendingPathComponent:[NSString stringWithFormat:@"tsan_%d.%@", f, isMDX ? @"mdx" : @"md"]];
        CHECK([longDoc writeToURL:u atomically:YES encoding:NSUTF8StringEncoding error:nil], @"write tsan file");
        [files addObject:u];
    }
    NSURL *missing = [folder URLByAppendingPathComponent:@"tsan_missing.md"];

    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;

    for (int i = 0; i < 200; i++) {
        // Alternate light and dark appearances to stress both SMPreviewStyleCache singletons.
        vc.view.appearance = [NSAppearance appearanceNamed:(i % 2 == 0) ? NSAppearanceNameAqua : NSAppearanceNameDarkAqua];
        NSURL *target = (i % 20 == 19) ? missing : files[(NSUInteger)(i % files.count)];
        __block BOOL called = NO;
        [vc preparePreviewOfFileAtURL:target completionHandler:^(NSError *e) {
            called = YES;
            if (target == missing) CHECK(e != nil, @"missing should fail");
            else CHECK(e == nil, @"tsan prepare %d failed: %@", i, e);
        }];
        CHECK(called, @"completionHandler not called on %d", i);
        if (i % 15 == 0) {
            [[NSRunLoop mainRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.002]];
        }
    }
    [vc waitForBackgroundWorkForTesting];
    // Last file (i=199, 199%20 == 19) was `missing`, so final buffer must be empty.
    CHECK([vc currentRenderedStringForTesting].length == 0, @"stale tail landed after final failed read");
    printf("ThreadSanitizer stress test (200 files back to back) passed\n");
}

// MARK: - Existing Core Limits, Images, Contrast & Snapshot Checks

static void testLimitsAndSafety(NSURL *folder) {
    NSURL *file = [folder URLByAppendingPathComponent:@"KeepThisNamePrivate.md"];
    unlink(file.fileSystemRepresentation);

    CHECK(mkfifo(file.fileSystemRepresentation, 0600) == 0, @"mkfifo failed");
    CHECK([SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil] == nil, @"FIFO must be rejected");
    unlink(file.fileSystemRepresentation);

    CHECK([SMPreviewSource readURL:folder limit:SMPreviewByteLimit error:nil] == nil, @"dir must be rejected");
    CHECK([SMPreviewSource readURL:[NSURL URLWithString:@"https://example.invalid/note.md"] limit:SMPreviewByteLimit error:nil] == nil, @"https URL must be rejected");

    CHECK([[NSData dataWithBytes:"\0abc" length:4] writeToURL:file atomically:YES], @"write NUL");
    SMPreviewSource *nulSrc = [SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil];
    CHECK(nulSrc != nil && nulSrc.hasNul && nulSrc.invalidUtf8, @"NUL source flags");
    NSAttributedString *nulAttr = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:300 maxWidth:620 error:nil];
    CHECK([nulAttr.string hasPrefix:@"Invalid UTF-8"] && [nulAttr.string containsString:@"\uFFFD"], @"NUL fallback text");

    uint8_t badByte = 0xFF;
    CHECK([[NSData dataWithBytes:&badByte length:1] writeToURL:file atomically:YES], @"write invalid utf8");
    SMPreviewSource *bad = [SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil];
    CHECK(bad != nil && bad.invalidUtf8, @"invalid utf8 flag");
    NSAttributedString *badAttr = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:300 maxWidth:620 error:nil];
    CHECK([badAttr.string hasPrefix:@"Invalid UTF-8"] && [badAttr.string hasSuffix:@"\uFFFD"], @"invalid utf8 notice");

    NSMutableData *splitBuf = [NSMutableData dataWithLength:SMPreviewByteLimit - 1];
    memset(splitBuf.mutableBytes, 'A', splitBuf.length);
    [splitBuf appendData:[@"雪" dataUsingEncoding:NSUTF8StringEncoding]];
    CHECK([splitBuf writeToURL:file atomically:YES], @"write utf8 boundary");
    SMPreviewSource *clipped = [SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil];
    CHECK(clipped != nil && clipped.truncated && !clipped.invalidUtf8 && clipped.bytesRead == SMPreviewByteLimit - 1,
          @"utf8 boundary split failed");

    // 5 MB note first-screen speed
    NSMutableString *big = [NSMutableString stringWithCapacity:5200000];
    [big appendString:@"# Plant Diary\n\nOpening note near the river.\n\n"];
    for (int i = 1; i <= 80000; i++) {
        [big appendFormat:@"## Day %d\n\nNo change beside the stone pier.\n\n", i];
        if (big.length >= 5100000) break;
    }
    CHECK([[big dataUsingEncoding:NSUTF8StringEncoding] writeToURL:file atomically:YES], @"write 5MB");
    double vcT0 = SMPreviewNowMs();
    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    double loadMs = SMPreviewNowMs() - vcT0;
    double coldMs = timePrepareFile(vc, file);
    double warmMs = timePrepareFile(vc, file);
    [vc waitForBackgroundWorkForTesting];
    CHECK(coldMs < 150.0, @"5MB cold first screen too slow: %.1f ms", coldMs);
    CHECK(warmMs < 50.0, @"5MB warm first screen too slow: %.1f ms", warmMs);

    NSAttributedString *bigFull = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:400 maxWidth:620 error:nil];
    CHECK([bigFull.string containsString:@"Plant Diary"] && [bigFull.string containsString:@"truncated"], @"5MB content/notice");

    // Pathological 30,000-line list + 6,000 nested <div>s
    NSMutableString *endless = [NSMutableString stringWithCapacity:600000];
    for (int i = 0; i < 30000; i++) [endless appendString:@"- item line\n"];
    CHECK([[endless dataUsingEncoding:NSUTF8StringEncoding] writeToURL:file atomically:YES], @"write endless list");
    double lt0 = SMPreviewNowMs();
    NSAttributedString *listAttr = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:250 maxWidth:620 error:nil];
    double lt = SMPreviewNowMs() - lt0;
    CHECK(listAttr.length > 0 && lt < 450.0, @"endless list too slow: %.1f ms", lt);

    for (NSNumber *depth in @[@511, @512, @513, @6000]) {
        NSMutableString *deep = [NSMutableString stringWithString:@"Before\n\n"];
        for (int k = 0; k < depth.intValue; k++) [deep appendString:@"<div>"];
        [deep appendString:@"keep &amp; safe"];
        for (int k = 0; k < depth.intValue; k++) [deep appendString:@"</div>"];
        [deep appendString:@"\n\nAfter\n"];
        CHECK([[deep dataUsingEncoding:NSUTF8StringEncoding] writeToURL:file atomically:YES], @"write deep html");
        NSAttributedString *da = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:300 maxWidth:620 error:nil];
        NSString *flat = [[da.string componentsSeparatedByCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]]
                          componentsJoinedByString:@" "];
        while ([flat rangeOfString:@"  "].location != NSNotFound) {
            flat = [flat stringByReplacingOccurrencesOfString:@"  " withString:@" "];
        }
        flat = [flat stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
        CHECK([flat isEqualToString:@"Before keep & safe After"], @"depth %@ gave: %@", depth, flat);
    }

    printf("Limits, UTF-8, 5 MB (loadView=%.1f ms, cold=%.1f ms, warm=%.1f ms), endless list (%.1f ms) and deep HTML passed\n",
           loadMs, coldMs, warmMs, lt);
}

static void testImages(NSURL *folder) {
    NSURL *file = [folder URLByAppendingPathComponent:@"paint.dat"];
    double now = 1000.0, deadline = 11000.0;
    SMPreviewPictures *pics = [[SMPreviewPictures alloc] initWithFolder:folder dark:NO deadlineMs:deadline];

    for (NSString *ext in @[@"png", @"jpeg", @"gif", @"webp"]) {
        NSData *data = [NSData dataWithContentsOfURL:[folder URLByAppendingPathComponent:ext]];
        CHECK(data && [data writeToURL:file atomically:YES], @"copy %@", ext);
        CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] != nil, @"failed to load %@", ext);
    }
    CHECK([pics loadLocalImageForTarget:file.path nowMs:now] == nil, @"abs path must fail");
    CHECK([pics loadLocalImageForTarget:@"../paint.dat" nowMs:now] == nil, @"traversal must fail");
    CHECK([pics loadLocalImageForTarget:@"https://example.invalid/a.png" nowMs:now] == nil, @"https must fail");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:deadline - 100.0] == nil, @"reserve 100ms");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:deadline - 101.0] != nil, @"before reserve");
    CHECK([pics isHiddenTarget:@"paint.dat#gh-dark-mode-only"], @"hide dark in light");
    CHECK(![pics isHiddenTarget:@"paint.dat#gh-light-mode-only"], @"show light in light");
    SMPreviewPictures *darkPics = [[SMPreviewPictures alloc] initWithFolder:folder dark:YES deadlineMs:deadline];
    CHECK([darkPics isHiddenTarget:@"paint.dat#gh-light-mode-only"], @"hide light in dark");
    CHECK(![darkPics isHiddenTarget:@"paint.dat#gh-dark-mode-only"], @"show dark in dark");

    CHECK([[@"This is text." dataUsingEncoding:NSUTF8StringEncoding] writeToURL:file atomically:YES], @"write text");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] == nil, @"text must fail");

    NSMutableData *png = [[NSData dataWithContentsOfURL:[folder URLByAppendingPathComponent:@"png"]] mutableCopy];
    png.length = 2 * 1024 * 1024 + 1;
    CHECK([png writeToURL:file atomically:YES], @"write 2MiB+1");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] == nil, @"2MiB+1 must fail");
    png.length = 2 * 1024 * 1024;
    CHECK([png writeToURL:file atomically:YES], @"write 2MiB");
    pics = [[SMPreviewPictures alloc] initWithFolder:folder dark:NO deadlineMs:deadline];
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] != nil &&
          [pics loadLocalImageForTarget:@"paint.dat" nowMs:now] != nil &&
          pics.remainingBytes == 0, @"4MiB total budget");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] == nil, @"budget exhausted");

    pics = [[SMPreviewPictures alloc] initWithFolder:folder dark:NO deadlineMs:deadline];
    CHECK([pics loadLocalImageForTarget:@"large" nowMs:now] != nil && pics.remainingPixels == 0, @"4096x4096 pixel budget");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] == nil, @"pixel budget exhausted");

    printf("Images: detected types, byte/pixel budgets, mode fragments and reserve passed\n");
}

static void testMarkdownTablesMDXAndContrast(NSURL *folder, NSString *picDir) {
    for (int d = 0; d <= 1; d++) {
        SMPreviewPalette p = SMPreviewPaletteForDark(d == 1);
        CHECK(contrastRatio(p.text, p.page) >= 4.5, @"text/page contrast dark=%d", d);
        CHECK(contrastRatio(p.muted, p.page) >= 4.5, @"muted/page contrast dark=%d", d);
        CHECK(contrastRatio(p.accent, p.page) >= 4.5, @"accent/page contrast dark=%d", d);
        CHECK(contrastRatio(p.text, p.codeBack) >= 4.5, @"text/codeBack contrast dark=%d", d);
        CHECK(contrastRatio(p.text, p.tableHead) >= 4.5, @"text/tableHead contrast dark=%d", d);
        CHECK(contrastRatio(p.accent, p.codeBack) >= 4.5, @"accent/codeBack contrast dark=%d", d);
    }

    NSString *tour =
        @"# Ferry to Birch Island\n\n"
         "The boat leaves **North Pier** at eight. Read the [timetable](https://example.invalid/times) first.\n\n"
         "| Stop | Leaves | Returns |\n"
         "| --- | ---: | ---: |\n"
         "| North Pier | 18:30 | 20:10 |\n"
         "| Birch Island | 18:55 | 19:45 |\n\n"
         "> Keep a dry spare lamp in the locker.\n\n"
         "```python\n"
         "def tickets(people):\n"
         "    return people * 2  # there and back\n"
         "```\n\n"
         "- [x] Buy tickets\n"
         "- [ ] Pack lunch\n\n"
         "![Remote Harbour](https://example.invalid/harbour.png)\n";

    NSURL *tourURL = [folder URLByAppendingPathComponent:@"Tour.md"];
    CHECK([[tour dataUsingEncoding:NSUTF8StringEncoding] writeToURL:tourURL atomically:YES], @"write Tour.md");

    for (int d = 0; d <= 1; d++) {
        BOOL dark = (d == 1);
        NSAttributedString *attr = [BloodPreview renderAttributedStringForURL:tourURL dark:dark deadlineMs:400 maxWidth:620 error:nil];
        CHECK(attr != nil, @"Tour render nil");
        CHECK([attr.string containsString:@"Ferry to Birch Island"], @"heading missing");
        CHECK([attr.string containsString:@"North Pier"] && [attr.string containsString:@"18:30"], @"table text missing");
        CHECK(![attr.string containsString:@"example.invalid"], @"raw URL leaked");

        __block BOOL sawTable = NO;
        __block NSInteger attachments = 0;
        __block BOOL sawLinkUnderline = NO;
        [attr enumerateAttributesInRange:NSMakeRange(0, attr.length) options:0 usingBlock:^(NSDictionary *a, NSRange r, BOOL *stop) {
            CHECK(a[NSLinkAttributeName] == nil, @"Links must NOT be clickable");
            NSParagraphStyle *ps = a[NSParagraphStyleAttributeName];
            for (NSTextBlock *tb in ps.textBlocks) {
                if ([tb isKindOfClass:NSTextTableBlock.class]) sawTable = YES;
            }
            if (a[NSAttachmentAttributeName]) attachments++;
            if (a[NSUnderlineStyleAttributeName] && a[NSUnderlineColorAttributeName]) sawLinkUnderline = YES;
        }];
        CHECK(sawTable && attachments >= 3 && sawLinkUnderline, @"Tour structure check failed");

        NSBitmapImageRep *rep = [BloodPreview renderSnapshotForURL:tourURL dark:dark size:NSMakeSize(720, 820) error:nil];
        CHECK(rep != nil, @"snapshot failed dark=%d", d);
        saveBitmap(rep, [picDir stringByAppendingPathComponent:[NSString stringWithFormat:@"preview-tour-%@.png", dark ? @"dark" : @"light"]]);

        SMPreviewPalette pal = SMPreviewPaletteForDark(dark);
        NSInteger paperPx = 0, codePx = 0;
        for (NSInteger y = 0; y < rep.pixelsHigh; y += 2) {
            for (NSInteger x = 0; x < rep.pixelsWide; x += 2) {
                NSColor *c = [[rep colorAtX:x y:y] colorUsingColorSpace:NSColorSpace.sRGBColorSpace];
                int r = (int)llround(c.redComponent * 255.0);
                int g = (int)llround(c.greenComponent * 255.0);
                int b = (int)llround(c.blueComponent * 255.0);
                int pr = (pal.page >> 16) & 255, pg = (pal.page >> 8) & 255, pb = pal.page & 255;
                int cr = (pal.codeBack >> 16) & 255, cg = (pal.codeBack >> 8) & 255, cb = pal.codeBack & 255;
                if (abs(r - pr) <= 4 && abs(g - pg) <= 4 && abs(b - pb) <= 4) paperPx++;
                else if (abs(r - cr) <= 4 && abs(g - cg) <= 4 && abs(b - cb) <= 4) codePx++;
            }
        }
        CHECK(paperPx > 20000 && codePx > 1000, @"missing theme pixels dark=%d", d);
    }

    NSString *mdx =
        @"---\ntags: trip\n---\n"
         "import fs from 'fs'\n"
         "export const x = 1\n\n"
         "# Trip plan\n\n"
         "<Callout type=\"tip\">Bring water.</Callout>\n\n"
         "<Weather city=\"Oslo\" days={3} />\n\n"
         "<YouTube id=\"abc\" />\n\n"
         "Two and two is {2 + 2}.\n\n"
         "<script>alert('ran')</script>\n";
    NSURL *mdxURL = [folder URLByAppendingPathComponent:@"Trip.mdx"];
    CHECK([[mdx dataUsingEncoding:NSUTF8StringEncoding] writeToURL:mdxURL atomically:YES], @"write Trip.mdx");
    NSAttributedString *mdxAttr = [BloodPreview renderAttributedStringForURL:mdxURL dark:NO deadlineMs:300 maxWidth:620 error:nil];
    CHECK([mdxAttr.string containsString:@"Trip plan"] &&
          [mdxAttr.string containsString:@"Bring water."] &&
          [mdxAttr.string containsString:@"Weather"] &&
          [mdxAttr.string containsString:@"YouTube video unavailable offline"] &&
          [mdxAttr.string containsString:@"{2 + 2}"] &&
          ![mdxAttr.string containsString:@"import fs"] &&
          ![mdxAttr.string containsString:@"alert("], @"MDX check failed");

    NSData *pngData = [NSData dataWithContentsOfURL:[folder URLByAppendingPathComponent:@"png"]];
    CHECK([pngData writeToURL:[folder URLByAppendingPathComponent:@"swatches.dat"] atomically:YES], @"write swatches");
    NSString *imgNote = @"# Map\n\n![Swatches](swatches.dat)\n\n**Blue** marks the river.\n";
    NSURL *imgURL = [folder URLByAppendingPathComponent:@"Palette.md"];
    CHECK([[imgNote dataUsingEncoding:NSUTF8StringEncoding] writeToURL:imgURL atomically:YES], @"write Palette.md");
    NSBitmapImageRep *imgRep = [BloodPreview renderSnapshotForURL:imgURL dark:NO size:NSMakeSize(720, 480) error:nil];
    CHECK(imgRep != nil, @"image snapshot");
    saveBitmap(imgRep, [picDir stringByAppendingPathComponent:@"preview-palette-light.png"]);
    BOOL foundBlueSwatch = NO;
    for (NSInteger y = 0; y < imgRep.pixelsHigh && !foundBlueSwatch; y += 2) {
        for (NSInteger x = 0; x < imgRep.pixelsWide; x += 2) {
            NSColor *c = [[imgRep colorAtX:x y:y] colorUsingColorSpace:NSColorSpace.sRGBColorSpace];
            if ((int)llround(c.blueComponent * 255.0) - (int)llround(c.redComponent * 255.0) > 40 &&
                (int)llround(c.blueComponent * 255.0) > 150) { foundBlueSwatch = YES; break; }
        }
    }
    CHECK(foundBlueSwatch, @"local raster image did not draw");

    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    NSScrollView *scroll = vc.view.subviews.firstObject;
    NSTextView *tv = (NSTextView *)scroll.documentView;
    CHECK([tv isKindOfClass:NSTextView.class] && tv.selectable && !tv.editable && !tv.automaticLinkDetectionEnabled,
          @"textView selection/link flags wrong");

    printf("Tables, checkboxes, MDX, local/remote images, selectable non-clickable links and AA contrast passed\n");
}

int main(int argc, const char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSApp.activationPolicy = NSApplicationActivationPolicyProhibited;

        if (argc >= 3 && !strcmp(argv[1], "--tsan")) {
            NSURL *folder = [[NSURL fileURLWithPath:@(argv[2])] URLByResolvingSymlinksInPath];
            testTSan200Files(folder);
            return 0;
        }

        CHECK(argc >= 4, @"Usage: PreviewCheck FIXTURES_DIR PICTURES_DIR REPO_ROOT");
        NSURL *folder = [[NSURL fileURLWithPath:@(argv[1])] URLByResolvingSymlinksInPath];
        NSString *picDir = @(argv[2]);
        NSURL *repoRoot = [[NSURL fileURLWithPath:@(argv[3])] URLByResolvingSymlinksInPath];

        createImageFixtures(folder);
        testLimitsAndSafety(folder);
        testLinearInlinePerformance(folder);
        testTwoStepAndNoVanishedText(repoRoot);
        testSmallFixes(folder);
        testImages(folder);
        testMarkdownTablesMDXAndContrast(folder, picDir);
        printf("ALL BLOODPREVIEW OBJC CHECKS PASSED\n");
        return 0;
    }
}
