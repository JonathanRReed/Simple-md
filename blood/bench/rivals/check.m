// Exercise the same prompt recognition as the runner, without opening a window.
#define main measure_main
#include "measure.m"
#undef main
#include <assert.h>
#import <objc/runtime.h>
#define HEADLESS
#include "standin.m"

// A windowless stand-in. Draw its first line into the same kind of buffer
// that the screen stream delivers. Do not read a window or the display.
static CMSampleBufferRef sample(NSString *text, SCFrameStatus status) {
    CVPixelBufferRef pixel;
    assert(!CVPixelBufferCreate(NULL, 960, 540, kCVPixelFormatType_420YpCbCr8BiPlanarFullRange, NULL, &pixel));
    assert(!CVPixelBufferLockBaseAddress(pixel, 0));
    CGColorSpaceRef gray = CGColorSpaceCreateDeviceGray();
    CGContextRef c = CGBitmapContextCreate(CVPixelBufferGetBaseAddressOfPlane(pixel, 0), 960, 540, 8,
                                           CVPixelBufferGetBytesPerRowOfPlane(pixel, 0), gray, (CGBitmapInfo)kCGImageAlphaNone);
    CGColorSpaceRelease(gray);
    assert(c);
    CGContextSetGrayFillColor(c, 1, 1);
    CGContextFillRect(c, CGRectMake(0, 0, 960, 540));
    CGContextSetGrayFillColor(c, 0, 1);

    id font = CFBridgingRelease(CTFontCreateWithName(CFSTR("Helvetica"), 32, NULL));
    int y = 455;
    for (NSString *row in [text componentsSeparatedByString:@"\n"]) {
        int x = 36;
        for (NSString *part in [row componentsSeparatedByString:@"|"]) {
            CGContextSetTextPosition(c, x, y);
            NSAttributedString *line = [[NSAttributedString alloc] initWithString:part attributes:@{(id)kCTFontAttributeName:font}];
            CTLineRef title = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)line);
            CTLineDraw(title, c);
            CFRelease(title);
            x += 500;
        }
        y -= 60;
    }
    CGContextRelease(c);
    CVPixelBufferUnlockBaseAddress(pixel, 0);
    CMVideoFormatDescriptionRef format;
    assert(!CMVideoFormatDescriptionCreateForImageBuffer(NULL, pixel, &format));
    CMSampleTimingInfo timing = {kCMTimeInvalid, kCMTimeZero, kCMTimeInvalid};
    CMSampleBufferRef s;
    assert(!CMSampleBufferCreateReadyWithImageBuffer(NULL, pixel, format, &timing, &s));
    NSArray *info = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(s, true);
    info.firstObject[SCStreamFrameInfoStatus] = @(status);
    CFRelease(format);
    CVPixelBufferRelease(pixel);
    return s;
}

@interface CountedPictures : Pictures
@property int reads;
@end
@implementation CountedPictures
- (NSUInteger)read:(NSUInteger)i { self.reads++; return [super read:i]; }
@end

static void checkPictures(NSString *body) {
    NSString *heading = [[standinText(@"text", body) componentsSeparatedByString:@"\n"] firstObject];
    CMSampleBufferRef empty = sample(standinText(@"never", body), SCFrameStatusComplete);
    CMSampleBufferRef shown = sample([heading stringByAppendingString:@"\nA flower grows near the bank."], SCFrameStatusComplete);
    CMSampleBufferRef idle = sample(heading, SCFrameStatusIdle);
    CountedPictures *p = [CountedPictures new];
    out = [NSMutableDictionary new];
    t0 = now();
    [p save:idle];
    assert(!p.frames.count);
    for (int i = 0; i < 32; i++) {
        usleep(20000);
        double start = now();
        [p save:i < 13 ? empty : shown];
        assert(start <= p.frames[i].stamp && p.frames[i].stamp <= now());
    }
    assert(!p.failure && p.frames.count == 32 && !p.reads && p.bytes < MaxBytes);
    lastPath = [NSTemporaryDirectory() stringByAppendingPathComponent:NSUUID.UUID.UUIDString];
    out[@"window_ms"] = @22.125;
    double found = firstWord(p, t0);
    assert([out[@"onscreen_to_first_picture_ms"] doubleValue] == p.frames.firstObject.stamp-t0-22.125);
    NSBitmapImageRep *saved = [NSBitmapImageRep imageRepWithData:[NSData dataWithContentsOfFile:lastPath]];
    assert(saved.pixelsWide == 800 && saved.pixelsHigh == 450);
    assert([NSFileManager.defaultManager removeItemAtPath:lastPath error:nil]);
    lastPath = nil;
    assert([out[@"heading_count"] intValue] == 1);
    assert([out[@"previous_picture_ms"] doubleValue] == p.frames[12].stamp-t0);
    assert(found == p.frames[13].stamp && p.reads <= 6);
    assert([out[@"word_ms"] doubleValue] == found - t0);
    assert([out[@"word_step_ms"] doubleValue] == found - p.frames[12].stamp);
    printf("Stand-in: 32 pictures, %zu bytes, %d reads, word %.0f ms, step %.0f ms\n",
           p.bytes, p.reads, found - t0, found - p.frames[12].stamp);
    WordPicture *first = p.frames[13], *prior = p.frames[12];
    p.frames = [NSMutableArray arrayWithObject:first];
    assert(firstWord(p, t0) == found && [out[@"word_step_ms"] doubleValue] == found - t0);
    assert(out[@"previous_picture_ms"] == NSNull.null);
    assert([out[@"earliest_ms"] doubleValue] == 0 && [out[@"latest_ms"] isEqual:out[@"word_ms"]]);
    out[@"window_ms"] = @95;
    assert(firstWord(p, t0+60) == found);
    assert([out[@"earliest_ms"] intValue] == 60 && [out[@"last_no_window_ms"] intValue] == 60);
    assert(fabs([out[@"first_gap_ms"] doubleValue] - (found-t0-60)) < .01);
    assert(fabs([out[@"word_step_ms"] doubleValue]-(found-t0-60)) < .000001);
    p.frames = [@[first, prior, first] mutableCopy];
    assert(firstWord(p, t0) == found && out[@"previous_picture_ms"] == NSNull.null);
    p.frames = [NSMutableArray arrayWithObject:first];
    // Two widely spaced pictures must not be reported at the requested rate.
    prior.stamp = prior.shown = found - 170;
    [p.frames insertObject:prior atIndex:0];
    assert(firstWord(p, t0) == found && [out[@"word_step_ms"] doubleValue] == 170);
    assert([out[@"earliest_ms"] isEqual:out[@"previous_picture_ms"]]);
    // A blank picture from before the switch arrives after the heading was already painted.
    prior.stamp = found + 10;
    prior.shown = found - 10;
    assert(firstWord(p, t0) == found && fabs([out[@"word_step_ms"] doubleValue]-10) < .000001);
    assert([out[@"earliest_ms"] doubleValue] == prior.shown-t0);
    prior.shown = t0 - 5000;             // older than the last look without a window
    assert(firstWord(p, t0+60) == found && [out[@"earliest_ms"] doubleValue] == 60);
    [p.frames removeAllObjects];
    [p save:empty];
    assert(!firstWord(p, t0));
    p.bytes = MaxBytes;
    [p save:shown];
    assert([p.failure isEqual:@"picture memory limit"] && p.frames.count == 1);
    Pictures *full = [Pictures new];
    for (int i = 0; i < MaxPictures; i++) [full.frames addObject:first];
    [full save:shown];
    assert([full.failure isEqual:@"picture count limit"] && full.frames.count == MaxPictures);
    CFRelease(empty);
    CFRelease(shown);
    CFRelease(idle);
}

static void checkSwitch(void) {
    Pictures *p = [Pictures new];
    p.warm = dispatch_semaphore_create(0);
    CMSampleBufferRef tool = sample(@"recorder", SCFrameStatusComplete);
    CMSampleBufferRef note = sample(@"note", SCFrameStatusComplete);
    NSArray *a = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(tool, true);
    NSArray *b = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(note, true);
    a.firstObject[SCStreamFrameInfoDisplayTime] = @(mach_absolute_time());
    [p save:tool];
    assert(!dispatch_semaphore_wait(p.warm, DISPATCH_TIME_NOW) && !p.frames.count);
    p.switched = now();
    [p save:tool]; // queued before the switch
    a.firstObject[SCStreamFrameInfoDisplayTime] = @(mach_absolute_time());
    [p save:tool]; // unchanged placeholder while switching
    assert(!p.frames.count);
    b.firstObject[SCStreamFrameInfoDisplayTime] = @(mach_absolute_time());
    usleep(10000);
    [p save:note];
    assert(p.frames.count == 1 && !p.failure);
    assert(p.frames.firstObject.stamp >= p.switched && p.frames.firstObject.delivered-p.frames.firstObject.stamp >= 9);
    // A window that stood still since before the switch: old display time, real picture.
    Pictures *still = [Pictures new];
    still.warm = dispatch_semaphore_create(0);
    a.firstObject[SCStreamFrameInfoDisplayTime] = @(mach_absolute_time());
    [still save:tool];
    a.firstObject[SCStreamFrameInfoDisplayTime] = @1;
    [still save:tool];                      // the recorder's own window again, hours old
    assert(!still.failure);
    still.switched = now();
    [still save:tool];
    assert(!still.frames.count && !still.failure);
    b.firstObject[SCStreamFrameInfoDisplayTime] = @1;
    [still save:note];
    assert(still.frames.count == 1 && !still.failure && still.frames.firstObject.stamp == still.frames.firstObject.delivered &&
           still.frames.firstObject.shown < still.switched);
    mach_timebase_info_data_t tb; mach_timebase_info(&tb);
    b.firstObject[SCStreamFrameInfoDisplayTime] = @(mach_absolute_time() + 1e9*tb.denom/tb.numer);
    [still save:note];
    assert([still.failure isEqual:@"invalid picture time"]);
    CFRelease(tool);
    CFRelease(note);
}

static void checkTyping(NSString *body) {
    NSMutableString *note = [body mutableCopy];
    assert(!typedMiddle(note));
    NSString *keys = [@"" stringByPaddingToLength:60 withString:@"x" startingAtIndex:0];
    [note insertString:keys atIndex:2500000];
    assert(typedMiddle(note));
    [note deleteCharactersInRange:NSMakeRange(2500000, 1)];
    assert(!typedMiddle(note));
    [note insertString:@"x" atIndex:2499999];
    assert(!typedMiddle(note));

    LetterPictures *pictures = [LetterPictures new];
    CMSampleBufferRef a = sample(@"Meadow", SCFrameStatusComplete);
    CMSampleBufferRef b = sample(@"Meadowx", SCFrameStatusComplete);
    CMSampleBufferRef idle = sample(@"Meadowx", SCFrameStatusIdle);
    Pictures *reference = [Pictures new];
    [reference save:a];
    CGImageRef image = [reference copyFrame:0];
    CGRect line;
    assert(locate(image, &line));
    CGImageRelease(image);
    pictures.line = line;
    [pictures save:a];
    pictures.before = pictures.latest;
    pictures.posted = now();
    [pictures save:idle];
    [pictures save:a];
    assert(!pictures.samples.count);
    [pictures save:b];
    assert(pictures.samples.count == 1 && !pictures.failure);
    [pictures save:b];
    assert(pictures.samples.count == 1);
    pictures.line = CGRectMake(.05, .2, .1, .06); // The text above the strip cannot count.
    [pictures save:a];
    pictures.before = pictures.latest;
    pictures.posted = now();
    [pictures save:b];
    assert(pictures.samples.count == 1);
    CFRelease(a);
    CFRelease(b);
    CFRelease(idle);

    uint8_t ink[96] = {0};
    NSData *blank = [NSData dataWithBytes:ink length:sizeof ink];
    for (int i = 0; i < 8; i++) memset(ink + i*12, 255, 2);
    NSData *caret = [NSData dataWithBytes:ink length:sizeof ink];
    assert(!changed(blank, caret, 12));
    memset(ink + 12, 255, 6);
    memset(ink + 24, 255, 6);
    NSData *letter = [NSData dataWithBytes:ink length:sizeof ink];
    pictures = [LetterPictures new];
    for (int i = 0; i < 60; i++) {
        double start = 200*i + 40;
        [pictures accept:blank width:12 at:start-10];
        pictures.before = pictures.latest;
        pictures.posted = start;
        [pictures accept:caret width:12 at:start+5];
        [pictures accept:letter width:12 at:start+27];
        assert(pictures.samples.count == i+1);
        assert([pictures.samples[i][@"key_ms"] doubleValue] == 27);
        assert([pictures.samples[i][@"step_ms"] doubleValue] == 22);
    }
}

static void checkScrollProof(NSString *body) {
    NSDictionary *index = paragraphIndex(body);
    assert([index[@0] intValue] == 5);
    assert([index[@1] intValue] == 16);
    // A page shows several paragraphs. Two in a row are enough, so one misread number doesn't matter.
    NSString *(^page)(int) = ^(int from) {
        NSMutableArray *rows = [NSMutableArray new];
        for (int i = from; i < from+6; i++)
            [rows addObject:[NSString stringWithFormat:@"Paragraph %d is about the river, the old mill and", i]];
        return [rows componentsJoinedByString:@"\n"];
    };
    NSArray *texts = @[page(0), page(20),
                       @"Paragraph 999999 is about the river", @"status 200, 201"];
    NSMutableArray *endpoints = [NSMutableArray new];
    for (NSString *text in texts) {
        CMSampleBufferRef buffer = sample(text, SCFrameStatusComplete);
        Pictures *p = [Pictures new];
        [p save:buffer];
        CFRelease(buffer);
        CGImageRef image = [p copyFrame:0];
        [endpoints addObject:visibleLines(image, NO, index)];
        CGImageRelease(image);
    }
    NSArray *first = endpoints[0], *last = endpoints[1];
    if (first.count < 2 || last.count < 2) fprintf(stderr, "lines read: %s\n", endpoints.description.UTF8String);
    assert(first.count >= 2 && last.count >= 2);
    NSArray *top = @[index[@0], index[@1], index[@2], index[@3], index[@4], index[@5]];
    for (NSNumber *line in first) assert([top containsObject:line]);
    assert(![endpoints[2] count] && ![endpoints[3] count]);
    ScrollPictures *stream = [ScrollPictures new];
    assert(!scrollProof(first,last,stream.samples));
    [stream.samples addObject:@[@20,@NO,@NO]]; // All wheel events can arrive while text stays put.
    assert(!scrollProof(first,last,stream.samples));
    [stream.samples addObject:@[@40,@YES,@NO]];
    assert(!scrollProof(first,first,stream.samples) && !scrollProof(last,first,stream.samples));
    assert(!scrollProof(first,@[],stream.samples) && !scrollProof(@[],last,stream.samples));
    NSDictionary *proof = scrollProof(first,last,stream.samples);
    assert([proof[@"scroll_from_line"] isEqual:first[0]] && [proof[@"scroll_to_line"] isEqual:last[0]]);
    assert([last[0] intValue] >= [index[@20] intValue] && [last[0] intValue] <= [index[@24] intValue]);
    assert([proof[@"scroll_distance_lines"] intValue] == [last[0] intValue]-[first[0] intValue]);
}

// Ends this process through finish(), with macOS refusing to list windows or to read a picture.
static void refuse(BOOL list) {
    out = [NSMutableDictionary new];
    if (list) {
        Method m = class_getClassMethod(SCShareableContent.class, @selector(getShareableContentExcludingDesktopWindows:onScreenWindowsOnly:completionHandler:));
        method_setImplementation(m, imp_implementationWithBlock(^(id me, BOOL a, BOOL b, void (^done)(id, NSError *)) {
            done(nil, [NSError errorWithDomain:@"test" code:1 userInfo:nil]);
        }));
        snapshot(NULL);
    } else {
        Method m = class_getInstanceMethod(VNImageRequestHandler.class, @selector(performRequests:error:));
        method_setImplementation(m, imp_implementationWithBlock(^BOOL(id me, NSArray *a, NSError **e) { return NO; }));
        scrollingDocument = YES;
        Pictures *p = [Pictures new];
        [p save:sample(@"Paragraph 1 is about water", SCFrameStatusComplete)];
        visibleLines([p copyFrame:0], NO, @{});
    }
}

static NSDictionary *refused(NSString *self, NSString *what) {
    NSTask *task = [NSTask new];
    task.executableURL = [NSURL fileURLWithPath:self];
    task.arguments = @[what];
    NSPipe *pipe = task.standardOutput = [NSPipe pipe];
    assert([task launchAndReturnError:nil]);
    return [NSJSONSerialization JSONObjectWithData:pipe.fileHandleForReading.readDataToEndOfFile options:0 error:nil];
}

int main(int argc, char **argv) { @autoreleasepool {
    if (argc == 2) { refuse(!strcmp(argv[1], "--no-list")); return 9; }
    assert([refused(@(argv[0]), @"--no-list")[@"outcome"] isEqual:@"capture failed"]);
    NSDictionary *unread = refused(@(argv[0]), @"--no-reading");
    assert([unread[@"outcome"] isEqual:@"not scrolled"] && [unread[@"why"] isEqual:@"recognition failed"]);
    for (NSString *result in @[@"ok",@"no word",@"dialog",@"no window"]) {
        out = [@{@"outcome":result, @"word_ms":@1500} mutableCopy];
        recordCensus(nil);
        assert([out[@"outcome"] isEqual:result] && [out[@"word_ms"] intValue]==1500);
        assert([out[@"close_fault"] isEqual:@"incomplete process list"]);
    }
    assert(!question(@"Sunflower by the water"));
    assert(question(@"Sign in"));
    assert(question(@"Accept the Terms of Service"));
    assert(question(@"I agree to the terms and conditions"));
    assert(question(@"Review our Terms of Use"));
    assert(question(@"Accept the EULA"));
    assert(question(@"Sunflower by the water\nAccept the license agreement"));
    assert(question(@"Start 15 Days Trial"));
    assert(question(@"Do you want to load this vault?"));
    assert(question(@"A question"));
    assert(question(@"Trust the authors of this folder"));
    assert(hasWord(@"# Sunflower by the water"));
    assert(!hasWord(@"Sunflowering"));
    out = [NSMutableDictionary new];
    beginLaunch();
    assert(out[@"load_before"] && [out[@"load_before"] isEqual:out[@"load"]] && !out[@"load_after"]);
    assert(argc == 4);
    for (int i = 1; i < argc; i++) {
        NSString *body = contents(argv[i]);
        assert(hasWord(standinText(@"text", body)));
        assert(!hasWord(standinText(@"never", body)));
        assert(question(standinText(@"licence", body)));
        assert(question(standinText(@"dialog", body)));
        assert(!question(body));
    }
    char *args[] = {"app", "note.md", "-ApplePersistenceIgnoreState", "YES", NULL};
    char *env[] = {"HOME=/test=h", NULL};
    NSWorkspaceOpenConfiguration *config = configuration(args, env);
    assert(config.createsNewApplicationInstance && !config.addsToRecentItems && !config.promptsUserIfNeeded);
    assert(config.arguments.count == 2 && [config.arguments[0] isEqual:@"-ApplePersistenceIgnoreState"]);
    assert([config.environment[@"HOME"] isEqual:@"/test=h"]);
    __block int reads = 0;
    pid_t parent, owner;
    BOOL (^alive)(pid_t) = ^BOOL(pid_t pid){ return YES; };
    pid_t (^good)(pid_t) = ^pid_t(pid_t pid){ return 20; };
    pid_t (^bad)(pid_t) = ^pid_t(pid_t pid){ reads++; return -1; };
    assert(relations(9, bad, good, alive, &parent, &owner) == RelationMissing && reads == 2);
    reads = 0;
    assert(relations(9, good, bad, alive, &parent, &owner) == RelationMissing && reads == 2);
    reads = 0;
    assert(relations(9, good, ^pid_t(pid_t pid){ return ++reads == 1 ? -1 : 42; },
                     alive, &parent, &owner) == RelationOK && reads == 2 && parent == 20 && owner == 42);
    assert(relations(9, bad, bad, ^BOOL(pid_t pid){ return NO; }, &parent, &owner) == RelationGone);
    NSMutableSet *members = [NSMutableSet setWithArray:@[@1,@5]];
    NSDictionary *parents = @{@2:@1,@3:@2,@4:@0,@5:@0,@6:@5};
    NSSet *missing = [NSSet setWithArray:@[@3,@4,@6]];
    assert(!completeFamily(members,parents,missing,^BOOL(pid_t pid){ return NO; }));
    assert(completeFamily(members,parents,missing,^BOOL(pid_t pid){ return pid == 4; }));
    assert([members containsObject:@3] && [members containsObject:@6] && ![members containsObject:@4]);
    __block int counts = 0;
    out = [NSMutableDictionary new];
    NSSet *fresh = retryCensus(^NSMutableSet *{
        return ++counts == 6 ? [NSMutableSet setWithObject:@77] : nil;
    });
    assert([fresh isEqualToSet:[NSSet setWithObject:@77]] && counts == 6);
    assert([out[@"census_retries"] intValue] == 5);
    counts = 0;
    assert(!retryCensus(^NSMutableSet *{ counts++; return nil; }));
    assert(counts == 6 && [out[@"census_retries"] intValue] == 10);
    app = getpid();
    out[@"app_start_ns"] = @(clock_gettime_nsec_np(CLOCK_REALTIME));   // processes older than the launch can't be the app's
    printf("Headless process inventory: %s\n", [family() containsObject:@(app)] ? "complete" : "incomplete");
    app = 0;
    checkSwitch();
    checkPictures(contents(argv[1]));
    for (NSString *text in @[@"Sunflower", @"Folder : Sunflower by the water\nA flower grows near the bank.",
                             @"note.md > Sunflower by the water\nSome other text",
                             @"note.md > Sunflower by the water\nA flower grows near the bank.",
                             @"> # Sunflower by the water\nA flower grows near the bank.",
                             @"note.md a # Sunflower by the water\nA flower grows near the bank.",
                             @"Sunflower by the water|Sunflower by the water\nA flower grows near the bank.|A flower grows near the bank."]) {
        Pictures *pictures = [Pictures new];
        CMSampleBufferRef frame = sample(text, SCFrameStatusComplete);
        [pictures save:frame];
        CFRelease(frame);
        out = [NSMutableDictionary new];
        BOOL split = [text containsString:@"|"];
        assert((firstWord(pictures, t0) != 0) == split);
        assert([out[@"heading_count"] intValue] == (split ? 2 : 0));
    }
    // A cursor in front of the # is read as a bullet, and some editors write the level beside it.
    for (NSString *text in @[@"\u2022 Sunflower by the water\nA flower grows near the bank.",
                             @"1 # Sunflower by the water\nA flower grows near the bank.",
                             @"h1 # Sunflower by the water\nA flower grows near the bank.",
                             @"Suntlower by the water\nA flower grows near the bank."]) {
        Pictures *pictures = [Pictures new];
        CMSampleBufferRef frame = sample(text, SCFrameStatusComplete);
        [pictures save:frame];
        CFRelease(frame);
        out = [NSMutableDictionary new];
        assert(firstWord(pictures, t0) != 0 && [out[@"heading_count"] intValue] == 1);
    }
    checkTyping(contents(argv[2]));
    checkScrollProof(contents(argv[2]));
    assert(memoryDecision(NO, 5000, 30000) == MemoryRetry);
    assert(memoryDecision(NO, 30000, 30000) == MemoryInvalid);
    assert(memoryDecision(YES, 30000, 30000) == MemoryKeep);
    NSDictionary *base = @{@1: @10, @2: @5};
    assert(quietCPU(base, @{@1: @50, @2: @5}, 2000)); // A burst of 40 ms is only 2%.
    assert(!quietCPU(base, @{@1: @110, @2: @5}, 2000));
    assert(quietCPU(base, @{@1: @20, @2: @19}, 500));
    assert(!quietCPU(base, @{@1: @20, @2: @20}, 500)); // Exactly 5% of a core.
    assert(!quietCPU(base, @{@1: @10, @2: @40}, 500));
    assert(!quietCPU(base, @{@1: @10}, 500));
    assert(!quietCPU(base, @{@1: @10, @2: @5, @3: @0}, 500));
    assert(!quietCPU(base, @{@1: @9, @2: @5}, 500));
    word = @"Today";
    checkPictures(@"# Today\n\nStay in **one piece**.");
    assert(!hasWord(@"# Sunflower by the water"));
    for (int misses = 0; misses <= 12; misses++) {
        ScrollPictures *scroll = [ScrollPictures new];
        NSMutableData *ink = [NSMutableData dataWithLength:5000];
        uint8_t *p = ink.mutableBytes;
        for (size_t i = 0; i < ink.length; i++) p[i] = (i % 3) ? 255 : 0;
        NSData *blank = [NSMutableData dataWithLength:5000];
        [scroll accept:ink at:0];
        scroll.start = 100;
        for (int i = misses; i < Ticks; i++)
            [scroll accept:(i-misses)%2 ? ink : blank at:100+(i+.5)*1000/Hz];
        NSDictionary *stats = scroll.result;
        assert([stats[@"still"] intValue] == misses);
        assert(([stats[@"still_share"] doubleValue] >= .02) == (misses >= 12));
        assert(fabs([stats[@"standstill_ms"] doubleValue] - misses*1000.0/Hz) < .001);
        assert([stats[@"empty_share"] doubleValue] == ((Ticks-misses+1)/2)/(double)Ticks);
    }
    // Pictures that tremble around the edge between two refreshes: none is missing, then every tenth.
    for (int every = 0; every <= 10; every += 10) for (int part = 0; part < 8; part++) {
        ScrollPictures *scroll = [ScrollPictures new];
        NSMutableData *ink = [NSMutableData dataWithLength:5000];
        uint8_t *p = ink.mutableBytes;
        for (size_t i = 0; i < ink.length; i++) p[i] = (i % 3) ? 255 : 0;
        NSData *blank = [NSMutableData dataWithLength:5000];
        [scroll accept:ink at:0];
        scroll.start = 100;
        int shown = 0;
        for (int i = 0; i <= Ticks; i++)
            if (!every || i % every != 5)
                [scroll accept:shown++%2 ? ink : blank at:100 + (i + part/8.)*1000/Hz + (i%3-1)*.6];
        assert([scroll.result[@"still"] intValue] == (every ? Ticks/every : 0));
    }
    puts("Stand-in checks passed");
} }
