// Read only. Neither the spelling checker nor a comparison window edits a note.
uint64_t sm_spelling(const uint8_t *raw, size_t n, uint64_t *ranges, size_t cap) {
    @autoreleasepool {
        NSString *s = text_of(raw,n);
        NSSpellChecker *checker = NSSpellChecker.sharedSpellChecker;
        NSUInteger start = 0, used = 0;
        while (start < s.length && used + 2 <= cap) {
            NSRange r = [checker checkSpellingOfString:s startingAt:start language:nil
                                                  wrap:NO inSpellDocumentWithTag:0 wordCount:NULL];
            if (r.location == NSNotFound || !r.length || r.location < start) break;
            ranges[used++] = r.location;
            ranges[used++] = NSMaxRange(r);
            start = NSMaxRange(r);
        }
        return used / 2;
    }
}

#include "../shared/versions.h"

@interface SmVersions : NSView
@property NSTextField *position;
@property NSColor *paper, *ink;
@property NSArray<NSTextView *> *views;
@property NSArray<NSArray<NSValue *> *> *marks;
@property NSInteger index, count;
@property BOOL scrolling;
@property NSArray<NSMutableData *> *places;
@end

// The top of the line at this place, or the bottom of the text.
static CGFloat versionY(NSTextView *text, NSUInteger at) {
    NSLayoutManager *layout = text.layoutManager;
    NSUInteger glyphs = layout.numberOfGlyphs;
    NSUInteger glyph = at < text.string.length ? [layout glyphIndexForCharacterAtIndex:at] : glyphs;
    CGFloat y = glyph < glyphs ? NSMinY([layout lineFragmentRectForGlyphAtIndex:glyph effectiveRange:NULL])
                               : NSMaxY([layout usedRectForTextContainer:text.textContainer]);
    return y + text.textContainerInset.height;
}
static CGFloat versionEnd(NSScrollView *scroll) {
    return MAX(0,NSHeight(scroll.documentView.frame)-NSHeight(scroll.contentView.bounds));
}
static void versionMove(NSScrollView *scroll, CGFloat y) {
    [scroll.contentView scrollToPoint:NSMakePoint(0,MIN(MAX(0,y),versionEnd(scroll)))];
    [scroll reflectScrolledClipView:scroll.contentView];
}

@implementation SmVersions
- (void)measure {
    NSMutableArray *places = [NSMutableArray array];
    for (NSUInteger side = 0; side < 2; side++) {
        [_views[side].layoutManager ensureLayoutForTextContainer:_views[side].textContainer];
        [_views[side] sizeToFit];
        NSMutableData *list = [NSMutableData dataWithLength:_marks[side].count*2*sizeof(double)];
        double *y = list.mutableBytes;
        for (NSValue *mark in _marks[side]) {
            *y++ = versionY(_views[side],mark.rangeValue.location);
            *y++ = versionY(_views[side],NSMaxRange(mark.rangeValue));
        }
        [places addObject:list];
    }
    self.places = places;
}
- (void)scroll:(NSNotification *)note {
    if (_scrolling || !_places) return;
    _scrolling = YES;
    NSClipView *clip = note.object;
    NSUInteger side = _views[1].enclosingScrollView.contentView == clip;
    NSScrollView *moved = _views[side].enclosingScrollView, *other = _views[!side].enclosingScrollView;
    versionMove(other,versions_follow(NSMinY(clip.bounds),_places[side].bytes,_places[!side].bytes,
        (size_t)_count*2,versionEnd(moved),versionEnd(other)));
    _scrolling = NO;
}
- (void)jump:(NSButton *)button {
    if (!_count) return;
    _scrolling = YES;
    _index = (_index + button.tag + _count) % _count;
    _position.stringValue = [NSString stringWithFormat:@"Difference %ld of %ld",(long)_index+1,(long)_count];
    for (NSUInteger i = 0; i < _views.count; i++) {
        [_views[i] setSelectedRange:NSMakeRange(_marks[i][_index].rangeValue.location,0)];
        versionMove(_views[i].enclosingScrollView,((const double *)_places[i].bytes)[_index*2]-36);
    }
    _scrolling = NO;
}
@end

static NSTextView *version(SmVersions *pair, NSRect frame, NSString *name, NSString *value,
                           const uint64_t *pairs, size_t n, NSMutableArray *marks) {
    NSTextField *label = [NSTextField labelWithString:name];
    label.textColor=pair.ink;
    label.font=[NSFont systemFontOfSize:13 weight:NSFontWeightMedium];
    label.frame = NSMakeRect(frame.origin.x,NSMaxY(frame),frame.size.width,24);
    [pair addSubview:label];
    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:frame];
    scroll.hasVerticalScroller = YES;
    NSTextView *text = [[NSTextView alloc] initWithFrame:scroll.bounds];
    text.editable = NO;
    text.automaticLinkDetectionEnabled = NO;
    text.font = [NSFont monospacedSystemFontOfSize:13 weight:NSFontWeightRegular];
    text.textContainerInset = NSMakeSize(8,8);
    text.string = value;
    text.accessibilityLabel=name;
    text.textColor=pair.ink;
    text.backgroundColor=[pair.paper blendedColorWithFraction:.04 ofColor:pair.ink];
    scroll.backgroundColor=text.backgroundColor;
    scroll.wantsLayer=YES;
    scroll.layer.cornerRadius=8;
    NSColor *mark=[pair.paper blendedColorWithFraction:.18 ofColor:pair.ink];
    text.selectedTextAttributes=@{NSForegroundColorAttributeName:pair.ink,NSBackgroundColorAttributeName:mark};
    [text.textStorage addAttribute:NSForegroundColorAttributeName value:pair.ink range:NSMakeRange(0,value.length)];
    for (size_t i=0; i+1<n; i+=4) {
        NSUInteger end=MIN(pairs[i+1],value.length), start=MIN(pairs[i],end);
        NSRange range = NSMakeRange(start,end-start);
        [marks addObject:[NSValue valueWithRange:range]];
        [text.textStorage addAttribute:NSBackgroundColorAttributeName value:mark range:range];
        if (NSWorkspace.sharedWorkspace.accessibilityDisplayShouldIncreaseContrast)
            [text.textStorage addAttribute:NSUnderlineStyleAttributeName value:@(NSUnderlineStyleDouble) range:range];
    }
    scroll.documentView = text;
    scroll.contentView.postsBoundsChangedNotifications = YES;
    [NSNotificationCenter.defaultCenter addObserver:pair selector:@selector(scroll:)
        name:NSViewBoundsDidChangeNotification object:scroll.contentView];
    [pair addSubview:scroll];
    return text;
}

// `width` is the window's. The sheet never gets wider than that.
static SmVersions *versionsView(CGFloat width, NSColor *paper, NSColor *ink, NSString *a, NSString *b,
                                const uint64_t *pairs, size_t count) {
        BOOL narrow = width <= 600;
        CGFloat height=!narrow && MAX(a.length,b.length)<300 ? 152 : 316;
        CGFloat column=narrow ? 400 : MIN(332,floor((width-60)/2));
        SmVersions *pair = [[SmVersions alloc] initWithFrame:NSMakeRect(0,0,narrow ? column : column*2+12,narrow ? 372 : height+56)];
        pair.paper=paper;
        pair.ink=ink;
        NSMutableArray *mine = [NSMutableArray array], *theirs = [NSMutableArray array];
        NSRect first = narrow ? NSMakeRect(0,204,column,144) : NSMakeRect(0,32,column,height);
        NSRect second = narrow ? NSMakeRect(0,32,column,144) : NSMakeRect(column+12,32,column,height);
        pair.views = @[version(pair,first,@"Your version",a,pairs,count,mine),
                       version(pair,second,@"On disk",b,pairs+2,count>2 ? count-2 : 0,theirs)];
        pair.marks = @[mine,theirs];
        [pair measure];
        // Trim common words from each changed group without splitting a composed character.
        for (NSUInteger i=0;i<MIN(mine.count,theirs.count);i++) {
            NSRange ma=[mine[i] rangeValue], mb=[theirs[i] rangeValue];
            if (!ma.length || !mb.length || ma.length+mb.length>65536) continue;
            NSString *x=[a substringWithRange:ma], *y=[b substringWithRange:mb];
            NSUInteger start=[x commonPrefixWithString:y options:NSLiteralSearch].length;
            NSCharacterSet *word=NSCharacterSet.alphanumericCharacterSet;
            while (start && [word characterIsMember:[x characterAtIndex:start-1]]) start--;
            NSUInteger tail=0;
            while (tail+start<MIN(x.length,y.length) && [x characterAtIndex:x.length-1-tail]==[y characterAtIndex:y.length-1-tail]) tail++;
            while (tail && [word characterIsMember:[x characterAtIndex:x.length-tail]]) tail--;
            for (NSTextView *text in pair.views) {
                NSRange group=text==pair.views.firstObject ? ma : mb;
                if (group.length<=start+tail) continue;
                NSRange inner=[text.string rangeOfComposedCharacterSequencesForRange:NSMakeRange(group.location+start,group.length-start-tail)];
                [text.textStorage removeAttribute:NSBackgroundColorAttributeName range:group];
                [text.textStorage addAttribute:NSBackgroundColorAttributeName value:text.selectedTextAttributes[NSBackgroundColorAttributeName] range:inner];
            }
        }
        pair.count = mine.count;
        pair.position = [NSTextField labelWithString:@""];
        pair.position.textColor=pair.ink;
        pair.position.frame = NSMakeRect(0,6,192,20);
        [pair addSubview:pair.position];
        for (NSInteger i=0; pair.count>1 && i<2; i++) {
            NSButton *button = [NSButton buttonWithTitle:i ? @"Next" : @"Previous" target:pair action:@selector(jump:)];
            button.frame = NSMakeRect(196+102*i,0,92,30);
            button.tag = i ? 1 : -1;
            button.enabled = YES;
            [pair addSubview:button];
        }
        [pair jump:nil];
        return pair;
}

int32_t sm_compare(uint64_t host, const uint8_t *draft, size_t n, const uint8_t *file, size_t m,
                   const uint64_t *pairs, size_t count, uint32_t flags) {
    @autoreleasepool {
        NSWindow *window = window_of(host);
        if (!window || window.attachedSheet) return 0;
        NSAlert *alert = [NSAlert new];
        alert.messageText = @(versions_title(flags));
        BOOL narrow = window.frame.size.width <= 600;
        SmVersions *pair = versionsView(NSWidth(window.frame),tabsFor(window).paper ?: NSColor.textBackgroundColor,
            tabsFor(window).ink ?: NSColor.textColor,text_of(draft,n),text_of(file,m),pairs,count);
        alert.accessoryView = pair;
        [alert addButtonWithTitle:@"Save As…"];
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:@"Use Disk Version"];
        if (flags & VERSIONS_KEEP) [alert addButtonWithTitle:@"Save My Version"];
        if (testBoard) {
            fprintf(stderr,"compare %s stacked %d\n",pair.position.stringValue.UTF8String,narrow);
            const char *path = getenv("SMD_COMPARE_PICTURE");
            if (path) {
                showSheet(alert,window,@(path));
            }
            return 0;
        }
        NSInteger choice = showSheet(alert,window,nil) - NSAlertFirstButtonReturn;
        return choice == 0 ? 53 : choice == 2 ? 61 : choice == 3 ? 60 : 0;
    }
}

// A reply is only a proposal. Blood rechecks the revision and caret before editing.
static char CorrectionKey;
void sm_check_word(uint64_t host, uint64_t rev, const uint8_t *bytes, size_t n) {
    NSWindow *window = window_of(host);
    if (!window || !n) return;
    NSString *s = text_of(bytes,n);
    NSTextCheckingTypes types = 0;
    if (NSSpellChecker.automaticSpellingCorrectionEnabled) types |= NSTextCheckingTypeCorrection;
    if (NSSpellChecker.automaticTextReplacementEnabled) types |= NSTextCheckingTypeReplacement;
    if (NSSpellChecker.automaticQuoteSubstitutionEnabled) types |= NSTextCheckingTypeQuote;
    __weak NSWindow *weakWindow = window;
    void (^offer)(NSRange,NSString *) = ^(NSRange range,NSString *value) {
        if (!value.length || NSMaxRange(range)>s.length) return;
        dispatch_async(dispatch_get_main_queue(), ^{
            NSWindow *w = weakWindow;
            if (!w || window_of(host)!=w) return;
            NSString *changed = [s stringByReplacingCharactersInRange:range withString:value];
            objc_setAssociatedObject(w,&CorrectionKey,@[@(rev),changed],OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            add(1,168,host,nil);
        });
    };
    if (testBoard) {
        if ([s isEqual:@"teh "]) offer(NSMakeRange(0,3),@"the");
        return;
    }
    if (!types) return;
    [NSSpellChecker.sharedSpellChecker requestCheckingOfString:s range:NSMakeRange(0,s.length)
        types:types options:nil inSpellDocumentWithTag:0
        completionHandler:^(NSInteger sequence, NSArray<NSTextCheckingResult *> *results, NSOrthography *ortho, NSInteger words) {
            (void)sequence; (void)ortho; (void)words;
            for (NSTextCheckingResult *r in results) {
                if (!(r.resultType & types) || !r.range.length) continue;
                NSUInteger end = NSMaxRange(r.range);
                if (end == s.length || (end+1 == s.length && r.resultType!=NSTextCheckingTypeQuote)) {
                    offer(r.range,r.replacementString);
                    break;
                }
            }
        }];
}

uint64_t sm_correction(uint64_t host, uint64_t rev, uint8_t *out, size_t cap) {
    NSWindow *w = window_of(host);
    NSArray *pair = objc_getAssociatedObject(w,&CorrectionKey);
    if (!pair || [pair[0] unsignedLongLongValue]!=rev) return 0;
    objc_setAssociatedObject(w,&CorrectionKey,nil,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    NSData *data = [pair[1] dataUsingEncoding:NSUTF8StringEncoding];
    if (data.length>cap) return 0;
    memcpy(out,data.bytes,data.length);
    return data.length;
}

uint64_t sm_guesses(const uint8_t *raw, size_t n, uint8_t *out, size_t cap) {
    @autoreleasepool {
        NSString *word = text_of(raw,n);
        NSSpellChecker *checker = NSSpellChecker.sharedSpellChecker;
        NSArray *words = [checker guessesForWordRange:NSMakeRange(0,word.length) inString:word
            language:checker.language inSpellDocumentWithTag:0];
        NSData *data = [[words componentsJoinedByString:@"\n"] dataUsingEncoding:NSUTF8StringEncoding];
        if (data.length>cap) return 0;
        [data getBytes:out length:data.length];
        return data.length;
    }
}

static NSString *testLearned;
void sm_learn(const uint8_t *raw, size_t n) {
    @autoreleasepool {
        if (privateFind) testLearned = text_of(raw,n);
        else [NSSpellChecker.sharedSpellChecker learnWord:text_of(raw,n)];
    }
}
uint32_t sm_learned(const uint8_t *raw, size_t n) {
    @autoreleasepool { return privateFind && [testLearned isEqual:text_of(raw,n)]; }
}
