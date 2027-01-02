// One desktop-independent window with real cursor captured (`showsCursor = YES`).
// Derived from video/record/window.m; keeps the exact single-window filter (excluding all other windows).
#import <AppKit/AppKit.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <AVFoundation/AVFoundation.h>
#import <mach/mach_time.h>
#import <stdatomic.h>
#import <unistd.h>

static uint64_t nano(uint64_t ticks) {
    static mach_timebase_info_data_t scale;
    if (!scale.denom) mach_timebase_info(&scale);
    return (uint64_t)((__uint128_t)ticks * scale.numer / scale.denom);
}
static void fail(NSString *why) {
    fprintf(stderr, "Capture stopped: %s\n", why.UTF8String);
    exit(2);
}
static void waitFor(dispatch_semaphore_t gate) {
    if (dispatch_semaphore_wait(gate,dispatch_time(DISPATCH_TIME_NOW,8*NSEC_PER_SEC)))
        fail(@"ScreenCaptureKit or encoder timeout");
}
static SCShareableContent *inventory(void) {
    __block SCShareableContent *list;
    dispatch_semaphore_t gate=dispatch_semaphore_create(0);
    [SCShareableContent getShareableContentExcludingDesktopWindows:YES onScreenWindowsOnly:YES
        completionHandler:^(SCShareableContent *content, NSError *error) {
            if (!content) fail(error.localizedDescription);
            list=content;
            dispatch_semaphore_signal(gate);
        }];
    waitFor(gate);
    return list;
}

@interface Sink : NSObject <SCStreamOutput,SCStreamDelegate> {
@public
    AVAssetWriter *movie;
    AVAssetWriterInput *input;
    AVAssetWriterInputPixelBufferAdaptor *adaptor;
    FILE *csv;
    int w,h;
    uint64_t origin,last,count,dropped;
}
@end
@implementation Sink
- (void)stream:(SCStream *)stream didStopWithError:(NSError *)error { fail(error.localizedDescription); }
- (void)stream:(SCStream *)stream didOutputSampleBuffer:(CMSampleBufferRef)sample ofType:(SCStreamOutputType)type {
    @autoreleasepool {
        if (type!=SCStreamOutputTypeScreen || !CMSampleBufferIsValid(sample)) return;
        NSArray *items=(__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(sample,false);
        NSDictionary *info=items.firstObject;
        NSNumber *status=info[SCStreamFrameInfoStatus];
        if (!status || (status.integerValue!=SCFrameStatusComplete && status.integerValue!=SCFrameStatusStarted)) return;
        CVPixelBufferRef p=CMSampleBufferGetImageBuffer(sample);
        if (!p && status.integerValue==SCFrameStatusStarted) return;
        if (!p || CVPixelBufferGetWidth(p)!=w || CVPixelBufferGetHeight(p)!=h ||
            CVPixelBufferGetPixelFormatType(p)!=kCVPixelFormatType_32BGRA) fail(@"Unexpected frame format");
        uint64_t stamp=nano([info[SCStreamFrameInfoDisplayTime] unsignedLongLongValue]);
        if (!stamp || stamp<=last) fail(@"Missing or unordered display time");
        if (!input.readyForMoreMediaData) { dropped++; return; }
        if (!count) origin=stamp;
        if (![adaptor appendPixelBuffer:p withPresentationTime:CMTimeMake(stamp-origin,1000000000)])
            fail(movie.error.localizedDescription ?: @"Cannot append frame");
        fprintf(csv,"%llu,%llu,%llu\n",count,stamp,stamp-origin);
        fflush(csv);
        last=stamp;
        if (++count==1 && !getenv("RECT")) { puts("FIRST"); fflush(stdout); }
    }
}
@end

static void take(void) {
    (void)inventory();
    double box[4]; const char *place=getenv("RECT");
    if (place && sscanf(place,"%lf,%lf,%lf,%lf",box,box+1,box+2,box+3)!=4) fail(@"Expected RECT=x,y,w,h");
    int pid=0;
    if (!place) {
        puts("ARMED"); fflush(stdout);
        if (scanf("%d",&pid)!=1 || pid<=1) fail(@"Expected the new app PID");
    }
    uint64_t start=nano(mach_absolute_time());
    SCWindow *one=nil;
    while(!place && !one && nano(mach_absolute_time())-start<8000000000ull) {
        @autoreleasepool {
            for (SCWindow *win in inventory().windows) {
                if (win.owningApplication.processID==pid && (win.windowLayer==0 || win.windowLayer==-1) && win.isOnScreen &&
                    win.frame.size.width>350 && win.frame.size.height>230) {
                    if (one) fail(@"Ambiguous window");
                    one=win;
                }
            }
            if (!one) usleep(2000);
        }
    }
    if (!one && !place) fail(@"No window for that process");
    CGRect rect=place ? CGRectMake(box[0],box[1],box[2],box[3]) : one.frame;
    __block NSInteger rate=0;
    dispatch_sync(dispatch_get_main_queue(), ^{
        CGFloat area=0;
        for(NSScreen *screen in NSScreen.screens) {
            CGDirectDisplayID did=[screen.deviceDescription[@"NSScreenNumber"] unsignedIntValue];
            CGRect overlap=CGRectIntersection(rect,CGDisplayBounds(did));
            if (overlap.size.width*overlap.size.height>area) {
                area=overlap.size.width*overlap.size.height;
                rate=screen.maximumFramesPerSecond;
            }
        }
    });
    if(rate<=0) fail(@"Cannot determine display rate");
    __block SCShareableContent *all;
    dispatch_semaphore_t listed=dispatch_semaphore_create(0);
    [SCShareableContent getShareableContentExcludingDesktopWindows:NO onScreenWindowsOnly:NO completionHandler:^(SCShareableContent *content, NSError *error) {
        if (!content) fail(error.localizedDescription);
        all=content; dispatch_semaphore_signal(listed);
    }];
    waitFor(listed);
    NSMutableArray *others=[NSMutableArray new];
    for (SCWindow *win in all.windows) if (!one || win.windowID!=one.windowID) [others addObject:win];
    SCDisplay *display=nil;
    for (SCDisplay *d in all.displays) if (CGRectContainsRect(d.frame,rect)) display=d;
    if (!display) fail(@"The window is not inside one display");
    SCContentFilter *filter=[[SCContentFilter alloc] initWithDisplay:display excludingWindows:others];
    double scale=filter.pointPixelScale;
    SCStreamConfiguration *cfg=[SCStreamConfiguration new];
    Sink *sink=[Sink new];
    sink->w=cfg.width=2*ceil(rect.size.width*scale/2);
    sink->h=cfg.height=2*ceil(rect.size.height*scale/2);
    cfg.minimumFrameInterval=CMTimeMake(1,(int32_t)rate);
    cfg.pixelFormat=kCVPixelFormatType_32BGRA;
    cfg.queueDepth=6;
    cfg.showsCursor=YES; // Real macOS cursor captured inside the single-window stream.
    cfg.capturesAudio=NO;
    cfg.sourceRect=CGRectOffset(rect,-display.frame.origin.x,-display.frame.origin.y);
    cfg.ignoreShadowsDisplay=YES;
    cfg.captureResolution=SCCaptureResolutionBest;
    sink->csv=fopen("frames.csv","wx");
    if(!sink->csv) fail(@"Cannot create frames.csv");
    fprintf(sink->csv,"frame,display_ns,movie_ns\n");
    FILE *meta=fopen("window.json","wx");
    if(!meta) fail(@"Cannot write window.json");
    fprintf(meta,"{\"pid\":%d,\"window\":%u,\"requested_hz\":%ld,\"scale\":%g,\"width\":%d,\"height\":%d,\"shows_cursor\":true,\"frame\":[%.1f,%.1f,%.1f,%.1f]}\n",
        pid,one ? one.windowID : 0,(long)rate,scale,sink->w,sink->h,
        rect.origin.x,rect.origin.y,rect.size.width,rect.size.height);
    fclose(meta);
    NSError *err=nil;
    sink->movie=[[AVAssetWriter alloc] initWithURL:[NSURL fileURLWithPath:@"window.mov"] fileType:AVFileTypeQuickTimeMovie error:&err];
    if(!sink->movie) fail(err.localizedDescription);
    NSDictionary *output=@{AVVideoCodecKey:AVVideoCodecTypeH264, AVVideoWidthKey:@(sink->w), AVVideoHeightKey:@(sink->h),
        AVVideoCompressionPropertiesKey:@{AVVideoAverageBitRateKey:@18000000,AVVideoAllowFrameReorderingKey:@NO,
                                          AVVideoExpectedSourceFrameRateKey:@(rate)}};
    sink->input=[AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeVideo outputSettings:output];
    sink->input.expectsMediaDataInRealTime=YES;
    sink->input.mediaTimeScale=1000000;
    sink->adaptor=[AVAssetWriterInputPixelBufferAdaptor assetWriterInputPixelBufferAdaptorWithAssetWriterInput:sink->input sourcePixelBufferAttributes:nil];
    [sink->movie addInput:sink->input];
    if(![sink->movie startWriting]) fail(sink->movie.error.localizedDescription);
    [sink->movie startSessionAtSourceTime:kCMTimeZero];
    dispatch_queue_t queue=dispatch_queue_create("window.frames",DISPATCH_QUEUE_SERIAL);
    SCStream *stream=[[SCStream alloc] initWithFilter:filter configuration:cfg delegate:sink];
    if(![stream addStreamOutput:sink type:SCStreamOutputTypeScreen sampleHandlerQueue:queue error:&err]) fail(err.localizedDescription);
    dispatch_semaphore_t gate=dispatch_semaphore_create(0);
    [stream startCaptureWithCompletionHandler:^(NSError *e){ if(e) fail(e.localizedDescription); dispatch_semaphore_signal(gate); }];
    waitFor(gate);
    if (place) {
        for (int i=0; !sink->count && i<4000; i++) usleep(1000);
        if (!sink->count) fail(@"No frame before the launch");
        puts("ARMED"); fflush(stdout);
        if (scanf("%d",&pid)!=1 || pid<=1) fail(@"Expected the new app PID");
        puts("FIRST"); fflush(stdout);
    }
    char finish[16];
    if(scanf("%15s",finish)!=1 || strcmp(finish,"STOP")) fail(@"Controller disconnected");
    uint64_t end=nano(mach_absolute_time());
    [stream stopCaptureWithCompletionHandler:^(NSError *e){ if(e) fail(e.localizedDescription); dispatch_semaphore_signal(gate); }];
    waitFor(gate);
    dispatch_sync(queue, ^{});
    if (!sink->count) fail(@"No complete frames");
    [sink->movie endSessionAtSourceTime:CMTimeMake(MAX(end,sink->last+1000000000/rate)-sink->origin,1000000000)];
    [sink->input markAsFinished];
    [sink->movie finishWritingWithCompletionHandler:^{ dispatch_semaphore_signal(gate); }];
    waitFor(gate);
    if(sink->movie.status!=AVAssetWriterStatusCompleted) fail(sink->movie.error.localizedDescription);
    if(sink->dropped) fprintf(stderr, "window: dropped %llu busy encoder frames (kept %llu)\n", sink->dropped, sink->count);
    fclose(sink->csv);
}

int main(int argc,char **argv) {
    @autoreleasepool {
        BOOL post=CGPreflightPostEventAccess(),record=CGPreflightScreenCaptureAccess();
        if(argc==2 && !strcmp(argv[1],"--check")) {
            printf("post=%d record=%d cursor=1\n",post,record); return 0;
        }
        if(argc!=2 || strcmp(argv[1],"--arm") || !record) fail(@"Screen Recording access required");
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{ @autoreleasepool { take(); exit(0); } });
        [[NSRunLoop mainRunLoop] addPort:[NSMachPort port] forMode:NSDefaultRunLoopMode];
        [[NSRunLoop mainRunLoop] run];
        return 2;
    }
}
