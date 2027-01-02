// The main thread writes one PDF at a time, with the reader's glyph runs.
#import <PDFKit/PDFKit.h>
#import "../../pkg/ui/mac/ui_abi.h"
extern uint32_t smt_prepared(uint32_t, uint32_t, const UiGlyphRun **);
#import <ImageIO/ImageIO.h>
#include "../shared/original.h"
#include <sys/stat.h>

static NSMutableData *pdfData;
static CGContextRef pdf;
static NSMutableArray *pdfOutline;
static CGRect sheet;
static NSUInteger pageNumber;
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 270000
static CGPDFStructureElementRef pdfDocument API_AVAILABLE(macos(27.0));
#endif
static const CGFloat margin = 43.2;

uint64_t sm_language(const uint8_t *raw, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        if (!n || n > 64) return 0;
        NSString *tag = text_of(raw,n);
        NSString *pattern = @"^[a-zA-Z]{2,3}(-[a-zA-Z]{4})?(-([a-zA-Z]{2}|[0-9]{3}))?(-([a-zA-Z0-9]{5,8}|[0-9][a-zA-Z0-9]{3}))*(-[a-zA-Z0-9](-[a-zA-Z0-9]{2,8})+)*$";
        if ([tag rangeOfString:pattern options:NSRegularExpressionSearch].length != n) return 0;
        NSArray *parts = [tag.lowercaseString componentsSeparatedByString:@"-"];
        if (![NSLocale.ISOLanguageCodes containsObject:parts.firstObject]) return 0;
        NSMutableArray *base = [NSMutableArray new];
        for (NSString *part in parts) {
            if (part.length == 1) break;
            [base addObject:!base.count ? part : part.length==2 ? part.uppercaseString :
                part.length==4 ? part.capitalizedString : part];
        }
        NSData *value = [[base componentsJoinedByString:@"-"] dataUsingEncoding:NSUTF8StringEncoding];
        if (value.length > cap) return 0;
        memcpy(out,value.bytes,value.length);
        return value.length;
    }
}

// One budget per output. Count aliases of the same open file once.
static NSMutableSet *seenImages;
static NSMutableDictionary<NSArray *,NSData *> *encodedByFile;
static uint64_t uniqueBytes, encodedBytes;
static BOOL exceeded;
uint32_t sm_image_budget(uint32_t reset) {
    encodedByFile = reset ? [NSMutableDictionary new] : nil;
    seenImages = reset ? [NSMutableSet new] : nil;
    uniqueBytes = encodedBytes = 0;
    if (reset) exceeded = NO;
    return !exceeded;
}

uint64_t sm_region(uint8_t *out, size_t cap) {
    NSData *region = [NSLocale.currentLocale.regionCode dataUsingEncoding:NSASCIIStringEncoding];
    if (region.length != 2 || cap < 2) return 0;
    memcpy(out,region.bytes,2);
    return 2;
}

uint32_t sm_begin_pdf(float width, float height, const uint8_t *title, size_t n) {
    if (pdf) return 0;
    pdfData = [NSMutableData new];
    pdfOutline = [NSMutableArray new];
    sheet = CGRectMake(0, 0, width, height);
    pageNumber = 0;
    CGDataConsumerRef sink = CGDataConsumerCreateWithCFData((__bridge CFMutableDataRef)pdfData);
    if (!sink) return 0;
    pdf = CGPDFContextCreate(sink, &sheet, (__bridge CFDictionaryRef)@{(id)kCGPDFContextTitle:text_of(title,n)});
    CGDataConsumerRelease(sink);
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 270000
    if (@available(macOS 27.0, *)) {
        if (pdf) pdfDocument = CGPDFStructureElementCreate(CGPDFTagTypeDocument);
    }
#endif
    return pdf != NULL;
}

void sm_sheet(void) {
    @autoreleasepool {
        if (pageNumber) CGPDFContextEndPage(pdf);
        CGPDFContextBeginPage(pdf, NULL);
        NSString *number = [NSString stringWithFormat:@"%lu", (unsigned long)++pageNumber];
        NSAttributedString *label = [[NSAttributedString alloc] initWithString:number
            attributes:@{NSFontAttributeName:[NSFont systemFontOfSize:9], NSForegroundColorAttributeName:NSColor.darkGrayColor}];
        CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)label);
        CGContextSetTextMatrix(pdf, CGAffineTransformIdentity);
        CGContextSetTextPosition(pdf, (sheet.size.width - CTLineGetTypographicBounds(line,NULL,NULL,NULL))/2, 20);
        CTLineDraw(line, pdf);
        CFRelease(line);
    }
}

static CGFloat yTop, factor;
void sm_band(float y, float top, float scale) {
    factor = scale;
    yTop = sheet.size.height - margin - y + top * scale;
}

static CGRect onPaper(float x, float y, float w, float h) {
    return CGRectMake(margin + factor*x, yTop - factor*(y+h), w*factor, h*factor);
}

void sm_heading(const uint8_t *name, size_t n, const uint8_t *anchor, size_t m, float y) {
    CGRect rect = onPaper(0,y,1,1);
    if (m) CGPDFContextAddDestinationAtPoint(pdf,(__bridge CFStringRef)text_of(anchor,m),rect.origin);
    [pdfOutline addObject:@{(__bridge id)kCGPDFOutlineTitle:text_of(name,n),
        (__bridge id)kCGPDFOutlineDestination:@(pageNumber),
        (__bridge id)kCGPDFOutlineDestinationRect:CFBridgingRelease(CGRectCreateDictionaryRepresentation(rect))}];
}

void sm_pdf_link(const uint8_t *name, size_t n, float x, float y, float w, float h) {
    @autoreleasepool {
        NSString *address = text_of(name,n);
        if ([address hasPrefix:@"#"]) {
            CGPDFContextSetDestinationForRect(pdf,(__bridge CFStringRef)[address substringFromIndex:1],onPaper(x,y,w,h));
            return;
        }
        NSURL *url = [NSURL URLWithString:address];
        if (url) CGPDFContextSetURLForRect(pdf, (__bridge CFURLRef)url, onPaper(x,y,w,h));
    }
}

void sm_rect(float x, float y, float w, float h, uint32_t rgba, uint32_t edge, float line, float radius) {
    CGRect box = onPaper(x,y,w,h);
    CGFloat corner = MIN(radius*factor,MIN(box.size.width,box.size.height)/2);
    CGPathRef path = CGPathCreateWithRoundedRect(box,corner,corner,NULL);
    CGContextAddPath(pdf,path);
    CGPathRelease(path);
    CGContextSetRGBStrokeColor(pdf,(edge>>24)/255.,((edge>>16)&255)/255.,((edge>>8)&255)/255.,(edge&255)/255.);
    CGContextSetLineWidth(pdf,line*factor);
    CGContextSetRGBFillColor(pdf, (rgba>>24)/255., ((rgba>>16)&255)/255., ((rgba>>8)&255)/255., (rgba&255)/255.);
    CGContextDrawPath(pdf,line > 0 ? kCGPathFillStroke : kCGPathFill);
}

void sm_tick(float x, float y, float size) {
    CGRect b = onPaper(x,y,size,size);
    CGFloat w = b.size.width, a = b.origin.x, t = b.origin.y;
    CGContextSetGrayStrokeColor(pdf,1,1);
    CGContextSetLineWidth(pdf,w*0.14);
    CGContextMoveToPoint(pdf,a+w*0.18,t+w*0.50);
    CGContextAddLineToPoint(pdf,a+w*0.43,t+w*0.25);
    CGContextAddLineToPoint(pdf,a+w*0.83,t+w*0.76);
    CGContextStrokePath(pdf);
}

void sm_actual(const uint8_t *s, size_t n) {
    @autoreleasepool {
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 270000
        if (@available(macOS 27.0, *)) {
            CGPDFMarkedContentItemRef item = CGPDFContextBeginMarkedContentSequence(pdf,CGPDFTagTypeSpan);
            CGPDFStructureElementRef span = CGPDFStructureElementCreate(CGPDFTagTypeSpan);
            CGPDFStructureElementSetActualText(span,(__bridge CFStringRef)text_of(s,n));
            if (item) CGPDFStructureElementAddMarkedContentItem(span,item);
            CGPDFStructureElementAddStructureElement(pdfDocument,span);
            CGPDFStructureElementRelease(span);
            CGPDFMarkedContentItemRelease(item);
            return;
        }
#endif
        CGPDFContextBeginTag(pdf,CGPDFTagTypeSpan,(__bridge CFDictionaryRef)@{
            (__bridge id)kCGPDFTagPropertyActualText:text_of(s,n)});
    }
}

void sm_end_actual(void) {
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 270000
    if (@available(macOS 27.0, *)) {
        CGPDFContextEndMarkedContentSequence(pdf);
        return;
    }
#endif
    CGPDFContextEndTag(pdf);
}

static CGFloat channel(float v, float a) {
    v /= a;
    return v <= 0.0031308f ? 12.92*v : 1.055*pow(v,1/2.4) - 0.055;
}

void sm_line(uint32_t text, uint32_t line, float x, float base, uint32_t decoration) {
    const UiGlyphRun *runs;
    uint32_t count = smt_prepared(text, line, &runs);
    CGContextSaveGState(pdf);
    CGContextTranslateCTM(pdf, margin + factor*x, yTop - factor*base);
    CGContextScaleCTM(pdf, factor, factor);
    CGContextSetTextMatrix(pdf, CGAffineTransformIdentity);
    for (uint32_t i=0; i<count; i++) {
        const UiGlyphRun *r = &runs[i];
        const float *c = r->ink;
        if (!c[3]) continue;
        CGContextSetRGBFillColor(pdf,channel(c[0],c[3]),channel(c[1],c[3]),channel(c[2],c[3]),c[3]);
        if (!decoration) {
            CTFontDrawGlyphs(r->font,r->glyphs,r->at,r->count,pdf);
            continue;
        }
        // Keep page furniture and repeated headings out of copied body text.
        for (uint32_t j=0; j<r->count; j++) {
            CGAffineTransform at = CGAffineTransformMakeTranslation(r->at[j].x,r->at[j].y);
            CGPathRef path = CTFontCreatePathForGlyph(r->font,r->glyphs[j],&at);
            if (!path) continue;
            CGContextAddPath(pdf,path);
            CGContextFillPath(pdf);
            CGPathRelease(path);
        }
    }
    CGContextRestoreGState(pdf);
}

// Only regular raster files within the document directory. Read from
// the checked descriptor so a later rename cannot change what gets embedded.
static CGImageRef raster(const uint8_t *path, size_t n, float w, float h, NSArray **cacheKey, NSData **original) {
    if (!(w > 0 && h > 0) || memchr(path,0,n)) return NULL;
    NSString *file = text_of(path,n);
    NSData *data;
    id identity;
    BOOL svg=[file.pathExtension.lowercaseString isEqual:@"svg"];
    if ([file hasPrefix:@"web:"]) {
        data=sm_picture_data(file,&svg);
        if (!data) return NULL;
        identity=file;
    } else {
        int fd = open(file.fileSystemRepresentation,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW_ANY|O_NOCTTY);
        if (fd < 0) return NULL;
        struct stat info;
        if (fstat(fd,&info) || !S_ISREG(info.st_mode) || info.st_size <= 0 || info.st_size > 25*1024*1024) {
            close(fd);
            return NULL;
        }
        identity=@[@(info.st_dev),@(info.st_ino)];
        if (cacheKey && encodedByFile) {
            *cacheKey=@[identity,@(svg),@(w),@(h)];
            if (encodedByFile[*cacheKey]) { close(fd); return NULL; }
        }
        NSFileHandle *handle = [[NSFileHandle alloc] initWithFileDescriptor:fd closeOnDealloc:YES];
        data = [handle readDataUpToLength:(NSUInteger)info.st_size error:nil];
        [handle closeAndReturnError:nil];
        if (data.length != (NSUInteger)info.st_size) return NULL;
    }
    if (seenImages) {
        id key = identity;
        if (![seenImages containsObject:key]) {
            [seenImages addObject:key];
            uniqueBytes += data.length;
        }
        if (uniqueBytes > 64ull*1024*1024) exceeded = YES;
        if (exceeded) return NULL;
    }
    if (svg) {
        extern bool smt_draw_svg(NSData *,CGContextRef,uint32_t,uint32_t);
        CGFloat scale=MIN(2.,2048./MAX(w,h));
        uint32_t pw=MAX(1.,ceil(w*scale)),ph=MAX(1.,ceil(h*scale));
        CGColorSpaceRef rgb=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef ctx=CGBitmapContextCreate(NULL,pw,ph,8,pw*4,rgb,(CGBitmapInfo)kCGImageAlphaPremultipliedLast);
        CGColorSpaceRelease(rgb);
        if (!ctx) return NULL;
        CGImageRef result=smt_draw_svg(data,ctx,pw,ph) ? CGBitmapContextCreateImage(ctx) : NULL;
        CGContextRelease(ctx);
        return result;
    }
    CGImageSourceRef src = CGImageSourceCreateWithData((__bridge CFDataRef)data,NULL);
    if (!src) return NULL;
    NSDictionary *opts = @{(id)kCGImageSourceCreateThumbnailFromImageAlways:@YES,
        (id)kCGImageSourceCreateThumbnailWithTransform:@YES,
        (id)kCGImageSourceThumbnailMaxPixelSize:@(MIN(2048.,ceil(2*MAX(w,h))))};
    CGImageRef image = CGImageSourceCreateThumbnailAtIndex(src,0,(__bridge CFDictionaryRef)opts);
    CFRelease(src);
    if (image && original && ![file hasPrefix:@"web:"]) *original=data;
    return image;
}

// The diagram renderer supplies premultiplied RGBA, never a URL or markup.
void sm_pdf_chart(const uint8_t *pixels, size_t n, uint32_t pw, uint32_t ph, float x, float y, float w, float h) {
    if (!pw || !ph || pw>4096 || ph>4096 || n!=(size_t)pw*ph*4) return;
    CGColorSpaceRef rgb = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CFDataRef bytes = CFDataCreate(NULL,pixels,n);
    CGDataProviderRef data = CGDataProviderCreateWithCFData(bytes);
    CFRelease(bytes);
    CGImageRef image = CGImageCreate(pw,ph,8,32,pw*4,rgb,(CGBitmapInfo)kCGImageAlphaPremultipliedLast,data,NULL,false,kCGRenderingIntentDefault);
    if (image) { CGContextDrawImage(pdf,onPaper(x,y,w,h),image); CGImageRelease(image); }
    CGDataProviderRelease(data);
    CGColorSpaceRelease(rgb);
}

void sm_pdf_picture(const uint8_t *path, size_t n, float x, float y, float w, float h) {
    @autoreleasepool {
        if (sm_progress(0)) return;
        NSTimeInterval start = outputNow();
        CGImageRef image = raster(path,n,w,h,NULL,NULL);
        imageTime += outputNow()-start;
        if (!image) return;
        if (sm_progress(0)) { CGImageRelease(image); return; }
        CGContextDrawImage(pdf,onPaper(x,y,w,h),image);
        CGImageRelease(image);
    }
}

uint64_t sm_finish_pdf(void) {
    CGPDFContextEndPage(pdf);
    if (pdfOutline.count) CGPDFContextSetOutline(pdf, (__bridge CFDictionaryRef)@{(__bridge id)kCGPDFOutlineChildren:pdfOutline});
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 270000
    if (@available(macOS 27.0, *)) {
        CGPDFContextAddStructureTreeRootChild(pdf,pdfDocument);
        CGPDFStructureElementRelease(pdfDocument);
        pdfDocument = NULL;
    }
#endif
    CGPDFContextClose(pdf);
    CGContextRelease(pdf);
    pdf = NULL;
    pdfOutline = nil;
    return pdfData.length;
}

void sm_pdf_bytes(uint8_t *out, size_t cap) {
    if (cap == pdfData.length) memcpy(out,pdfData.bytes,cap);
    pdfData = nil;
}

uint32_t sm_print(const uint8_t *data, size_t n) {
    @autoreleasepool {
        PDFDocument *doc = [[PDFDocument alloc] initWithData:[NSData dataWithBytes:data length:n]];
        if (!doc.pageCount) return 3;
        NSTimeInterval loaded = outputNow();
        if (sm_output_proof()) {
            static unsigned attempts;
            const char *mode = getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
            if (!strcmp(mode,"late-print") || (!strcmp(mode,"retry") && attempts++==0)) loaded = printDeadline;
        }
        if (loaded>=printDeadline) return 2;
        if (privateFind) {
            if (sm_output_proof() && getenv("SIMPLEMD_BLOOD_PRINT_PDF")) {
                NSString *dest = [NSString stringWithUTF8String:getenv("SIMPLEMD_BLOOD_PRINT_PDF")];
                [[NSData dataWithBytes:data length:n] writeToFile:dest atomically:YES];
            }
            fprintf(stderr,"print: %s\n",doc.string.UTF8String);
            return 1;
        }
        NSPrintOperation *job = [doc printOperationForPrintInfo:NSPrintInfo.sharedPrintInfo
            scalingMode:kPDFPrintPageScaleDownToFit autoRotate:YES];
        if (!job) return 3;
        if (outputNow()>=printDeadline) return 2;
        return keepKeys(^{ return (NSModalResponse)[job runOperation]; });
    }
}

// Use the already checked bytes only for a metadata-free local bitmap.
static NSData *encodedPNG;
uint64_t sm_encode_picture(const uint8_t *path, size_t n, float w, float h) {
    @autoreleasepool {
        NSArray *key=nil;
        NSData *original=nil;
        CGImageRef image = raster(path,n,w,h,&key,&original);
        NSData *encoded=key ? encodedByFile[key] : nil;
        if (encoded) {
            if (sm_output_proof()) fprintf(stderr,"reused raster\n");
        } else {
            if (!image) return 0;
            const char *kind=original_image(original.bytes,original.length);
            if (kind) {
                NSString *url=[NSString stringWithFormat:@"data:image/%s;base64,%@",kind,
                    [original base64EncodedStringWithOptions:0]];
                encoded=[url dataUsingEncoding:NSASCIIStringEncoding];
            } else {
                NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithCGImage:image];
                NSData *png = [rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
                encoded = [png base64EncodedDataWithOptions:0];
            }
            CGImageRelease(image);
        }
        // Each appearance still costs bytes in the finished HTML.
        if (seenImages && (encodedBytes += encoded.length) > 128ull*1024*1024) {
            exceeded = YES;
            return 0;
        }
        if (key) encodedByFile[key]=encoded;
        encodedPNG=encoded;
        return encodedPNG.length;
    }
}

void sm_png_bytes(uint8_t *out, size_t cap) {
    if (cap == encodedPNG.length) memcpy(out,encodedPNG.bytes,cap);
    encodedPNG = nil;
}
