// The editor occupies this Metal view. Hide the painted labels from AX.
- (NSAccessibilityRole)accessibilityRole {
    return self.editorBox ? NSAccessibilityTextAreaRole : [super accessibilityRole];
}
- (NSString *)accessibilityLabel { return self.editorBox ? @"Editor" : [super accessibilityLabel]; }
- (id)accessibilityValue { return self.editorBox ? [self.buffer copy] : [super accessibilityValue]; }
- (NSInteger)accessibilityNumberOfCharacters { return self.buffer.length; }
- (NSRange)accessibilitySelectedTextRange { return self.selectedRange; }
- (NSString *)accessibilitySelectedText { return [self accessibilityStringForRange:self.selectedRange]; }
- (void)setAccessibilitySelectedTextRange:(NSRange)range {
    if (self.editorBox) editor_send(self, 5, @"", NSMakeRange(0, 0), range);
}
- (NSString *)accessibilityStringForRange:(NSRange)r {
    if (r.location > self.buffer.length || r.length > self.buffer.length - r.location) return nil;
    return [self.buffer substringWithRange:r];
}
- (NSRect)accessibilityFrameForRange:(NSRange)r {
    return self.editorBox ? editor_rect(self, r, NULL, 13) : NSZeroRect;
}
- (NSRange)accessibilityRangeForPosition:(NSPoint)point {
    NSUInteger at = [self characterIndexForPoint:point];
    return at < self.buffer.length ? [self.buffer rangeOfComposedCharacterSequenceAtIndex:at] : NSMakeRange(at, 0);
}
- (NSInteger)accessibilityLineForIndex:(NSInteger)index {
    if (!self.editorBox || index < 0 || (NSUInteger)index > self.buffer.length) return NSNotFound;
    return query(self, 16, NSMakeRange(index, 0), NULL);
}
- (NSRange)accessibilityRangeForLine:(NSInteger)line {
    if (!self.editorBox || line < 0) return NSMakeRange(NSNotFound, 0);
    NSUInteger start = query(self, 17, NSMakeRange(line, 0), NULL);
    return start == NSNotFound ? NSMakeRange(start, 0) : [self.buffer lineRangeForRange:NSMakeRange(start, 0)];
}
- (NSRange)accessibilityVisibleCharacterRange {
    if (!self.editorBox) return NSMakeRange(NSNotFound, 0);
    NSUInteger a = query(self, 9, NSMakeRange(0, 0), NULL);
    return NSMakeRange(a, query(self, 10, NSMakeRange(0, 0), NULL) - a);
}
