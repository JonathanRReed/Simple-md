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

@interface SmVersions : NSView
@property NSTextField *position;
@property NSColor *paper, *ink;
@property NSArray<NSTextView *> *views;
@property NSArray<NSArray<NSValue *> *> *marks;
@property NSInteger index, count;
@property BOOL scrolling;
@end

@implementation SmVersions
- (void)scroll:(NSNotification *)note {
    if (_scrolling) return;
    _scrolling = YES;
    NSClipView *clip = note.object;
    for (NSTextView *text in _views) {
        NSScrollView *scroll = text.enclosingScrollView;
        if (scroll.contentView != clip) {
            [scroll.contentView scrollToPoint:clip.bounds.origin];
            [scroll reflectScrolledClipView:scroll.contentView];
        }
    }
    _scrolling = NO;
}
- (void)jump:(NSButton *)button {
    if (!_count) return;
    _scrolling = YES;
    _index = (_index + button.tag + _count) % _count;
    _position.stringValue = [NSString stringWithFormat:@"Difference %ld of %ld",(long)_index+1,(long)_count];
    for (NSUInteger i = 0; i < _views.count; i++) {
        if ((NSUInteger)_index >= _marks[i].count) continue;
        NSRange range = _marks[i][_index].rangeValue;
        [_views[i] setSelectedRange:NSMakeRange(range.location,0)];
        [_views[i] scrollRangeToVisible:range];
    }
    _scrolling = NO;
}
@end

static NSTextView *version(SmVersions *pair, NSRect frame, NSString *name, NSString *value,
                           const uint64_t *ranges, size_t n, NSMutableArray *marks) {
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
    for (size_t i=0; i+1<n; i+=2) {
        if (ranges[i+1] > value.length) break;
        NSRange range = NSMakeRange(ranges[i],ranges[i+1]-ranges[i]);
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

static NSString *normalized(NSString *s) {
    return [[s stringByReplacingOccurrencesOfString:@"\r\n" withString:@"\n"] stringByReplacingOccurrencesOfString:@"\r" withString:@"\n"];
}

int32_t sm_compare(uint64_t host, const uint8_t *draft, size_t n, const uint8_t *file, size_t m,
                   const uint64_t *left, size_t l, const uint64_t *right, size_t r) {
    @autoreleasepool {
        NSWindow *window = window_of(host);
        if (!window || window.attachedSheet) return 0;
        NSAlert *alert = [NSAlert new];
        NSString *a = text_of(draft,n), *b = text_of(file,m);
        alert.messageText = @"The file changed on disk while you were editing.";
        if ([a isEqual:b]) alert.messageText = @"The two versions are identical";
        else if ([normalized(a) isEqual:normalized(b)]) alert.messageText = @"Only the line endings differ";
        BOOL narrow = window.frame.size.width <= 600;
        CGFloat height=!narrow && MAX(a.length,b.length)<300 ? 152 : 316;
        SmVersions *pair = [[SmVersions alloc] initWithFrame:NSMakeRect(0,0,narrow ? 400 : 676,narrow ? 372 : height+56)];
        pair.paper=tabsFor(window).paper ?: NSColor.textBackgroundColor;
        pair.ink=tabsFor(window).ink ?: NSColor.textColor;
        NSMutableArray *mine = [NSMutableArray array], *theirs = [NSMutableArray array];
        NSRect first = narrow ? NSMakeRect(0,204,400,144) : NSMakeRect(0,32,332,height);
        NSRect second = narrow ? NSMakeRect(0,32,400,144) : NSMakeRect(344,32,332,height);
        pair.views = @[version(pair,first,@"Your version",a,left,l,mine),
                       version(pair,second,@"On disk",b,right,r,theirs)];
        pair.marks = @[mine,theirs];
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
        pair.count = MAX(mine.count,theirs.count);
        pair.position = [NSTextField labelWithString:@""];
        pair.position.textColor=pair.ink;
        pair.position.frame = NSMakeRect(0,4,192,22);
        [pair addSubview:pair.position];
        for (NSInteger i=0; pair.count && i<2; i++) {
            NSButton *button = [NSButton buttonWithTitle:i ? @"Next" : @"Previous" target:pair action:@selector(jump:)];
            button.frame = NSMakeRect(196+100*i,0,98,30);
            button.tag = i ? 1 : -1;
            button.enabled = pair.count > 1;
            [pair addSubview:button];
        }
        [pair jump:nil];
        alert.accessoryView = pair;
        [alert addButtonWithTitle:@"Save As…"];
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        [alert addButtonWithTitle:@"Use Disk Version"];
        [alert addButtonWithTitle:@"Save My Version"];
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
