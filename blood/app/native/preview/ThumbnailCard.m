#import "ThumbnailCard.h"
#import "PreviewColors.h"
#import "PreviewSource.h"
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#include <stdint.h>
#include <stdlib.h>

extern uint64_t sm_preview_parse(const uint8_t *src, size_t len, uint32_t flags, uint8_t *out, size_t cap);
extern int32_t blood_thread_enter(void);
extern void blood_thread_leave(void);

static const NSUInteger SMThumbByteLimit = 64 * 1024;

@implementation SMThumbnailLine
- (instancetype)initWithText:(NSString *)text isCode:(BOOL)isCode {
    if ((self = [super init])) {
        _text = [text copy];
        _isCode = isCode;
    }
    return self;
}
@end

@implementation SMThumbnailCard

- (instancetype)initWithTitle:(NSString *)title
                        lines:(NSArray<SMThumbnailLine *> *)lines
                        badge:(NSString *)badge {
    if ((self = [super init])) {
        _title = [title copy];
        _lines = [lines copy];
        _badge = [badge copy];
    }
    return self;
}

+ (nullable instancetype)cardForFileURL:(NSURL *)url
                              bytesRead:(NSUInteger *)outBytesRead
                                  error:(NSError **)error {
    NSData *data = SMReadRegularFile(url, SMThumbByteLimit, error);
    if (!data) return nil;
    if (outBytesRead) *outBytesRead = data.length;

    NSString *filename = url.lastPathComponent ?: @"Note";
    BOOL isMDX = [url.pathExtension.lowercaseString isEqualToString:@"mdx"];
    NSString *badge = isMDX ? @"MDX" : @"MD";

    const size_t wireCap = 65536;
    uint8_t *wire = (uint8_t *)malloc(wireCap);
    uint64_t n = 0;
    if (wire) {
        blood_thread_enter();
        n = sm_preview_parse(data.bytes ? (const uint8_t *)data.bytes : (const uint8_t *)"",
                             data.length, isMDX ? 1u : 0u, wire, wireCap);
        blood_thread_leave();
    }

    NSString *title = nil;
    NSMutableArray<SMThumbnailLine *> *lines = [NSMutableArray arrayWithCapacity:24];

    if (wire && n >= 8 && n <= wireCap &&
        wire[0] == 'S' && wire[1] == 'M' && wire[2] == 'P' && wire[3] == 'V' && wire[4] == 1) {
        NSMutableString *cur = [NSMutableString new];
        uint8_t curBlk = 0;
        BOOL curIsCode = NO;
        BOOL inBlock = NO;
        size_t pos = 8;
        while (pos + 8 <= (size_t)n && (title == nil || lines.count < 24)) {
            uint8_t kind = wire[pos];
            uint8_t a = wire[pos + 1];
            uint32_t rlen = (uint32_t)wire[pos + 4] |
                            ((uint32_t)wire[pos + 5] << 8) |
                            ((uint32_t)wire[pos + 6] << 16) |
                            ((uint32_t)wire[pos + 7] << 24);
            pos += 8;
            if (rlen > (size_t)n - pos) break;
            const uint8_t *payload = wire + pos;
            pos += rlen;

            if (kind == 1) { // REC_BLOCK_START
                if (a == 1 || a == 2 || a == 3 || a == 4 || a == 8 || a == 10 || a == 11) {
                    [cur setString:@""];
                    curBlk = a;
                    curIsCode = (a == 3 || a == 11);
                    inBlock = YES;
                }
            } else if (kind == 2 && inBlock && cur.length < 512) { // REC_RUN
                NSString *s = [[NSString alloc] initWithBytes:payload length:rlen encoding:NSUTF8StringEncoding];
                if (s.length) [cur appendString:s];
            } else if (kind == 4 && inBlock && cur.length < 512) { // REC_BREAK
                [cur appendString:@" "];
            } else if (kind == 5 && inBlock) { // REC_BLOCK_END
                inBlock = NO;
                if (curIsCode) {
                    for (NSString *cl in [cur componentsSeparatedByString:@"\n"]) {
                        if (lines.count >= 24) break;
                        NSString *c = cl.length > 256 ? [cl substringToIndex:256] : cl;
                        [lines addObject:[[SMThumbnailLine alloc] initWithText:c isCode:YES]];
                    }
                } else {
                    NSString *t = [cur stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
                    if (t.length) {
                        if (!title && curBlk == 2) {
                            title = t.length > 180 ? [t substringToIndex:180] : t;
                        } else if (lines.count < 24) {
                            NSString *c = t.length > 256 ? [t substringToIndex:256] : t;
                            [lines addObject:[[SMThumbnailLine alloc] initWithText:c isCode:NO]];
                        }
                    }
                }
            }
        }
    }
    free(wire);

    if (!title.length) {
        title = filename.length > 180 ? [filename substringToIndex:180] : filename;
    }
    return [[self alloc] initWithTitle:title lines:lines badge:badge];
}

static NSAttributedString *attributedLine(NSString *text, CTFontRef font) {
    return [[NSAttributedString alloc] initWithString:text ?: @"" attributes:@{
        (NSString *)kCTFontAttributeName: (__bridge id)font,
        (NSString *)kCTForegroundColorFromContextAttributeName: @YES,
    }];
}

static void drawCTFrame(CTFramesetterRef fs, CGRect rect, CGContextRef ctx) {
    CGContextSaveGState(ctx);
    CGContextClipToRect(ctx, rect);
    CGContextSetTextMatrix(ctx, CGAffineTransformIdentity);
    CGPathRef path = CGPathCreateWithRect(rect, NULL);
    CTFrameRef frame = CTFramesetterCreateFrame(fs, CFRangeMake(0, 0), path, NULL);
    CTFrameDraw(frame, ctx);
    CFRelease(frame);
    CGPathRelease(path);
    CGContextRestoreGState(ctx);
}

- (void)drawInContext:(CGContextRef)context size:(CGSize)size dark:(BOOL)dark {
    SMPreviewPalette pal = SMPreviewPaletteForDark(dark);
    CGColorRef paperColor = SMCGColorCreateRGB(pal.page);
    CGColorRef ruleColor  = SMCGColorCreateRGB(pal.border);
    CGColorRef codeColor  = SMCGColorCreateRGB(pal.codeBack);
    CGColorRef inkColor   = SMCGColorCreateRGB(pal.text);
    CGColorRef badgeColor = SMCGColorCreateRGB(pal.tableHead);
    CGColorRef shadowColor = CGColorCreateGenericGray(0.0, 0.12);

    CGContextSaveGState(context);
    CGFloat scale = MIN(size.width, size.height) / 512.0;
    if (scale <= 0.0) scale = 1.0;
    CGContextScaleCTM(context, scale, scale);
    CGFloat width = size.width / scale;
    CGFloat height = size.height / scale;

    CGRect paper = CGRectMake(14.0, 12.0, width - 28.0, height - 24.0);
    CGPathRef shape = CGPathCreateWithRoundedRect(paper, 14.0, 14.0, NULL);

    CGContextSetShadowWithColor(context, CGSizeMake(0.0, -2.0), 7.0, shadowColor);
    CGContextSetFillColorWithColor(context, paperColor);
    CGContextAddPath(context, shape);
    CGContextFillPath(context);
    CGContextSetShadowWithColor(context, CGSizeZero, 0.0, NULL);

    CGContextSetStrokeColorWithColor(context, ruleColor);
    CGContextSetLineWidth(context, 1.0);
    CGContextAddPath(context, shape);
    CGContextStrokePath(context);

    CGContextAddPath(context, shape);
    CGContextClip(context);

    CGFloat left = 44.0;
    CGFloat contentWidth = width - 88.0;
    CGRect badgeRect = CGRectMake(left, height - 80.0, [self.badge isEqualToString:@"MDX"] ? 57.0 : 46.0, 28.0);
    CGPathRef badgePath = CGPathCreateWithRoundedRect(badgeRect, 6.0, 6.0, NULL);
    CGContextSetFillColorWithColor(context, badgeColor);
    CGContextAddPath(context, badgePath);
    CGContextFillPath(context);
    CGPathRelease(badgePath);

    CGContextSetFillColorWithColor(context, inkColor);
    CTFontRef badgeFont = CTFontCreateWithName(CFSTR("AvenirNext-Bold"), 16.0, NULL);
    NSAttributedString *badgeAttr = attributedLine(self.badge, badgeFont);
    CTLineRef badgeLine = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)badgeAttr);
    CGRect badgeBounds = CTLineGetBoundsWithOptions(badgeLine, kCTLineBoundsUseGlyphPathBounds);
    CGContextSetTextMatrix(context, CGAffineTransformIdentity);
    CGContextSetTextPosition(context, CGRectGetMidX(badgeRect) - CGRectGetMidX(badgeBounds),
                             CGRectGetMidY(badgeRect) - CGRectGetMidY(badgeBounds));
    CTLineDraw(badgeLine, context);
    CFRelease(badgeLine);
    CFRelease(badgeFont);

    CTFontRef titleFont = CTFontCreateWithName(CFSTR("Charter-Bold"), 34.0, NULL);
    NSAttributedString *titleAttr = attributedLine(self.title, titleFont);
    CTFramesetterRef titleFS = CTFramesetterCreateWithAttributedString((__bridge CFAttributedStringRef)titleAttr);
    CGSize measuredTitle = CTFramesetterSuggestFrameSizeWithConstraints(titleFS, CFRangeMake(0, 0), NULL,
                                                                        CGSizeMake(contentWidth, 1000.0), NULL);
    CGFloat titleHeight = MIN(82.0, ceil(measuredTitle.height) + 4.0);
    CGFloat ruleY = height - 112.0 - titleHeight;
    drawCTFrame(titleFS, CGRectMake(left, ruleY + 17.0, contentWidth, titleHeight), context);
    CFRelease(titleFS);
    CFRelease(titleFont);

    CGContextSetStrokeColorWithColor(context, ruleColor);
    CGContextMoveToPoint(context, left, ruleY);
    CGContextAddLineToPoint(context, width - left, ruleY);
    CGContextStrokePath(context);

    CTFontRef bodyFont = CTFontCreateWithName(CFSTR("Charter-Roman"), 18.0, NULL);
    CTFontRef codeFont = CTFontCreateWithName(CFSTR("Menlo-Regular"), 15.0, NULL);
    CGFloat top = ruleY - 22.0;
    for (SMThumbnailLine *line in self.lines) {
        if (top <= 54.0) break;
        CTFontRef font = line.isCode ? codeFont : bodyFont;
        NSAttributedString *attr = attributedLine(line.text, font);
        CTFramesetterRef fs = CTFramesetterCreateWithAttributedString((__bridge CFAttributedStringRef)attr);
        CFRange fit = CFRangeMake(0, 0);
        CGFloat textWidth = contentWidth - (line.isCode ? 16.0 : 0.0);
        CGSize measured = CTFramesetterSuggestFrameSizeWithConstraints(fs, CFRangeMake(0, 0), NULL,
                                                                       CGSizeMake(textWidth, 10000.0), &fit);
        CGFloat available = top - 48.0;
        CGFloat lineHeight = line.isCode ? 22.0 : 25.0;
        CGFloat blockHeight = MIN(ceil(measured.height / lineHeight) * lineHeight + 4.0, available);
        if (blockHeight < lineHeight) {
            CFRelease(fs);
            break;
        }
        if (line.isCode) {
            CGContextSetFillColorWithColor(context, codeColor);
            CGContextFillRect(context, CGRectMake(left, top - blockHeight, contentWidth, blockHeight));
        }
        CGContextSetFillColorWithColor(context, inkColor);
        drawCTFrame(fs, CGRectMake(left + (line.isCode ? 8.0 : 0.0), top - blockHeight, textWidth, blockHeight), context);
        CFRelease(fs);
        top -= blockHeight + (line.isCode ? 0.0 : 8.0);
    }
    CFRelease(bodyFont);
    CFRelease(codeFont);

    CGPathRelease(shape);
    CGContextRestoreGState(context);
    CGColorRelease(paperColor);
    CGColorRelease(ruleColor);
    CGColorRelease(codeColor);
    CGColorRelease(inkColor);
    CGColorRelease(badgeColor);
    CGColorRelease(shadowColor);
}

@end
