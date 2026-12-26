// A private named pasteboard only. No window or HTML importer.
#import <AppKit/AppKit.h>
static NSPasteboard *testBoard;
static NSString *text_of(const uint8_t *s, size_t n) {
    return [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding];
}
#include "../../../app/native/rich.inc"

int main(int argc,char **argv) {
    @autoreleasepool {
        if (argc!=3) return 2;
        NSString *path=@(argv[1]);
        NSData *rtf=[NSData dataWithContentsOfFile:path];
        if ([path hasSuffix:@".html"]) {
            NSString *html=text_of(rtf.bytes,rtf.length);
            NSRange a=[html rangeOfString:@"<article>"], b=[html rangeOfString:@"</article>"];
            if (a.location==NSNotFound || b.location==NSNotFound) return 3;
            NSString *body=[html substringWithRange:NSMakeRange(a.location, NSMaxRange(b)-a.location)];
            NSData *article=[body dataUsingEncoding:NSUTF8StringEncoding];
            testBoard=[NSPasteboard pasteboardWithUniqueName];
            BOOL ok=sm_rich((const uint8_t *)"# Test",6,article.bytes,article.length,1);
            NSString *plain=[testBoard stringForType:NSPasteboardTypeString];
            NSString *markup=[testBoard stringForType:NSPasteboardTypeHTML];
            rtf=[testBoard dataForType:NSPasteboardTypeRTF];
            [testBoard releaseGlobally];
            if (!ok || ![plain isEqual:@"# Test"] || ![markup hasSuffix:body] || !rtf.length) return 7;
            if (![rtf writeToFile:[path stringByAppendingString:@".rtf"] atomically:YES]) return 4;
        }
        NSAttributedString *text=[[NSAttributedString alloc] initWithRTF:rtf documentAttributes:nil];
        if (!text.length) return 5;
        puts(text.string.UTF8String);
        NSBitmapImageRep *image=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:nil pixelsWide:720 pixelsHigh:780 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
        NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:image];
        [NSColor.whiteColor setFill];
        NSRectFill(NSMakeRect(0,0,720,780));
        [text drawWithRect:NSMakeRect(30,30,660,720) options:NSStringDrawingUsesLineFragmentOrigin|NSStringDrawingUsesFontLeading];
        NSGraphicsContext.currentContext=nil;
        return [[image representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:@(argv[2]) atomically:YES] ? 0 : 6;
    }
}
