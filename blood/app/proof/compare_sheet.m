// The comparison's own view on no window: no display, sheet or activation.
// Covers SAVE-232 to SAVE-235 on the Mac.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>
@interface SmTabs : NSView
@property NSColor *paper,*ink;
@end
static BOOL testBoard, privateFind;
static NSWindow *window_of(uint64_t host) { (void)host; return nil; }
static SmTabs *tabsFor(NSWindow *window) { (void)window; return nil; }
static NSString *text_of(const uint8_t *p, size_t n) { return [[NSString alloc] initWithBytes:p length:n encoding:NSUTF8StringEncoding]; }
static NSInteger showSheet(NSAlert *a, NSWindow *w, NSString *p) { (void)a; (void)w; (void)p; return 0; }
static void add(uint32_t kind, int32_t tag, uint64_t value, NSString *text) { (void)kind; (void)tag; (void)value; (void)text; }
#include "../native/review.inc"
#include "../shared/versions_tests.h"

static NSButton *button(SmVersions *v, NSString *title) {
    for (NSView *i in v.subviews)
        if ([i isKindOfClass:NSButton.class] && [((NSButton *)i).title isEqual:title]) return (NSButton *)i;
    return nil;
}
static CGFloat top(SmVersions *v, NSUInteger side) { return NSMinY(v.views[side].enclosingScrollView.contentView.bounds); }
static double place(SmVersions *v, NSUInteger side, size_t i) { return ((const double *)v.places[side].bytes)[i]; }

// With a folder as argument, also draw the view into it. Nothing goes to the screen.
static void picture(SmVersions *v, const char *folder, NSString *name) {
    if (!folder) return;
    NSBitmapImageRep *rep = [v bitmapImageRepForCachingDisplayInRect:v.bounds];
    [v cacheDisplayInRect:v.bounds toBitmapImageRep:rep];
    [[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}]
        writeToFile:[@(folder) stringByAppendingPathComponent:name] atomically:YES];
}

static BOOL contrast;
static BOOL asked_contrast(id self, SEL name) { (void)self; (void)name; return contrast; }
static BOOL underlined(SmVersions *v, NSUInteger side, NSUInteger at) {
    return [[v.views[side].textStorage attribute:NSUnderlineStyleAttributeName atIndex:at effectiveRange:NULL] intValue]==NSUnderlineStyleDouble;
}

// SAVE-235: with increased contrast a color alone does not mark a changed line.
static void check_contrast(void) {
    Method asks = class_getInstanceMethod(object_getClass(NSWorkspace.sharedWorkspace),@selector(accessibilityDisplayShouldIncreaseContrast));
    IMP before = method_setImplementation(asks,(IMP)asked_contrast);
    const uint64_t pairs[] = {5,9,5,9};
    for (int on = 0; on < 2; on++) {
        contrast = on;
        SmVersions *v = versionsView(600,NSColor.whiteColor,NSColor.blackColor,@"same\nmine\nsame\n",@"same\ndisk\nsame\n",pairs,4);
        for (NSUInteger side = 0; side < 2; side++) assert(underlined(v,side,6)==on && !underlined(v,side,1) && !underlined(v,side,11));
    }
    method_setImplementation(asks,before);
}

int main(int argc, char **argv) { @autoreleasepool {
    const char *folder = argc>1 ? argv[1] : NULL;
    check_versions();
    check_contrast();
    // Ten changed lines, each after a moon that takes two UTF-16 units. The disk also has 60 lines more at line 110.
    NSMutableString *text[2] = {[NSMutableString new],[NSMutableString new]};
    uint64_t pairs[44];
    size_t n = 0;
    for (int line = 0; line < 400; line++) {
        BOOL changed = line%40==20;
        uint64_t from[2] = {text[0].length,text[1].length};
        if (line==110) for (int i = 0; i < 60; i++) [text[1] appendString:@"only here\n"];
        else for (int side = 0; side < 2; side++)
            [text[side] appendFormat:@"\U0001F319 line %03d %@\n",line,changed ? side ? @"disk" : @"mine" : @"same"];
        if (line!=110 && !changed) continue;
        uint64_t four[] = {from[0],text[0].length,from[1],text[1].length};
        memcpy(pairs+4*n++,four,sizeof four);
    }
    assert(n==11);
    const CGFloat widths[] = {600,640,1000};
    for (int w = 0; w < 3; w++) {
        SmVersions *v = versionsView(widths[w],NSColor.whiteColor,NSColor.blackColor,text[0],text[1],pairs,44);
        assert(NSWidth(v.frame)<=widths[w]-40);
        for (NSView *one in v.subviews) {
            assert(NSContainsRect(v.bounds,one.frame));
            for (NSView *two in v.subviews) assert(one==two || !NSIntersectsRect(one.frame,two.frame));
        }
        NSRect a = v.views[0].enclosingScrollView.frame, b = v.views[1].enclosingScrollView.frame;
        assert(w ? NSMinY(a)==NSMinY(b) && NSMaxX(a)<NSMinX(b) : NSMinX(a)==NSMinX(b) && NSMinY(a)>NSMaxY(b));
        assert([[text[0] substringWithRange:v.marks[0][0].rangeValue] isEqual:@"\U0001F319 line 020 mine\n"]);
        assert([[text[1] substringWithRange:v.marks[1][0].rangeValue] isEqual:@"\U0001F319 line 020 disk\n"]);
        NSButton *next = button(v,@"Next"), *back = button(v,@"Previous");
        assert(next && back);
        for (size_t i = 0; i <= n; i++) {
            NSString *words = [NSString stringWithFormat:@"Difference %zu of 11",i%n+1];
            assert([v.position.stringValue isEqual:words]);
            for (NSUInteger side = 0; side < 2; side++) {
                CGFloat y = place(v,side,i%n*2)-top(v,side);
                assert(y>=0 && y<NSHeight(v.views[side].enclosingScrollView.contentView.bounds));
            }
            [next performClick:nil];
        }
        [back performClick:nil];
        assert([v.position.stringValue isEqual:@"Difference 1 of 11"]);
        picture(v,folder,[NSString stringWithFormat:@"mac-%d.png",(int)widths[w]]);
        // Lines without a difference stay level from either side, also behind the 60 extra lines.
        for (NSUInteger side = 0; side < 2; side++) for (size_t i = 0; i+1 < n; i++) {
            [v.views[side].enclosingScrollView.contentView scrollToPoint:NSMakePoint(0,place(v,side,i*2+1)+3)];
            assert(fabs(top(v,0)-place(v,0,i*2+1)-top(v,1)+place(v,1,i*2+1))<1.5);
        }
        NSScrollView *left = v.views[0].enclosingScrollView, *right = v.views[1].enclosingScrollView;
        [left.contentView scrollToPoint:NSMakePoint(0,versionEnd(left))];
        assert(versionEnd(right)>versionEnd(left)+500 && fabs(top(v,1)-versionEnd(right))<1);
        [right.contentView scrollToPoint:NSZeroPoint];
        assert(top(v,0)==0);
    }
    // One difference has a count and nothing to step through. No difference has neither.
    const uint64_t one[] = {4,6,4,6};
    for (size_t count = 0; count < 2; count++) {
        SmVersions *v = versionsView(1000,NSColor.whiteColor,NSColor.blackColor,@"one\nA\n",@"one\nB\n",one,count*4);
        assert([v.position.stringValue isEqual:count ? @"Difference 1 of 1" : @""]);
        assert(!button(v,@"Next") && !button(v,@"Previous"));
    }
    assert(!strcmp(versions_title(0),"The file changed on disk while you were editing."));
    assert(!strcmp(versions_title(VERSIONS_IDENTICAL|VERSIONS_KEEP),"The two versions are identical"));
    assert(!strcmp(versions_title(VERSIONS_ENDINGS),"Only the line endings differ"));
    puts("compare: ok");
} }
