// Exercise the production fields in a detached view. No window.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>

@interface FindHost : NSObject
@property NSView *contentView;
@property NSResponder *firstResponder;
@end
@implementation FindHost
- (BOOL)makeFirstResponder:(id)sender { (void)sender; return NO; }
@end
static FindHost *hostView;
static NSPasteboard *testFindBoard,*testBoard;
static BOOL privateFind=YES;
static NSWindow *window_of(uint64_t host) { assert(host==1); return (id)hostView; }
static CGFloat sm_top(uint64_t host) { assert(host==1); return 0; }
static void sm_wake(void) { abort(); }
static void add(int a,int b,uint64_t c,NSString *s) { abort(); }
static NSString *text_of(const uint8_t *s,size_t n) { abort(); }
NSView *blood_ui_editor_view(uint64_t host) { abort(); }
#include "../native/find.inc"

// Supply only the window's focus and undo stack. Use the native text view
// for editing and a private board for Cut and Paste.
@interface FieldEditor : NSTextView
@property NSUndoManager *history;
@end
@implementation FieldEditor
- (NSUndoManager *)undoManager { return self.history; }
@end
@interface SearchField : NSTextField
@property FieldEditor *editor;
@end
@implementation SearchField
- (NSText *)currentEditor { return self.editor; }
@end

static void fieldHistory(SmSearch *bar) {
    testBoard=[NSPasteboard pasteboardWithUniqueName];
    for (int replacement=0;replacement<2;replacement++) {
        SearchField *field=[SearchField new];
        if (replacement) bar.replacement=field; else bar.query=field;
        FieldEditor *editor=[FieldEditor new];
        editor.history=[NSUndoManager new];
        editor.history.groupsByEvent=NO;
        editor.allowsUndo=YES;
        editor.string=@"north";
        field.editor=editor;
        hostView.firstResponder=editor;
        assert(sm_field_action(1,13));
        [editor.history beginUndoGrouping];
        assert(sm_field_action(1,57) && !editor.string.length);
        [editor.history endUndoGrouping];
        assert(sm_field_action(1,54) && [editor.string isEqual:@"north"]);
        assert(sm_field_action(1,55) && !editor.string.length);
        [editor.history beginUndoGrouping];
        assert(sm_field_action(1,12) && [editor.string isEqual:@"north"]);
        [editor.history endUndoGrouping];
        assert(sm_field_action(1,62) && [editor.string isEqual:@"north"]);
        hostView.firstResponder=nil;
        assert(!sm_field_action(1,54) && [editor.string isEqual:@"north"]);
        field.editor=nil;
    }
    [testBoard releaseGlobally];
}

// Search actual UTF-8 chunks. Emoji make the character offsets different
// from both byte offsets and the number of displayed characters.
static void counts(SmSearch *bar, NSUInteger n) {
    NSString *raw=[@"" stringByPaddingToLength:n*4 withString:@"😀ab" startingAtIndex:0];
    bar.query.stringValue=@"ab";
    assert(sm_begin_search(1,0,0));
    [bar.scan.chunks addObject:[[raw dataUsingEncoding:NSUTF8StringEncoding] mutableCopy]];
    scanText(bar.scan);
    bar.scan.ready=YES;
    assert(!bar.scan.problem && bar.scan.hits.count==n);
    NSString *total=n>1000 ? @"1000+" : @(n).stringValue;
    sm_find_count(1,2,1);
    assert([bar.count.stringValue isEqual:[total stringByAppendingString:@" matches"]]);
    sm_find_count(1,4*n-2,2);
    assert(([bar.count.stringValue isEqual:[NSString stringWithFormat:@"%lu of %@",n,total]]));
}

static void checkLayout(SmSearch *bar, NSAppearanceName appearance, CGFloat size) {
    bar.appearance=[NSAppearance appearanceNamed:appearance];
    bar.count.font=[NSFont systemFontOfSize:size];
    bar.needsLayout=YES;
    for (NSNumber *n in @[@420,@445,@465,@466,@480,@520,@620,@860,@1440,@420]) {
        [bar setFrameSize:NSMakeSize(n.doubleValue,64)];
        [bar layoutSubtreeIfNeeded];
        for (NSString *message in @[@"100000 of 1000+",@"1,000,000 of 1000+",@"1000+ matches",@"Search timed out",@"Pattern too long",@"Invalid pattern",@"Search failed",@"Too many matches"]) {
            bar.count.stringValue=message;
            assert([bar.count.accessibilityValue isEqual:message]);
            NSSize need=bar.count.intrinsicContentSize;
            if (need.width>NSWidth(bar.count.frame) || need.height>NSHeight(bar.count.frame))
                fprintf(stderr,"%s needs %s in %s\n",message.UTF8String,NSStringFromSize(need).UTF8String,
                    NSStringFromSize(bar.count.frame.size).UTF8String);
            assert(need.width<=NSWidth(bar.count.frame) && need.height<=NSHeight(bar.count.frame));
        }
        for (NSButton *button in @[bar.words,bar.selection,bar.pattern,bar.exact]) {
            CGFloat wanted=button.intrinsicContentSize.width;
            if (wanted>NSWidth(button.frame)) fprintf(stderr,"%s needs %.1f got %.1f\n",
                button.title.UTF8String,wanted,NSWidth(button.frame));
            assert(wanted<=NSWidth(button.frame));
            for (NSView *other in bar.subviews)
                if (other!=button) assert(!NSIntersectsRect(button.frame,other.frame));
        }
        assert(NSWidth(bar.query.frame)>=70 && NSWidth(bar.query.frame)==NSWidth(bar.replacement.frame));
    }
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        hostView=[FindHost new];
        hostView.contentView=[[NSView alloc] initWithFrame:NSMakeRect(0,0,860,400)];
        sm_search(1,2);
        SmSearch *bar=barFor(1);
        assert(!bar.window && bar.selection.enabled && bar.subviews.count==12);
        counts(bar,1000);
        counts(bar,1001);
        counts(bar,10000);
        bar.pattern.state=NSControlStateValueOn;
        bar.query.stringValue=[@"" stringByPaddingToLength:65536 withString:@"[" startingAtIndex:0];
        assert(!sm_begin_search(1,0,0) && [bar.count.accessibilityValue isEqual:@"Pattern too long"]);
        checkLayout(bar,NSAppearanceNameAqua,12);
        checkLayout(bar,NSAppearanceNameDarkAqua,12);
        checkLayout(bar,NSAppearanceNameAccessibilityHighContrastDarkAqua,16);
        checkLayout(bar,NSAppearanceNameAccessibilityHighContrastAqua,16);
        fieldHistory(bar);
        puts("Find counts, errors and options fit before and after resize");
    }
}
