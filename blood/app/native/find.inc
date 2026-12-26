// Native text fields and pattern matching. Only Blood may mutate the note.
extern NSView *blood_ui_editor_view(uint64_t host);
enum { Preview = 76, Replace = 77, ReplaceAll = 78, Finish = 79, Forward = 80, Backward = 81 };
@interface SmSearch : NSView <NSTextFieldDelegate>
@property uint64_t host;
@property NSTextField *query, *replacement, *count;
@property NSButton *pattern, *exact;
@end
@implementation SmSearch
- (BOOL)isFlipped { return YES; }
- (void)request:(NSControl *)sender { add(1,(int)sender.tag,self.host,nil); }
- (void)controlTextDidChange:(NSNotification *)note {
    if (note.object == self.query) add(1,Preview,self.host,nil);
}
- (BOOL)control:(NSControl *)control textView:(NSTextView *)view doCommandBySelector:(SEL)sel {
    if (sel != @selector(cancelOperation:)) return NO;
    add(1,Finish,self.host,nil);
    return YES;
}
- (void)layout {
    [super layout];
    CGFloat w = self.bounds.size.width;
    self.query.frame = NSMakeRect(12,4,MAX(58,w-282),24);
    self.replacement.frame = NSMakeRect(12,34,MAX(58,w-282),24);
    self.count.frame = NSMakeRect(w-264,8,100,20);
    self.pattern.frame = NSMakeRect(w-264,36,60,22);
    self.exact.frame = NSMakeRect(w-206,36,48,22);
    for (NSView *v in self.subviews) {
        if (![v isKindOfClass:NSButton.class]) continue;
        if (v.tag == Forward || v.tag == Backward) v.frame = NSMakeRect(w-(v.tag==Forward?130:166),2,36,28);
        if (v.tag == Finish) v.frame = NSMakeRect(w-88,2,78,28);
        if (v.tag == Replace) v.frame = NSMakeRect(w-155,32,86,28);
        if (v.tag == ReplaceAll) v.frame = NSMakeRect(w-67,32,57,28);
    }
}
@end
static char FindKey;
static SmSearch *barFor(uint64_t host) { return objc_getAssociatedObject(window_of(host),&FindKey); }

void sm_search(uint64_t host, uint32_t open) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w) return;
        SmSearch *bar = barFor(host);
        if (!open) {
            [w makeFirstResponder:blood_ui_editor_view(host)];
            [bar removeFromSuperview];
            objc_setAssociatedObject(w,&FindKey,nil,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            return;
        }
        if (!bar) {
            bar = [SmSearch new];
            bar.host = host;
            bar.query = [NSTextField textFieldWithString:@""];
            bar.query.placeholderString = @"Find";
            bar.query.tag = Forward;
            bar.replacement = [NSTextField textFieldWithString:@""];
            bar.replacement.placeholderString = @"Replace with";
            bar.replacement.tag = Replace;
            for (NSTextField *field in @[bar.query,bar.replacement]) {
                field.delegate = bar;
                field.target = bar;
                field.action = @selector(request:);
                [bar addSubview:field];
            }
            bar.count = [NSTextField labelWithString:@""];
            bar.count.font = [NSFont systemFontOfSize:11];
            [bar addSubview:bar.count];
            bar.pattern = [NSButton checkboxWithTitle:@"Regex" target:bar action:@selector(request:)];
            bar.exact = [NSButton checkboxWithTitle:@"Aa" target:bar action:@selector(request:)];
            bar.exact.toolTip = @"Match case";
            for (NSButton *b in @[bar.pattern,bar.exact]) { b.tag = Preview; [bar addSubview:b]; }
            NSArray *titles = @[@"Replace",@"All",@"Done",@"›",@"‹"];
            for (NSInteger i=0; i<(NSInteger)titles.count; ++i) {
                NSButton *b = [NSButton buttonWithTitle:titles[i] target:bar action:@selector(request:)];
                b.tag = Replace+i;
                b.bezelStyle = NSBezelStylePush;
                [bar addSubview:b];
            }
            NSView *parent = w.contentView;
            bar.frame = NSMakeRect(0,parent.isFlipped ? sm_top(host) : parent.bounds.size.height-sm_top(host)-64,
                                   parent.bounds.size.width,64);
            bar.autoresizingMask = NSViewWidthSizable | (parent.isFlipped?NSViewMaxYMargin:NSViewMinYMargin);
            [parent addSubview:bar];
            objc_setAssociatedObject(w,&FindKey,bar,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
        [w makeFirstResponder:bar.query];
        [bar.query selectText:nil];
    }
}

uint64_t sm_matches(uint64_t host, uint64_t *positions, size_t cap) {
    @autoreleasepool {
        SmSearch *bar = barFor(host);
        NSString *pattern = bar.query.stringValue;
        if (!pattern.length) { bar.count.stringValue = @""; return 0; }
        if (!bar.pattern.state) pattern = [NSRegularExpression escapedPatternForString:pattern];
        NSRegularExpression *re = [NSRegularExpression regularExpressionWithPattern:pattern
            options:bar.exact.state ? 0 : NSRegularExpressionCaseInsensitive error:nil];
        if (!re) { bar.count.stringValue = @"Invalid pattern"; return 0; }
        NSString *source = [blood_ui_editor_view(host) accessibilityValue];
        __block NSUInteger count = 0;
        __block BOOL stopped = NO;
        NSTimeInterval end = NSProcessInfo.processInfo.systemUptime + 0.15;
        [re enumerateMatchesInString:source options:NSMatchingReportProgress range:NSMakeRange(0,source.length)
            usingBlock:^(NSTextCheckingResult *hit, NSMatchingFlags flags, BOOL *stop) {
                (void)flags;
                if ((!hit && NSProcessInfo.processInfo.systemUptime > end) || count+2 > cap) {
                    stopped = YES; *stop = YES; return;
                }
                if (!hit || !hit.range.length) return;
                positions[count++] = hit.range.location;
                positions[count++] = NSMaxRange(hit.range);
            }];
        bar.count.stringValue = stopped ? @"Narrow search" : [NSString stringWithFormat:@"%lu matches",count/2];
        return stopped ? 0 : count/2;
    }
}

uint64_t sm_replacement(uint64_t host, uint8_t *out, size_t cap) {
    NSData *data = [barFor(host).replacement.stringValue dataUsingEncoding:NSUTF8StringEncoding];
    if (data.length && data.length <= cap) memcpy(out,data.bytes,data.length);
    return data.length;
}

// One compiled pattern per chunk of reader work. The reader works in UTF-8.
static NSRegularExpression *readerPattern;
static NSTimeInterval readerDeadline;
uint32_t sm_pattern(const uint8_t *q, size_t n, uint32_t exact) {
    @autoreleasepool {
        readerPattern = nil;
        if (!n || n > 2048) return 0;
        readerPattern = [NSRegularExpression regularExpressionWithPattern:text_of(q,n)
            options:exact ? 0 : NSRegularExpressionCaseInsensitive error:nil];
        readerDeadline = NSProcessInfo.processInfo.systemUptime + 0.15;
        return readerPattern != nil;
    }
}

uint32_t sm_pattern_ranges(const uint8_t *s, size_t n, uint32_t *out, size_t cap) {
    @autoreleasepool {
        NSString *source = text_of(s,n);
        __block NSUInteger count = 0, unit = 0, byte = 0;
        __block BOOL stopped = NO;
        [readerPattern enumerateMatchesInString:source options:NSMatchingReportProgress range:NSMakeRange(0,source.length)
            usingBlock:^(NSTextCheckingResult *hit, NSMatchingFlags flags, BOOL *stop) {
                if (flags & NSMatchingInternalError || NSProcessInfo.processInfo.systemUptime > readerDeadline || count+2 > cap) {
                    stopped = YES; *stop = YES; return;
                }
                if (!hit || !hit.range.length) return;
                NSUInteger start = hit.range.location;
                if (start < unit || NSMaxRange(hit.range) > source.length) { stopped = YES; *stop = YES; return; }
                byte += [[source substringWithRange:NSMakeRange(unit,start-unit)] lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
                out[count++] = (uint32_t)byte;
                byte += [[source substringWithRange:hit.range] lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
                out[count++] = (uint32_t)byte;
                unit = NSMaxRange(hit.range);
            }];
        return stopped ? UINT32_MAX : (uint32_t)count;
    }
}
