// Native text fields and pattern matching. Only Blood may mutate the note.
extern NSView *blood_ui_editor_view(uint64_t host);
enum { Preview = 76, Replace = 77, ReplaceAll = 78, Finish = 79, Forward = 80, Backward = 81 };
// Background matching reads only immutable data copied from one revision.
@interface SmScan : NSObject
@property (atomic) BOOL cancelled;
@property NSMutableArray<NSData *> *chunks;
@property NSString *pattern, *source, *problem;
@property NSRegularExpression *regex;
@property NSArray<NSTextCheckingResult *> *hits;
@property NSRange scope;
@property BOOL literal, exact, scoped, ready;
@end
@implementation SmScan
@end

// The work of this thread alone. A busy Mac does not make a search slow.
static double worked(void) { return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID) / 1e9; }

static void scanText(SmScan *scan) {
    @autoreleasepool {
        if (scan.cancelled) return;
        NSMutableData *bytes = [NSMutableData data];
        for (NSData *chunk in scan.chunks) {
            if (scan.cancelled) return;
            [bytes appendData:chunk];
        }
        scan.chunks = nil;
        scan.source = [[NSString alloc] initWithData:bytes encoding:NSUTF8StringEncoding];
        scan.regex = [NSRegularExpression regularExpressionWithPattern:scan.pattern
            options:scan.exact ? 0 : NSRegularExpressionCaseInsensitive error:nil];
        if (!scan.regex) { scan.problem = @"Invalid pattern"; return; }
        NSRange range = scan.scoped ? scan.scope : NSMakeRange(0,scan.source.length);
        if (!scan.source || NSMaxRange(range)>scan.source.length) { scan.problem = @"Search failed"; return; }
        NSMutableArray *hits = [NSMutableArray array];
        // Only a runaway pattern gets here: new typing and Done stop a search at once.
        double end = worked() + 3;
        // Reports let a pattern be stopped between matches, but come at nearly every character: five
        // times the work in a long note. Plain words need none.
        [scan.regex enumerateMatchesInString:scan.source options:(scan.literal ? 0 : NSMatchingReportProgress) |
            NSMatchingWithTransparentBounds | NSMatchingWithoutAnchoringBounds range:range
            usingBlock:^(NSTextCheckingResult *hit, NSMatchingFlags flags, BOOL *stop) {
                if (scan.cancelled) { *stop = YES; return; }
                if ((flags & NSMatchingInternalError) || worked() > end || hits.count>=100000) {
                    scan.problem = flags & NSMatchingInternalError ? @"Search failed" :
                        hits.count>=100000 ? @"Too many matches" : @"Search timed out";
                    *stop = YES; return;
                }
                if (hit.range.length) [hits addObject:hit];
            }];
        if (!scan.problem && !scan.cancelled) scan.hits = hits;
    }
}

@interface SmSearch : NSView <NSTextFieldDelegate>
@property uint64_t host;
@property NSTextField *query, *replacement, *count;
@property NSButton *pattern, *exact, *words, *selection;
@property SmScan *scan;
@end
@implementation SmSearch
- (BOOL)isFlipped { return YES; }
- (void)invalidateScan {
    SmScan *scan = self.scan;
    if (!scan) return;
    scan.cancelled = YES;
    self.scan = nil;
    // Releasing many captures also belongs off the main thread.
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0), ^{ (void)scan.cancelled; });
}
- (void)cancelPreview { [NSObject cancelPreviousPerformRequestsWithTarget:self selector:@selector(preview) object:nil]; }
- (void)preview { if (self.superview) add(1,Preview,self.host,nil); }
- (void)request:(NSControl *)sender { [self cancelPreview]; add(1,(int)sender.tag,self.host,nil); }
- (void)controlTextDidChange:(NSNotification *)note {
    if (note.object != self.query) return;
    [self invalidateScan];
    [self cancelPreview];
    [self performSelector:@selector(preview) withObject:nil afterDelay:0.15];
}
- (BOOL)control:(NSControl *)control textView:(NSTextView *)view doCommandBySelector:(SEL)sel {
    if (sel != @selector(cancelOperation:)) return NO;
    add(1,Finish,self.host,nil);
    return YES;
}
- (void)layout {
    [super layout];
    CGFloat w = self.bounds.size.width;
    // Keep both rows aligned as the field editor grows. The same controls
    // fit the minimum window without changing size during a resize.
    // Leave the query at least 70 points. At the narrowest widths the
    // count or error can take both lines of the top row.
    CGFloat countWidth=MIN(126,MAX(78,w-340));
    CGFloat options=w-252-countWidth;
    CGFloat field=MAX(40,options-18);
    self.query.frame = NSMakeRect(12,4,field,24);
    self.replacement.frame = NSMakeRect(12,34,field,24);
    self.words.frame = NSMakeRect(options,36,96,22);
    self.selection.frame = NSMakeRect(options,6,96,22);
    self.count.preferredMaxLayoutWidth=countWidth;
    // Larger labels can wrap even at the full width. The buttons below
    // have four points to spare without changing the editor's 64-point inset.
    BOOL large=self.count.font.pointSize>13;
    self.count.frame = large ? NSMakeRect(options+100,1,countWidth,38)
                     : countWidth<126 ? NSMakeRect(options+100,1,countWidth,32)
                                      : NSMakeRect(options+100,8,countWidth,20);
    self.pattern.frame = NSMakeRect(options+100,large?40:36,60,22);
    self.exact.frame = NSMakeRect(options+162,large?40:36,41,22);
    for (NSView *v in self.subviews) {
        if (![v isKindOfClass:NSButton.class]) continue;
        if (v.tag == Forward || v.tag == Backward) v.frame = NSMakeRect(w-(v.tag==Forward?116:150),2,30,28);
        if (v.tag == Finish) v.frame = NSMakeRect(w-80,2,70,28);
        if (v.tag == Replace) v.frame = NSMakeRect(w-126,32,72,28);
        if (v.tag == ReplaceAll) v.frame = NSMakeRect(w-50,32,40,28);
    }
}
@end
static char FindKey;
static SmSearch *barFor(uint64_t host) { return objc_getAssociatedObject(window_of(host),&FindKey); }

static NSPasteboard *findBoard(void) {
    if (!privateFind) return [NSPasteboard pasteboardWithName:NSPasteboardNameFind];
    if (!testFindBoard) testFindBoard = [NSPasteboard pasteboardWithUniqueName];
    return testFindBoard;
}

uint32_t sm_find_write(const uint8_t *data, size_t n) {
    @autoreleasepool {
        if (!n || n>3*65536) return 0;
        NSString *value = text_of(data,n);
        if (!value.length || value.length>65536) return 0;
        NSPasteboard *board = findBoard();
        [board clearContents];
        return [board setString:value forType:NSPasteboardTypeString];
    }
}

uint64_t sm_find_read(uint8_t *out, size_t cap) {
    @autoreleasepool {
        // Opening Find with no selection gives ICU time to initialize
        // while the bar draws. The worker never sees the query.
        static dispatch_once_t once;
        dispatch_once(&once, ^{
            dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0), ^{
                @autoreleasepool {
                    (void)[NSRegularExpression regularExpressionWithPattern:@"." options:0 error:nil];
                }
            });
        });
        NSString *value = [findBoard() stringForType:NSPasteboardTypeString];
        if (!value.length || value.length>65536) return 0;
        NSData *data = [value dataUsingEncoding:NSUTF8StringEncoding];
        if (data.length>cap) return 0;
        memcpy(out,data.bytes,data.length);
        return data.length;
    }
}

// Find and Replace use AppKit's field editor and its own undo stack.
uint32_t sm_field_action(uint64_t host, int32_t action) {
    SmSearch *bar = barFor(host);
    NSTextView *field = (NSTextView *)(bar.query.currentEditor ?: bar.replacement.currentEditor);
    if (!field || field != window_of(host).firstResponder) return 0;
    // Menu tags match menus.blood. Zero only asks who owns focus.
    switch (action) {
        case 54: if (field.undoManager.canUndo) [field.undoManager undo]; break;
        case 55: if (field.undoManager.canRedo) [field.undoManager redo]; break;
        case 13: [field selectAll:nil]; break;
        case 10:
        case 57: {
            if (!field.selectedRange.length) break;
            NSPasteboard *board = testBoard ?: NSPasteboard.generalPasteboard;
            [board clearContents];
            NSString *selection = [field.string substringWithRange:field.selectedRange];
            if ([board setString:selection forType:NSPasteboardTypeString] && action == 57)
                [field delete:nil];
            break;
        }
        case 12: {
            NSString *value = [testBoard ?: NSPasteboard.generalPasteboard stringForType:NSPasteboardTypeString];
            if (value) [field insertText:value replacementRange:field.selectedRange];
            break;
        }
    }
    return 1;
}

void sm_find_seed(uint64_t host, const uint8_t *data, size_t n) {
    SmSearch *bar = barFor(host);
    if (!n || !bar) return;
    bar.query.stringValue = text_of(data,n);
    [bar.query selectText:nil];
    [bar preview];
}

void sm_find_count(uint64_t host, uint64_t at, uint64_t len) {
    SmSearch *bar = barFor(host);
    SmScan *scan = bar.scan;
    if (!scan.ready || scan.problem) return;
    NSUInteger count = scan.hits.count, lo=0, hi=count;
    NSString *total = count>1000 ? @"1000+" : @(count).stringValue;
    while (lo<hi) {
        NSUInteger mid=(lo+hi)/2;
        if (scan.hits[mid].range.location<at) lo=mid+1; else hi=mid;
    }
    bar.count.stringValue = lo<count && NSEqualRanges(scan.hits[lo].range,NSMakeRange(at,len))
        ? [NSString stringWithFormat:@"%lu of %@",lo+1,total]
        : [NSString stringWithFormat:@"%@ matches",total];
}

void sm_search(uint64_t host, uint32_t open) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (!w) return;
        SmSearch *bar = barFor(host);
        if (!open) {
            [bar cancelPreview];
            [bar invalidateScan];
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
                field.accessibilityLabel = field.placeholderString;
                field.delegate = bar;
                field.target = bar;
                field.action = @selector(request:);
                [bar addSubview:field];
            }
            bar.count = [NSTextField wrappingLabelWithString:@""];
            bar.count.font = [NSFont systemFontOfSize:12];
            [bar addSubview:bar.count];
            bar.pattern = [NSButton checkboxWithTitle:@"Regex" target:bar action:@selector(request:)];
            bar.exact = [NSButton checkboxWithTitle:@"Aa" target:bar action:@selector(request:)];
            bar.exact.toolTip = @"Match case";
            bar.exact.accessibilityLabel = bar.exact.toolTip;
            bar.words = [NSButton checkboxWithTitle:@"Whole words" target:bar action:@selector(request:)];
            bar.selection = [NSButton checkboxWithTitle:@"In selection" target:bar action:@selector(request:)];
            bar.selection.enabled = open == 2;
            for (NSButton *b in @[bar.pattern,bar.exact,bar.words,bar.selection]) { b.controlSize = NSControlSizeSmall; b.tag = Preview; [bar addSubview:b]; }
            NSArray *titles = @[@"Replace",@"All",@"Done",@"›",@"‹"];
            for (NSInteger i=0; i<(NSInteger)titles.count; ++i) {
                NSButton *b = [NSButton buttonWithTitle:titles[i] target:bar action:@selector(request:)];
                b.tag = Replace+i;
                if (b.tag == Forward) b.accessibilityLabel = @"Find Next";
                if (b.tag == Backward) b.accessibilityLabel = @"Find Previous";
                if (b.tag == ReplaceAll) b.accessibilityLabel = @"Replace All";
                b.controlSize = NSControlSizeSmall;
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

void sm_cancel_search(uint64_t host) { [barFor(host) invalidateScan]; }

uint32_t sm_begin_search(uint64_t host, uint64_t at, uint64_t len) {
    SmSearch *bar = barFor(host);
    [bar cancelPreview];
    [bar invalidateScan];
    NSString *pattern = bar.query.stringValue;
    if (!pattern.length) { bar.count.stringValue = @""; return 0; }
    if (pattern.length>2048) { bar.count.stringValue = @"Pattern too long"; return 0; }
    if (!bar.pattern.state) pattern = [NSRegularExpression escapedPatternForString:pattern];
    if (bar.words.state) pattern = [NSString stringWithFormat:@"(?<!\\w)(?:%@)(?!\\w)",pattern];
    SmScan *scan = [SmScan new];
    scan.pattern = pattern;
    scan.literal = !bar.pattern.state;
    scan.exact = bar.exact.state;
    scan.scoped = bar.selection.state;
    scan.scope = NSMakeRange(at,len);
    scan.chunks = [NSMutableArray array];
    bar.scan = scan;
    bar.count.stringValue = @"Searching";
    return 1;
}

// A provisional literal match can be shown before the worker finishes.
// Regex and word boundaries need context outside this short sample.
uint64_t sm_visible_matches(uint64_t host, uint64_t *positions, size_t cap) {
    SmSearch *bar = barFor(host);
    if (!bar.scan || bar.words.state || bar.pattern.state) return 0;
    NSView *view = blood_ui_editor_view(host);
    NSRange range = [view accessibilityVisibleCharacterRange];
    if (!range.length || range.location==NSNotFound) return 0;
    range.length = MIN(range.length,4096);
    if (bar.scan.scoped) range = NSIntersectionRange(range,bar.scan.scope);
    if (!range.length) return 0;
    NSString *source = [view accessibilityStringForRange:range];
    NSUInteger count = 0, start = 0;
    while (start<source.length && count+2<=cap) {
        NSRange r = [source rangeOfString:bar.query.stringValue
            options:bar.exact.state ? NSLiteralSearch : NSLiteralSearch|NSCaseInsensitiveSearch
            range:NSMakeRange(start,source.length-start)];
        if (!r.length) break;
        positions[count++] = range.location+r.location;
        start = NSMaxRange(r);
        positions[count++] = range.location+start;
    }
    return count/2;
}

uint32_t sm_search_chunk(uint64_t host, const uint8_t *data, size_t n, uint32_t last) {
    SmSearch *bar = barFor(host);
    SmScan *scan = bar.scan;
    if (!scan) return 0;
    [scan.chunks addObject:[NSData dataWithBytes:data length:n]];
    if (last) {
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0), ^{
            scanText(scan);
            dispatch_async(dispatch_get_main_queue(), ^{
                if (scan.cancelled) return;
                scan.ready = YES;
                sm_wake();
            });
        });
    }
    return 1;
}

// Only the active job can supply ranges or replacement captures.
uint64_t sm_matches(uint64_t host, uint64_t offset, uint64_t *positions, size_t cap) {
    SmSearch *bar = barFor(host);
    SmScan *scan = bar.scan;
    if (!scan) return 0;
    if (!scan.ready) return UINT64_MAX;
    NSUInteger count = scan.hits.count;
    if (!offset) bar.count.stringValue = scan.problem ?: [NSString stringWithFormat:@"%lu matches",count];
    for (NSUInteger i=0; i<cap/2 && offset+i<count; ++i) {
        NSRange r = scan.hits[offset+i].range;
        positions[2*i] = r.location;
        positions[2*i+1] = NSMaxRange(r);
    }
    return count;
}

uint32_t sm_search_ready(uint64_t host) {
    return barFor(host).scan.ready;
}

uint32_t sm_expand(uint64_t host) {
    SmSearch *bar = barFor(host);
    return bar.pattern.state && [bar.replacement.stringValue containsString:@"$"];
}

uint64_t sm_replacement(uint64_t host, uint64_t index, uint8_t *out, size_t cap) {
    SmSearch *bar = barFor(host);
    NSString *value = bar.replacement.stringValue;
    if (sm_expand(host)) {
        if (index >= bar.scan.hits.count || value.length > cap) return cap+1;
        NSTextCheckingResult *hit = bar.scan.hits[index];
        NSUInteger longest = 0;
        for (NSUInteger i=0; i<hit.numberOfRanges; ++i) longest = MAX(longest,[hit rangeAtIndex:i].length);
        if (longest && [value componentsSeparatedByString:@"$"].count-1 > cap/longest) return cap+1;
        value = [bar.scan.regex replacementStringForResult:hit inString:bar.scan.source offset:0 template:value];
    }
    NSData *data = [value dataUsingEncoding:NSUTF8StringEncoding];
    if (data.length && data.length <= cap) memcpy(out,data.bytes,data.length);
    return data.length;
}

// The main thread can alternate readers. Reuse only an identical
// pattern and options, with the caller's remaining budget on every slice.
static NSRegularExpression *readerPattern;
static NSTimeInterval readerDeadline;
uint64_t sm_search_work_ns(void) { return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID); }
uint32_t sm_pattern(const uint8_t *q, size_t n, uint32_t exact, uint64_t remaining_ns) {
    @autoreleasepool {
        readerDeadline = worked() + (double)remaining_ns / 1e9;
        if (!n || n > 2048) { readerPattern = nil; return 0; }
        NSString *query = text_of(q,n);
        NSRegularExpressionOptions options = exact ? 0 : NSRegularExpressionCaseInsensitive;
        if (readerPattern.options != options || ![readerPattern.pattern isEqualToString:query]) {
            readerPattern = [NSRegularExpression regularExpressionWithPattern:query options:options error:nil];
        }
        return readerPattern != nil;
    }
}

uint32_t sm_pattern_ranges(const uint8_t *s, size_t n, uint32_t *out, size_t cap) {
    @autoreleasepool {
        NSString *source = text_of(s,n);
        // UTF-8 bytes and UTF-16 units coincide throughout an ASCII block.
        BOOL ascii = source.length == n;
        __block NSUInteger count = 0, unit = 0, byte = 0;
        __block uint32_t failure = 0;
        [readerPattern enumerateMatchesInString:source options:NSMatchingReportProgress range:NSMakeRange(0,source.length)
            usingBlock:^(NSTextCheckingResult *hit, NSMatchingFlags flags, BOOL *stop) {
                if (flags & NSMatchingInternalError) failure = UINT32_MAX - 2;
                else if (worked() >= readerDeadline) failure = UINT32_MAX - 1;
                else if (count+2 > cap) failure = UINT32_MAX;
                if (failure) { *stop = YES; return; }
                if (!hit || !hit.range.length) return;
                NSUInteger start = hit.range.location;
                if (start < unit || NSMaxRange(hit.range) > source.length) { failure = UINT32_MAX - 2; *stop = YES; return; }
                if (ascii) {
                    out[count++] = (uint32_t)start;
                    unit = NSMaxRange(hit.range);
                    out[count++] = (uint32_t)unit;
                    return;
                }
                byte += [[source substringWithRange:NSMakeRange(unit,start-unit)] lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
                out[count++] = (uint32_t)byte;
                byte += [[source substringWithRange:hit.range] lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
                out[count++] = (uint32_t)byte;
                unit = NSMaxRange(hit.range);
            }];
        return failure ?: (uint32_t)count;
    }
}
