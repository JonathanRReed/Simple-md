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
@property (nonatomic) double deadlineMs;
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

    NSImage *img = [NSImage imageWithSize:size flipped:NO drawingHandler:^BOOL(NSRect dstRect) {
        NSBezierPath *box = [NSBezierPath bezierPathWithRoundedRect:NSInsetRect(dstRect, 1.0, 1.0)
                                                            xRadius:7.0
                                                            yRadius:7.0];
        [SMColorFromRGB(palette.codeBack) setFill];
        [box fill];
        [SMColorFromRGB(palette.border) setStroke];
        box.lineWidth = 1.0;
        [box stroke];

        // Quiet picture glyph on the left of the label.
        NSFont *font = [NSFont systemFontOfSize:12.5 weight:NSFontWeightRegular];
        NSDictionary *attrs = @{
            NSFontAttributeName: font,
            NSForegroundColorAttributeName: SMColorFromRGB(palette.muted),
        };
        NSSize textSize = [caption sizeWithAttributes:attrs];
        CGFloat iconW = 16.0, iconH = 12.0, gap = 8.0;
        CGFloat totalW = iconW + gap + textSize.width;
        CGFloat startX = MAX(14.0, floor((dstRect.size.width - totalW) * 0.5));
        CGFloat midY = floor(dstRect.size.height * 0.5);

        NSRect iconRect = NSMakeRect(startX, midY - iconH * 0.5, iconW, iconH);
        NSBezierPath *frame = [NSBezierPath bezierPathWithRoundedRect:iconRect xRadius:2.0 yRadius:2.0];
        [SMColorFromRGB(palette.muted) setStroke];
        frame.lineWidth = 1.1;
        [frame stroke];
        NSBezierPath *hills = [NSBezierPath bezierPath];
        [hills moveToPoint:NSMakePoint(NSMinX(iconRect) + 2.5, NSMinY(iconRect) + 2.0)];
        [hills lineToPoint:NSMakePoint(NSMinX(iconRect) + 6.5, NSMinY(iconRect) + 7.5)];
        [hills lineToPoint:NSMakePoint(NSMinX(iconRect) + 10.0, NSMinY(iconRect) + 4.0)];
        [hills lineToPoint:NSMakePoint(NSMinX(iconRect) + 12.0, NSMinY(iconRect) + 6.5)];
        [hills lineToPoint:NSMakePoint(NSMaxX(iconRect) - 2.0, NSMinY(iconRect) + 2.0)];
        hills.lineWidth = 1.0;
        [hills stroke];

        NSRect textRect = NSMakeRect(startX + iconW + gap,
                                     midY - textSize.height * 0.5,
                                     dstRect.size.width - (startX + iconW + gap) - 12.0,
                                     textSize.height + 2.0);
        [caption drawWithRect:textRect
                      options:NSStringDrawingUsesLineFragmentOrigin | NSStringDrawingTruncatesLastVisibleLine
                   attributes:attrs];
        return YES;
    }];
    return img;
}

@end
