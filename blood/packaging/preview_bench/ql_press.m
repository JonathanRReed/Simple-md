// ql_press: presses Space on the selected Finder file on a GitHub-hosted Mac,
// records ScreenCaptureKit frames with hardware display timestamps, closes Quick Look
// with Escape, and finds the first frame where the note's words appear via Vision OCR.
// Refuses to run anywhere outside GitHub-hosted macOS runners.
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <Vision/Vision.h>
#import <os/log.h>
#include <mach/mach_time.h>
#include <time.h>

static double nowMs(void) {
    return (double)clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6;
}

static mach_timebase_info_data_t timebaseInfo(void) {
    static mach_timebase_info_data_t tb;
    if (!tb.denom) mach_timebase_info(&tb);
    return tb;
}

static BOOL isHostedGitHubMac(void) {
    const char *gha = getenv("GITHUB_ACTIONS");
    const char *env = getenv("RUNNER_ENVIRONMENT");
    return gha && !strcmp(gha, "true") && env && !strcmp(env, "github-hosted");
}

@interface CapturedFrame : NSObject
@property double stamp;      // Hardware display timestamp (CLOCK_UPTIME_RAW ms)
@property double shown;      // Same as stamp (for prev-frame lower bound)
@property double delivered;  // Callback arrival time (CLOCK_UPTIME_RAW ms)
@property NSData *bytes;     // LZ4-compressed luma plane (shared pointer if identical)
@end

@implementation CapturedFrame
@end

enum { MaxWidth = 1440, MaxHeight = 960, MaxFrames = 1200, MaxBytes = 96 * 1024 * 1024 };

@interface ScreenRecorder : NSObject <SCStreamOutput, SCStreamDelegate>
@property NSMutableArray<CapturedFrame *> *frames;
@property CapturedFrame *baseline;
@property size_t width, height, stride, bytes;
@property double displayW, displayH;
@property dispatch_semaphore_t readySem;
@property (atomic) BOOL recording;
@property (atomic) double pressTime;
@property (atomic) NSString *failure;
@end

@implementation ScreenRecorder

- (instancetype)init {
    if ((self = [super init])) {
        _frames = [NSMutableArray new];
        _readySem = dispatch_semaphore_create(0);
    }
    return self;
}

- (void)stream:(SCStream *)stream didStopWithError:(NSError *)error {
    self.failure = [NSString stringWithFormat:@"stream stopped: %@", error.localizedDescription ?: @"unknown"];
}

- (void)stream:(SCStream *)stream didOutputSampleBuffer:(CMSampleBufferRef)sample ofType:(SCStreamOutputType)type {
    if (type != SCStreamOutputTypeScreen) return;
    double delivered = nowMs();
    @autoreleasepool {
        if (self.failure || !CMSampleBufferIsValid(sample)) return;
        NSArray *info = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(sample, false);
        NSNumber *status = info.firstObject[SCStreamFrameInfoStatus];
        if (!status || (status.integerValue != SCFrameStatusComplete && status.integerValue != SCFrameStatusStarted)) return;
        CVPixelBufferRef buffer = CMSampleBufferGetImageBuffer(sample);
        if (!buffer) return;
        if (CVPixelBufferGetPixelFormatType(buffer) != kCVPixelFormatType_420YpCbCr8BiPlanarFullRange ||
            CVPixelBufferLockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly)) {
            self.failure = @"unexpected pixel format";
            return;
        }

        mach_timebase_info_data_t tb = timebaseInfo();
        NSNumber *ticks = info.firstObject[SCStreamFrameInfoDisplayTime];
        double stamp = delivered;
        if (ticks && ticks.unsignedLongLongValue > 0) {
            stamp = (double)ticks.unsignedLongLongValue * (double)tb.numer / (double)tb.denom / 1e6;
        } else {
            CMTime pts = CMSampleBufferGetPresentationTimeStamp(sample);
            if (CMTIME_IS_NUMERIC(pts)) stamp = CMTimeGetSeconds(pts) * 1000.0;
        }
        if (!isfinite(stamp) || stamp > delivered + 50.0) stamp = delivered;

        size_t w = CVPixelBufferGetWidthOfPlane(buffer, 0);
        size_t h = CVPixelBufferGetHeightOfPlane(buffer, 0);
        size_t stride = CVPixelBufferGetBytesPerRowOfPlane(buffer, 0);
        if (!_width) { _width = w; _height = h; _stride = stride; }
        if (!w || !h || w != _width || h != _height || stride != _stride) {
            CVPixelBufferUnlockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly);
            self.failure = @"unexpected frame size";
            return;
        }

        NSData *gray = [NSData dataWithBytesNoCopy:CVPixelBufferGetBaseAddressOfPlane(buffer, 0)
                                            length:stride * h
                                      freeWhenDone:NO];
        NSData *compressed = [gray compressedDataUsingAlgorithm:NSDataCompressionAlgorithmLZ4 error:nil];
        CVPixelBufferUnlockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly);
        if (!compressed) {
            self.failure = @"compression failed";
            return;
        }

        CapturedFrame *frame = [CapturedFrame new];
        frame.stamp = stamp;
        frame.shown = stamp;
        frame.delivered = delivered;
        frame.bytes = compressed;

        if (!self.recording) {
            BOOL first = (_baseline == nil);
            _baseline = frame;
            if (first) dispatch_semaphore_signal(_readySem);
            return;
        }

        if (stamp < self.pressTime) {
            _baseline = frame;
            return;
        }

        if (_frames.count >= MaxFrames) {
            self.failure = @"frame count limit";
            return;
        }

        CapturedFrame *prev = _frames.lastObject ?: _baseline;
        if (prev && [compressed isEqualToData:prev.bytes]) {
            frame.bytes = prev.bytes;
            [_frames addObject:frame];
        } else if (_bytes + compressed.length > MaxBytes) {
            self.failure = @"frame memory limit";
        } else {
            _bytes += compressed.length;
            [_frames addObject:frame];
        }
    }
}

- (CGImageRef)copyImageForFrame:(CapturedFrame *)frame cropPoints:(CGRect)cropPts {
    @autoreleasepool {
        NSData *gray = [frame.bytes decompressedDataUsingAlgorithm:NSDataCompressionAlgorithmLZ4 error:nil];
        if (!gray || gray.length != _stride * _height) return NULL;
        CGDataProviderRef provider = CGDataProviderCreateWithCFData((__bridge CFDataRef)gray);
        CGColorSpaceRef space = CGColorSpaceCreateDeviceGray();
        CGImageRef img = CGImageCreate(_width, _height, 8, 8, _stride, space,
                                       (CGBitmapInfo)kCGImageAlphaNone, provider, NULL, false,
                                       kCGRenderingIntentDefault);
        CGColorSpaceRelease(space);
        CGDataProviderRelease(provider);
        if (!img || CGRectIsEmpty(cropPts) || _displayW <= 0 || _displayH <= 0) return img;

        double sx = (double)_width / _displayW;
        double sy = (double)_height / _displayH;
        // Crop strictly to the settled Quick Look panel bounds (inset 2pt so the
        // Finder window behind the panel never leaks into OCR).
        double inset = 2.0;
        CGRect px = CGRectMake(floor((cropPts.origin.x + inset) * sx),
                               floor((cropPts.origin.y + inset) * sy),
                               ceil(MAX(0.0, cropPts.size.width - 2.0 * inset) * sx),
                               ceil(MAX(0.0, cropPts.size.height - 2.0 * inset) * sy));
        px = CGRectIntersection(px, CGRectMake(0, 0, _width, _height));
        if (px.size.width < 100 || px.size.height < 100) return img;
        CGImageRef cropped = CGImageCreateWithImageInRect(img, px);
        CGImageRelease(img);
        return cropped;
    }
}

- (BOOL)saveFrame:(CapturedFrame *)frame cropPoints:(CGRect)cropPts toPath:(NSString *)path {
    CGImageRef img = [self copyImageForFrame:frame cropPoints:cropPts];
    if (!img) return NO;
    NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithCGImage:img];
    CGImageRelease(img);
    NSData *png = [rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    return [png writeToFile:path atomically:YES];
}

- (BOOL)saveFrame:(CapturedFrame *)frame toPath:(NSString *)path {
    return [self saveFrame:frame cropPoints:CGRectZero toPath:path];
}

@end

static NSString *ocrText(CGImageRef img, BOOL accurate) {
    VNRecognizeTextRequest *req = [VNRecognizeTextRequest new];
    req.recognitionLevel = accurate ? VNRequestTextRecognitionLevelAccurate : VNRequestTextRecognitionLevelFast;
    req.minimumTextHeight = 0.008;
    req.recognitionLanguages = @[@"en-US"];
    VNImageRequestHandler *handler = [[VNImageRequestHandler alloc] initWithCGImage:img options:@{}];
    if (![handler performRequests:@[req] error:nil]) return nil;
    NSMutableArray<NSString *> *lines = [NSMutableArray new];
    for (VNRecognizedTextObservation *obs in req.results) {
        VNRecognizedText *top = [obs topCandidates:1].firstObject;
        if (top.string.length) [lines addObject:top.string];
    }
    return [lines componentsJoinedByString:@"\n"];
}

static BOOL textMatchesExpect(NSString *text, NSString *pat1, NSString *pat2) {
    if (!text.length) return NO;
    BOOL m1 = [text rangeOfString:pat1 options:NSRegularExpressionSearch | NSCaseInsensitiveSearch].location != NSNotFound;
    if (!m1) return NO;
    if (!pat2.length) return YES;
    return [text rangeOfString:pat2 options:NSRegularExpressionSearch | NSCaseInsensitiveSearch].location != NSNotFound;
}

static BOOL textHasTag(NSString *text, NSString *tag) {
    if (!tag.length) return YES;
    if (!text.length) return NO;
    NSString *esc = [NSRegularExpression escapedPatternForString:tag];
    esc = [esc stringByReplacingOccurrencesOfString:@"\\-" withString:@"\\s*-\\s*"];
    return [text rangeOfString:esc options:NSRegularExpressionSearch | NSCaseInsensitiveSearch].location != NSNotFound;
}

static void postKey(CGKeyCode keyCode) {
    CGEventSourceRef src = CGEventSourceCreate(kCGEventSourceStateHIDSystemState);
    CGEventRef down = CGEventCreateKeyboardEvent(src, keyCode, true);
    CGEventRef up = CGEventCreateKeyboardEvent(src, keyCode, false);
    CGEventPost(kCGHIDEventTap, down);
    usleep(12000);
    CGEventPost(kCGHIDEventTap, up);
    CFRelease(down);
    CFRelease(up);
    if (src) CFRelease(src);
}

static NSMutableDictionary<NSNumber *, NSDictionary *> *onScreenLargeWindows(void) {
    NSMutableDictionary<NSNumber *, NSDictionary *> *map = [NSMutableDictionary new];
    NSArray *list = CFBridgingRelease(CGWindowListCopyWindowInfo(
        kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, kCGNullWindowID));
    for (NSDictionary *w in list) {
        CGRect r = CGRectZero;
        CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r);
        double alpha = [w[(id)kCGWindowAlpha] doubleValue];
        if (alpha < 0.1 || r.size.width < 200 || r.size.height < 150) continue;
        NSNumber *wid = w[(id)kCGWindowNumber];
        if (wid) map[wid] = w;
    }
    return map;
}

static void saveColorScreenshot(SCDisplay *display, CGRect panelRect, NSString *path) {
    SCContentFilter *filter = [[SCContentFilter alloc] initWithDisplay:display excludingWindows:@[]];
    SCStreamConfiguration *cfg = [SCStreamConfiguration new];
    NSScreen *screen = NSScreen.screens.firstObject;
    double scale = screen ? screen.backingScaleFactor : 1.0;
    cfg.width = (size_t)(display.width * scale);
    cfg.height = (size_t)(display.height * scale);
    cfg.showsCursor = NO;
    dispatch_semaphore_t sem = dispatch_semaphore_create(0);
    [SCScreenshotManager captureImageWithFilter:filter configuration:cfg completionHandler:^(CGImageRef img, NSError *e) {
        if (img) {
            CGImageRef outImg = CGImageRetain(img);
            if (!CGRectIsEmpty(panelRect)) {
                CGRect px = CGRectMake(floor(panelRect.origin.x * scale),
                                       floor(panelRect.origin.y * scale),
                                       ceil(panelRect.size.width * scale),
                                       ceil(panelRect.size.height * scale));
                px = CGRectIntersection(px, CGRectMake(0, 0, CGImageGetWidth(img), CGImageGetHeight(img)));
                if (px.size.width >= 100 && px.size.height >= 100) {
                    CGImageRef cropped = CGImageCreateWithImageInRect(img, px);
                    if (cropped) {
                        CGImageRelease(outImg);
                        outImg = cropped;
                    }
                }
            }
            NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithCGImage:outImg];
            CGImageRelease(outImg);
            [[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:path atomically:YES];
        }
        dispatch_semaphore_signal(sem);
    }];
    dispatch_semaphore_wait(sem, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC));
}

static void emitJSON(NSDictionary *dict) {
    NSData *data = [NSJSONSerialization dataWithJSONObject:dict options:NSJSONWritingSortedKeys error:nil];
    fwrite(data.bytes, 1, data.length, stdout);
    fputc('\n', stdout);
    fflush(stdout);
}

static int runCheck(void) {
    mach_timebase_info_data_t tb = timebaseInfo();
    CGRect bounds = CGDisplayBounds(CGMainDisplayID());
    [NSApplication sharedApplication];
    NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    NSScreen *screen = NSScreen.screens.firstObject;
    emitJSON(@{
        @"screen_width_pt": @(bounds.size.width),
        @"screen_height_pt": @(bounds.size.height),
        @"scale": @(screen ? screen.backingScaleFactor : 1.0),
        @"hz": @(screen ? (long)screen.maximumFramesPerSecond : 60),
        @"mach_numer": @(tb.numer),
        @"mach_denom": @(tb.denom),
        @"capture_ok": @(CGPreflightScreenCaptureAccess()),
        @"post_ok": @(CGPreflightPostEventAccess()),
        @"uptime_ms": @(nowMs()),
    });
    return 0;
}

static int runUTType(const char *path) {
    NSURL *url = [NSURL fileURLWithPath:@(path)];
    UTType *type = nil;
    NSError *err = nil;
    [url getResourceValue:&type forKey:NSURLContentTypeKey error:&err];
    emitJSON(@{
        @"path": @(path),
        @"uttype": type ? type.identifier : NSNull.null,
        @"conforms_plain_text": @(type ? [type conformsToType:UTTypePlainText] : NO),
        @"error": err ? err.localizedDescription : NSNull.null,
    });
    return type ? 0 : 1;
}

static int runPress(NSString *variant, int pressNum, NSString *pat1, NSString *pat2,
                    NSString *requireTag, double captureMs,
                    NSString *saveLastPath, NSString *saveColorPath) {
    mach_timebase_info_data_t tb = timebaseInfo();
    NSMutableDictionary *out = [@{
        @"variant": variant ?: @"unknown",
        @"press": @(pressNum),
        @"mach_numer": @(tb.numer),
        @"mach_denom": @(tb.denom),
        @"outcome": @"error",
    } mutableCopy];

    if (!CGPreflightScreenCaptureAccess()) {
        out[@"why"] = @"capture unavailable";
        emitJSON(out);
        return 1;
    }
    if (!CGPreflightPostEventAccess()) {
        out[@"why"] = @"post event unavailable";
        emitJSON(out);
        return 1;
    }

    dispatch_semaphore_t scSem = dispatch_semaphore_create(0);
    __block SCDisplay *display = nil;
    __block NSError *scErr = nil;
    [SCShareableContent getShareableContentExcludingDesktopWindows:YES
                                               onScreenWindowsOnly:YES
                                                 completionHandler:^(SCShareableContent *content, NSError *error) {
        display = content.displays.firstObject;
        scErr = error;
        dispatch_semaphore_signal(scSem);
    }];
    if (dispatch_semaphore_wait(scSem, dispatch_time(DISPATCH_TIME_NOW, 8 * NSEC_PER_SEC)) || !display) {
        out[@"why"] = scErr ? scErr.localizedDescription : @"no display";
        emitJSON(out);
        return 1;
    }

    [NSApplication sharedApplication];
    NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
    NSScreen *screen = NSScreen.screens.firstObject;
    double scale = screen ? screen.backingScaleFactor : 1.0;
    double rawW = display.width * scale;
    double rawH = display.height * scale;
    double fit = MIN(1.0, MIN((double)MaxWidth / rawW, (double)MaxHeight / rawH));
    size_t capW = (size_t)(2 * ceil(rawW * fit / 2.0));
    size_t capH = (size_t)(2 * ceil(rawH * fit / 2.0));
    if (capW > MaxWidth) capW = MaxWidth;
    if (capH > MaxHeight) capH = MaxHeight;

    SCContentFilter *filter = [[SCContentFilter alloc] initWithDisplay:display excludingWindows:@[]];
    SCStreamConfiguration *cfg = [SCStreamConfiguration new];
    cfg.width = capW;
    cfg.height = capH;
    cfg.pixelFormat = kCVPixelFormatType_420YpCbCr8BiPlanarFullRange;
    cfg.minimumFrameInterval = kCMTimeZero;
    cfg.showsCursor = NO;
    cfg.queueDepth = 8;

    ScreenRecorder *rec = [ScreenRecorder new];
    rec.displayW = display.width;
    rec.displayH = display.height;
    dispatch_queue_t q = dispatch_queue_create("ql_press.capture", DISPATCH_QUEUE_SERIAL);
    SCStream *stream = [[SCStream alloc] initWithFilter:filter configuration:cfg delegate:rec];
    NSError *addErr = nil;
    if (![stream addStreamOutput:rec type:SCStreamOutputTypeScreen sampleHandlerQueue:q error:&addErr]) {
        out[@"why"] = addErr ? addErr.localizedDescription : @"addStreamOutput failed";
        emitJSON(out);
        return 1;
    }

    dispatch_semaphore_t startSem = dispatch_semaphore_create(0);
    __block NSError *startErr = nil;
    [stream startCaptureWithCompletionHandler:^(NSError *error) {
        startErr = error;
        dispatch_semaphore_signal(startSem);
    }];
    if (dispatch_semaphore_wait(startSem, dispatch_time(DISPATCH_TIME_NOW, 8 * NSEC_PER_SEC)) || startErr) {
        out[@"why"] = startErr ? startErr.localizedDescription : @"startCapture timeout";
        emitJSON(out);
        return 1;
    }

    if (dispatch_semaphore_wait(rec.readySem, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC)) || !rec.baseline) {
        out[@"why"] = rec.failure ?: @"no baseline frame";
        [stream stopCaptureWithCompletionHandler:nil];
        emitJSON(out);
        return 1;
    }

    // Fast baseline check: note words must NOT already be visible.
    CGImageRef baseImg = [rec copyImageForFrame:rec.baseline cropPoints:CGRectZero];
    NSString *baseText = baseImg ? ocrText(baseImg, NO) : nil;
    if (baseImg) CGImageRelease(baseImg);
    if (textMatchesExpect(baseText, pat1, pat2)) {
        out[@"outcome"] = @"already_visible";
        out[@"why"] = @"note words visible before keypress";
        if (saveLastPath.length) [rec saveFrame:rec.baseline toPath:saveLastPath];
        postKey(53);
        dispatch_semaphore_t stopSem = dispatch_semaphore_create(0);
        [stream stopCaptureWithCompletionHandler:^(NSError *e) { dispatch_semaphore_signal(stopSem); }];
        dispatch_semaphore_wait(stopSem, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC));
        emitJSON(out);
        return 0;
    }

    NSDictionary<NSNumber *, NSDictionary *> *beforeWins = onScreenLargeWindows();
    os_log_t benchLog = os_log_create("com.jonathanrreed.qlbench", "harness");

    __block double t0 = 0;
    dispatch_sync(q, ^{
        [rec.frames removeAllObjects];
        rec.bytes = 0;
        t0 = nowMs();
        rec.pressTime = t0;
        rec.recording = YES;
    });

    out[@"t0_uptime_ms"] = @(t0);
    os_log_with_type(benchLog, OS_LOG_TYPE_DEFAULT,
                     "bench_press variant=%{public}s press=%{public}d t0_ms=%.3f",
                     variant.UTF8String, pressNum, t0);

    // Press Space (key code 49) to open Quick Look.
    postKey(49);

    NSNumber *panelWID = nil;
    CGRect panelBounds = CGRectZero;
    CGRect firstPanelBounds = CGRectZero;
    double endAt = t0 + captureMs;

    while (nowMs() < endAt && !rec.failure) {
        @autoreleasepool {
            NSDictionary<NSNumber *, NSDictionary *> *cur = onScreenLargeWindows();
            if (!panelWID) {
                double bestArea = 0.0;
                NSNumber *bestWID = nil;
                NSDictionary *bestW = nil;
                CGRect bestR = CGRectZero;
                for (NSNumber *wid in cur) {
                    if (beforeWins[wid]) continue;
                    NSDictionary *w = cur[wid];
                    NSString *owner = w[(id)kCGWindowOwnerName] ?: @"";
                    if ([owner isEqualToString:@"Finder"] ||
                        [owner containsString:@"QuickLook"] ||
                        [owner containsString:@"Preview"]) {
                        CGRect r = CGRectZero;
                        CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r);
                        double area = r.size.width * r.size.height;
                        if (area > bestArea) {
                            bestArea = area;
                            bestWID = wid;
                            bestW = w;
                            bestR = r;
                        }
                    }
                }
                if (bestWID) {
                    panelWID = bestWID;
                    double panelMs = nowMs() - t0;
                    panelBounds = bestR;
                    firstPanelBounds = bestR;
                    out[@"panel_ms"] = @(panelMs);
                    out[@"panel_wid"] = bestWID;
                    out[@"panel_owner"] = bestW[(id)kCGWindowOwnerName] ?: @"";
                    out[@"panel_bounds_first"] = @[@(firstPanelBounds.origin.x), @(firstPanelBounds.origin.y),
                                                   @(firstPanelBounds.size.width), @(firstPanelBounds.size.height)];
                }
            } else {
                // Keep updating panelBounds while the Quick Look zoom animation settles,
                // and switch if a larger new QuickLook/Finder panel window appears.
                double curArea = panelBounds.size.width * panelBounds.size.height;
                NSDictionary *w = cur[panelWID];
                if (w) {
                    CGRect r = CGRectZero;
                    if (CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r) &&
                        r.size.width >= 200 && r.size.height >= 150) {
                        panelBounds = r;
                        curArea = r.size.width * r.size.height;
                    }
                } else {
                    curArea = 0.0;
                }
                for (NSNumber *wid in cur) {
                    if (beforeWins[wid] || [wid isEqualToNumber:panelWID]) continue;
                    NSDictionary *cand = cur[wid];
                    NSString *owner = cand[(id)kCGWindowOwnerName] ?: @"";
                    if (!([owner isEqualToString:@"Finder"] ||
                          [owner containsString:@"QuickLook"] ||
                          [owner containsString:@"Preview"])) continue;
                    CGRect r = CGRectZero;
                    if (CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)cand[(id)kCGWindowBounds], &r) &&
                        r.size.width >= 200 && r.size.height >= 150 &&
                        r.size.width * r.size.height > curArea * 1.15) {
                        panelWID = wid;
                        panelBounds = r;
                        curArea = r.size.width * r.size.height;
                        out[@"panel_wid"] = wid;
                        out[@"panel_owner"] = owner;
                    }
                }
            }
            usleep(panelWID ? 10000 : 2000);
        }
    }

    // One final bounds read before closing, once the panel has fully settled.
    if (panelWID) {
        NSDictionary<NSNumber *, NSDictionary *> *settled = onScreenLargeWindows();
        NSDictionary *w = settled[panelWID];
        if (w) {
            CGRect r = CGRectZero;
            if (CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r) &&
                r.size.width >= 200 && r.size.height >= 150) {
                panelBounds = r;
            }
        }
        out[@"panel_bounds"] = @[@(panelBounds.origin.x), @(panelBounds.origin.y),
                                 @(panelBounds.size.width), @(panelBounds.size.height)];
    }

    // Stop capture and drain queue.
    dispatch_semaphore_t stopSem = dispatch_semaphore_create(0);
    [stream stopCaptureWithCompletionHandler:^(NSError *e) { dispatch_semaphore_signal(stopSem); }];
    dispatch_semaphore_wait(stopSem, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC));
    dispatch_sync(q, ^{ rec.recording = NO; });

    // Optional full-color screenshot of the open Quick Look panel before closing it.
    if (saveColorPath.length) {
        saveColorScreenshot(display, panelBounds, saveColorPath);
    }

    // Close Quick Look with Escape (key code 53) and confirm the panel is gone.
    postKey(53);
    BOOL closed = NO;
    double closeStart = nowMs();
    BOOL retriedEscape = NO;
    if (!panelWID) {
        usleep(150000);
        closed = YES;
    } else {
        while (nowMs() - closeStart < 2500.0) {
            @autoreleasepool {
                NSDictionary<NSNumber *, NSDictionary *> *cur = onScreenLargeWindows();
                if (!cur[panelWID]) {
                    usleep(100000);
                    closed = YES;
                    break;
                }
                if (!retriedEscape && nowMs() - closeStart > 600.0) {
                    retriedEscape = YES;
                    postKey(53);
                }
                usleep(30000);
            }
        }
    }
    out[@"panel_closed"] = @(closed);

    if (rec.failure) {
        out[@"why"] = rec.failure;
        emitJSON(out);
        return 0;
    }

    NSArray<CapturedFrame *> *frames = rec.frames;
    out[@"frames_count"] = @(frames.count);
    if (!frames.count) {
        out[@"outcome"] = @"no_frames";
        if (saveLastPath.length && rec.baseline) [rec saveFrame:rec.baseline toPath:saveLastPath];
        emitJSON(out);
        return 0;
    }

    NSUInteger distinct = 0;
    NSData *prevBytes = rec.baseline ? rec.baseline.bytes : nil;
    double firstChangeMs = -1;
    for (CapturedFrame *f in frames) {
        if (f.bytes != prevBytes) {
            distinct++;
            if (firstChangeMs < 0) firstChangeMs = f.stamp - t0;
            prevBytes = f.bytes;
        }
    }
    out[@"distinct_frames"] = @(distinct);
    if (firstChangeMs >= 0) out[@"first_change_ms"] = @(firstChangeMs);

    if (saveLastPath.length) {
        [rec saveFrame:frames.lastObject toPath:saveLastPath];
    }

    // Fast cropped OCR for binary search; fall back to Accurate only if Fast misses on the last frame.
    NSMutableDictionary<NSData *, NSNumber *> *cache = [NSMutableDictionary new];
    __block BOOL useAccurate = NO;
    BOOL (^frameHasWords)(NSUInteger, NSString **) = ^BOOL(NSUInteger idx, NSString **textOut) {
        CapturedFrame *f = frames[idx];
        if (!textOut && cache[f.bytes]) return cache[f.bytes].boolValue;
        CGImageRef img = [rec copyImageForFrame:f cropPoints:panelBounds];
        if (!img) return NO;
        NSString *txt = ocrText(img, useAccurate);
        CGImageRelease(img);
        if (textOut) *textOut = txt;
        BOOL ok = textMatchesExpect(txt, pat1, pat2);
        cache[f.bytes] = @(ok);
        return ok;
    };

    NSString *lastText = nil;
    NSUInteger high = frames.count - 1;
    BOOL foundLast = frameHasWords(high, &lastText);
    if (!foundLast) {
        [cache removeAllObjects];
        useAccurate = YES;
        foundLast = frameHasWords(high, &lastText);
    }
    out[@"ocr_mode"] = useAccurate ? @"accurate" : @"fast";
    out[@"last_ocr_snippet"] = lastText.length > 400 ? [lastText substringToIndex:400] : (lastText ?: @"");
    if (!foundLast) {
        if (saveLastPath.length && !CGRectIsEmpty(panelBounds)) {
            [rec saveFrame:frames.lastObject cropPoints:panelBounds toPath:[saveLastPath stringByAppendingString:@".crop.png"]];
        }
        out[@"outcome"] = @"no_word";
        emitJSON(out);
        return 0;
    }

    if (requireTag.length) {
        out[@"tag_matched"] = @(textHasTag(lastText, requireTag));
    }

    // Binary search over distinct frames (fast: ceil(log2(distinct)) Vision calls).
    NSUInteger low = 0;
    while (low < high) {
        NSUInteger mid = low + (high - low) / 2;
        if (low && frames[mid].bytes == frames[low - 1].bytes) {
            low = mid + 1;
        } else if (frames[mid].bytes == frames[high].bytes) {
            high = mid;
        } else if (frameHasWords(mid, NULL)) {
            high = mid;
        } else {
            low = mid + 1;
        }
    }

    double wordStamp = frames[low].stamp;
    double prevStamp = low > 0 ? frames[low - 1].shown : t0;
    if (prevStamp < t0) prevStamp = t0;

    out[@"outcome"] = @"ok";
    out[@"word_ms"] = @(wordStamp - t0);
    out[@"prev_frame_ms"] = @(prevStamp - t0);
    out[@"word_step_ms"] = @(wordStamp - prevStamp);
    out[@"delivery_lag_ms"] = @(frames[low].delivered - wordStamp);
    out[@"word_frame_index"] = @(low);
    emitJSON(out);
    return 0;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (!isHostedGitHubMac()) {
            fprintf(stderr, "ql_press refuses to run outside GitHub-hosted macOS runners.\n");
            return 2;
        }
        if (argc >= 2 && !strcmp(argv[1], "--check")) {
            return runCheck();
        }
        if (argc >= 3 && !strcmp(argv[1], "--uttype")) {
            return runUTType(argv[2]);
        }
        if (argc >= 2 && !strcmp(argv[1], "--press")) {
            NSString *variant = @"unknown";
            int pressNum = 1;
            NSString *pat1 = @"Harbor\\s+Beacon";
            NSString *pat2 = @"stone\\s+pier";
            NSString *requireTag = nil;
            double captureMs = 1800.0;
            NSString *saveLast = nil;
            NSString *saveColor = nil;
            for (int i = 2; i < argc; i++) {
                if (!strcmp(argv[i], "--variant") && i + 1 < argc) variant = @(argv[++i]);
                else if (!strcmp(argv[i], "--press-num") && i + 1 < argc) pressNum = atoi(argv[++i]);
                else if (!strcmp(argv[i], "--expect1") && i + 1 < argc) pat1 = @(argv[++i]);
                else if (!strcmp(argv[i], "--expect2") && i + 1 < argc) pat2 = @(argv[++i]);
                else if (!strcmp(argv[i], "--require-tag") && i + 1 < argc) requireTag = @(argv[++i]);
                else if (!strcmp(argv[i], "--capture-ms") && i + 1 < argc) captureMs = atof(argv[++i]);
                else if (!strcmp(argv[i], "--save-last") && i + 1 < argc) saveLast = @(argv[++i]);
                else if (!strcmp(argv[i], "--save-color") && i + 1 < argc) saveColor = @(argv[++i]);
                else {
                    fprintf(stderr, "Unknown arg: %s\n", argv[i]);
                    return 2;
                }
            }
            return runPress(variant, pressNum, pat1, pat2, requireTag, captureMs, saveLast, saveColor);
        }
        fprintf(stderr, "Usage: ql_press --check | --uttype PATH | --press ...\n");
        return 2;
    }
}
