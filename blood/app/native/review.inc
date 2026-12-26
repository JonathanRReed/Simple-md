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

static NSView *version(NSString *name, NSString *value) {
    NSView *v = [[NSView alloc] initWithFrame:NSMakeRect(0,0,332,342)];
    NSTextField *label = [NSTextField labelWithString:name];
    label.frame = NSMakeRect(0,318,332,24);
    [v addSubview:label];
    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:NSMakeRect(0,0,332,316)];
    scroll.hasVerticalScroller = YES;
    NSTextView *text = [[NSTextView alloc] initWithFrame:scroll.bounds];
    text.editable = NO;
    text.automaticLinkDetectionEnabled = NO;
    text.font = [NSFont monospacedSystemFontOfSize:13 weight:NSFontWeightRegular];
    text.textContainerInset = NSMakeSize(8,8);
    text.string = value;
    scroll.documentView = text;
    [v addSubview:scroll];
    return v;
}

void sm_compare(uint64_t host, const uint8_t *draft, size_t n, const uint8_t *file, size_t m) {
    @autoreleasepool {
        NSWindow *window = window_of(host);
        if (!window || window.attachedSheet || testBoard) return;
        NSAlert *alert = [NSAlert new];
        alert.messageText = @"The file changed on disk";
        NSView *pair = [[NSView alloc] initWithFrame:NSMakeRect(0,0,676,342)];
        NSView *disk = version(@"On disk",text_of(file,m));
        [disk setFrameOrigin:NSMakePoint(344,0)];
        [pair addSubview:version(@"Your draft",text_of(draft,n))];
        [pair addSubview:disk];
        alert.accessoryView = pair;
        [alert addButtonWithTitle:@"Cancel"];
        [alert addButtonWithTitle:@"Save As…"];
        [alert addButtonWithTitle:@"Use Disk Version"];
        [alert addButtonWithTitle:@"Save My Version"];
        [alert beginSheetModalForWindow:window completionHandler:^(NSModalResponse result) {
            NSInteger index = result - NSAlertFirstButtonReturn;
            if (index >= 1 && index <= 3) add(1, index == 1 ? 53 : index == 2 ? 61 : 60,host,nil);
        }];
    }
}
