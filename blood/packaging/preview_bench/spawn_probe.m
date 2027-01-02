// GitHub-only Step 1 proof extension: tests whether a sandboxed Quick Look
// preview extension can posix_spawn Contents/MacOS/simplemd-blood from its own
// app bundle, send note bytes over stdin, read the answer from stdout, and
// verifies sandbox inheritance + cold/warm/early-child timing.
#import <Cocoa/Cocoa.h>
#import <QuickLookUI/QuickLookUI.h>
#import <os/log.h>

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef EARLY_SPAWN
#define EARLY_SPAWN 0
#endif

#ifndef POSIX_SPAWN_CLOEXEC_DEFAULT
#define POSIX_SPAWN_CLOEXEC_DEFAULT 0x4000
#endif

static uint64_t gLoadNs = 0;

static uint64_t nowNs(void) {
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
}

__attribute__((constructor)) static void probeCtor(void) {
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

typedef struct {
    pid_t pid;
    int stdinFd;
    int stdoutFd;
    int stderrFd;
    int spawnRc;
    int spawnErrno;
    uint64_t spawnStartNs;
    uint64_t spawnRetNs;
} SpawnedChild;

typedef struct {
    int spawnRc;
    int spawnErrno;
    pid_t childPid;
    int waitStatus;
    int exitCode;
    int termSig;
    BOOL timedOut;
    BOOL earlyUsed;
    double spawnCallMs;
    double spawnToFirstByteMs;
    double writeToFirstByteMs;
    double prepareToFirstByteMs;
    double earlyLeadMs;
    double readFileMs;
    double extLoadToPrepareMs;
    double totalMs;
    NSUInteger inputBytes;
    NSString *reply;
    NSString *stderrText;
} ProbeResult;

static void setNonBlockCloexec(int fd) {
    int fl = fcntl(fd, F_GETFL, 0);
    if (fl >= 0) (void)fcntl(fd, F_SETFL, fl | O_NONBLOCK);
    (void)fcntl(fd, F_SETFD, FD_CLOEXEC);
}

static SpawnedChild spawnChild(const char *exePath, char *const argv[]) {
    SpawnedChild c = { .pid = -1, .stdinFd = -1, .stdoutFd = -1, .stderrFd = -1 };
    if (!exePath || !exePath[0]) {
        c.spawnRc = ENOENT;
        c.spawnErrno = ENOENT;
        return c;
    }

    int inP[2] = { -1, -1 };
    int outP[2] = { -1, -1 };
    int errP[2] = { -1, -1 };
    if (pipe(inP) != 0 || pipe(outP) != 0 || pipe(errP) != 0) {
        c.spawnRc = errno;
        c.spawnErrno = errno;
        for (int i = 0; i < 2; i++) {
            if (inP[i] >= 0) close(inP[i]);
            if (outP[i] >= 0) close(outP[i]);
            if (errP[i] >= 0) close(errP[i]);
        }
        return c;
    }

    setNonBlockCloexec(inP[1]);
    setNonBlockCloexec(outP[0]);
    setNonBlockCloexec(errP[0]);
#ifdef F_SETNOSIGPIPE
    (void)fcntl(inP[1], F_SETNOSIGPIPE, 1);
#endif

    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attr;
    posix_spawn_file_actions_init(&actions);
    posix_spawnattr_init(&attr);

    posix_spawn_file_actions_adddup2(&actions, inP[0], STDIN_FILENO);
    posix_spawn_file_actions_adddup2(&actions, outP[1], STDOUT_FILENO);
    posix_spawn_file_actions_adddup2(&actions, errP[1], STDERR_FILENO);
    posix_spawn_file_actions_addclose(&actions, inP[0]);
    posix_spawn_file_actions_addclose(&actions, inP[1]);
    posix_spawn_file_actions_addclose(&actions, outP[0]);
    posix_spawn_file_actions_addclose(&actions, outP[1]);
    posix_spawn_file_actions_addclose(&actions, errP[0]);
    posix_spawn_file_actions_addclose(&actions, errP[1]);

    short flags = POSIX_SPAWN_CLOEXEC_DEFAULT;
    posix_spawnattr_setflags(&attr, flags);

    char *emptyEnv[] = { NULL };
    c.spawnStartNs = nowNs();
    errno = 0;
    c.spawnRc = posix_spawn(&c.pid, exePath, &actions, &attr, argv, emptyEnv);
    c.spawnErrno = errno;
    c.spawnRetNs = nowNs();

    posix_spawn_file_actions_destroy(&actions);
    posix_spawnattr_destroy(&attr);

    close(inP[0]);
    close(outP[1]);
    close(errP[1]);

    if (c.spawnRc != 0) {
        close(inP[1]);
        close(outP[0]);
        close(errP[0]);
        c.pid = -1;
        return c;
    }

    c.stdinFd = inP[1];
    c.stdoutFd = outP[0];
    c.stderrFd = errP[0];
    return c;
}

#if EARLY_SPAWN
static void killAndCleanupChild(SpawnedChild *c) {
    if (!c) return;
    if (c->stdinFd >= 0) { close(c->stdinFd); c->stdinFd = -1; }
    if (c->stdoutFd >= 0) { close(c->stdoutFd); c->stdoutFd = -1; }
    if (c->stderrFd >= 0) { close(c->stderrFd); c->stderrFd = -1; }
    if (c->pid > 0) {
        (void)kill(c->pid, SIGKILL);
        int st = 0;
        (void)waitpid(c->pid, &st, 0);
        c->pid = -1;
    }
}
#endif

static ProbeResult runChildIO(SpawnedChild *c, NSData *input, uint64_t prepareStartNs, BOOL earlyUsed) {
    ProbeResult r = {0};
    r.spawnRc = c->spawnRc;
    r.spawnErrno = c->spawnErrno;
    r.childPid = c->pid;
    r.exitCode = -1;
    r.termSig = 0;
    r.earlyUsed = earlyUsed;
    r.inputBytes = input.length;
    r.spawnCallMs = (double)(c->spawnRetNs - c->spawnStartNs) / 1e6;
    if (earlyUsed && prepareStartNs >= c->spawnStartNs) {
        r.earlyLeadMs = (double)(prepareStartNs - c->spawnStartNs) / 1e6;
    }

    if (c->spawnRc != 0 || c->pid <= 0) {
        r.reply = @"";
        r.stderrText = @"";
        return r;
    }

    const uint8_t *inPtr = (const uint8_t *)input.bytes;
    size_t inLen = input.length;
    size_t inOff = 0;

    NSMutableData *outBuf = [NSMutableData dataWithCapacity:256];
    NSMutableData *errBuf = [NSMutableData dataWithCapacity:256];

    uint64_t writeStartNs = nowNs();
    uint64_t firstByteNs = 0;
    uint64_t deadlineNs = writeStartNs + 5000000000ULL;

    if (inLen == 0 && c->stdinFd >= 0) {
        close(c->stdinFd);
        c->stdinFd = -1;
    }

    while (c->stdinFd >= 0 || c->stdoutFd >= 0 || c->stderrFd >= 0) {
        uint64_t now = nowNs();
        if (now >= deadlineNs) {
            r.timedOut = YES;
            break;
        }
        int remMs = (int)((deadlineNs - now) / 1000000ULL);
        if (remMs < 1) remMs = 1;

        struct pollfd fds[3];
        int nfds = 0;
        int idxIn = -1, idxOut = -1, idxErr = -1;
        if (c->stdinFd >= 0) {
            idxIn = nfds;
            fds[nfds++] = (struct pollfd){ .fd = c->stdinFd, .events = POLLOUT };
        }
        if (c->stdoutFd >= 0) {
            idxOut = nfds;
            fds[nfds++] = (struct pollfd){ .fd = c->stdoutFd, .events = POLLIN };
        }
        if (c->stderrFd >= 0) {
            idxErr = nfds;
            fds[nfds++] = (struct pollfd){ .fd = c->stderrFd, .events = POLLIN };
        }

        int pr = poll(fds, (nfds_t)nfds, remMs);
        if (pr < 0) {
            if (errno == EINTR) continue;
            break;
        }
        if (pr == 0) {
            r.timedOut = YES;
            break;
        }

        if (idxIn >= 0 && (fds[idxIn].revents & (POLLOUT | POLLERR | POLLHUP))) {
            if (fds[idxIn].revents & (POLLERR | POLLHUP)) {
                close(c->stdinFd);
                c->stdinFd = -1;
            } else {
                ssize_t w = write(c->stdinFd, inPtr + inOff, inLen - inOff);
                if (w > 0) {
                    inOff += (size_t)w;
                    if (inOff >= inLen) {
                        close(c->stdinFd);
                        c->stdinFd = -1;
                    }
                } else if (w < 0 && errno != EAGAIN && errno != EINTR) {
                    close(c->stdinFd);
                    c->stdinFd = -1;
                }
            }
        }

        if (idxOut >= 0 && (fds[idxOut].revents & (POLLIN | POLLHUP | POLLERR))) {
            uint8_t tmp[4096];
            for (;;) {
                ssize_t n = read(c->stdoutFd, tmp, sizeof(tmp));
                if (n > 0) {
                    if (firstByteNs == 0) firstByteNs = nowNs();
                    if (outBuf.length < 65536) {
                        [outBuf appendBytes:tmp length:(NSUInteger)n];
                    }
                } else if (n == 0) {
                    close(c->stdoutFd);
                    c->stdoutFd = -1;
                    break;
                } else if (errno == EAGAIN) {
                    break;
                } else if (errno == EINTR) {
                    continue;
                } else {
                    close(c->stdoutFd);
                    c->stdoutFd = -1;
                    break;
                }
            }
        }

        if (idxErr >= 0 && (fds[idxErr].revents & (POLLIN | POLLHUP | POLLERR))) {
            uint8_t tmp[4096];
            for (;;) {
                ssize_t n = read(c->stderrFd, tmp, sizeof(tmp));
                if (n > 0) {
                    if (errBuf.length < 16384) {
                        [errBuf appendBytes:tmp length:(NSUInteger)n];
                    }
                } else if (n == 0) {
                    close(c->stderrFd);
                    c->stderrFd = -1;
                    break;
                } else if (errno == EAGAIN) {
                    break;
                } else if (errno == EINTR) {
                    continue;
                } else {
                    close(c->stderrFd);
                    c->stderrFd = -1;
                    break;
                }
            }
        }
    }

    if (c->stdinFd >= 0) { close(c->stdinFd); c->stdinFd = -1; }
    if (c->stdoutFd >= 0) { close(c->stdoutFd); c->stdoutFd = -1; }
    if (c->stderrFd >= 0) { close(c->stderrFd); c->stderrFd = -1; }

    if (r.timedOut) {
        (void)kill(c->pid, SIGKILL);
    }

    int status = 0;
    pid_t wr;
    do {
        wr = waitpid(c->pid, &status, 0);
    } while (wr < 0 && errno == EINTR);
    uint64_t reapedNs = nowNs();
    c->pid = -1;

    r.waitStatus = status;
    if (WIFEXITED(status)) {
        r.exitCode = WEXITSTATUS(status);
    } else if (WIFSIGNALED(status)) {
        r.termSig = WTERMSIG(status);
    }

    if (firstByteNs > 0) {
        r.spawnToFirstByteMs = (double)(firstByteNs - c->spawnStartNs) / 1e6;
        r.writeToFirstByteMs = (double)(firstByteNs - writeStartNs) / 1e6;
        if (firstByteNs >= prepareStartNs) {
            r.prepareToFirstByteMs = (double)(firstByteNs - prepareStartNs) / 1e6;
        }
    } else {
        r.spawnToFirstByteMs = -1.0;
        r.writeToFirstByteMs = -1.0;
        r.prepareToFirstByteMs = -1.0;
    }
    r.totalMs = (double)(reapedNs - prepareStartNs) / 1e6;

    NSString *outStr = [[NSString alloc] initWithData:outBuf encoding:NSUTF8StringEncoding] ?: @"";
    NSString *errStr = [[NSString alloc] initWithData:errBuf encoding:NSUTF8StringEncoding] ?: @"";
    r.reply = [outStr stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
    r.stderrText = [errStr stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
    return r;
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

static void emitProbeJSON(NSString *mode, NSString *fileName, const ProbeResult *r, NSString *exePath, int readErr) {
    NSDictionary *obj = @{
        @"mode": mode ?: @"",
        @"early_build": @(EARLY_SPAWN != 0),
        @"early_used": @(r->earlyUsed),
        @"file": fileName ?: @"",
        @"exe": exePath ?: @"",
        @"read_errno": @(readErr),
        @"input_bytes": @(r->inputBytes),
        @"pid": @(getpid()),
        @"child_pid": @(r->childPid),
        @"spawn_rc": @(r->spawnRc),
        @"spawn_errno": @(r->spawnErrno),
        @"wait_status": @(r->waitStatus),
        @"exit_code": @(r->exitCode),
        @"term_sig": @(r->termSig),
        @"timed_out": @(r->timedOut),
        @"spawn_call_ms": @(r->spawnCallMs),
        @"spawn_to_first_byte_ms": @(r->spawnToFirstByteMs),
        @"write_to_first_byte_ms": @(r->writeToFirstByteMs),
        @"prepare_to_first_byte_ms": @(r->prepareToFirstByteMs),
        @"early_lead_ms": @(r->earlyLeadMs),
        @"read_file_ms": @(r->readFileMs),
        @"ext_load_to_prepare_ms": @(r->extLoadToPrepareMs),
        @"total_ms": @(r->totalMs),
        @"reply": r->reply ?: @"",
        @"stderr": r->stderrText ?: @"",
    };
    NSData *json = [NSJSONSerialization dataWithJSONObject:obj options:0 error:nil];
    if (json) {
        NSString *s = [[NSString alloc] initWithData:json encoding:NSUTF8StringEncoding];
        if (s) {
            os_log_with_type(probeLog(), OS_LOG_TYPE_DEFAULT, "PROBE_JSON %{public}s", s.UTF8String);
        }
    }
}

#if EARLY_SPAWN
static pthread_mutex_t gEarlyLock = PTHREAD_MUTEX_INITIALIZER;
static SpawnedChild gEarlyChild = { .pid = -1, .stdinFd = -1, .stdoutFd = -1, .stderrFd = -1 };
static BOOL gHasEarlyChild = NO;
static dispatch_queue_t gPreSpawnQueue;

static void cleanupEarlyChild(void) {
    pthread_mutex_lock(&gEarlyLock);
    if (gHasEarlyChild) {
        killAndCleanupChild(&gEarlyChild);
        gHasEarlyChild = NO;
    }
    pthread_mutex_unlock(&gEarlyLock);
}
#endif

static NSString *headingFromNote(NSData *data, NSString *fallback) {
    if (!data.length) return fallback ?: @"EMPTY";
    NSString *s = [[NSString alloc] initWithBytes:data.bytes length:MIN(data.length, (NSUInteger)256) encoding:NSUTF8StringEncoding];
    if (!s.length) return fallback ?: @"NOTE";
    for (NSString *rawLine in [s componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet]) {
        NSString *line = [rawLine stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (!line.length || [line hasPrefix:@"#SANDBOX_PROBE"]) continue;
        while ([line hasPrefix:@"#"]) line = [[line substringFromIndex:1] stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (line.length) return line.length > 64 ? [line substringToIndex:64] : line;
    }
    return fallback ?: @"NOTE";
}

static NSAttributedString *formatProbeDisplay(NSString *heading, NSString *statusLine, NSString *detailLine) {
    NSMutableAttributedString *out = [NSMutableAttributedString new];
    NSDictionary *hAttr = @{
        NSFontAttributeName: [NSFont boldSystemFontOfSize:28.0],
        NSForegroundColorAttributeName: NSColor.blackColor,
    };
    NSDictionary *sAttr = @{
        NSFontAttributeName: [NSFont boldSystemFontOfSize:20.0],
        NSForegroundColorAttributeName: NSColor.blackColor,
    };
    NSDictionary *dAttr = @{
        NSFontAttributeName: [NSFont monospacedSystemFontOfSize:15.0 weight:NSFontWeightRegular],
        NSForegroundColorAttributeName: NSColor.darkGrayColor,
    };
    [out appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@"%@\n\n", heading ?: @"PROBE"] attributes:hAttr]];
    [out appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@"%@\n\n", statusLine ?: @""] attributes:sAttr]];
    if (detailLine.length) {
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:detailLine attributes:dAttr]];
    }
    return out;
}

@interface SpawnProbeController : NSViewController <QLPreviewingController>
@property (nonatomic, strong) NSTextView *textView;
@property (nonatomic, assign) NSUInteger callCount;
@end

@implementation SpawnProbeController

+ (void)initialize {
    if (self == [SpawnProbeController class]) {
        signal(SIGPIPE, SIG_IGN);
#if EARLY_SPAWN
        gPreSpawnQueue = dispatch_queue_create("com.jonathanrreed.qlspawnprobe.early", DISPATCH_QUEUE_SERIAL);
        atexit(cleanupEarlyChild);
#endif
    }
}

+ (NSString *)hostExecutablePath {
    NSURL *bundleURL = [NSBundle bundleForClass:self].bundleURL;
    NSURL *contentsURL = [[bundleURL URLByDeletingLastPathComponent] URLByDeletingLastPathComponent];
    NSURL *exeURL = [contentsURL URLByAppendingPathComponent:@"MacOS/simplemd-blood"];
    return exeURL.path;
}

#if EARLY_SPAWN
+ (void)schedulePreSpawn {
    NSString *exePath = [self hostExecutablePath];
    dispatch_async(gPreSpawnQueue, ^{
        pthread_mutex_lock(&gEarlyLock);
        BOOL already = gHasEarlyChild;
        pthread_mutex_unlock(&gEarlyLock);
        if (already) return;

        const char *cExe = exePath.fileSystemRepresentation;
        char *argv[] = { (char *)cExe, (char *)"--preview-probe", NULL };
        SpawnedChild c = spawnChild(cExe, argv);

        pthread_mutex_lock(&gEarlyLock);
        if (!gHasEarlyChild) {
            gEarlyChild = c;
            gHasEarlyChild = YES;
        } else {
            killAndCleanupChild(&c);
        }
        pthread_mutex_unlock(&gEarlyLock);
    });
}

+ (BOOL)takePreSpawned:(SpawnedChild *)outChild {
    __block BOOL got = NO;
    dispatch_sync(gPreSpawnQueue, ^{
        pthread_mutex_lock(&gEarlyLock);
        if (gHasEarlyChild) {
            *outChild = gEarlyChild;
            gEarlyChild = (SpawnedChild){ .pid = -1, .stdinFd = -1, .stdoutFd = -1, .stderrFd = -1 };
            gHasEarlyChild = NO;
            got = YES;
        }
        pthread_mutex_unlock(&gEarlyLock);
    });
    return got;
}
#endif

- (instancetype)initWithNibName:(NSNibName)nibNameOrNil bundle:(NSBundle *)nibBundleOrNil {
    self = [super initWithNibName:nil bundle:nil];
    if (self) {
#if EARLY_SPAWN
        [SpawnProbeController schedulePreSpawn];
#endif
    }
    return self;
}

- (void)dealloc {
#if EARLY_SPAWN
    cleanupEarlyChild();
#endif
}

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

- (void)showDisplay:(NSAttributedString *)attr {
    (void)self.view;
    [self.textView.textStorage setAttributedString:attr ?: [NSAttributedString new]];
    [self.textView scrollRangeToVisible:NSMakeRange(0, 0)];
}

- (void)preparePreviewOfFileAtURL:(NSURL *)url completionHandler:(void (^)(NSError * _Nullable))handler {
    uint64_t prepareStartNs = nowNs();
    double extLoadToPrepareMs = (gLoadNs > 0 && prepareStartNs >= gLoadNs) ? (double)(prepareStartNs - gLoadNs) / 1e6 : -1.0;
    NSString *exePath = [SpawnProbeController hostExecutablePath];
    NSString *fileName = url.lastPathComponent ?: @"unknown";
    const char *cExe = exePath.fileSystemRepresentation;

    int readErr = 0;
    uint64_t readStartNs = nowNs();
    NSData *fileData = readRegularFile(url, &readErr);
    double readFileMs = (double)(nowNs() - readStartNs) / 1e6;
    if (!fileData) {
        ProbeResult empty = {0};
        empty.spawnRc = -1;
        empty.exitCode = -1;
        empty.reply = @"";
        empty.stderrText = @"readRegularFile failed";
        emitProbeJSON(@"read_error", fileName, &empty, exePath, readErr);
        NSAttributedString *attr = formatProbeDisplay(@"READ FAILED", fileName, [NSString stringWithFormat:@"read_errno=%d", readErr]);
        dispatch_async(dispatch_get_main_queue(), ^{
            [self showDisplay:attr];
            handler(nil);
        });
        return;
    }

    NSString *heading = headingFromNote(fileData, fileName);
    NSAttributedString *displayAttr = nil;

#if !EARLY_SPAWN
    if ([fileName hasPrefix:@"sandbox-"]) {
        // First line format: #SANDBOX_PROBE outside=<path> ip=<ip> port=<port>
        NSString *text = [[NSString alloc] initWithData:fileData encoding:NSUTF8StringEncoding] ?: @"";
        NSRange nl = [text rangeOfString:@"\n"];
        NSString *firstLine = (nl.location != NSNotFound) ? [text substringToIndex:nl.location] : text;
        NSString *outsidePath = @"-";
        NSString *ipStr = @"127.0.0.1";
        NSString *portStr = @"0";
        for (NSString *tok in [firstLine componentsSeparatedByString:@" "]) {
            if ([tok hasPrefix:@"outside="]) outsidePath = [tok substringFromIndex:8];
            else if ([tok hasPrefix:@"ip="]) ipStr = [tok substringFromIndex:3];
            else if ([tok hasPrefix:@"port="]) portStr = [tok substringFromIndex:5];
        }

        // Probe A: outside file + local loopback listener.
        char *argvA[] = {
            (char *)cExe,
            (char *)"--preview-probe",
            (char *)outsidePath.fileSystemRepresentation,
            (char *)ipStr.UTF8String,
            (char *)portStr.UTF8String,
            NULL,
        };
        SpawnedChild childA = spawnChild(cExe, argvA);
        ProbeResult resA = runChildIO(&childA, fileData, prepareStartNs, NO);
        resA.readFileMs = readFileMs;
        resA.extLoadToPrepareMs = extLoadToPrepareMs;
        emitProbeJSON(@"sandbox_outside", fileName, &resA, exePath, 0);

        // Probe B: previewed note path itself + public IP 1.1.1.1:80.
        uint64_t tB = nowNs();
        char *argvB[] = {
            (char *)cExe,
            (char *)"--preview-probe",
            (char *)url.fileSystemRepresentation,
            (char *)"1.1.1.1",
            (char *)"80",
            NULL,
        };
        SpawnedChild childB = spawnChild(cExe, argvB);
        ProbeResult resB = runChildIO(&childB, fileData, tB, NO);
        emitProbeJSON(@"sandbox_note", fileName, &resB, exePath, 0);

        BOOL okA = (resA.spawnRc == 0 && resA.exitCode == 0 && [resA.reply hasPrefix:@"OK "]);
        displayAttr = formatProbeDisplay(
            heading,
            okA ? @"STATUS OK" : @"STATUS FAIL",
            [NSString stringWithFormat:@"%@\nA: rc=%d exit=%d %@\nB: rc=%d exit=%d %@",
             fileName, resA.spawnRc, resA.exitCode, resA.reply,
             resB.spawnRc, resB.exitCode, resB.reply]);
    } else
#endif
    {
        self.callCount += 1;
        BOOL earlyUsed = NO;
        SpawnedChild child = { .pid = -1, .stdinFd = -1, .stdoutFd = -1, .stderrFd = -1 };
#if EARLY_SPAWN
        earlyUsed = [SpawnProbeController takePreSpawned:&child];
        if (!earlyUsed) {
            char *argv[] = { (char *)cExe, (char *)"--preview-probe", NULL };
            child = spawnChild(cExe, argv);
        }
#else
        char *argv[] = { (char *)cExe, (char *)"--preview-probe", NULL };
        child = spawnChild(cExe, argv);
#endif
        ProbeResult res = runChildIO(&child, fileData, prepareStartNs, earlyUsed);
        res.readFileMs = readFileMs;
        res.extLoadToPrepareMs = extLoadToPrepareMs;
        NSString *mode = @"probe";
        if ([fileName hasPrefix:@"first-"]) mode = @"first";
        else if ([fileName hasPrefix:@"cold-purged-"]) mode = @"cold_purged";
        else if ([fileName hasPrefix:@"cold-"]) mode = @"cold";
        else if ([fileName hasPrefix:@"warm-"]) mode = @"warm";
        else if ([fileName hasPrefix:@"early-first-"]) mode = @"early_first";
        else if ([fileName hasPrefix:@"early-cold-purged-"]) mode = @"early_cold_purged";
        else if ([fileName hasPrefix:@"early-cold-"]) mode = @"early_cold";
        else if ([fileName hasPrefix:@"early-warm-"]) mode = @"early_warm";
        emitProbeJSON(mode, fileName, &res, exePath, 0);

        BOOL ok = (res.spawnRc == 0 && res.exitCode == 0 && [res.reply hasPrefix:@"OK "]);
        displayAttr = formatProbeDisplay(
            ok ? heading : @"PROBE REFUSED",
            ok ? @"STATUS OK" : @"STATUS FAIL",
            [NSString stringWithFormat:@"%@ mode=%@ bytes=%lu first=%.2fms\n%@",
             fileName, mode, (unsigned long)res.inputBytes, res.spawnToFirstByteMs,
             ok ? res.reply : [NSString stringWithFormat:@"rc=%d errno=%d exit=%d sig=%d %@",
                               res.spawnRc, res.spawnErrno, res.exitCode, res.termSig, res.stderrText]]);

#if EARLY_SPAWN
        if (ok) {
            // Pre-spawn next child right after answering so warm presses find one waiting on stdin.
            dispatch_async(dispatch_get_main_queue(), ^{
                [self showDisplay:displayAttr];
                handler(nil);
                [SpawnProbeController schedulePreSpawn];
            });
            return;
        }
#endif
    }

    dispatch_async(dispatch_get_main_queue(), ^{
        [self showDisplay:displayAttr];
        handler(nil);
    });
}

@end
