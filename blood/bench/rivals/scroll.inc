// ScreenCaptureKit sends a new picture when the window changes. Count refreshes
// on the display clock, including the ones for which no new picture arrived.
enum { Hz = 120 };
#define Ticks (5 * Hz)
static double hostMS(void) { return CMTimeGetSeconds(CMClockGetTime(CMClockGetHostTimeClock())) * 1000; }

@interface ScrollPictures : Pictures
@property double center, start;
@property NSData *previous;
@property BOOL blank;
@property NSMutableArray *samples, *frameIDs;
- (void)accept:(NSData *)area at:(double)stamp;
- (NSDictionary *)result;
@end

@implementation ScrollPictures
- (instancetype)init {
    if ((self = [super init])) _samples = [NSMutableArray new];
    return self;
}
- (void)accept:(NSData *)area at:(double)stamp {
    if (_previous && area.length != _previous.length) { self.failure = @"window resized"; return; }
    const uint8_t *old = _previous.bytes, *p = area.bytes;
    unsigned edges = 0, changes = 0;
    for (size_t i = 1; i < area.length; i++) {
        edges += abs(p[i] - p[i-1]) >= 35;
        changes += old && abs(p[i] - old[i]) >= 35;
    }
    _previous = area;
    BOOL empty = edges < area.length / 1000;
    if (!_start || stamp < _start) { _blank = empty; return; }
    if (stamp < _start + 5000 + 1000.0/Hz)
        [_samples addObject:@[@(stamp - _start), @(changes >= area.length / 500), @(empty)]];
}
- (void)save:(CMSampleBufferRef)sample {
    if (self.failure || !CMSampleBufferIsValid(sample)) return;
    NSArray *info = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(sample, false);
    NSNumber *status = info.firstObject[SCStreamFrameInfoStatus];
    if (!status || (status.integerValue != SCFrameStatusComplete && status.integerValue != SCFrameStatusStarted)) return;
    CVPixelBufferRef b = CMSampleBufferGetImageBuffer(sample);
    double stamp = CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(sample))*1000;
    if (!isfinite(stamp) || fabs(stamp - hostMS()) > 1000 || !b ||
        CVPixelBufferGetPixelFormatType(b) != kCVPixelFormatType_420YpCbCr8BiPlanarFullRange ||
        CVPixelBufferLockBaseAddress(b, kCVPixelBufferLock_ReadOnly)) {
        self.failure = @"invalid scrolling picture"; return;
    }
    size_t w = CVPixelBufferGetWidthOfPlane(b, 0), h = CVPixelBufferGetHeightOfPlane(b, 0);
    size_t row = CVPixelBufferGetBytesPerRowOfPlane(b, 0);
    // Sample every other pixel, away from the title, gutter, status and scroll bars.
    size_t width = w/6, height = h/4, left = w*_center - width;
    if (w > MaxWidth || h > MaxHeight || width < 25 || height < 20 || row < w || left+2*width > w)
        self.failure = @"invalid scrolling area";
    else {
        const uint8_t *base = CVPixelBufferGetBaseAddressOfPlane(b, 0);
        NSMutableData *area = [NSMutableData dataWithLength:width*height];
        uint8_t *p = area.mutableBytes;
        for (size_t y = 0; y < height; y++)
            for (size_t x = 0; x < width; x++) *p++ = base[(h/4+2*y)*row + left+2*x];
        if (_frameIDs) {
            unsigned serial = 0;
            for (int bit = 0; bit < 16; bit++)
                if (base[h/2*row + (49+2*bit)*w/128] > 127) serial |= 1u << bit;
            [_frameIDs addObject:@(serial)];
        }
        [self accept:area at:stamp];
    }
    CVPixelBufferUnlockBaseAddress(b, kCVPixelBufferLock_ReadOnly);
}
- (NSDictionary *)result {
    int still = 0, longest = 0, run = 0, empty = 0;
    BOOL blank = _blank;
    NSUInteger i = 0;
    // The start falls anywhere between two refreshes. Put the pictures in the middle of
    // their refresh, or a tiny tremble moves one into its neighbour and leaves a false gap.
    double x = 0, y = 0;
    for (NSArray *sample in _samples) {
        double turn = [sample[0] doubleValue] * Hz/1000 * 2*M_PI;
        x += cos(turn); y += sin(turn);
    }
    double first = atan2(y, x) / (2*M_PI) + .5;     // 0 to 1 refresh after the start
    if (first > .999) first = 0;
    while (i < _samples.count && [_samples[i][0] doubleValue] < first*1000/Hz) blank = [_samples[i++][2] boolValue];
    for (int tick = 1; tick <= Ticks; tick++) {
        BOOL moved = NO;
        while (i < _samples.count && [_samples[i][0] doubleValue] < (first+tick)*1000/Hz) {
            moved |= [_samples[i][1] boolValue];
            blank = [_samples[i++][2] boolValue];
        }
        if (moved) run = 0;
        else { still++; run++; longest = MAX(longest, run); }
        empty += blank;
    }
    return @{@"refreshes": @(Ticks), @"hz": @(Hz), @"still": @(still), @"still_share": @(still/(double)Ticks),
             @"standstill_ms": @(longest*1000.0/Hz), @"empty_share": @(empty/(double)Ticks),
             @"frames": _samples};
}
@end

// Match the numbered sentences in the generated note. Source (including
// blank lines and code fences) and preview use the same one-based positions.
static NSDictionary<NSNumber *,NSNumber *> *paragraphIndex(NSString *body) {
    NSMutableDictionary *lines = [NSMutableDictionary new];
    __block NSInteger number = 0;
    [body enumerateLinesUsingBlock:^(NSString *line, BOOL *stop) {
        number++;
        if (![line hasPrefix:@"Paragraph "]) return;
        NSInteger ident = [line substringFromIndex:10].integerValue;
        if (![line hasPrefix:[NSString stringWithFormat:@"Paragraph %ld is about ", (long)ident]]) return;
        // A repeated anchor is ambiguous.
        lines[@(ident)] = lines[@(ident)] ? @0 : @(number);
    }];
    return lines;
}

static NSArray<NSNumber *> *visibleLines(CGImageRef frame, BOOL split, NSDictionary *index) {
    if (!frame) return @[];
    VNRecognizeTextRequest *request = [VNRecognizeTextRequest new];
    request.recognitionLevel = VNRequestTextRecognitionLevelAccurate;
    request.recognitionLanguages = @[@"en-US"];
    request.minimumTextHeight = .008;
    // The split view receives wheel events in its left pane. A change in
    // the other pane cannot qualify it.
    if (split) request.regionOfInterest = CGRectMake(0,0,.5,1);
    VNImageRequestHandler *handler = [[VNImageRequestHandler alloc] initWithCGImage:frame options:@{}];
    if (![handler performRequests:@[request] error:nil]) finish(@"recognition failed", nil);
    NSRegularExpression *pattern = [NSRegularExpression regularExpressionWithPattern:
        @"\\bParagraph\\s+([0-9]+)\\s+is\\s+about\\b" options:NSRegularExpressionCaseInsensitive error:nil];
    NSArray *ordered = [request.results sortedArrayUsingComparator:^NSComparisonResult(VNRecognizedTextObservation *a,
                                                                                        VNRecognizedTextObservation *b) {
        return [@(CGRectGetMidY(b.boundingBox)) compare:@(CGRectGetMidY(a.boundingBox))];
    }];
    // Confirm consecutive paragraph numbers in reading order. Ignore
    // isolated OCR guesses, page numbers, line numbers and toolbar text.
    NSMutableArray *lines = [NSMutableArray new];
    NSInteger previous = -2;
    for (VNRecognizedTextObservation *line in ordered) {
        NSString *text = [line topCandidates:1].firstObject.string;
        if (question(text)) finish(@"dialog", @"sign-in, licence or question");
        NSTextCheckingResult *match = [pattern firstMatchInString:text options:0 range:NSMakeRange(0,text.length)];
        if (!match) continue;
        NSInteger ident = [text substringWithRange:[match rangeAtIndex:1]].integerValue;
        if (![index[@(ident)] integerValue]) continue;
        if (previous == ident-1) {
            if (![lines.lastObject isEqual:index[@(previous)]]) [lines addObject:index[@(previous)]];
            [lines addObject:index[@(ident)]];
        }
        previous = ident;
    }
    return lines;
}

static NSDictionary *scrollProof(NSArray<NSNumber *> *first, NSArray<NSNumber *> *last, NSArray *samples) {
    if (first.count < 2 || last.count < 2) return nil;
    NSInteger from = first.firstObject.integerValue, to = last.firstObject.integerValue;
    if (to <= from || last.lastObject.integerValue <= first.lastObject.integerValue) return nil;
    for (NSArray *sample in samples) {
        if ([sample[1] boolValue] && ![sample[2] boolValue])
            return @{@"scroll_from_line": @(from), @"scroll_to_line": @(to), @"scroll_distance_lines": @(to-from)};
    }
    return nil;
}

static void scrollNote(BOOL calibration, BOOL split, double after, NSString *body) {
    CGWindowID wanted = target;
    rest(MAX(now(), t0 + after) + 5000 - now());
    ensureEditor(wanted);
    NSDictionary *index = nil;
    NSArray *first = nil;
    if (!calibration) {
        index = paragraphIndex(body);
        CGImageRef initial = copyWindowPicture();
        if (!initial) finish(@"not scrolled", @"no initial picture");
        if (locate(initial, NULL)) first = visibleLines(initial, split, index);
        CGImageRelease(initial);
        if (!first.count) finish(@"not scrolled", @"initial note position unproven");
    }
    SCWindow *window = appWindow();
    if (!window) finish(listed ? @"no window" : @"capture failed", nil);
    CGRect frame = window.frame;
    NSScreen *main = NSScreen.screens.firstObject;
    out[@"screen_hz"] = @(main.maximumFramesPerSecond);
    // A hosted 60 Hz screen can exercise the control and record why it
    // failed. Never send a wheel event there or accept the calibration.
    if (!calibration && main.maximumFramesPerSecond != Hz) finish(@"needs a 120 Hz main screen", nil);
    if (!CGRectContainsRect(CGDisplayBounds(CGMainDisplayID()), frame)) finish(@"window off main screen", nil);
    ScrollPictures *pictures = [ScrollPictures new];
    if (calibration) pictures.frameIDs = [NSMutableArray new];
    pictures.center = split ? .25 : .5;
    dispatch_queue_t queue = dispatch_queue_create("scroll", DISPATCH_QUEUE_SERIAL);
    SCStream *stream = startStream(window, pictures, queue);
    rest(500);
    ensureEditor(wanted);
    __block double start;
    dispatch_sync(queue, ^{
        if (!pictures.previous) pictures.failure = @"no initial scrolling picture";
        start = pictures.start = hostMS() + 50;
    });
    if (!calibration && pictures.failure) finish(@"not scrolled", pictures.failure);
    // The wheel has its own thread: looking after the focus can take longer than one picture.
    NSMutableArray *events = [NSMutableArray new];
    __block NSString *missed = nil;
    CGPoint place = CGPointMake(frame.origin.x + pictures.center*frame.size.width, CGRectGetMidY(frame));
    dispatch_queue_t wheel = dispatch_queue_create("wheel", dispatch_queue_attr_make_with_qos_class(DISPATCH_QUEUE_SERIAL, QOS_CLASS_USER_INTERACTIVE, 0));
    dispatch_group_t turning = dispatch_group_create();
    dispatch_group_async(turning, wheel, ^{
        for (int i = 0; i < Ticks && !told; i++) { @autoreleasepool {
            double due = start + i*1000.0/Hz;
            double wait = due - hostMS();
            if (wait > 0) usleep((useconds_t)(wait*1000));
            double late = hostMS() - due;
            if (!calibration && late >= 1000.0/Hz) { missed = [NSString stringWithFormat:@"wheel %d came %.0f ms late", i, late]; return; }
            if (calibration) continue;
            CGEventRef e = CGEventCreateScrollWheelEvent(NULL, kCGScrollEventUnitPixel, 1, -40);
            if (!e) { missed = @"wheel unavailable"; return; }
            CGEventSetLocation(e, place);
            CGEventSetFlags(e, 0);
            [events addObject:@(hostMS() - start)];
            CGEventPostToPid(app, e);
            CFRelease(e);
        } }
    });
    do ensureEditor(wanted);
    while (dispatch_group_wait(turning, dispatch_time(DISPATCH_TIME_NOW, 100*NSEC_PER_MSEC)));
    if (missed) finish(@"wheel schedule missed", missed);
    rest(100);
    ensureEditor(wanted);
    stopStream(stream, pictures, queue);
    if (pictures.failure) {
        if (!calibration) finish(@"not scrolled", pictures.failure);
        finish(pictures.failure, nil);
    }
    if (!calibration) {
        ensureEditor(wanted);
        if (!pictures.samples.count) finish(@"not scrolled", @"no pictures during wheel events");
        CGImageRef final = copyWindowPicture();
        if (!final) finish(@"not scrolled", @"no final picture");
        NSArray *last = visibleLines(final, split, index);
        CGImageRelease(final);
        if (!last.count) finish(@"not scrolled", @"final note position unproven");
        NSDictionary *proof = scrollProof(first, last, pictures.samples);
        if (!proof) finish(@"not scrolled", @"no verified downward movement");
        [out addEntriesFromDictionary:proof];
    }
    [out addEntriesFromDictionary:pictures.result];
    out[@"wheel_ms"] = events;
    if (calibration) {
        out[@"frame_ids"] = pictures.frameIDs;
        out[@"start_ms"] = @(start);
        if (main.maximumFramesPerSecond != Hz) finish(@"needs a 120 Hz main screen", nil);
    }
    if (calibration && [out[@"still_share"] doubleValue] >= .02) finish(@"recorder missed at least 2%", nil);
    finish(@"ok", nil);
}
