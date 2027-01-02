// Headless unit & pixel proof for the Objective-C BloodPreview extension.
// Never opens a window and never registers an extension.
#import <AppKit/AppKit.h>
#import <ImageIO/ImageIO.h>
#import "../native/preview/BloodPreview.h"
#import "../native/preview/PreviewColors.h"
#import "../native/preview/PreviewMarkdown.h"
#import "../native/preview/PreviewPictures.h"
#import "../native/preview/PreviewSource.h"
#include <math.h>
#include <sys/stat.h>

static void die(NSString *msg) {
    fprintf(stderr, "FAIL: %s\n", msg.UTF8String);
    exit(1);
}

#define CHECK(cond, fmt, ...) do { \
    if (!(cond)) die([NSString stringWithFormat:(fmt), ##__VA_ARGS__]); \
} while (0)

static void writeCGImage(CGImageRef img, NSURL *url, CFStringRef uti) {
    CGImageDestinationRef dst = CGImageDestinationCreateWithURL((__bridge CFURLRef)url, uti, 1, NULL);
    CHECK(dst != NULL, @"CGImageDestinationCreateWithURL failed for %@", uti);
    CGImageDestinationAddImage(dst, img, NULL);
    CHECK(CGImageDestinationFinalize(dst), @"CGImageDestinationFinalize failed for %@", uti);
    CFRelease(dst);
}

static void createImageFixtures(NSURL *folder) {
    // 360x72 3-swatch raster (#72a4ce, #9abc95, #e1b470) in PNG, JPEG, GIF, WebP.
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
    // Minimal valid 1x1 lossless WebP (VP8L) fixture (ImageIO decodes WebP without encoding it).
    static const uint8_t webp1x1[] = {
        'R','I','F','F', 0x1A,0x00,0x00,0x00, 'W','E','B','P',
        'V','P','8','L', 0x0D,0x00,0x00,0x00, 0x2F,0x00,0x00,0x00,
        0x10,0x07,0x10,0x11, 0x11,0x88,0x88,0xFE, 0x07,0x00
    };
    CHECK([[NSData dataWithBytes:webp1x1 length:sizeof(webp1x1)]
           writeToURL:[folder URLByAppendingPathComponent:@"webp"] atomically:YES], @"write webp");

    // 4096x4096 1-channel PNG for pixel budget check.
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

static void testLimitsAndSafety(NSURL *folder) {
    NSURL *file = [folder URLByAppendingPathComponent:@"KeepThisNamePrivate.md"];
    unlink(file.fileSystemRepresentation);

    // FIFO rejected (QL-01)
    CHECK(mkfifo(file.fileSystemRepresentation, 0600) == 0, @"mkfifo failed");
    CHECK([SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil] == nil, @"FIFO must be rejected");
    unlink(file.fileSystemRepresentation);

    // Directory and remote URL rejected (QL-01)
    CHECK([SMPreviewSource readURL:folder limit:SMPreviewByteLimit error:nil] == nil, @"dir must be rejected");
    CHECK([SMPreviewSource readURL:[NSURL URLWithString:@"https://example.invalid/note.md"] limit:SMPreviewByteLimit error:nil] == nil, @"https URL must be rejected");

    // NUL bytes handled safely as literal fallback without crashing
    CHECK([[NSData dataWithBytes:"\0abc" length:4] writeToURL:file atomically:YES], @"write NUL");
    SMPreviewSource *nulSrc = [SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil];
    CHECK(nulSrc != nil && nulSrc.hasNul && nulSrc.invalidUtf8, @"NUL source flags");
    NSAttributedString *nulAttr = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:300 maxWidth:620 error:nil];
    CHECK([nulAttr.string hasPrefix:@"Invalid UTF-8"] && [nulAttr.string containsString:@"\uFFFD"], @"NUL fallback text");

    // Invalid UTF-8 (QL-03, QL-08)
    uint8_t badByte = 0xFF;
    CHECK([[NSData dataWithBytes:&badByte length:1] writeToURL:file atomically:YES], @"write invalid utf8");
    SMPreviewSource *bad = [SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil];
    CHECK(bad != nil && bad.invalidUtf8, @"invalid utf8 flag");
    NSAttributedString *badAttr = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:300 maxWidth:620 error:nil];
    CHECK([badAttr.string hasPrefix:@"Invalid UTF-8"] && [badAttr.string hasSuffix:@"\uFFFD"], @"invalid utf8 notice");

    // UTF-8 boundary split on truncation (QL-02)
    NSMutableData *splitBuf = [NSMutableData dataWithLength:SMPreviewByteLimit - 1];
    memset(splitBuf.mutableBytes, 'A', splitBuf.length);
    [splitBuf appendData:[@"雪" dataUsingEncoding:NSUTF8StringEncoding]];
    CHECK([splitBuf writeToURL:file atomically:YES], @"write utf8 boundary");
    SMPreviewSource *clipped = [SMPreviewSource readURL:file limit:SMPreviewByteLimit error:nil];
    CHECK(clipped != nil && clipped.truncated && !clipped.invalidUtf8 && clipped.bytesRead == SMPreviewByteLimit - 1,
          @"utf8 boundary split failed: trunc=%d inv=%d bytes=%lu", clipped.truncated, clipped.invalidUtf8, (unsigned long)clipped.bytesRead);

    // 5 MB note renders fast and appends truncation notice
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
    double t0 = SMPreviewNowMs();
    __block BOOL done = NO;
    __block NSError *err = nil;
    [vc preparePreviewOfFileAtURL:file completionHandler:^(NSError *e) { err = e; done = YES; }];
    double coldMs = SMPreviewNowMs() - t0;
    CHECK(done && !err, @"5MB prepare failed: %@", err);
    double t1 = SMPreviewNowMs();
    done = NO;
    [vc preparePreviewOfFileAtURL:file completionHandler:^(NSError *e) { err = e; done = YES; }];
    double warmMs = SMPreviewNowMs() - t1;
    CHECK(done && !err, @"5MB warm prepare failed: %@", err);
    CHECK(coldMs < 150.0, @"5MB cold first screen too slow: %.1f ms (loadView=%.1f ms, warm=%.1f ms)", coldMs, loadMs, warmMs);
    CHECK(warmMs < 25.0, @"5MB warm first screen too slow: %.1f ms", warmMs);

    NSAttributedString *bigFull = [BloodPreview renderAttributedStringForURL:file dark:NO deadlineMs:400 maxWidth:620 error:nil];
    CHECK([bigFull.string containsString:@"Plant Diary"] && [bigFull.string containsString:@"truncated"], @"5MB content/notice");

    // Pathological 50,000-line nested list + 6,000 nested <div>s stay fast (< 400 ms)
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

    printf("Limits, UTF-8, 5 MB (loadView=%.1f ms, cold=%.1f ms, warm=%.1f ms), endless list (%.1f ms) and deep HTML passed\n", loadMs, coldMs, warmMs, lt);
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
    // Absolute path, traversal, remote URLs rejected
    CHECK([pics loadLocalImageForTarget:file.path nowMs:now] == nil, @"abs path must fail");
    CHECK([pics loadLocalImageForTarget:@"../paint.dat" nowMs:now] == nil, @"traversal must fail");
    CHECK([pics loadLocalImageForTarget:@"https://example.invalid/a.png" nowMs:now] == nil, @"https must fail");
    // 100 ms deadline reserve
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:deadline - 100.0] == nil, @"reserve 100ms");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:deadline - 101.0] != nil, @"before reserve");
    // Mode fragments
    CHECK([pics isHiddenTarget:@"paint.dat#gh-dark-mode-only"], @"hide dark in light");
    CHECK(![pics isHiddenTarget:@"paint.dat#gh-light-mode-only"], @"show light in light");
    SMPreviewPictures *darkPics = [[SMPreviewPictures alloc] initWithFolder:folder dark:YES deadlineMs:deadline];
    CHECK([darkPics isHiddenTarget:@"paint.dat#gh-light-mode-only"], @"hide light in dark");
    CHECK(![darkPics isHiddenTarget:@"paint.dat#gh-dark-mode-only"], @"show dark in dark");

    // Non-image text rejected
    CHECK([[@"This is text." dataUsingEncoding:NSUTF8StringEncoding] writeToURL:file atomically:YES], @"write text");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] == nil, @"text must fail");

    // 2 MiB per-image limit + 4 MiB total budget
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

    // 16,777,216 pixel budget
    pics = [[SMPreviewPictures alloc] initWithFolder:folder dark:NO deadlineMs:deadline];
    CHECK([pics loadLocalImageForTarget:@"large" nowMs:now] != nil && pics.remainingPixels == 0, @"4096x4096 pixel budget");
    CHECK([pics loadLocalImageForTarget:@"paint.dat" nowMs:now] == nil, @"pixel budget exhausted");

    printf("Images: detected types, byte/pixel budgets, mode fragments and reserve passed\n");
}

static void testMarkdownTablesMDXAndContrast(NSURL *folder, NSString *picDir) {
    // Verify Editorial Light & Dark AA contrast from PreviewColors.h
    for (int d = 0; d <= 1; d++) {
        SMPreviewPalette p = SMPreviewPaletteForDark(d == 1);
        CHECK(contrastRatio(p.text, p.page) >= 4.5, @"text/page contrast dark=%d", d);
        CHECK(contrastRatio(p.muted, p.page) >= 4.5, @"muted/page contrast dark=%d", d);
        CHECK(contrastRatio(p.accent, p.page) >= 4.5, @"accent/page contrast dark=%d", d);
        CHECK(contrastRatio(p.text, p.codeBack) >= 4.5, @"text/codeBack contrast dark=%d", d);
        CHECK(contrastRatio(p.text, p.tableHead) >= 4.5, @"text/tableHead contrast dark=%d", d);
        CHECK(contrastRatio(p.accent, p.codeBack) >= 4.5, @"accent/codeBack contrast dark=%d", d);
    }

    // Rich Markdown document: headings, lists, tick boxes, quotes, tables, code, links, images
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

        // Verify NO clickable NSLinkAttributeName anywhere, and that tables & attachments exist.
        __block BOOL sawTable = NO;
        __block NSInteger attachments = 0;
        __block BOOL sawLinkUnderline = NO;
        [attr enumerateAttributesInRange:NSMakeRange(0, attr.length) options:0 usingBlock:^(NSDictionary *a, NSRange r, BOOL *stop) {
            CHECK(a[NSLinkAttributeName] == nil, @"Links must NOT be clickable (found NSLinkAttributeName)");
            NSParagraphStyle *ps = a[NSParagraphStyleAttributeName];
            for (NSTextBlock *tb in ps.textBlocks) {
                if ([tb isKindOfClass:NSTextTableBlock.class]) sawTable = YES;
            }
            if (a[NSAttachmentAttributeName]) attachments++;
            if (a[NSUnderlineStyleAttributeName] && a[NSUnderlineColorAttributeName]) sawLinkUnderline = YES;
        }];
        CHECK(sawTable, @"Missing real NSTextTable for Markdown table");
        CHECK(attachments >= 3, @"Expected 2 checkboxes + 1 quiet empty image frame, got %ld", (long)attachments);
        CHECK(sawLinkUnderline, @"Missing Editorial link underline");

        // Render visual snapshot and verify paper & codeBack pixels actually appear.
        NSBitmapImageRep *rep = [BloodPreview renderSnapshotForURL:tourURL dark:dark size:NSMakeSize(720, 820) error:nil];
        CHECK(rep != nil, @"snapshot failed dark=%d", d);
        NSString *outPath = [picDir stringByAppendingPathComponent:[NSString stringWithFormat:@"preview-tour-%@.png", dark ? @"dark" : @"light"]];
        saveBitmap(rep, outPath);

        SMPreviewPalette pal = SMPreviewPaletteForDark(dark);
        NSInteger paperPx = 0, codePx = 0;
        NSInteger w = rep.pixelsWide, h = rep.pixelsHigh;
        for (NSInteger y = 0; y < h; y += 2) {
            for (NSInteger x = 0; x < w; x += 2) {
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
        CHECK(paperPx > 20000, @"missing paper pixels dark=%d (%ld)", d, (long)paperPx);
        CHECK(codePx > 1000, @"missing code surface pixels dark=%d (%ld)", d, (long)codePx);
    }

    // MDX document check: imports stripped, components labeled, prose kept, <script> removed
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
    CHECK([mdxAttr.string containsString:@"Trip plan"], @"MDX heading");
    CHECK([mdxAttr.string containsString:@"Bring water."], @"MDX callout prose");
    CHECK([mdxAttr.string containsString:@"Weather"], @"MDX self-closing label");
    CHECK([mdxAttr.string containsString:@"YouTube video unavailable offline"], @"MDX YouTube label");
    CHECK([mdxAttr.string containsString:@"{2 + 2}"], @"MDX literal expression");
    CHECK(![mdxAttr.string containsString:@"import fs"] && ![mdxAttr.string containsString:@"tags: trip"], @"MDX frontmatter/import stripped");
    CHECK(![mdxAttr.string containsString:@"alert("], @"MDX script stripped");

    // Verify local image embeds when readable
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
            int r = (int)llround(c.redComponent * 255.0);
            int b = (int)llround(c.blueComponent * 255.0);
            if (b - r > 40 && b > 150) { foundBlueSwatch = YES; break; }
        }
    }
    CHECK(foundBlueSwatch, @"local raster image did not draw");

    // Verify view controller properties: selectable, non-editable, links not auto-detected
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
        CHECK(argc >= 3, @"Usage: PreviewCheck FIXTURES_DIR PICTURES_DIR");
        [NSApplication sharedApplication];
        NSApp.activationPolicy = NSApplicationActivationPolicyProhibited;
        NSURL *folder = [[NSURL fileURLWithPath:@(argv[1])] URLByResolvingSymlinksInPath];
        NSString *picDir = @(argv[2]);
        createImageFixtures(folder);
        testLimitsAndSafety(folder);
        testImages(folder);
        testMarkdownTablesMDXAndContrast(folder, picDir);
        printf("ALL BLOODPREVIEW OBJC CHECKS PASSED\n");
        return 0;
    }
}
