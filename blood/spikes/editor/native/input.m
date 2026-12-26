#include <sys/resource.h>
#include <stdint.h>

uint64_t typing_peak(void) {
    struct rusage usage;
    return getrusage(RUSAGE_SELF, &usage) == 0 ? usage.ru_maxrss : 0;
}

#import <AppKit/AppKit.h>

// Test only. Use the same headless client attachment as ui/round21_field_tests.
@interface NSView (TypingProbe)
@property(nonatomic, assign) uint64_t shellHandle;
@end

static NSView<NSTextInputClient> *view;

uint64_t typing_send(uint64_t host, uint64_t action, const uint8_t *bytes, uint64_t n) {
    @autoreleasepool {
        if (!view) {
            Class cls = NSClassFromString(@"UiMetalView");
            view = [[cls alloc] initWithFrame:NSMakeRect(0, 0, 880, 600)];
            if (!view) return 0;
            view.shellHandle = host;
        }
        NSString *s = [[NSString alloc] initWithBytes:bytes length:n encoding:NSUTF8StringEncoding];
        NSRange current = NSMakeRange(NSNotFound, 0);
        if (action == 0) {
            [view insertText:s replacementRange:current];
        } else if (action == 1) {
            [view setMarkedText:s selectedRange:NSMakeRange(s.length, 0) replacementRange:current];
            return view.hasMarkedText && view.markedRange.length == s.length;
        } else {
            [view unmarkText];
        }
        return !view.hasMarkedText;
    }
}

uint64_t typing_rect(float x, float y, float w, float h, uint64_t anchor) {
    @autoreleasepool {
        NSRange sel = view.selectedRange;
        NSRect r = [view firstRectForCharacterRange:sel actualRange:NULL];
        fprintf(stderr, "rect %.2f %.2f %.2f %.2f utf16 %lu\n",
                r.origin.x, r.origin.y, r.size.width, r.size.height, sel.location);
        return view.markedRange.location == anchor && sel.location == NSMaxRange(view.markedRange)
            && NSEqualRects(r, NSMakeRect(x, y, w, h));
    }
}
