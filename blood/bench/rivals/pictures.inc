// The stream owns the pixel buffers. Copy only the full-range brightness plane,
// then release the buffer before the next picture. Vision runs after capture.
@interface WordPicture : NSObject
@property double stamp, delivered;
@property double shown;         // on the screen since then. Older than stamp only for a picture from before the switch
@property NSData *bytes;
@end
@implementation WordPicture
@end

enum { MaxWidth = 1440, MaxHeight = 960, MaxPictures = 3200, MaxBytes = 128 * 1024 * 1024 };

@interface Pictures : NSObject <SCStreamOutput, SCStreamDelegate>
@property NSMutableArray<WordPicture *> *frames;
@property size_t width, height, stride, bytes;
@property NSArray<NSValue *> *anchors;
@property dispatch_semaphore_t warm;
@property double switched;
@property NSData *placeholder;
@property int early;            // pictures after the switch that carry a display time from before it
@property double slowest;       // the longest way from the screen to us
@property (atomic) NSString *failure;
@end

@implementation Pictures
- (instancetype)init {
    if ((self = [super init])) _frames = [NSMutableArray new];
    return self;
}
- (void)stream:(SCStream *)stream didStopWithError:(NSError *)error {
    self.failure = @"capture failed";
}
- (void)stream:(SCStream *)stream didOutputSampleBuffer:(CMSampleBufferRef)sample ofType:(SCStreamOutputType)type {
    if (type == SCStreamOutputTypeScreen) [self save:sample];
}
- (void)save:(CMSampleBufferRef)sample {
    double delivered = now();
    @autoreleasepool {
        if (self.failure || !CMSampleBufferIsValid(sample)) return;
        NSArray *info = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(sample, false);
        NSNumber *status = info.firstObject[SCStreamFrameInfoStatus];
        if (!status || (status.integerValue != SCFrameStatusComplete && status.integerValue != SCFrameStatusStarted)) return;
        CVPixelBufferRef buffer = CMSampleBufferGetImageBuffer(sample);
        if (!buffer) return;
        double stamp = delivered, shown = delivered;
        if (_warm) {
            if (!_switched && _placeholder) return; // The warm-up surface is static.
            NSNumber *ticks = info.firstObject[SCStreamFrameInfoDisplayTime];
            mach_timebase_info_data_t tb;
            mach_timebase_info(&tb);
            stamp = ticks.doubleValue > 0 ? ticks.doubleValue * tb.numer / tb.denom / 1e6 :
                CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(sample))*1000;
            if (!isfinite(stamp) || stamp > delivered+50) {
                self.failure = @"invalid picture time";
                return;
            }
            shown = stamp;
            // A window that stood still since before the switch brings its old display time.
            // As the heading's own time only the arrival is certain: on the screen by now at
            // the latest. As proof that the heading was missing only the old time is.
            if (_switched && stamp < _switched) { stamp = delivered; _early++; }
            else if (_switched) _slowest = MAX(_slowest, delivered-stamp);
        }
        if (CVPixelBufferGetPixelFormatType(buffer) != kCVPixelFormatType_420YpCbCr8BiPlanarFullRange ||
            CVPixelBufferLockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly)) {
            self.failure = @"unexpected picture format";
            return;
        }
        size_t w = CVPixelBufferGetWidthOfPlane(buffer, 0), h = CVPixelBufferGetHeightOfPlane(buffer, 0);
        size_t stride = CVPixelBufferGetBytesPerRowOfPlane(buffer, 0);
        if (!_frames.count) { _width = w; _height = h; _stride = stride; }
        if (_frames.count >= MaxPictures) self.failure = @"picture count limit";
        else if (!w || !h || w > MaxWidth || h > MaxHeight || stride < w || stride > 2*MaxWidth ||
            w != _width || h != _height || stride != _stride) {
            self.failure = @"unexpected picture size";
        } else {
            NSData *gray = [NSData dataWithBytesNoCopy:CVPixelBufferGetBaseAddressOfPlane(buffer, 0)
                                                length:stride*h freeWhenDone:NO];
            WordPicture *frame = [WordPicture new];
            frame.stamp = stamp;
            frame.shown = shown;
            frame.delivered = delivered;
            frame.bytes = [gray compressedDataUsingAlgorithm:NSDataCompressionAlgorithmLZ4 error:nil];
            if (_warm && !_switched && frame.bytes) {
                _placeholder = frame.bytes;
                dispatch_semaphore_signal(_warm);
            } else if (_placeholder && [frame.bytes isEqual:_placeholder]) {
                // A delayed callback for the recorder's own window.
            } else if ([frame.bytes isEqual:_frames.lastObject.bytes]) {
                frame.bytes = _frames.lastObject.bytes;
                [_frames addObject:frame];
            } else if (!frame.bytes) self.failure = @"picture compression failed";
            else if (_bytes + frame.bytes.length > MaxBytes) self.failure = @"picture memory limit";
            else {
                _bytes += frame.bytes.length;
                [_frames addObject:frame];
            }
        }
        CVPixelBufferUnlockBaseAddress(buffer, kCVPixelBufferLock_ReadOnly);
    }
}
- (CGImageRef)copyFrame:(NSUInteger)i {
    @autoreleasepool {
        NSData *gray = [_frames[i].bytes decompressedDataUsingAlgorithm:NSDataCompressionAlgorithmLZ4 error:nil];
        if (gray.length != _stride * _height) finish(@"unreadable picture", nil);
        CGDataProviderRef provider = CGDataProviderCreateWithCFData((__bridge CFDataRef)gray);
        CGColorSpaceRef space = CGColorSpaceCreateDeviceGray();
        CGImageRef frame = CGImageCreate(_width, _height, 8, 8, _stride, space, (CGBitmapInfo)kCGImageAlphaNone,
                                         provider, NULL, false, kCGRenderingIntentDefault);
        CGColorSpaceRelease(space);
        CGDataProviderRelease(provider);
        if (!frame) finish(@"unreadable picture", nil);
        return frame;
    }
}
- (NSUInteger)read:(NSUInteger)i {
    @autoreleasepool {
        CGImageRef frame = [self copyFrame:i];
        NSArray *matches = headings(frame, NULL, _anchors);
        if (i == _frames.count-1) _anchors = matches;
        CGImageRelease(frame);
        return matches.count;
    }
}
- (void)saveLast:(NSString *)path {
    CGImageRef frame = [self copyFrame:_frames.count - 1];
    double scale = MIN(1, 800.0 / _width);
    size_t w = ceil(_width*scale), h = ceil(_height*scale);
    CGColorSpaceRef space = CGColorSpaceCreateDeviceGray();
    CGContextRef c = CGBitmapContextCreate(NULL, w, h, 8, 0, space, (CGBitmapInfo)kCGImageAlphaNone);
    CGColorSpaceRelease(space);
    if (!c) finish(@"thumbnail failed", nil);
    CGContextDrawImage(c, CGRectMake(0, 0, w, h), frame);
    CGImageRelease(frame);
    CGImageRef small = CGBitmapContextCreateImage(c);
    CGContextRelease(c);
    NSBitmapImageRep *image = [[NSBitmapImageRep alloc] initWithCGImage:small];
    CGImageRelease(small);
    if (![[image representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:path atomically:YES])
        finish(@"thumbnail failed", nil);
}
@end

// The note should stay open. Require the last picture to show the word,
// then halve the remaining interval until the two pictures are adjacent.
static double firstWord(Pictures *pictures, double absent) {
    NSArray<WordPicture *> *frames = pictures.frames;
    if (lastPath && frames.count) [pictures saveLast:lastPath];
    if (pictures.failure) finish(pictures.failure, nil);
    if (!frames.count) finish(@"no pictures", nil);
    out[@"last_no_window_ms"] = @(absent-t0);
    out[@"pictures"] = @(frames.count);
    out[@"pictures_from_before_switch"] = @(pictures.early);
    out[@"slowest_picture_ms"] = @(pictures.slowest);
    out[@"first_picture_ms"] = @(frames.firstObject.stamp - t0);
    out[@"onscreen_to_first_picture_ms"] = @(frames.firstObject.stamp-t0-[out[@"window_ms"] doubleValue]);
    NSUInteger low = 0, high = frames.count - 1;
    out[@"first_delivery_ms"] = @(frames.firstObject.delivered-frames.firstObject.stamp);
    NSUInteger count = [pictures read:high];
    if (!count) return 0;
    NSMutableDictionary<NSData *, NSNumber *> *read = [NSMutableDictionary new];
    read[frames[high].bytes] = @(count);
    // Find an upper bound quickly. A repaint can temporarily hide a heading.
    while (low < high) {
        NSUInteger mid = low + (high - low) / 2;
        if (low && frames[mid].bytes == frames[low-1].bytes) low = mid + 1;
        else if (frames[mid].bytes == frames[high].bytes) high = mid;
        else {
            NSUInteger matches = [pictures read:mid];
            read[frames[mid].bytes] = @(matches);
            if (matches) { high = mid; count = matches; }
            else low = mid + 1;
        }
    }
    // Verify every earlier distinct image, even across a blank interval.
    for (NSUInteger i = 0; i < low; i++) {
        NSData *image = frames[i].bytes;
        if (!read[image]) read[image] = @([pictures read:i]);
        if (read[image].unsignedIntegerValue) {
            count = read[image].unsignedIntegerValue;
            low = i;
            break;
        }
    }
    double stamp = frames[low].stamp, before = low ? MAX(absent, frames[low-1].shown) : absent;
    out[@"previous_picture_ms"] = low ? @(before-t0) : NSNull.null;
    out[@"heading_count"] = @(count);
    out[@"word_delivery_ms"] = @(frames[low].delivered-stamp);
    out[@"word_ms"] = @(stamp - t0);
    out[@"earliest_ms"] = low ? out[@"previous_picture_ms"] : out[@"last_no_window_ms"];
    out[@"latest_ms"] = out[@"word_ms"];
    out[@"first_gap_ms"] = @(frames.firstObject.stamp-absent);
    out[@"word_step_ms"] = @(stamp - before);
    return stamp;
}
