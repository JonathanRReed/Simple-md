// Worker-local CoreText and CoreGraphics objects. No window or shared font state.
#import <CoreText/CoreText.h>
#import <Foundation/Foundation.h>

typedef struct {
    uint32_t kind, rgba;
    float x, y, w, h, a, b, line, dash;
    uint32_t start, count;
} Ink;

void sm_advances(const uint8_t *text, size_t n, float *out, size_t cap) {
    @autoreleasepool {
        NSString *s = [[NSString alloc] initWithBytes:text length:n encoding:NSUTF8StringEncoding];
        CTFontRef font = CTFontCreateWithName(CFSTR("Charter"), 100, NULL);
        NSMutableDictionary<NSString *, NSNumber *> *fallback = nil;
        for (NSUInteger i=0, j=0; i<s.length && j<cap; j++) {
            UniChar c[2] = {[s characterAtIndex:i++], 0};
            CGGlyph g[2];
            int count = 1;
            if (CFStringIsSurrogateHighCharacter(c[0]) && i<s.length) { c[1] = [s characterAtIndex:i++]; count++; }
            if (CTFontGetGlyphsForCharacters(font, c, g, count)) {
                out[j] = (float)(CTFontGetAdvancesForGlyphs(font, kCTFontOrientationHorizontal, g, NULL, count)/100);
                continue;
            }
            // Use the same fallback as the painter for CJK and other missing glyphs.
            if (!fallback) fallback = [NSMutableDictionary dictionary];
            NSString *key = [NSString stringWithCharacters:c length:count];
            NSNumber *value = fallback[key];
            if (!value) {
                NSDictionary *attr = @{(__bridge NSString *)kCTFontAttributeName:(__bridge id)font};
                NSAttributedString *str = [[NSAttributedString alloc] initWithString:key attributes:attr];
                CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)str);
                value = @(CTLineGetTypographicBounds(line, NULL, NULL, NULL)/100);
                CFRelease(line);
                fallback[key] = value;
            }
            out[j] = value.floatValue;
        }
        CFRelease(font);
    }
}

static void label(CGContextRef c, Ink p, const uint8_t *text) {
    @autoreleasepool {
        NSString *s = [[NSString alloc] initWithBytes:text+p.start length:p.count encoding:NSUTF8StringEncoding];
        if (!s) return;
        CTFontRef font = CTFontCreateWithName(CFSTR("Charter"), p.a, NULL);
        CTFontSymbolicTraits traits=(p.line>=600 ? kCTFontBoldTrait : 0) | (p.dash ? kCTFontItalicTrait : 0);
        if (traits) {
            CTFontRef styled=CTFontCreateCopyWithSymbolicTraits(font,p.a,NULL,traits,traits);
            if (styled) { CFRelease(font); font=styled; }
        }
        NSDictionary *attr = @{(__bridge NSString *)kCTFontAttributeName:(__bridge id)font,
            (__bridge NSString *)kCTForegroundColorFromContextAttributeName:@YES};
        NSAttributedString *str = [[NSAttributedString alloc] initWithString:s attributes:attr];
        CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)str);
        CGFloat w = CTLineGetTypographicBounds(line, NULL, NULL, NULL);
        CGContextSaveGState(c);
        CGContextTranslateCTM(c, p.x+p.w/2, p.y+p.h/2);
        if (p.kind == 6) CGContextRotateCTM(c, -M_PI_2);
        CGContextScaleCTM(c, 1, -1);
        CGContextSetTextMatrix(c, CGAffineTransformIdentity);
        CGContextSetTextPosition(c, (p.w-w)*p.b-p.w/2, (CTFontGetDescent(font)-CTFontGetAscent(font))/2);
        CTLineDraw(line,c);
        CGContextRestoreGState(c);
        CFRelease(line);
        CFRelease(font);
    }
}

uint32_t sm_chart(const Ink *ops, size_t n, const uint8_t *text, size_t len, uint32_t w, uint32_t h,
                  float scale, uint8_t *out, size_t cap) {
    if (!w || !h || w>4096 || h>4096 || cap<(size_t)w*h*4) return 0;
    CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef c = CGBitmapContextCreate(out,w,h,8,w*4,space,(CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    CGColorSpaceRelease(space);
    if (!c) return 0;
    CGContextTranslateCTM(c,0,h);
    CGContextScaleCTM(c,scale,-scale);
    CGContextSetLineCap(c,kCGLineCapRound);
    for (size_t i=0; i<n; i++) {
        Ink p = ops[i];
        CGFloat r=(p.rgba>>24)/255., g=((p.rgba>>16)&255)/255., b=((p.rgba>>8)&255)/255., a=(p.rgba&255)/255.;
        CGContextSetRGBFillColor(c,r,g,b,a);
        if (p.kind == 0) {
            CGPathRef path = CGPathCreateWithRoundedRect(CGRectMake(p.x,p.y,p.w,p.h),p.a,p.a,NULL);
            CGContextAddPath(c,path);
            CGContextFillPath(c);
            CGPathRelease(path);
        } else if (p.kind == 1) {
            // Rasterize each mesh together so shared edges have no seam.
            if (!p.count || p.count>n-i) { CGContextRelease(c); return 0; }
            for (size_t j=0; j<p.count; j++) {
                Ink t = ops[i+j];
                CGContextMoveToPoint(c,t.x,t.y);
                CGContextAddLineToPoint(c,t.w,t.h);
                CGContextAddLineToPoint(c,t.a,t.b);
                CGContextClosePath(c);
            }
            CGContextFillPath(c);
            i+=p.count-1;
        } else if (p.kind < 5) {
            CGContextSetRGBStrokeColor(c,r,g,b,a);
            CGContextSetLineWidth(c,p.line);
            CGFloat dash = p.dash/2;
            CGContextSetLineDash(c,0,&dash,dash>0 ? 1 : 0);
            if (p.kind == 4) CGContextAddArc(c,p.x,p.y,p.w,p.a,p.b,false);
            else {
                CGContextMoveToPoint(c,p.x,p.y);
                if (p.kind == 3) CGContextAddQuadCurveToPoint(c,p.a,p.b,p.w,p.h);
                else CGContextAddLineToPoint(c,p.w,p.h);
            }
            CGContextStrokePath(c);
        } else if ((size_t)p.start+p.count<=len) label(c,p,text);
    }
    CGContextRelease(c);
    return 1;
}
