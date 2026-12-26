// Read the text replacements and navigation from the finished file.
#import <PDFKit/PDFKit.h>
#import <CoreGraphics/CoreGraphics.h>
#include <assert.h>

int main(int argc, char **argv) {
    @autoreleasepool {
        assert(argc >= 2);
        NSURL *url = [NSURL fileURLWithPath:@(argv[1])];
        CGPDFDocumentRef file = CGPDFDocumentCreateWithURL((__bridge CFURLRef)url);
        assert(file);
        CGPDFDictionaryRef root, doc;
        CGPDFArrayRef spans;
        assert(CGPDFDictionaryGetDictionary(CGPDFDocumentGetCatalog(file),"StructTreeRoot",&root));
        if (!CGPDFDictionaryGetDictionary(root,"K",&doc)) {
            CGPDFArrayRef kids;
            assert(CGPDFDictionaryGetArray(root,"K",&kids));
            assert(CGPDFArrayGetDictionary(kids,0,&doc));
        }
        bool many = CGPDFDictionaryGetArray(doc,"K",&spans);
        size_t count = many ? CGPDFArrayGetCount(spans) : 1;
        for (size_t i=0; i<count; i++) {
            CGPDFDictionaryRef span;
            CGPDFStringRef text;
            if (many) assert(CGPDFArrayGetDictionary(spans,i,&span));
            else assert(CGPDFDictionaryGetDictionary(doc,"K",&span));
            assert(CGPDFDictionaryGetString(span,"ActualText",&text));
            NSString *value = CFBridgingRelease(CGPDFStringCopyTextString(text));
            assert(value);
            puts(value.UTF8String);
        }
        CGPDFDocumentRelease(file);
        PDFDocument *pdf = [[PDFDocument alloc] initWithURL:url];
        assert(pdf.pageCount > 0);
        if (argc == 3) {
            assert([[pdf.outlineRoot childAtIndex:0].label isEqual:@(argv[2])]);
            assert([pdf.outlineRoot childAtIndex:0].destination.page != nil);
            BOOL found = NO;
            for (PDFAnnotation *a in [pdf pageAtIndex:0].annotations)
                if ([a.URL.absoluteString isEqual:@"https://example.org/map"]) found = YES;
            assert(found);
        }
        for (NSUInteger n=0; n<pdf.pageCount; n++) {
            PDFPage *page = [pdf pageAtIndex:n];
            CGRect bounds = [page boundsForBox:kPDFDisplayBoxMediaBox];
            for (NSUInteger i=0; i<page.numberOfCharacters; i++) {
                CGRect r = [page characterBoundsAtIndex:i];
                assert(CGRectIsEmpty(r) || CGRectContainsRect(bounds,r));
            }
        }
    }
}
