// Exercise both native representations without touching the general pasteboard.
#import <AppKit/AppKit.h>
#include <assert.h>
static NSPasteboard *testBoard;
static NSString *text_of(const uint8_t *s, size_t n) {
    return [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding];
}
#include "../native/rich.inc"

int main(void) {
    @autoreleasepool {
        testBoard = [NSPasteboard pasteboardWithUniqueName];
        NSString *sample = @"<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 2 1\"><text>猫</text></svg>";
        NSData *svg = [sample dataUsingEncoding:NSUTF8StringEncoding];
        assert(sm_copy_chart(svg.bytes,svg.length,NULL,0,2,1,1));
        assert([[testBoard stringForType:NSPasteboardTypeString] isEqual:sample]);
        assert([[testBoard dataForType:@"public.svg-image"] isEqual:svg]);
        uint8_t pixels[] = {255,0,0,255, 0,0,128,128};
        assert(!sm_copy_chart(NULL,0,pixels,4,2,1,1));
        assert(sm_copy_chart(NULL,0,pixels,8,2,1,1));
        NSData *png = [testBoard dataForType:NSPasteboardTypePNG];
        NSBitmapImageRep *rep = [NSBitmapImageRep imageRepWithData:png];
        assert(rep.pixelsWide==2 && rep.pixelsHigh==1);
        assert([rep colorAtX:0 y:0].redComponent>0.99);
        assert(fabs([rep colorAtX:1 y:0].alphaComponent-0.5)<0.01);
        [testBoard releaseGlobally];
    }
}
