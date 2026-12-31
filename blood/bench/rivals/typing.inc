// No clicks, Return or dialog responses.
enum { Letters = 60 };
static void ensureEditor(CGWindowID wanted) {
    check();
    [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.001]];
    systemPrompt();
    BOOL covered = NO;
    int n = windows(&covered);
    if (n > 1) finish(@"dialog", @"more than one window");
    if (!n || covered || target != wanted || NSWorkspace.sharedWorkspace.frontmostApplication.processIdentifier != app)
        finish(@"editor lost focus", nil);
}

// Ignore a blinking caret. Look for ink in at least four nearby columns of the text row.
static BOOL changed(NSData *before, NSData *after, size_t width) {
    const uint8_t *a = before.bytes, *b = after.bytes;
    if (!width || !before.length || before.length != after.length) return NO;
    unsigned columns = 0;
    for (size_t x = 0; x < width; x++) {
        unsigned pixels = 0;
        for (size_t i = x; i < before.length; i += width) {
            if (abs(a[i] - b[i]) >= 40 && ++pixels == 2) break;
        }
        columns = (columns << 1 | (pixels >= 2)) & 0xff;
        if (__builtin_popcount(columns) >= 4) return YES;
    }
    return NO;
}

// The queue serializes picture arrivals and key posts. Only the last strip and the
// one immediately before key down are needed. No recognition during the burst.
@interface LetterPictures : Pictures
@property CGRect line;
@property NSData *latest, *before;
@property double previous, posted, lastChange;
@property NSMutableArray *samples;
- (void)accept:(NSData *)strip width:(size_t)width at:(double)stamp;
@end
@implementation LetterPictures
- (instancetype)init {
    if ((self = [super init])) _samples = [NSMutableArray new];
    return self;
}
- (void)accept:(NSData *)strip width:(size_t)width at:(double)stamp {
    if (changed(_latest, strip, width)) _lastChange = stamp;
    if (_posted && stamp > _posted && changed(_before, strip, width)) {
        [_samples addObject:@{@"key_ms": @(stamp - _posted), @"step_ms": @(stamp - _previous)}];
        _posted = 0;
    }
    _previous = stamp;
    _latest = strip;
}
- (void)save:(CMSampleBufferRef)sample {
    double stamp = now();
    @autoreleasepool {
        if (self.failure || !CMSampleBufferIsValid(sample)) return;
        NSArray *info = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(sample, false);
        NSNumber *status = info.firstObject[SCStreamFrameInfoStatus];
        if (!status || (status.integerValue != SCFrameStatusComplete && status.integerValue != SCFrameStatusStarted)) return;
        CVPixelBufferRef buffer = CMSampleBufferGetImageBuffer(sample);
        if (!buffer || CVPixelBufferGetPixelFormatType(buffer) != kCVPixelFormatType_420YpCbCr8BiPlanarFullRange ||
            CVPixelBufferLockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly)) {
            self.failure = @"unexpected picture format";
            return;
        }
        size_t w = CVPixelBufferGetWidthOfPlane(buffer, 0), h = CVPixelBufferGetHeightOfPlane(buffer, 0);
        size_t stride = CVPixelBufferGetBytesPerRowOfPlane(buffer, 0);
        // Vision's origin is at the bottom left. Include a possible wrapped line.
        size_t x = MAX(0, floor(CGRectGetMinX(_line)*w) - 4);
        size_t y = MAX(0, floor((1-CGRectGetMaxY(_line))*h) - 3);
        size_t end = MIN(h, ceil((1-CGRectGetMinY(_line) + 2*_line.size.height)*h) + 4);
        if (w > MaxWidth || h > MaxHeight || x >= w || y >= end || stride < w) self.failure = @"bad typing area";
        else {
            const uint8_t *base = CVPixelBufferGetBaseAddressOfPlane(buffer, 0);
            NSMutableData *strip = [NSMutableData dataWithLength:(w-x)*(end-y)];
            for (size_t i = y; i < end; i++)
                memcpy((uint8_t *)strip.mutableBytes + (i-y)*(w-x), base + i*stride + x, w-x);
            [self accept:strip width:w-x at:stamp];
        }
        CVPixelBufferUnlockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly);
    }
}
@end

static void key(CGKeyCode code, CGEventFlags flags, LetterPictures *pictures) {
    CGEventRef down = CGEventCreateKeyboardEvent(NULL, code, true);
    CGEventRef up = CGEventCreateKeyboardEvent(NULL, code, false);
    if (!down || !up) finish(@"keyboard event unavailable", nil);
    CGEventSetFlags(down, flags);
    CGEventSetFlags(up, flags);
    if (pictures) {
        pictures.before = pictures.latest;
        pictures.posted = now();
    }
    CGEventPostToPid(app, down);
    CGEventPostToPid(app, up);
    CFRelease(down);
    CFRelease(up);
}
static void shortcut(CGWindowID wanted, CGKeyCode code, CGEventFlags flags, int wait) {
    ensureEditor(wanted);
    key(code, flags, nil);
    rest(wait);
}
static NSString *selection(CGWindowID wanted) {
    NSPasteboard *board = NSPasteboard.generalPasteboard;
    NSInteger cleared = [board clearContents];
    shortcut(wanted, 8, kCGEventFlagMaskCommand, 100); // Copy
    for (int i = 0; i < 40 && cleared == board.changeCount; i++) rest(50);
    ownCopy = board.changeCount;
    return [board stringForType:NSPasteboardTypeString];
}
static BOOL typedMiddle(NSString *text) {
    NSString *letters = [@"" stringByPaddingToLength:Letters withString:@"x" startingAtIndex:0];
    NSString *line = [NSString stringWithFormat:@"\n\nMeadow%@\n\n", letters];
    return text.length >= 2500000 + Letters + 2 &&
        [text compare:line options:NSLiteralSearch range:NSMakeRange(2500000-8, line.length)] == NSOrderedSame;
}

static void typeLetters(BOOL edit, double after) {
    CGWindowID wanted = target;
    // Only send commands once the actual note is visible in a single foreground window.
    rest(MAX(1000, t0 + MIN(after, 6000) - now()));
    double end = now() + 25000;
    ensureEditor(wanted);
    while (!snapshot(NULL)) {
        ensureEditor(wanted);
        if (now() > end) finish(@"typing note unavailable", nil);
        rest(500);
    }
#ifdef LOCAL_MAC
    // Don't read or replace someone's clipboard. Only our generated text may be left here.
    if (NSPasteboard.generalPasteboard.types.count) finish(@"clipboard in use", nil);
#endif
    CGEventFlags cmd = kCGEventFlagMaskCommand;
    if (edit) shortcut(wanted, 14, cmd, 1200); // Read or Edit, with Source selected
    shortcut(wanted, 3, cmd, 500);           // Find
    shortcut(wanted, 0, cmd, 100);           // Select the query
    [NSPasteboard.generalPasteboard clearContents];
    [NSPasteboard.generalPasteboard setString:@"meadow" forType:NSPasteboardTypeString];
    ownCopy = NSPasteboard.generalPasteboard.changeCount;
    shortcut(wanted, 9, cmd, 1200);          // Paste
    shortcut(wanted, 5, cmd, 500);           // Find Next
    shortcut(wanted, 53, 0, 300);            // Escape
    shortcut(wanted, 124, cmd, 100);         // End of line
    shortcut(wanted, 123, cmd | kCGEventFlagMaskShift, 100);
    // The lower-case query in a search field must never pass for the document.
    if (![selection(wanted) isEqual:@"Meadow"]) finish(@"middle line not selected", nil);
    shortcut(wanted, 124, 0, 300);           // Collapse at the right edge
    CGRect line;
    if (!snapshot(&line)) finish(@"middle line not visible", nil);
    ensureEditor(wanted);
    SCWindow *window = appWindow();
    if (!window) finish(@"editor window unavailable", nil);
    LetterPictures *pictures = [LetterPictures new];
    pictures.line = line;
    dispatch_queue_t queue = dispatch_queue_create("letters", DISPATCH_QUEUE_SERIAL);
    SCStream *stream = startStream(window, pictures, queue);
    for (int i = 0; i < Letters; i++) {
        double until = now() + 4000;
        __block BOOL sent = NO, received = NO;
        while (!received && !pictures.failure && now() < until) {
            if (!sent) ensureEditor(wanted);
            dispatch_sync(queue, ^{
                if (!sent && pictures.latest && now() - pictures.lastChange >= 80) {
                    key(7, 0, pictures); // x
                    sent = YES;
                }
                received = pictures.samples.count == i + 1;
            });
            if (!received) usleep(5000);
        }
        if (!received) {
            if (!pictures.failure) pictures.failure = sent ? @"no visible letter" : @"no stable typing picture";
            break;
        }
    }
    stopStream(stream, pictures, queue);
    out[@"letters"] = pictures.samples;
    if (pictures.failure) finish(pictures.failure, nil);
    shortcut(wanted, 0, cmd, 200);           // Select All after timing
    if (!typedMiddle(selection(wanted))) finish(@"typed text did not match", nil);
    finish(@"ok", nil);
}
