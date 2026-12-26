#import <AppKit/AppKit.h>
extern NSView<NSTextInputClient> *blood_ui_editor_view(uint64_t);
@interface NSView (InputProbe)
- (void)editorBlur;
@end

uint64_t typing_send(uint64_t host, uint64_t op, uint64_t at, uint64_t len, const void *p, uint64_t n) {
    @autoreleasepool {
        NSView<NSTextInputClient> *v = blood_ui_editor_view(host);
        NSString *s = [[NSString alloc] initWithBytes:p length:n encoding:NSUTF8StringEncoding];
        NSRange r = NSMakeRange(at,len);
        if (op == 1) [v insertText:s replacementRange:r];
        else if (op == 2) [v setMarkedText:s selectedRange:NSMakeRange(s.length,0) replacementRange:r];
        else if (op == 3) [v unmarkText];
        else if (op == 4) [v editorBlur];
        else if (op == 5) [v setAccessibilitySelectedTextRange:r];
        else if (op == 6) {
            NSMutableAttributedString *a = [[NSMutableAttributedString alloc] initWithString:s];
            [a addAttribute:NSUnderlineStyleAttributeName value:@1 range:NSMakeRange(0,1)];
            [a addAttribute:NSUnderlineStyleAttributeName value:@2 range:NSMakeRange(1,1)];
            [a addAttribute:NSMarkedClauseSegmentAttributeName value:@7 range:NSMakeRange(1,1)];
            [v setMarkedText:a selectedRange:NSMakeRange(1,1) replacementRange:r];
        } else if (op == 7) {
            NSRange actual;
            NSAttributedString *part = [v attributedSubstringForProposedRange:r actualRange:&actual];
            return [part.string isEqual:s] && actual.location == at && actual.length == s.length;
        } else if (op == 8) {
            return [v.accessibilityValue isEqual:s] && NSEqualRanges(v.accessibilitySelectedTextRange,r);
        } else if (op == 9) {
            return NSEqualRanges(v.markedRange,r) && [v.validAttributesForMarkedText containsObject:NSUnderlineStyleAttributeName];
        } else if (op == 10) {
            [v doCommandBySelector:@selector(cancelOperation:)];
        } else if (op == 11) {
            return [v.accessibilityValue isEqual:s];
        } else if (op == 12) {
            [v doCommandBySelector:@selector(insertNewline:)];
        }
        return v.selectedRange.location;
    }
}

uint64_t typing_check(uint64_t host, uint64_t at, uint64_t line, float x, float y, const void *p, uint64_t n) {
    @autoreleasepool {
        NSView<NSTextInputClient> *v = blood_ui_editor_view(host);
        NSString *s = [[NSString alloc] initWithBytes:p length:n encoding:NSUTF8StringEncoding];
        if (![v.accessibilityRole isEqual:NSAccessibilityTextAreaRole] || !v.isAccessibilityElement) return 1;
        if (![v.accessibilityValue isEqual:s] || (NSUInteger)v.accessibilityNumberOfCharacters != s.length) return 2;
        if (!NSEqualRanges(v.accessibilitySelectedTextRange, v.selectedRange)) return 3;
        NSRange r = NSMakeRange(at,0), actual;
        NSRect rect = [v firstRectForCharacterRange:r actualRange:&actual];
        if (!NSEqualRanges(r,actual) || fabs(rect.origin.x-x) > .01 || fabs(rect.origin.y-y) > .01 ||
            rect.size.width != 1.5 || rect.size.height != 21) return 4;
        if (!NSEqualRects(rect,[v accessibilityFrameForRange:r])) return 5;
        if ([v characterIndexForPoint:rect.origin] != at || [v accessibilityRangeForPosition:rect.origin].location != at) return 6;
        if ([v accessibilityLineForIndex:at] != (NSInteger)line) return 7;
        NSRange span = [s lineRangeForRange:r];
        if (!NSEqualRanges([v accessibilityRangeForLine:line],span)) return 8;
        if (![[v accessibilityStringForRange:span] isEqual:[s substringWithRange:span]]) return 9;
        if (!NSEqualRanges(v.accessibilityVisibleCharacterRange, NSMakeRange(0,s.length))) return 10;
        if (at > 0 && line == 0 && y > 26) {
            NSRange whole = NSMakeRange(0,at);
            NSRect first = [v firstRectForCharacterRange:whole actualRange:&actual];
            if (actual.length >= at || !actual.length || first.origin.y != 26 ||
                [v accessibilityFrameForRange:whole].size.height <= 21) return 11;
        }
        return 0;
    }
}
