// GitHub-only Step 1 fallback proof extension: links ONLY pkg/markdown (and its
// deps text + html) directly into the Quick Look preview extension, with no child
// process, to compare cold (purged & unpurged), very-first, and warm start times
// directly against posix_spawn of simplemd-blood.
#import <Cocoa/Cocoa.h>
#import <QuickLookUI/QuickLookUI.h>
#import <os/log.h>

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stddef.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

extern uint64_t sm_fallback_parse(const uint8_t *ptr, size_t len, uint32_t mdx);
extern int32_t blood_thread_enter(void);
extern void blood_thread_leave(void);

static uint64_t gLoadNs = 0;

static uint64_t nowNs(void) {
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
}

__attribute__((constructor)) static void fallbackCtor(void) {
    gLoadNs = nowNs();
}

static os_log_t probeLog(void) {
    static os_log_t logObj;
    static dispatch_once_t onceToken;
    dispatch_once(&onceToken, ^{
        logObj = os_log_create("com.jonathanrreed.qlspawnprobe", "probe");
    });
    return logObj;
}

static NSData *readRegularFile(NSURL *url, int *outErr) {
    const char *path = url.fileSystemRepresentation;
    if (!path) {
        if (outErr) *outErr = EINVAL;
        return nil;
    }
    int fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW | O_NOCTTY);
    if (fd < 0) {
        if (outErr) *outErr = errno;
        return nil;
    }
    struct stat st;
    if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode)) {
        int e = errno ? errno : EFTYPE;
        close(fd);
        if (outErr) *outErr = e;
        return nil;
    }
    NSUInteger cap = (st.st_size > 0 && st.st_size < 10485760) ? (NSUInteger)st.st_size : 4096;
    NSMutableData *data = [NSMutableData dataWithCapacity:cap];
    uint8_t buf[32768];
    for (;;) {
        ssize_t n = read(fd, buf, sizeof(buf));
        if (n > 0) {
            if (data.length + (NSUInteger)n > 10485760) {
                close(fd);
                if (outErr) *outErr = EFBIG;
                return nil;
            }
            [data appendBytes:buf length:(NSUInteger)n];
        } else if (n == 0) {
            break;
        } else if (errno == EINTR) {
            continue;
        } else {
            int e = errno;
            close(fd);
            if (outErr) *outErr = e;
            return nil;
        }
    }
    close(fd);
    if (outErr) *outErr = 0;
    return data;
}

static NSString *headingFromNote(NSData *data, NSString *fallback) {
    if (!data.length) return fallback ?: @"EMPTY";
    NSString *s = [[NSString alloc] initWithBytes:data.bytes length:MIN(data.length, (NSUInteger)256) encoding:NSUTF8StringEncoding];
    if (!s.length) return fallback ?: @"NOTE";
    for (NSString *rawLine in [s componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet]) {
        NSString *line = [rawLine stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (!line.length) continue;
        while ([line hasPrefix:@"#"]) line = [[line substringFromIndex:1] stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (line.length) return line.length > 64 ? [line substringToIndex:64] : line;
    }
    return fallback ?: @"NOTE";
}

@interface FallbackProbeController : NSViewController <QLPreviewingController>
@property (nonatomic, strong) NSTextView *textView;
@end

@implementation FallbackProbeController

- (void)loadView {
    NSView *root = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, 620, 420)];
    root.wantsLayer = YES;
    root.layer.backgroundColor = NSColor.whiteColor.CGColor;

    NSTextView *tv = [[NSTextView alloc] initWithFrame:NSMakeRect(24, 24, 572, 372)];
    tv.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    tv.editable = NO;
    tv.selectable = YES;
    tv.drawsBackground = YES;
    tv.backgroundColor = NSColor.whiteColor;
    tv.textColor = NSColor.blackColor;
    tv.font = [NSFont fontWithName:@"Menlo" size:18.0] ?: [NSFont monospacedSystemFontOfSize:18.0 weight:NSFontWeightRegular];
    [root addSubview:tv];

    self.textView = tv;
    self.view = root;
    self.preferredContentSize = NSMakeSize(620, 420);
}

- (void)preparePreviewOfFileAtURL:(NSURL *)url completionHandler:(void (^)(NSError * _Nullable))handler {
    uint64_t prepareStartNs = nowNs();
    double extLoadToPrepareMs = (gLoadNs > 0 && prepareStartNs >= gLoadNs) ? (double)(prepareStartNs - gLoadNs) / 1e6 : -1.0;
    NSString *fileName = url.lastPathComponent ?: @"unknown";

    int readErr = 0;
    uint64_t readStartNs = nowNs();
    NSData *fileData = readRegularFile(url, &readErr);
    double readFileMs = (double)(nowNs() - readStartNs) / 1e6;

    uint64_t tokens = 0;
    double parseMs = -1.0;
    BOOL ok = NO;
    if (fileData) {
        uint64_t parseStartNs = nowNs();
        uint32_t isMdx = [fileName.lowercaseString containsString:@"mdx"] ? 1u : 0u;
        blood_thread_enter();
        tokens = sm_fallback_parse((const uint8_t *)fileData.bytes, fileData.length, isMdx);
        blood_thread_leave();
        parseMs = (double)(nowNs() - parseStartNs) / 1e6;
        ok = (tokens > 0 || fileData.length == 0);
    }

    NSString *mode = @"fb_probe";
    if ([fileName hasPrefix:@"fb-first-"]) mode = @"fb_first";
    else if ([fileName hasPrefix:@"fb-cold-purged-"]) mode = @"fb_cold_purged";
    else if ([fileName hasPrefix:@"fb-cold-"]) mode = @"fb_cold";
    else if ([fileName hasPrefix:@"fb-warm-"]) mode = @"fb_warm";

    NSString *heading = ok ? headingFromNote(fileData, fileName) : @"PROBE FAILED";
    NSMutableAttributedString *attr = [NSMutableAttributedString new];
    [attr appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@"%@\n\n", heading]
                                                                 attributes:@{NSFontAttributeName: [NSFont boldSystemFontOfSize:28.0],
                                                                              NSForegroundColorAttributeName: NSColor.blackColor}]];
    [attr appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@"%@\n\n", ok ? @"STATUS OK" : @"STATUS FAIL"]
                                                                 attributes:@{NSFontAttributeName: [NSFont boldSystemFontOfSize:20.0],
                                                                              NSForegroundColorAttributeName: NSColor.blackColor}]];
    [attr appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@"%@ mode=%@ bytes=%lu tokens=%llu parse=%.2fms",
                                                                             fileName, mode, (unsigned long)fileData.length,
                                                                             (unsigned long long)tokens, parseMs]
                                                                 attributes:@{NSFontAttributeName: [NSFont monospacedSystemFontOfSize:15.0 weight:NSFontWeightRegular],
                                                                              NSForegroundColorAttributeName: NSColor.darkGrayColor}]];

    dispatch_async(dispatch_get_main_queue(), ^{
        (void)self.view;
        [self.textView.textStorage setAttributedString:attr];
        [self.textView scrollRangeToVisible:NSMakeRange(0, 0)];
        double totalMs = (double)(nowNs() - prepareStartNs) / 1e6;
        NSDictionary *obj = @{
            @"mode": mode,
            @"file": fileName,
            @"pid": @(getpid()),
            @"read_errno": @(readErr),
            @"input_bytes": @(fileData.length),
            @"tokens": @(tokens),
            @"spawn_rc": @(ok ? 0 : -1),
            @"exit_code": @(ok ? 0 : 1),
            @"reply": ok ? [NSString stringWithFormat:@"OK bytes=%lu tokens=%llu", (unsigned long)fileData.length, (unsigned long long)tokens] : @"",
            @"ext_load_to_prepare_ms": @(extLoadToPrepareMs),
            @"read_file_ms": @(readFileMs),
            @"parse_ms": @(parseMs),
            @"total_ms": @(totalMs),
        };
        NSData *json = [NSJSONSerialization dataWithJSONObject:obj options:0 error:nil];
        if (json) {
            NSString *s = [[NSString alloc] initWithData:json encoding:NSUTF8StringEncoding];
            if (s) os_log_with_type(probeLog(), OS_LOG_TYPE_DEFAULT, "PROBE_JSON %{public}s", s.UTF8String);
        }
        handler(nil);
    });
}

@end
