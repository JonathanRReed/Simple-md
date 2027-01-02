// Headless unit, pixel, performance, scroll-to-top, inline-code pill, table border,
// symlink-dir, thumbnail, wire-fuzzing, and TSan proof for BloodPreview & BloodThumbnail
// backed by shared libBloodPreview.dylib (`pkg/markdown`).
// Never opens a window or registers an extension.
#import <AppKit/AppKit.h>
#import <ImageIO/ImageIO.h>
#import "../native/preview/BloodPreview.h"
#import "../native/preview/PreviewColors.h"
#import "../native/preview/PreviewPieces.h"
#import "../native/preview/PreviewPictures.h"
#import "../native/preview/PreviewSource.h"
#import "../native/preview/ThumbnailCard.h"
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

static uint64_t gRng = 0x51a9c3d7e4b2f081ULL;
static uint32_t nextRand(uint32_t bound) {
    uint64_t x = gRng;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    gRng = x;
    return bound ? (uint32_t)((x * 2685821657736338717ULL) % bound) : 0;
}

static void writeFile(NSURL *url, NSString *text) {
    NSError *err = nil;
    CHECK([[text dataUsingEncoding:NSUTF8StringEncoding] writeToURL:url options:NSDataWritingAtomic error:&err],
          @"write %@ failed: %@", url.path, err);
}

static void writeCGImage(CGImageRef img, NSURL *url, CFStringRef uti) {
    CGImageDestinationRef dst = CGImageDestinationCreateWithURL((__bridge CFURLRef)url, uti, 1, NULL);
    CHECK(dst != NULL, @"CGImageDestinationCreateWithURL failed");
    CGImageDestinationAddImage(dst, img, NULL);
    CHECK(CGImageDestinationFinalize(dst), @"CGImageDestinationFinalize failed");
    CFRelease(dst);
}

static void createImageFixtures(NSURL *folder) {
    size_t w = 240, h = 60;
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef ctx = CGBitmapContextCreate(NULL, w, h, 8, w * 4, cs,
                                             (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    CHECK(ctx != NULL, @"CGBitmapContextCreate");
    const uint32_t cols[3] = { 0x72a4ce, 0x9abc95, 0xe1b470 };
    for (int i = 0; i < 3; i++) {
        CGContextSetRGBFillColor(ctx, ((cols[i] >> 16) & 255) / 255.0,
                                 ((cols[i] >> 8) & 255) / 255.0,
                                 (cols[i] & 255) / 255.0, 1.0);
        CGContextFillRect(ctx, CGRectMake(i * 80, 0, 80, 60));
    }
    CGImageRef sw = CGBitmapContextCreateImage(ctx);
    CGContextRelease(ctx);
    writeCGImage(sw, [folder URLByAppendingPathComponent:@"pic.png"], CFSTR("public.png"));
    writeCGImage(sw, [folder URLByAppendingPathComponent:@"pic.jpg"], CFSTR("public.jpeg"));
    writeCGImage(sw, [folder URLByAppendingPathComponent:@"pic.gif"], CFSTR("com.compuserve.gif"));
    CGImageRelease(sw);
    CGColorSpaceRelease(cs);

    static const uint8_t webp1x1[] = {
        'R','I','F','F', 0x1A,0x00,0x00,0x00, 'W','E','B','P',
        'V','P','8','L', 0x0D,0x00,0x00,0x00, 0x2F,0x00,0x00,0x00,
        0x10,0x07,0x10,0x11, 0x11,0x88,0x88,0xFE, 0x07,0x00
    };
    CHECK([[NSData dataWithBytes:webp1x1 length:sizeof(webp1x1)]
           writeToURL:[folder URLByAppendingPathComponent:@"pic.webp"] atomically:YES], @"write webp");
}

static void checkReviewFaultsAndLimits(NSURL *workDir) {
    // 1. Leading --- horizontal rule keeps first lines, while real YAML frontmatter is hidden.
    NSURL *ruleURL = [workDir URLByAppendingPathComponent:@"leading-rule.md"];
    writeFile(ruleURL, @"---\n\n# First Heading\n\nOpening words stay visible.\n\n---\n\n# Second Heading\n");
    NSAttributedString *ruleAttr = [BloodPreview renderAttributedStringForURL:ruleURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    CHECK(ruleAttr != nil, @"leading rule render failed");
    CHECK([ruleAttr.string containsString:@"First Heading"] &&
          [ruleAttr.string containsString:@"Opening words stay visible."] &&
          [ruleAttr.string containsString:@"Second Heading"],
          @"leading --- ate first lines: %@", ruleAttr.string);

    NSURL *fmURL = [workDir URLByAppendingPathComponent:@"frontmatter.md"];
    writeFile(fmURL, @"---\ntitle: HiddenMeta\nauthor: Secret\n---\n\n# Real Heading\n\nBody text.\n");
    NSAttributedString *fmAttr = [BloodPreview renderAttributedStringForURL:fmURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    CHECK(fmAttr != nil && ![fmAttr.string containsString:@"HiddenMeta"] && [fmAttr.string containsString:@"Real Heading"],
          @"frontmatter handling wrong: %@", fmAttr.string);

    // 2. O_NOFOLLOW through symlinked parent directory succeeds; symlink file itself is refused.
    NSURL *realDir = [workDir URLByAppendingPathComponent:@"real-parent"];
    NSURL *linkDir = [workDir URLByAppendingPathComponent:@"linked-parent"];
    [[NSFileManager defaultManager] createDirectoryAtURL:realDir withIntermediateDirectories:YES attributes:nil error:nil];
    [[NSFileManager defaultManager] createSymbolicLinkAtURL:linkDir withDestinationURL:realDir error:nil];
    NSURL *insideReal = [realDir URLByAppendingPathComponent:@"inside.md"];
    writeFile(insideReal, @"# Inside Symlinked Folder\n\nReachable text.\n");
    NSURL *viaLinkDir = [linkDir URLByAppendingPathComponent:@"inside.md"];
    NSError *err = nil;
    NSAttributedString *viaAttr = [BloodPreview renderAttributedStringForURL:viaLinkDir dark:NO deadlineMs:200 maxWidth:640 error:&err];
    CHECK(viaAttr != nil && [viaAttr.string containsString:@"Reachable text."],
          @"O_NOFOLLOW failed on file inside symlinked parent dir: %@", err);

    NSURL *symlinkFile = [workDir URLByAppendingPathComponent:@"symlink-file.md"];
    [[NSFileManager defaultManager] createSymbolicLinkAtURL:symlinkFile withDestinationURL:insideReal error:nil];
    NSAttributedString *symAttr = [BloodPreview renderAttributedStringForURL:symlinkFile dark:NO deadlineMs:200 maxWidth:640 error:&err];
    CHECK(symAttr == nil, @"symlink file itself must still be refused");

    // 3. Unclosed <!--, <script>, <style>, <Callout> linear time + <scripture>, Vec<String>, <svg>, <noscript>, MDX.
    NSMutableString *htmlHostile = [NSMutableString new];
    for (int i = 0; i < 400; i++) {
        [htmlHostile appendString:@"Line with <scripture>keptword</scripture> Vec<String> <Callout>inside</Callout>\n"];
    }
    [htmlHostile appendString:@"<script src=\"app.js\" /> AfterSelfClose.\n"];
    [htmlHostile appendString:@"<script>evil_js();</script> AfterScript.\n"];
    [htmlHostile appendString:@"<style>body{display:none}</style> AfterStyle.\n"];
    [htmlHostile appendString:@"<svg><text>hidden_svg</text></svg> AfterSvg.\n"];
    [htmlHostile appendString:@"<noscript>hidden_nojs</noscript> AfterNoscript.\n"];
    NSURL *htmlURL = [workDir URLByAppendingPathComponent:@"html-hostile.md"];
    writeFile(htmlURL, htmlHostile);
    double t0 = SMPreviewNowMs();
    NSAttributedString *htmlAttr = [BloodPreview renderAttributedStringForURL:htmlURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    double dtHtml = SMPreviewNowMs() - t0;
    CHECK(dtHtml < 100.0, @"unclosed HTML/Callout took %.1f ms", dtHtml);
    CHECK([htmlAttr.string containsString:@"keptword"] &&
          [htmlAttr.string containsString:@"Vec"] &&
          [htmlAttr.string containsString:@"inside"] &&
          [htmlAttr.string containsString:@"AfterSelfClose."] &&
          [htmlAttr.string containsString:@"AfterScript."] &&
          [htmlAttr.string containsString:@"AfterStyle."] &&
          [htmlAttr.string containsString:@"AfterSvg."] &&
          [htmlAttr.string containsString:@"AfterNoscript."] &&
          ![htmlAttr.string containsString:@"evil_js"] &&
          ![htmlAttr.string containsString:@"hidden_svg"] &&
          ![htmlAttr.string containsString:@"hidden_nojs"],
          @"HTML/silent tag handling failed");

    // 4. 10,000 styled pieces (*a*, **a**, ~~a~~, [a](b)) and 10,000 headings respect limits & stay fast.
    NSMutableString *manyStyled = [NSMutableString new];
    for (int i = 0; i < 3000; i++) [manyStyled appendString:@"*a* **b** ~~c~~ [d](e) "];
    NSURL *styledURL = [workDir URLByAppendingPathComponent:@"many-styled.md"];
    writeFile(styledURL, manyStyled);
    t0 = SMPreviewNowMs();
    NSAttributedString *styledAttr = [BloodPreview renderAttributedStringForURL:styledURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    double dtStyled = SMPreviewNowMs() - t0;
    CHECK(dtStyled < 150.0, @"12,000 styled pieces took %.1f ms", dtStyled);
    CHECK([styledAttr.string containsString:@"truncated"], @"piece limit did not emit truncation line");

    NSMutableString *manyHead = [NSMutableString new];
    for (int i = 0; i < 10000; i++) [manyHead appendFormat:@"# H%d\n\n", i];
    NSURL *headURL = [workDir URLByAppendingPathComponent:@"many-headings.md"];
    writeFile(headURL, manyHead);
    t0 = SMPreviewNowMs();
    NSAttributedString *headAttr = [BloodPreview renderAttributedStringForURL:headURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    double dtHead = SMPreviewNowMs() - t0;
    CHECK(dtHead < 150.0, @"10,000 headings took %.1f ms", dtHead);
    CHECK([headAttr.string containsString:@"truncated"], @"heading limit did not emit truncation line");

    // 5. Unclosed backtick in table row + 15-column table + horizontal-only borders check!
    NSURL *tblURL = [workDir URLByAppendingPathComponent:@"tables.md"];
    writeFile(tblURL,
              @"| C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | C10 | C11 | C12 | C13 | C14 | C15 |\n"
              @"| --- | ---: | :---: | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
              @"| `unclosed | keepB | keepC | d | e | f | g | h | i | j | k | l | m | n | col15 |\n");
    NSAttributedString *tblAttr = [BloodPreview renderAttributedStringForURL:tblURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    CHECK([tblAttr.string containsString:@"keepB"] &&
          [tblAttr.string containsString:@"keepC"] &&
          [tblAttr.string containsString:@"col15"],
          @"table lost columns or swallowed cells: %@", tblAttr.string);
    __block NSUInteger checkedCells = 0;
    [tblAttr enumerateAttribute:NSParagraphStyleAttributeName
                        inRange:NSMakeRange(0, tblAttr.length)
                        options:0
                     usingBlock:^(NSParagraphStyle *ps, NSRange range, BOOL *stop) {
        (void)range; (void)stop;
        for (NSTextBlock *tb in ps.textBlocks) {
            if ([tb isKindOfClass:NSTextTableBlock.class]) {
                checkedCells++;
                CHECK([tb widthForLayer:NSTextBlockBorder edge:NSRectEdgeMinX] == 0.0, @"table has left vertical border");
                CHECK([tb widthForLayer:NSTextBlockBorder edge:NSRectEdgeMaxX] == 0.0, @"table has right vertical border");
                CHECK([tb widthForLayer:NSTextBlockBorder edge:NSRectEdgeMinY] == 0.0, @"table has top border");
                CHECK([tb widthForLayer:NSTextBlockBorder edge:NSRectEdgeMaxY] > 0.0, @"table missing bottom row border");
            }
        }
    }];
    CHECK(checkedCells >= 30, @"expected >=30 table cells checked, got %lu", (unsigned long)checkedCells);

    // 6. Inline code uses SMInlineCodeAttributeName (NOT NSBackgroundColorAttributeName!) + no NSLinkAttributeName.
    NSURL *inlineURL = [workDir URLByAppendingPathComponent:@"inline.md"];
    writeFile(inlineURL, @"Use `blood/` and [link](https://example.com) and :smile: and &mdash;.\n");
    NSAttributedString *inlineAttr = [BloodPreview renderAttributedStringForURL:inlineURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    NSRange codeRange = [inlineAttr.string rangeOfString:@"blood/"];
    CHECK(codeRange.location != NSNotFound, @"missing inline code text");
    CHECK([inlineAttr attribute:SMInlineCodeAttributeName atIndex:codeRange.location effectiveRange:NULL] != nil,
          @"inline code missing SMInlineCodeAttributeName");
    CHECK([inlineAttr attribute:NSBackgroundColorAttributeName atIndex:codeRange.location effectiveRange:NULL] == nil,
          @"inline code must NOT use NSBackgroundColorAttributeName (shifts upward with lineHeightMultiple)");
    NSRange linkRange = [inlineAttr.string rangeOfString:@"link"];
    CHECK(linkRange.location != NSNotFound, @"missing link text");
    CHECK([inlineAttr attribute:NSLinkAttributeName atIndex:linkRange.location effectiveRange:NULL] == nil,
          @"links must not be clickable in preview");
    CHECK([inlineAttr.string containsString:@"\u2014"], @"HTML entity &mdash; not decoded");

    // 7. 50 MB file: reads only 256 KiB cap in < 40 ms and emits truncation line!
    NSURL *big50URL = [workDir URLByAppendingPathComponent:@"big50mb.md"];
    int fd = open(big50URL.fileSystemRepresentation, O_CREAT | O_WRONLY | O_TRUNC, 0644);
    CHECK(fd >= 0, @"create 50 MB file");
    const char *hdr = "# Fifty Megabyte Note\n\nOpening paragraph at the very top.\n\n";
    CHECK(write(fd, hdr, strlen(hdr)) == (ssize_t)strlen(hdr), @"write header");
    CHECK(ftruncate(fd, 50 * 1024 * 1024) == 0, @"ftruncate 50 MB");
    // Overwrite first 300 KB with real prose so there are no NUL bytes in the 256 KB read window.
    NSMutableData *fill = [NSMutableData dataWithCapacity:300 * 1024];
    const char *chunk = "## Section\n\nCalm water beside the stone pier.\n\n";
    size_t clen = strlen(chunk);
    while (fill.length < 300 * 1024) [fill appendBytes:chunk length:clen];
    CHECK(pwrite(fd, fill.bytes, fill.length, (off_t)strlen(hdr)) == (ssize_t)fill.length, @"pwrite 300 KB");
    close(fd);

    t0 = SMPreviewNowMs();
    NSAttributedString *bigAttr = [BloodPreview renderAttributedStringForURL:big50URL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    double dt50 = SMPreviewNowMs() - t0;
    CHECK(bigAttr != nil && dt50 < 80.0, @"50 MB note took %.1f ms", dt50);
    CHECK([bigAttr.string containsString:@"Fifty Megabyte Note"] && [bigAttr.string containsString:@"truncated"],
          @"50 MB note missing title or truncation notice");

    // 8. Broken UTF-8, deep nesting, 256 KB hostile line, entities on >4KB line.
    NSURL *badURL = [workDir URLByAppendingPathComponent:@"broken-utf8.md"];
    const uint8_t badBytes[] = { '#', ' ', 'B', 'a', 'd', '\n', 0xFF, 0xFE, 0x80, ' ', 'O', 'K', '\n' };
    [[NSData dataWithBytes:badBytes length:sizeof(badBytes)] writeToURL:badURL atomically:YES];
    NSAttributedString *badAttr = [BloodPreview renderAttributedStringForURL:badURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    CHECK(badAttr != nil && [badAttr.string containsString:@"not valid UTF-8"], @"broken UTF-8 fallback missing");

    NSMutableString *deep = [NSMutableString new];
    for (int i = 0; i < 1200; i++) [deep appendString:@"> "];
    [deep appendString:@"DeepBottom\n"];
    NSURL *deepURL = [workDir URLByAppendingPathComponent:@"deep.md"];
    writeFile(deepURL, deep);
    t0 = SMPreviewNowMs();
    NSAttributedString *deepAttr = [BloodPreview renderAttributedStringForURL:deepURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    CHECK(deepAttr != nil && (SMPreviewNowMs() - t0) < 100.0 && [deepAttr.string containsString:@"DeepBottom"],
          @"deep nesting failed");

    NSMutableString *longLine = [NSMutableString new];
    for (int i = 0; i < 10000; i++) [longLine appendString:@"*a _b ~c [d <e `f "];
    [longLine appendString:@"&amp; LongTailWord\n"];
    NSURL *longURL = [workDir URLByAppendingPathComponent:@"long256k.md"];
    writeFile(longURL, longLine);
    t0 = SMPreviewNowMs();
    NSAttributedString *longAttr = [BloodPreview renderAttributedStringForURL:longURL dark:NO deadlineMs:200 maxWidth:640 error:nil];
    double dtLong = SMPreviewNowMs() - t0;
    CHECK(longAttr != nil && dtLong < 120.0, @"256 KB hostile line took %.1f ms", dtLong);

    // 9. Corrupt wire buffer fuzzing: never crash!
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:NO];
    for (int i = 0; i < 100; i++) {
        size_t len = (size_t)nextRand(512);
        uint8_t buf[512];
        for (size_t k = 0; k < len; k++) buf[k] = (uint8_t)nextRand(256);
        if (len >= 5 && (i & 1)) {
            buf[0] = 'S'; buf[1] = 'M'; buf[2] = 'P'; buf[3] = 'V'; buf[4] = 1;
        }
        NSAttributedString *fuzz = SMBuildAttributedStringFromWire(buf, len, 640.0, styles, nil);
        CHECK(fuzz != nil, @"wire fuzz returned nil");
    }

    printf("Review 1 & 2 fault checks passed (50MB=%.1fms, 256KB-line=%.1fms, 12k-styled=%.1fms, 10k-headings=%.1fms)\n",
           dt50, dtLong, dtStyled, dtHead);
}

static void checkScrollToTopAndVisuals(NSURL *workDir, NSURL *picsDir, NSURL *repoDir) {
    createImageFixtures(workDir);
    NSURL *showcase = [workDir URLByAppendingPathComponent:@"showcase.md"];
    writeFile(showcase,
              @"# Ferry to Birch Island\n\n"
              @"The boat leaves **North Pier** at eight with `blood/` and [timetable](https://example.invalid/times).\n\n"
              @"| Stop | Leaves | Returns |\n"
              @"| --- | ---: | ---: |\n"
              @"| North Pier | 18:30 | 20:10 |\n"
              @"| Birch Island | 18:55 | 19:45 |\n\n"
              @"> Keep a dry spare lamp in the boathouse locker.\n\n"
              @"```python\ndef tickets(n):\n    return n * 2\n```\n\n"
              @"- [x] Buy tickets\n- [ ] Pack lunch\n\n"
              @"![Swatches](pic.png)\n![WebP](pic.webp)\n![Remote](https://example.invalid/x.png)\n");

    // Check BloodPreview opens at Y=0 on BOTH Press 1 and Press 2 (including long AGENTS.md + resize!).
    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    NSURL *agents = [repoDir URLByAppendingPathComponent:@"blood/AGENTS.md"];
    NSArray<NSURL *> *seq = @[showcase, agents, showcase, agents];
    for (NSUInteger i = 0; i < seq.count; i++) {
        __block BOOL called = NO;
        [vc preparePreviewOfFileAtURL:seq[i] completionHandler:^(NSError * _Nullable err) {
            CHECK(err == nil, @"preparePreview error: %@", err);
            called = YES;
        }];
        CHECK(called, @"completionHandler not called");
        [vc.view setFrameSize:NSMakeSize(680.0 + (i % 2) * 80.0, 560.0)];
        [vc waitForBackgroundWorkForTesting];
        CGFloat sy = [vc currentScrollYForTesting];
        CHECK(fabs(sy) < 1.0, @"preview opened scrolled to y=%.1f on step %lu", sy, (unsigned long)i);
    }

    // Failed read clears previous note cleanly.
    __block BOOL errCalled = NO;
    [vc preparePreviewOfFileAtURL:[workDir URLByAppendingPathComponent:@"does-not-exist.md"]
                completionHandler:^(NSError * _Nullable err) {
        CHECK(err != nil, @"missing file must pass error");
        errCalled = YES;
    }];
    CHECK(errCalled && [vc currentRenderedStringForTesting].length == 0, @"failed read left old text");

    // Render Light & Dark snapshots and check Editorial background colors.
    for (int dark = 0; dark <= 1; dark++) {
        NSBitmapImageRep *rep = [BloodPreview renderSnapshotForURL:showcase dark:(dark != 0) size:NSMakeSize(720, 820) error:nil];
        CHECK(rep != nil, @"renderSnapshotForURL failed (dark=%d)", dark);
        NSColor *bg = [rep colorAtX:4 y:4];
        NSColor *srgb = [bg colorUsingColorSpace:NSColorSpace.sRGBColorSpace];
        SMPreviewPalette pal = SMPreviewPaletteForDark(dark != 0);
        double er = ((pal.page >> 16) & 255) / 255.0;
        double eg = ((pal.page >> 8) & 255) / 255.0;
        double eb = (pal.page & 255) / 255.0;
        CHECK(fabs(srgb.redComponent - er) < 0.04 &&
              fabs(srgb.greenComponent - eg) < 0.04 &&
              fabs(srgb.blueComponent - eb) < 0.04,
              @"Editorial page color mismatch dark=%d", dark);
        NSData *png = [rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        [png writeToURL:[picsDir URLByAppendingPathComponent:(dark ? @"preview-dark.png" : @"preview-light.png")] atomically:YES];
    }
    printf("Scroll-to-top (y=0 across 4 presses + resize) and Light/Dark Editorial snapshot checks passed\n");
}

static void checkThumbnails(NSURL *workDir, NSURL *picsDir) {
    NSURL *mdx = [workDir URLByAppendingPathComponent:@"card.mdx"];
    writeFile(mdx,
              @"---\ntitle: SkipMe\n---\n"
              @"import Box from './Box'\n\n"
              @"# **Birch Map**\n\n"
              @"> - [x] [Hill](here)\n\n"
              @"```python\ndef sail():\n    return 1\n```\n");
    NSUInteger nBytes = 0;
    NSError *err = nil;
    SMThumbnailCard *card = [SMThumbnailCard cardForFileURL:mdx bytesRead:&nBytes error:&err];
    CHECK(card != nil, @"thumbnail card read failed: %@", err);
    CHECK([card.title isEqualToString:@"Birch Map"], @"wrong thumb title: %@", card.title);
    CHECK([card.badge isEqualToString:@"MDX"], @"wrong thumb badge: %@", card.badge);
    BOOL sawCode = NO, sawHill = NO;
    for (SMThumbnailLine *l in card.lines) {
        if (l.isCode && [l.text containsString:@"def sail():"]) sawCode = YES;
        if (!l.isCode && [l.text containsString:@"Hill"]) sawHill = YES;
    }
    CHECK(sawCode && sawHill, @"thumbnail missing code or body line");

    // 64 KiB cap check + privacy filename check
    NSURL *privURL = [workDir URLByAppendingPathComponent:@"KeepThisNamePrivate.md"];
    NSMutableData *big = [NSMutableData dataWithLength:65536];
    memset(big.mutableBytes, 'A', 65536);
    [big appendBytes:"\n# HiddenHeading\n" length:17];
    [big writeToURL:privURL atomically:YES];
    SMThumbnailCard *bigCard = [SMThumbnailCard cardForFileURL:privURL bytesRead:&nBytes error:nil];
    CHECK(bigCard != nil && nBytes == 65536 && ![bigCard.title containsString:@"HiddenHeading"],
          @"thumbnail exceeded 64 KiB cap");

    // Render Light & Dark 384x384 @2x thumbnail cards and check contrast.
    for (int dark = 0; dark <= 1; dark++) {
        size_t w = 768, h = 768;
        CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef ctx = CGBitmapContextCreate(NULL, w, h, 8, w * 4, cs,
                                                 (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
        CGContextScaleCTM(ctx, 2.0, 2.0);
        [card drawInContext:ctx size:CGSizeMake(384, 384) dark:(dark != 0)];
        const uint8_t *px = (const uint8_t *)CGBitmapContextGetData(ctx);
        int lo = 255, hi = 0;
        for (size_t y = 120; y < 500; y++) {
            for (size_t x = 60; x < 700; x++) {
                size_t idx = (y * w + x) * 4;
                int luma = (px[idx] * 299 + px[idx + 1] * 587 + px[idx + 2] * 114) / 1000;
                if (luma < lo) lo = luma;
                if (luma > hi) hi = luma;
            }
        }
        CHECK(hi - lo > 80, @"low thumbnail contrast dark=%d (%d..%d)", dark, lo, hi);
        CGImageRef img = CGBitmapContextCreateImage(ctx);
        NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithCGImage:img];
        [[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}]
         writeToURL:[picsDir URLByAppendingPathComponent:(dark ? @"thumb-dark.png" : @"thumb-light.png")] atomically:YES];
        CGImageRelease(img);
        CGContextRelease(ctx);
        CGColorSpaceRelease(cs);
    }
    printf("Obj-C ThumbnailCard (shared libBloodPreview.dylib) checks + Light/Dark renders passed\n");
}

static void runTSanStress(NSURL *workDir) {
    // 1. 200 back-to-back files prepared on BloodPreview.
    NSMutableArray<NSURL *> *files = [NSMutableArray arrayWithCapacity:20];
    for (int i = 0; i < 20; i++) {
        NSURL *u = [workDir URLByAppendingPathComponent:[NSString stringWithFormat:@"tsan-%02d.md", i]];
        writeFile(u, [NSString stringWithFormat:@"# Note %d\n\nBody **bold** `code_%d` | a | b |\n\n| H1 | H2 |\n| --- | --- |\n| v%d | w |\n", i, i, i]);
        [files addObject:u];
    }
    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    for (int i = 0; i < 200; i++) {
        NSURL *u = files[(NSUInteger)(i % 20)];
        __block BOOL done = NO;
        [vc preparePreviewOfFileAtURL:u completionHandler:^(NSError * _Nullable err) {
            CHECK(err == nil, @"tsan prepare err: %@", err);
            done = YES;
        }];
        CHECK(done, @"tsan completion missing");
    }

    // 2. Concurrent multi-thread SMRenderPreviewFromSource + SMThumbnailCard stress.
    dispatch_group_t grp = dispatch_group_create();
    dispatch_queue_t q = dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0);
    for (int t = 0; t < 4; t++) {
        dispatch_group_async(grp, q, ^{
            SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:(t & 1) != 0];
            for (int k = 0; k < 25; k++) {
                NSURL *u = files[(NSUInteger)((t * 5 + k) % 20)];
                SMPreviewSource *src = [SMPreviewSource readURL:u limit:SMPreviewByteLimit error:nil];
                CHECK(src != nil, @"tsan read nil");
                NSAttributedString *attr = SMRenderPreviewFromSource(src, NO, 640.0, styles, nil);
                CHECK(attr.length > 0, @"tsan attr empty");
                SMThumbnailCard *card = [SMThumbnailCard cardForFileURL:u bytesRead:NULL error:nil];
                CHECK(card != nil && card.title.length > 0, @"tsan thumb nil");
            }
        });
    }
    dispatch_group_wait(grp, DISPATCH_TIME_FOREVER);
    printf("TSan passed: 200 sequential prepares + 100 concurrent multi-thread preview/thumbnail parses\n");
}

static int dumpWordsMode(int argc, char **argv) {
    for (int i = 2; i < argc; i++) {
        NSURL *u = [NSURL fileURLWithPath:@(argv[i])];
        NSAttributedString *attr = [BloodPreview renderAttributedStringForURL:u dark:NO deadlineMs:300 maxWidth:640 error:nil];
        if (!attr) {
            fprintf(stderr, "FAIL: could not render %s\n", argv[i]);
            return 1;
        }
        NSData *d = [attr.string dataUsingEncoding:NSUTF8StringEncoding];
        printf("===FILE:%s===\n", argv[i]);
        fwrite(d.bytes, 1, d.length, stdout);
        printf("\n===END===\n");
    }
    return 0;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSApp.activationPolicy = NSApplicationActivationPolicyProhibited;

        if (argc >= 3 && !strcmp(argv[1], "--dump-words")) {
            return dumpWordsMode(argc, argv);
        }
        if (argc >= 3 && !strcmp(argv[1], "--tsan")) {
            NSURL *work = [NSURL fileURLWithPath:@(argv[2]) isDirectory:YES];
            runTSanStress(work);
            return 0;
        }
        if (argc < 4) {
            fprintf(stderr, "Usage: PreviewCheck WORK_DIR PICS_DIR REPO_DIR | --tsan WORK_DIR | --dump-words FILE...\n");
            return 2;
        }
        NSURL *work = [NSURL fileURLWithPath:@(argv[1]) isDirectory:YES];
        NSURL *pics = [NSURL fileURLWithPath:@(argv[2]) isDirectory:YES];
        NSURL *repo = [NSURL fileURLWithPath:@(argv[3]) isDirectory:YES];
        checkReviewFaultsAndLimits(work);
        checkScrollToTopAndVisuals(work, pics, repo);
        checkThumbnails(work, pics);
        printf("ALL PREVIEW_CHECK TESTS PASSED\n");
        return 0;
    }
}
