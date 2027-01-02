#import "PreviewPictures.h"
#import "PreviewSource.h"
#import <CoreText/CoreText.h>
#import <ImageIO/ImageIO.h>

static const NSUInteger SMMaxImageFileBytes = 2 * 1024 * 1024;
static const NSUInteger SMTotalImageByteBudget = 4 * 1024 * 1024;
static const NSUInteger SMTotalImagePixelBudget = 16777216;

@interface SMPreviewPictures ()
@property (nonatomic, strong, nullable) NSURL *folder;
@property (nonatomic) BOOL dark;
@property (nonatomic, readwrite) NSUInteger remainingBytes;
@property (nonatomic, readwrite) NSUInteger remainingPixels;
@end

@implementation SMPreviewPictures

- (instancetype)initWithFolder:(nullable NSURL *)folder
                          dark:(BOOL)dark
                    deadlineMs:(double)deadlineMs {
    if ((self = [super init])) {
        _folder = folder;
        _dark = dark;
        _deadlineMs = deadlineMs;
        _remainingBytes = SMTotalImageByteBudget;
        _remainingPixels = SMTotalImagePixelBudget;
    }
    return self;
}

static void splitTarget(NSString *raw, NSString **pathOut, NSString **fragOut) {
    NSString *s = [raw stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
    if ([s hasPrefix:@"<"] && [s hasSuffix:@">"] && s.length >= 2) {
        s = [s substringWithRange:NSMakeRange(1, s.length - 2)];
    }
    NSRange hash = [s rangeOfString:@"#"];
    if (hash.location != NSNotFound) {
        *pathOut = [s substringToIndex:hash.location];
        *fragOut = [s substringFromIndex:hash.location + 1];
    } else {
        *pathOut = s;
        *fragOut = @"";
    }
    // Strip query string if present on local path.
    NSRange q = [*pathOut rangeOfString:@"?"];
    if (q.location != NSNotFound) {
        *pathOut = [*pathOut substringToIndex:q.location];
    }
}

- (BOOL)isHiddenTarget:(NSString *)rawTarget {
    NSString *path = nil, *frag = nil;
    splitTarget(rawTarget, &path, &frag);
    if (self.dark) return [frag isEqualToString:@"gh-light-mode-only"];
    return [frag isEqualToString:@"gh-dark-mode-only"];
}

static BOOL isAllowedImageType(CFStringRef uti) {
    if (!uti) return NO;
    return CFStringCompare(uti, CFSTR("public.png"), 0) == kCFCompareEqualTo ||
           CFStringCompare(uti, CFSTR("public.jpeg"), 0) == kCFCompareEqualTo ||
           CFStringCompare(uti, CFSTR("com.compuserve.gif"), 0) == kCFCompareEqualTo ||
           CFStringCompare(uti, CFSTR("org.webmproject.webp"), 0) == kCFCompareEqualTo;
}

- (nullable NSImage *)loadLocalImageForTarget:(NSString *)rawTarget nowMs:(double)nowMs {
    if (!self.folder) return nil;
    if (nowMs + 100.0 >= self.deadlineMs) return nil;
    if (self.remainingBytes == 0 || self.remainingPixels == 0) return nil;
    if ([self isHiddenTarget:rawTarget]) return nil;

    NSString *path = nil, *frag = nil;
    splitTarget(rawTarget, &path, &frag);
    if (path.length == 0) return nil;
    if ([path hasPrefix:@"/"] || [path hasPrefix:@"//"]) return nil;
    if ([path rangeOfString:@"://"].location != NSNotFound) return nil;
    if ([path rangeOfString:@":"].location != NSNotFound) return nil;
    if ([path rangeOfString:@"\0"].location != NSNotFound) return nil;

    NSString *decoded = path.stringByRemovingPercentEncoding ?: path;
    if ([decoded hasPrefix:@"/"] || [decoded rangeOfString:@"\0"].location != NSNotFound) return nil;
    for (NSString *comp in decoded.pathComponents) {
        if ([comp isEqualToString:@".."]) return nil;
    }

    NSURL *fileURL = [self.folder URLByAppendingPathComponent:decoded];
    NSUInteger limit = MIN(self.remainingBytes, SMMaxImageFileBytes);
    NSData *data = SMReadRegularFile(fileURL, limit + 1, nil);
    if (!data || data.length == 0 || data.length > limit) return nil;

    CGImageSourceRef src = CGImageSourceCreateWithData((__bridge CFDataRef)data, NULL);
    if (!src) return nil;

    CFStringRef kind = CGImageSourceGetType(src);
    if (!isAllowedImageType(kind)) {
        CFRelease(src);
        return nil;
    }

    CFDictionaryRef props = CGImageSourceCopyPropertiesAtIndex(src, 0, NULL);
    if (!props) {
        CFRelease(src);
        return nil;
    }
    NSNumber *wNum = ((__bridge NSDictionary *)props)[(__bridge id)kCGImagePropertyPixelWidth];
    NSNumber *hNum = ((__bridge NSDictionary *)props)[(__bridge id)kCGImagePropertyPixelHeight];
    NSInteger w = wNum.integerValue;
    NSInteger h = hNum.integerValue;
    CFRelease(props);

    if (w <= 0 || h <= 0 || (NSUInteger)w > self.remainingPixels / (NSUInteger)h) {
        CFRelease(src);
        return nil;
    }

    NSDictionary *opts = @{
        (__bridge id)kCGImageSourceCreateThumbnailFromImageAlways: @YES,
        (__bridge id)kCGImageSourceCreateThumbnailWithTransform: @YES,
        (__bridge id)kCGImageSourceThumbnailMaxPixelSize: @1200,
    };
    CGImageRef cgImg = CGImageSourceCreateThumbnailAtIndex(src, 0, (__bridge CFDictionaryRef)opts);
    CFRelease(src);
    if (!cgImg) return nil;

    self.remainingBytes -= data.length;
    self.remainingPixels -= (NSUInteger)w * (NSUInteger)h;

    NSSize pxSize = NSMakeSize((CGFloat)CGImageGetWidth(cgImg), (CGFloat)CGImageGetHeight(cgImg));
    NSImage *img = [[NSImage alloc] initWithCGImage:cgImg size:pxSize];
    CGImageRelease(cgImg);
    return img;
}

+ (NSImage *)quietEmptyFrameWithLabel:(NSString *)label
                             maxWidth:(CGFloat)maxWidth
                              palette:(SMPreviewPalette)palette {
    CGFloat w = MIN(MAX(220.0, maxWidth), 460.0);
    CGFloat h = 68.0;
    NSSize size = NSMakeSize(w, h);
    NSString *caption = label.length > 0 ? label : @"Image";
    if (caption.length > 64) {
        caption = [[caption substringToIndex:61] stringByAppendingString:@"…"];
    }

    // Eagerly render into an immutable CGImage at 2x so the NSImage is 100% thread-safe.
    size_t pw = (size_t)ceil(w * 2.0);
    size_t ph = (size_t)ceil(h * 2.0);
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef ctx = CGBitmapContextCreate(NULL, pw, ph, 8, pw * 4, cs,
                                             (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    if (!ctx) {
        CGColorSpaceRelease(cs);
        return [[NSImage alloc] initWithSize:size];
    }
    CGContextScaleCTM(ctx, 2.0, 2.0);

    CGRect boxRect = CGRectInset(CGRectMake(0, 0, w, h), 1.0, 1.0);
    CGPathRef box = CGPathCreateWithRoundedRect(boxRect, 7.0, 7.0, NULL);
    CGColorRef fillC = SMCGColorCreateRGB(palette.codeBack);
    CGColorRef borderC = SMCGColorCreateRGB(palette.border);
    CGColorRef mutedC = SMCGColorCreateRGB(palette.muted);

    CGContextAddPath(ctx, box);
    CGContextSetFillColorWithColor(ctx, fillC);
    CGContextFillPath(ctx);
    CGContextAddPath(ctx, box);
    CGContextSetStrokeColorWithColor(ctx, borderC);
    CGContextSetLineWidth(ctx, 1.0);
    CGContextStrokePath(ctx);
    CGPathRelease(box);

    // Measure label with CoreText (100% thread-safe off main thread).
    CTFontRef ctFont = CTFontCreateUIFontForLanguage(kCTFontUIFontSystem, 12.5, NULL);
    NSDictionary *attrs = @{
        (id)kCTFontAttributeName: (__bridge id)ctFont,
        (id)kCTForegroundColorAttributeName: (__bridge id)mutedC,
    };
    NSAttributedString *attrStr = [[NSAttributedString alloc] initWithString:caption attributes:attrs];
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)attrStr);
    CGFloat ascent = 0, descent = 0, leading = 0;
    double textW = CTLineGetTypographicBounds(line, &ascent, &descent, &leading);
    CGFloat maxTextW = w - 48.0;
    if (textW > maxTextW) textW = maxTextW;

    CGFloat iconW = 16.0, iconH = 12.0, gap = 8.0;
    CGFloat totalW = iconW + gap + (CGFloat)textW;
    CGFloat startX = MAX(14.0, floor((w - totalW) * 0.5));
    CGFloat midY = floor(h * 0.5);

    CGRect iconRect = CGRectMake(startX, midY - iconH * 0.5, iconW, iconH);
    CGPathRef iconPath = CGPathCreateWithRoundedRect(iconRect, 2.0, 2.0, NULL);
    CGContextAddPath(ctx, iconPath);
    CGContextSetStrokeColorWithColor(ctx, mutedC);
    CGContextSetLineWidth(ctx, 1.1);
    CGContextStrokePath(ctx);
    CGPathRelease(iconPath);

    CGContextBeginPath(ctx);
    CGContextMoveToPoint(ctx, CGRectGetMinX(iconRect) + 2.5, CGRectGetMinY(iconRect) + 2.0);
    CGContextAddLineToPoint(ctx, CGRectGetMinX(iconRect) + 6.5, CGRectGetMinY(iconRect) + 7.5);
    CGContextAddLineToPoint(ctx, CGRectGetMinX(iconRect) + 10.0, CGRectGetMinY(iconRect) + 4.0);
    CGContextAddLineToPoint(ctx, CGRectGetMinX(iconRect) + 12.0, CGRectGetMinY(iconRect) + 6.5);
    CGContextAddLineToPoint(ctx, CGRectGetMaxX(iconRect) - 2.0, CGRectGetMinY(iconRect) + 2.0);
    CGContextSetLineWidth(ctx, 1.0);
    CGContextStrokePath(ctx);

    CGContextSaveGState(ctx);
    CGContextClipToRect(ctx, CGRectMake(startX + iconW + gap, 4.0, w - (startX + iconW + gap) - 12.0, h - 8.0));
    CGContextSetTextMatrix(ctx, CGAffineTransformIdentity);
    CGContextSetTextPosition(ctx, startX + iconW + gap, midY - (ascent - descent) * 0.5);
    CTLineDraw(line, ctx);
    CGContextRestoreGState(ctx);

    CGImageRef cgImg = CGBitmapContextCreateImage(ctx);
    CFRelease(line);
    CFRelease(ctFont);
    CGColorRelease(fillC);
    CGColorRelease(borderC);
    CGColorRelease(mutedC);
    CGContextRelease(ctx);
    CGColorSpaceRelease(cs);

    NSImage *img = [[NSImage alloc] initWithCGImage:cgImg size:size];
    CGImageRelease(cgImg);
    return img;
}

@end
