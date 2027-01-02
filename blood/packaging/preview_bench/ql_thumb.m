// ql_thumb: times real macOS QuickLookThumbnailing requests on GitHub-hosted Macs.
// Refuses to run anywhere outside GitHub-hosted macOS runners.
#import <Cocoa/Cocoa.h>
#import <QuickLookThumbnailing/QuickLookThumbnailing.h>
#include <time.h>

static double nowMs(void) {
    return (double)clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6;
}

static BOOL isHostedGitHubMac(void) {
    const char *gha = getenv("GITHUB_ACTIONS");
    const char *env = getenv("RUNNER_ENVIRONMENT");
    return gha && !strcmp(gha, "true") && env && !strcmp(env, "github-hosted");
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (!isHostedGitHubMac()) {
            fprintf(stderr, "ql_thumb refuses to run outside GitHub-hosted macOS runners.\n");
            return 2;
        }
        if (argc < 2) {
            fprintf(stderr, "Usage: ql_thumb FILE [SAVE_PNG]\n");
            return 2;
        }
        NSURL *url = [NSURL fileURLWithPath:@(argv[1])];
        NSString *savePath = (argc >= 3) ? @(argv[2]) : nil;

        QLThumbnailGenerationRequest *req =
            [[QLThumbnailGenerationRequest alloc] initWithFileAtURL:url
                                                               size:CGSizeMake(256, 256)
                                                              scale:2.0
                                                representationTypes:QLThumbnailGenerationRequestRepresentationTypeThumbnail];
        dispatch_semaphore_t sem = dispatch_semaphore_create(0);
        __block double elapsed = -1.0;
        __block NSString *errStr = nil;
        __block NSInteger w = 0, h = 0;
        double t0 = nowMs();

        [QLThumbnailGenerator.sharedGenerator generateBestRepresentationForRequest:req
                                                                 completionHandler:^(QLThumbnailRepresentation *rep, NSError *err) {
            elapsed = nowMs() - t0;
            if (err) {
                errStr = err.localizedDescription;
            } else if (rep && rep.CGImage) {
                w = (NSInteger)CGImageGetWidth(rep.CGImage);
                h = (NSInteger)CGImageGetHeight(rep.CGImage);
                if (savePath.length) {
                    NSBitmapImageRep *bmp = [[NSBitmapImageRep alloc] initWithCGImage:rep.CGImage];
                    [[bmp representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:savePath atomically:YES];
                }
            }
            dispatch_semaphore_signal(sem);
        }];
        BOOL timedOut = dispatch_semaphore_wait(sem, dispatch_time(DISPATCH_TIME_NOW, 15 * NSEC_PER_SEC)) != 0;
        NSDictionary *out = @{
            @"file": url.lastPathComponent ?: @"",
            @"ok": @(!timedOut && !errStr && w > 0),
            @"ms": @(elapsed),
            @"width": @(w),
            @"height": @(h),
            @"error": timedOut ? @"timeout" : (errStr ?: NSNull.null),
        };
        NSData *json = [NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingSortedKeys error:nil];
        fwrite(json.bytes, 1, json.length, stdout);
        fputc('\n', stdout);
        fflush(stdout);
        return 0;
    }
}
