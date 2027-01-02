// measure: starts one app with one note, measures it, closes it by its process id. One line of JSON on stdout.
//   measure [--memory | --typing [--edit]] [--document] [--picture] [--last PNG] [--capture MS] [--after MS] [--limit S] [--front] [--no-recents] [--word W] [--pids FILE] [--log FILE] [--env K=V]... -- PROGRAM ARGS...
// By default: time until the app's window is on the screen, and until WORD can be read in it by OCR or accessibility.
// With --memory: one picture only after the footprint, no accessibility. Sample the whole family at +3 s and again after two quiet seconds.
// --document: open the URL through Launch Services. --typing: time keys in a separate source editor run.
// --front: this program takes the front first and hands it to the app, as a start from the Dock would.
// --no-recents: the app cannot reach macOS's list of recent documents. AppKit adds a note there even with a limit of 0.
//   Only for apps without a sandbox of their own inside: Chromium's helpers do not start in one.
// The runner selects one reader for every app. Only typing runs post keys. Scrolling is local only.
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>
#import <Vision/Vision.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <libproc.h>
#include <mach/mach_time.h>
#include <spawn.h>
#include <sys/wait.h>
#include <sys/sysctl.h>

static NSInteger ownCopy;
static BOOL scrolling, scrollingDocument;
static pid_t app;
static NSRunningApplication *opened;
static NSString *lastPath;
static double t0;
static NSMutableDictionary *out;
static NSString *word = @"Sunflower";
static BOOL question(NSString *text) {
    NSString *pattern = @"\\btrial\\b|licen[sc]e (agreement|key|code)|\\bactivate\\b|\\b(sign|log)[ -]?in\\b|"
                         "terms (of (service|use)|and conditions)|\\beula\\b|\\bi agree\\b|accept (the )?terms|"
                         "purchase|trust the authors|a question|allow access|would you like|do you want|"
                         "check for updates automatically|\\?$|(can.t|cannot|could ?n.t|could not) (be )?open";
    return [text rangeOfString:pattern options:NSRegularExpressionSearch | NSCaseInsensitiveSearch].length > 0;
}
static BOOL hasWord(NSString *text) {
    NSString *pattern = [NSString stringWithFormat:@"\\b%@\\b", [NSRegularExpression escapedPatternForString:word]];
    return [text rangeOfString:pattern options:NSRegularExpressionSearch | NSCaseInsensitiveSearch].length > 0;
}
static double now(void) { return clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6; }

#ifdef IDLE_FILE
static double idle(void) {
    return [NSString stringWithContentsOfFile:@IDLE_FILE encoding:NSUTF8StringEncoding error:nil].doubleValue;
}
#endif

// ---- the app and its helpers: children, and what macOS charges to it (WebKit's helpers are not its children)
enum Relation { RelationOK, RelationGone, RelationMissing };
static enum Relation relations(pid_t pid, pid_t (^readParent)(pid_t), pid_t (^readOwner)(pid_t),
                               BOOL (^alive)(pid_t), pid_t *parent, pid_t *owner) {
    for (int attempt = 0; attempt < 2; attempt++) {
        *parent = readParent(pid);
        *owner = readOwner(pid);
        if (*parent >= 0 && *owner > 0) return RelationOK;
        if (!alive(pid)) return RelationGone;
    }
    return RelationMissing;
}

static BOOL predatesLaunch(pid_t pid) {
    struct kinfo_proc k = {0};
    int mib[] = {CTL_KERN, KERN_PROC, KERN_PROC_PID, pid};
    size_t size = sizeof k;
    if (sysctl(mib,4,&k,&size,NULL,0) || size != sizeof k || k.kp_proc.p_pid != pid) return NO;
    struct timeval start = k.kp_proc.p_starttime;
    uint64_t micros = (uint64_t)start.tv_sec * 1000000 + start.tv_usec;
    return micros && micros < [out[@"app_start_ns"] unsignedLongLongValue]/1000;
}

static BOOL completeFamily(NSMutableSet *set, NSDictionary *parent, NSSet *unresolved,
                           BOOL (^older)(pid_t)) {
    // Include descendants of both the main PID and any charged helper,
    // regardless of UID. Resolve unreadable owners only after closing the tree.
    for (NSUInteger before = 0; before != set.count;) {
        before = set.count;
        for (NSNumber *p in parent) if ([set containsObject:parent[p]]) [set addObject:p];
    }
    for (NSNumber *pid in unresolved)
        if (![set containsObject:pid] && !older(pid.intValue)) return NO;
    return YES;
}

static NSMutableSet<NSNumber *> *census(void) {
    static pid_t (*owner)(pid_t);
    if (!owner) owner = dlsym(RTLD_DEFAULT, "responsibility_get_pid_responsible_for_pid");
    pid_t all[8192]; int n = proc_listallpids(all, sizeof all);
    if (n <= 0 || n >= 8192) return nil;
    NSMutableDictionary *parent = [NSMutableDictionary new];
    NSMutableSet *set = [NSMutableSet setWithObject:@(app)];
    NSMutableSet *unresolved = [NSMutableSet new];
    NSUInteger other = 0;
    uid_t user = getuid();
    __block BOOL sameUser;
    pid_t (^readParent)(pid_t) = ^pid_t(pid_t pid) {
        struct proc_bsdshortinfo b;
        if (proc_pidinfo(pid, PROC_PIDT_SHORTBSDINFO, 0, &b, sizeof b) != sizeof b || b.pbsi_pid != pid) return -1;
        sameUser = b.pbsi_uid == user || b.pbsi_ruid == user || b.pbsi_svuid == user;
        return b.pbsi_ppid;
    };
    pid_t (^readOwner)(pid_t) = ^pid_t(pid_t pid) { return owner ? owner(pid) : -1; };
    BOOL (^alive)(pid_t) = ^BOOL(pid_t pid) { return !kill(pid,0) || errno != ESRCH; };
    for (int i = 0; i < n; i++) {
        pid_t pid = all[i], ppid, responsible;
        if (!pid) continue; // kernel_task cannot belong to the measured app.
        enum Relation state = relations(pid, readParent, readOwner, alive, &ppid, &responsible);
        if (state == RelationGone) continue;
        if (ppid < 0) return nil;
        if (state == RelationMissing) {
            if (sameUser) [unresolved addObject:@(pid)];
            else other++;
        }
        parent[@(pid)] = @(ppid);
        if (responsible == app) [set addObject:@(pid)];
    }
    // The row records the largest count in a single census, not the sum of repeats.
    out[@"unreadable_other_users"] = @(MAX(other, [out[@"unreadable_other_users"] unsignedIntegerValue]));
    if (!completeFamily(set,parent,unresolved,^BOOL(pid_t pid){ return predatesLaunch(pid) || !alive(pid); }))
        return nil;
    return set;
}
static NSMutableSet *retryCensus(NSMutableSet *(^count)(void)) {
    NSUInteger retries = 0;
    NSMutableSet *members = count();
    while (!members && retries < 5) {
        usleep(20000);
        retries++;
        members = count();
    }
    out[@"census_retries"] = @([out[@"census_retries"] unsignedIntegerValue] + retries);
    return members;
}
static NSMutableSet<NSNumber *> *family(void) {
    return retryCensus(^NSMutableSet *{ return census(); });
}
static double footprint(NSSet *pids, NSMutableDictionary *cpu) {
    static mach_timebase_info_data_t tb; if (!tb.denom) mach_timebase_info(&tb);
    double bytes = 0;
    for (NSNumber *p in pids) {
        struct rusage_info_v4 r;
        if (proc_pid_rusage(p.intValue, RUSAGE_INFO_V4, (rusage_info_t *)&r)) continue;
        bytes += r.ri_phys_footprint;
        cpu[p] = @((r.ri_user_time + r.ri_system_time) * (double)tb.numer / tb.denom / 1e6);
    }
    return bytes / 1048576;
}
// Files the family holds open in the real home folder outside our own one. lib.py's real_files says which are not allowed.
static NSArray *outside(NSString *ours, NSSet *pids) {
    NSMutableSet *found = [NSMutableSet new];
    for (NSNumber *p in pids) {
        struct proc_fdinfo f[4096]; int n = proc_pidinfo(p.intValue, PROC_PIDLISTFDS, 0, f, sizeof f) / (int)sizeof *f;
        for (int i = 0; i < n; i++) {
            struct vnode_fdinfowithpath v;
            if (f[i].proc_fdtype != PROX_FDTYPE_VNODE ||
                proc_pidfdinfo(p.intValue, f[i].proc_fd, PROC_PIDFDVNODEPATHINFO, &v, sizeof v) <= 0) continue;
            NSString *s = @(v.pvip.vip_path);
            if ([s hasPrefix:NSHomeDirectory()] && ![s hasPrefix:ours]) [found addObject:s];
        }
    }
    return found.allObjects;
}

static NSArray *names(NSSet *pids) {
    NSMutableArray *a = [NSMutableArray new];
    for (NSNumber *p in pids) { char s[PROC_PIDPATHINFO_MAXSIZE] = ""; proc_pidpath(p.intValue, s, sizeof s); [a addObject:@(s).lastPathComponent]; }
    return [a sortedArrayUsingSelector:@selector(compare:)];
}

// ---- the end
static void recordCensus(NSSet *pids) {
    if (!pids) out[@"close_fault"] = @"incomplete process list";
}
static void closeApp(void) {
    if (app <= 0) return;
    NSSet *pids = family(); int status;
    recordCensus(pids);
    out[@"app_end_ns"] = @(clock_gettime_nsec_np(CLOCK_REALTIME));
    out[@"app_runtime_ns"] = @(llround((now()-t0)*1e6));
    if (opened) {
        // Launch Services owns this process. It isn't a child we can waitpid().
        [opened forceTerminate];
        for (int i = 0; i < 150 && !opened.terminated; i++)
            [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.02]];
    } else {
        kill(app, SIGTERM);
        for (int i = 0; i < 150 && !waitpid(app, &status, WNOHANG); i++) usleep(20000);
        if (!waitpid(app, &status, WNOHANG)) { kill(app, SIGKILL); waitpid(app, &status, 0); }
    }
    usleep(200000);
    // Helpers normally leave with the app. A number can be reused, so look at the program's path again.
    NSString *root = [out[@"program"] componentsSeparatedByString:@"/Contents/"][0];
    for (NSNumber *p in pids) {
        char path[PROC_PIDPATHINFO_MAXSIZE] = "";
        if (p.intValue != app && proc_pidpath(p.intValue, path, sizeof path) > 0 && [@(path) hasPrefix:root]) kill(p.intValue, SIGKILL);
    }
    app = 0;
}
static NSNumber *loadAverage(void) {
    double load;
    return getloadavg(&load, 1) == 1 ? @(load) : nil;
}
static void beginLaunch(void) {
    out[@"load"] = out[@"load_before"] = loadAverage();
    out[@"app_start_ns"] = @(clock_gettime_nsec_np(CLOCK_REALTIME));
    t0 = now();
}
static volatile sig_atomic_t told;
static BOOL diagnostic;
static void saveWindow(void);
static __attribute__((noreturn)) void finish(NSString *outcome, NSString *why) {
    // Memory may already be complete while the extra ten-second CPU sample is pending.
    if (out[@"memory_mb"] && ([outcome isEqual:@"incomplete process list"] ||
                              [outcome isEqual:@"incomplete CPU sample"])) {
        out[@"close_fault"] = outcome;
        outcome = @"ok";
    }
    if (scrollingDocument && [@[@"no window", @"capture timeout", @"capture failed",
                                 @"recognition failed"] containsObject:outcome]) {
        why = why ?: outcome;
        outcome = @"not scrolled";
    }
    if (t0) out[@"launch_uptime_ms"] = @(t0);
    out[@"outcome"] = outcome; if (why) out[@"why"] = why;
    if (diagnostic && app > 0 && lastPath && !told) {
        diagnostic = NO;
        saveWindow();
    }
    closeApp();
    out[@"load_after"] = loadAverage();
#ifdef LOCAL_MAC
    if (ownCopy && ownCopy == NSPasteboard.generalPasteboard.changeCount)
        [NSPasteboard.generalPasteboard clearContents];
#endif
    NSData *d = [NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingSortedKeys error:nil];
    fwrite(d.bytes, 1, d.length, stdout); puts(""); fflush(stdout);
    _exit([outcome isEqual:@"input"] || [outcome isEqual:@"not quiet"] ? 3 : 0);
}
static void tell(int s) {
    told = 1;
#ifdef LOCAL_MAC
    // Vision can block the main thread. Stop the measured app even then.
    if (app > 0) kill(app, SIGTERM);
#endif
}
static void check(void) {
    int status;
    if (told || getppid() == 1) finish(@"input", @"asked to stop");
    if (opened && kill(app, 0) && errno == ESRCH) { app = 0; finish(@"died", @"document app closed"); }
    if (!opened && waitpid(app, &status, WNOHANG) == app) { app = 0; finish(@"died", [NSString stringWithFormat:@"status %d", status]); }
#ifdef IDLE_FILE
    if (idle() < now() - t0) finish(@"input", @"keyboard or mouse");
#endif
}
static void rest(double ms) { for (double end = now() + ms; now() < end; usleep(50000)) check(); }

// ---- windows, from the window list: no picture and no accessibility
static NSSet *promptOwners;
static NSArray *prompts(void) {
    NSMutableArray *a = [NSMutableArray new];
    if (!promptOwners) promptOwners = [NSSet setWithArray:@[@"SecurityAgent", @"UserNotificationCenter", @"CoreServicesUIAgent", @"universalAccessAuthWarn", @"coreautha"]];
    for (NSDictionary *w in CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, 0)))
        if ([promptOwners containsObject:w[(id)kCGWindowOwnerName] ?: @""]) [a addObject:w[(id)kCGWindowNumber]];
    return a;
}
static NSArray *known;
static CGWindowID target;
static int windows(BOOL *covered) {
    int n = 0; NSMutableArray *above = [NSMutableArray new];
    for (NSDictionary *w in CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, 0))) {
        if ([promptOwners containsObject:w[(id)kCGWindowOwnerName] ?: @""] &&
            ![known containsObject:w[(id)kCGWindowNumber]]) finish(@"dialog", @"a question from macOS itself");
        CGRect r; CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r);
        int layer = [w[(id)kCGWindowLayer] intValue];
        if ([w[(id)kCGWindowAlpha] doubleValue] < .1 || r.size.width < 200 || r.size.height < 100) continue;
        if ([w[(id)kCGWindowOwnerPID] intValue] != app) { if (!layer) [above addObject:@(r)]; continue; }
        if (layer != 0 && layer != 3 && layer != 8) continue;     // normal, floating, modal panel
        if (!n) {
            target = [w[(id)kCGWindowNumber] unsignedIntValue];
            if (!out[@"window_ms"]) {
                out[@"window_width_pt"] = @(r.size.width);
                out[@"window_height_pt"] = @(r.size.height);
            }
        }
        if (!n++ && covered) for (NSValue *v in above) if (CGRectIntersectsRect(v.rectValue, r)) *covered = YES;
    }
    return n;
}
static void systemPrompt(void) {
    for (id w in prompts()) if (![known containsObject:w]) finish(@"dialog", @"a question from macOS itself");
}

// Give a sandboxed document app the URL and its access grant in the same open event.
static NSWorkspaceOpenConfiguration *configuration(char **argv, char **env) {
    NSWorkspaceOpenConfiguration *config = [NSWorkspaceOpenConfiguration configuration];
    config.createsNewApplicationInstance = YES;
    config.addsToRecentItems = NO;
    config.promptsUserIfNeeded = NO;
    NSMutableArray *args = [NSMutableArray new];
    for (char **p = argv + 2; *p; p++) [args addObject:@(*p)];
    config.arguments = args;
    NSMutableDictionary *vars = [NSMutableDictionary new];
    for (char **p = env; *p; p++) {
        NSString *pair = @(*p);
        NSRange split = [pair rangeOfString:@"="];
        if (split.location == NSNotFound) finish(@"bad environment", nil);
        vars[[pair substringToIndex:split.location]] = [pair substringFromIndex:NSMaxRange(split)];
    }
    config.environment = vars;
    return config;
}
static void openDocument(char **argv, char **env) {
    NSURL *file = [NSURL fileURLWithPath:@(argv[1])];
    NSURL *exe = [NSURL fileURLWithPath:@(argv[0])].URLByResolvingSymlinksInPath;
    NSURL *bundle = exe.URLByDeletingLastPathComponent.URLByDeletingLastPathComponent.URLByDeletingLastPathComponent;
    NSWorkspaceOpenConfiguration *config = configuration(argv, env);
    NSWorkspace *workspace = NSWorkspace.sharedWorkspace;
    // Subscribe before requesting the document. No running-app enumeration
    // between the first window and the common single-window capture path.
    __block NSRunningApplication *received;
    __block BOOL completed = NO;
    id token = [workspace.notificationCenter addObserverForName:NSWorkspaceWillLaunchApplicationNotification
        object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *notification) {
        NSRunningApplication *r = notification.userInfo[NSWorkspaceApplicationKey];
        if (r.processIdentifier > 0 && [r.executableURL.URLByResolvingSymlinksInPath.path isEqual:exe.path])
            received = r;
    }];
    beginLaunch();
    [workspace openURLs:@[file] withApplicationAtURL:bundle configuration:config
        completionHandler:^(NSRunningApplication *running, NSError *error) {
        dispatch_async(dispatch_get_main_queue(), ^{ if (!received) received = running; completed = YES; });
    }];
    while (!received && !completed) {
        if (told || now() - t0 > 30000) finish(@"document launch timed out", nil);
        [NSRunLoop.currentRunLoop runMode:NSDefaultRunLoopMode beforeDate:[NSDate dateWithTimeIntervalSinceNow:.001]];
    }
    [workspace.notificationCenter removeObserver:token];
    opened = received;
    if (opened.processIdentifier <= 0 || ![opened.executableURL.URLByResolvingSymlinksInPath.path isEqual:exe.path])
        finish(@"document launch failed", nil);
    app = opened.processIdentifier;
}

// ---- reading the window's text by accessibility
typedef struct { int left; BOOL found; __unsafe_unretained NSMutableArray *texts; __unsafe_unretained NSMutableString *box; } Look;
static id attr(AXUIElementRef e, CFStringRef name) {
    CFTypeRef v = NULL; return AXUIElementCopyAttributeValue(e, name, &v) ? nil : CFBridgingRelease(v);
}
static void look(AXUIElementRef e, int depth, Look *l) {
    if (l->left-- <= 0 || depth > 45) return;
    CFArrayRef raw = NULL;
    NSArray *names = @[@"AXRole", @"AXSubrole", @"AXTitle", @"AXDescription"];
    if (AXUIElementCopyMultipleAttributeValues(e, (CFArrayRef)names, 0, &raw)) return;
    NSArray *v = CFBridgingRelease(raw);
    NSString *role = v[0], *sub = v[1]; id value = nil;
    if ([role isEqual:@"AXTextArea"]) {      // only its start: it can hold 5 MB
        CFRange r = CFRangeMake(0, MIN([attr(e, CFSTR("AXNumberOfCharacters")) longValue], 4000)); CFTypeRef s = NULL;
        AXValueRef box = AXValueCreate(kAXValueTypeCFRange, &r);
        if (!AXUIElementCopyParameterizedAttributeValue(e, CFSTR("AXStringForRange"), box, &s)) value = CFBridgingRelease(s);
        CFRelease(box);
    }
    if (!value) value = attr(e, kAXValueAttribute);
    for (id s in @[v[2], v[3], value ?: @""]) if ([s isKindOfClass:NSString.class] && [s length]) {
        if (depth && s == value && [role isEqual:@"AXTextArea"] && hasWord(s) &&
            (![word isEqual:@"Sunflower"] || [s localizedCaseInsensitiveContainsString:@"A flower grows near the bank"]))
            l->found = YES;
        if ([s length] < 400) [l->texts addObject:s];
    }
    if ([role isEqual:@"AXSheet"] || [@[@"AXDialog", @"AXSystemDialog", @"AXApplicationDialog", @"AXApplicationAlertDialog"] containsObject:sub])
        [l->box appendFormat:@"%@ ", [sub isKindOfClass:NSString.class] ? sub : role];
    CFArrayRef kids = NULL;                  // the word is near the top: the first 60 of each level are enough
    if (AXUIElementCopyAttributeValues(e, kAXChildrenAttribute, 0, 60, &kids)) return;
    for (id k in (NSArray *)CFBridgingRelease(kids)) look((__bridge AXUIElementRef)k, depth + 1, l);
}
// YES once a window shows the word. Ends the run when a window asks something instead.
static BOOL readable(AXUIElementRef ax) {
    BOOL found = NO;
    for (id w in attr(ax, kAXWindowsAttribute)) {
        NSMutableArray *texts = [NSMutableArray new]; NSMutableString *box = [NSMutableString new];
        Look l = {3000, NO, texts, box};
        look((__bridge AXUIElementRef)w, 0, &l);
        if (l.found) found = YES;
        NSString *all = [texts componentsJoinedByString:@" | "];
        if (box.length || [attr((__bridge AXUIElementRef)w, CFSTR("AXModal")) boolValue])
            finish(@"dialog", @"modal question");
        if (question(all)) finish(@"dialog", @"sign-in, licence or question");
    }
    return found;
}

// Locate the heading in the finished note, then use its position on earlier
// pictures. The first frame need not have painted the paragraph yet.
static NSArray<NSValue *> *headings(CGImageRef frame, CGRect *middle, NSArray<NSValue *> *anchors) {
    VNRecognizeTextRequest *request = [VNRecognizeTextRequest new];
    request.recognitionLevel = VNRequestTextRecognitionLevelAccurate;
    request.minimumTextHeight = .008;
    request.recognitionLanguages = @[@"en-US"];
    VNImageRequestHandler *handler = [[VNImageRequestHandler alloc] initWithCGImage:frame options:@{}];
    if (![handler performRequests:@[request] error:nil]) finish(@"recognition failed", nil);
    NSMutableArray<NSValue *> *candidates = [NSMutableArray new], *body = [NSMutableArray new];
    BOOL scorecard = [word isEqual:@"Sunflower"];
    NSRegularExpression *phrases = [NSRegularExpression regularExpressionWithPattern:
        // Vision can take the "fl" of some typefaces for "tl" or "ll".
        @"(\\bSun[ftl]lower\\s+by\\s+the\\s+water\\b)|(?:\\bA\\s+)?flower\\s+grows\\b"
        options:NSRegularExpressionCaseInsensitive error:nil];
    for (VNRecognizedTextObservation *line in request.results) {
        VNRecognizedText *reading = [line topCandidates:1].firstObject;
        NSString *text = reading.string;
        if (question(text)) finish(@"dialog", @"sign-in, licence or question");
        CGRect box = line.boundingBox;
        if (middle) {
            if ([text localizedCaseInsensitiveContainsString:@"Meadow"]) {
                *middle = box;
                [candidates addObject:@(box)];
            }
        } else if (scorecard) {
            // Vision can join two panes into one line. Use the boxes for
            // each matching range, not the box around both paragraphs.
            NSUInteger from = 0;
            for (NSTextCheckingResult *match in [phrases matchesInString:text options:0 range:NSMakeRange(0,text.length)]) {
                VNRectangleObservation *part = [reading boundingBoxForRange:match.range error:nil];
                BOOL heading = [match rangeAtIndex:1].location != NSNotFound;
                NSString *prefix = [text substringWithRange:NSMakeRange(from, match.range.location-from)];
                from = NSMaxRange(match.range);
                // Allow a line number, Markdown's #, and what Vision makes of a text cursor or
                // an editor's small level mark there ("•", "h1 #"). Never a path prefix.
                NSString *mark = [prefix stringByReplacingOccurrencesOfString:@"[0-9#\\s]" withString:@""
                                  options:NSRegularExpressionSearch range:NSMakeRange(0,prefix.length)];
                if (heading && (mark.length > 1 || [mark rangeOfString:@"[>\u203a/:.\\\\]" options:NSRegularExpressionSearch].length)) continue;
                [(heading ? candidates : body) addObject:@(part ? part.boundingBox : box)];
            }
        } else if (hasWord(text)) [candidates addObject:@(box)];
        else [body addObject:@(box)];
    }
    if (middle) return candidates;
    NSMutableSet<NSValue *> *found = [NSMutableSet new];
    for (NSValue *line in body) {
        CGRect b = line.rectValue;
        NSValue *nearest = nil;
        double gap = INFINITY;
        for (NSValue *item in candidates) {
            CGRect h = item.rectValue;
            double dy = CGRectGetMidY(h) - CGRectGetMidY(b);
            double unit = MAX(h.size.height, b.size.height);
            if (dy > .5*unit && dy < 6*unit && dy < gap && fabs(h.origin.x-b.origin.x) < 3*unit) {
                gap = dy;
                nearest = item;
            }
        }
        if (nearest) [found addObject:nearest];
    }
    for (NSValue *anchor in anchors) {
        CGRect h = anchor.rectValue;
        for (NSValue *item in candidates) {
            CGRect c = item.rectValue;
            if (fabs(CGRectGetMidY(h)-CGRectGetMidY(c)) < .5*h.size.height &&
                fabs(h.origin.x-c.origin.x) < h.size.height) [found addObject:item];
        }
    }
    return found.allObjects;
}
static BOOL locate(CGImageRef frame, CGRect *middle) { return headings(frame, middle, nil).count > 0; }

#include "pictures.inc"

// Restrict both the stream and the final check to this process's window.
static BOOL listed;     // macOS answered the last time we asked for its windows
static SCWindow *ownedWindow(CGWindowID wanted, pid_t owner) {
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    __block SCWindow *window;
    [SCShareableContent getShareableContentExcludingDesktopWindows:YES onScreenWindowsOnly:YES
        completionHandler:^(SCShareableContent *content, NSError *error) {
        listed = content && !error;
        for (SCWindow *w in content.windows)
            if (w.windowID == wanted && w.owningApplication.processID == owner) { window = w; break; }
        dispatch_semaphore_signal(done);
    }];
    if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 5*NSEC_PER_SEC)))
        finish(@"capture timeout", nil);
    return window;
}

static SCWindow *appWindow(void) { return ownedWindow(target, app); }

// A dialog can stop the hosted home check before the normal stream has a
// last frame. Keep a diagnostic picture of that process's window only.
static void saveWindow(void) {
    if (!target || [NSFileManager.defaultManager fileExistsAtPath:lastPath]) return;
    SCWindow *window = appWindow();
    if (!window || !window.frame.size.width) return;
    SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
    SCStreamConfiguration *config = [SCStreamConfiguration new];
    config.width = MIN(800, window.frame.size.width);
    config.height = ceil(config.width * window.frame.size.height / window.frame.size.width);
    config.showsCursor = NO;
    config.ignoreShadowsSingleWindow = YES;
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    [SCScreenshotManager captureImageWithFilter:filter configuration:config completionHandler:^(CGImageRef image, NSError *e) {
        if (image) {
            NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithCGImage:image];
            [[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:lastPath atomically:YES];
        }
        dispatch_semaphore_signal(done);
    }];
    dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 3*NSEC_PER_SEC));
}

static void geometry(SCWindow *window, SCContentFilter *filter, size_t width, size_t height) {
    out[@"window_width_pt"] = @(window.frame.size.width);
    out[@"window_height_pt"] = @(window.frame.size.height);
    out[@"window_scale"] = @(filter.pointPixelScale);
    out[@"recording_width_px"] = @(width);
    out[@"recording_height_px"] = @(height);
}

static SCStream *startStream(SCWindow *window, Pictures *pictures, dispatch_queue_t queue) {
    SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
    SCStreamConfiguration *config = [SCStreamConfiguration new];
    CGSize size = window.frame.size;
    double scale = MIN(filter.pointPixelScale, MIN(MaxWidth/size.width, MaxHeight/size.height));
    config.width = MIN(MaxWidth, 2 * ceil(size.width * scale / 2));
    config.height = MIN(MaxHeight, 2 * ceil(size.height * scale / 2));
    config.pixelFormat = kCVPixelFormatType_420YpCbCr8BiPlanarFullRange;
    // Asking for 1/120 s makes macOS skip every picture that comes a moment early.
    // Zero means every refresh of the screen.
    config.minimumFrameInterval = scrolling ? kCMTimeZero : CMTimeMake(1, pictures.warm ? 120 : 60);
    if (pictures.warm) {
        // Keep the surface unchanged across the switch. No second setup interval.
        config.width = MaxWidth;
        config.height = MaxHeight;
        config.scalesToFit = YES;
        config.preservesAspectRatio = YES;
    }
    config.showsCursor = NO;
    config.ignoreShadowsSingleWindow = YES;
    config.shouldBeOpaque = YES;
    if (!pictures.warm) geometry(window, filter, config.width, config.height);
    SCStream *stream = [[SCStream alloc] initWithFilter:filter configuration:config delegate:pictures];
    if (![stream addStreamOutput:pictures type:SCStreamOutputTypeScreen sampleHandlerQueue:queue error:nil])
        finish(@"capture failed", nil);
    [stream startCaptureWithCompletionHandler:^(NSError *error) { if (error) pictures.failure = @"capture failed"; }];
    return stream;
}
static void stopStream(SCStream *stream, Pictures *pictures, dispatch_queue_t queue) {
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    [stream stopCaptureWithCompletionHandler:^(NSError *error) {
        if (error) pictures.failure = @"capture failed";
        dispatch_semaphore_signal(done);
    }];
    if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 5*NSEC_PER_SEC)))
        finish(@"capture timeout", nil);
    dispatch_sync(queue, ^{});  // Drain callbacks before reading the pictures.
}

// Prime a single-window stream. Never use a display or application filter,
// even briefly. The small two-tone window belongs to this process alone.
static NSWindow *placeholder;
static SCStream *prime(Pictures *pictures, dispatch_queue_t queue) {
    if (!NSApp) {
        [NSApplication sharedApplication];
        NSApp.activationPolicy = NSApplicationActivationPolicyAccessory;
        [NSApp finishLaunching];
    }
    NSScreen *main = NSScreen.screens.firstObject;
    out[@"screen_hz"] = @(main.maximumFramesPerSecond);
    NSRect rect = main.visibleFrame;
    rect.size = NSMakeSize(48, 32);
    placeholder = [[NSWindow alloc] initWithContentRect:rect styleMask:NSWindowStyleMaskBorderless
                                               backing:NSBackingStoreBuffered defer:NO];
    placeholder.hasShadow = NO;
    placeholder.ignoresMouseEvents = YES;
    placeholder.backgroundColor = NSColor.blackColor;
    NSView *stripe = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, 24, 32)];
    stripe.wantsLayer = YES;
    stripe.layer.backgroundColor = NSColor.whiteColor.CGColor;
    [placeholder.contentView addSubview:stripe];
    [placeholder orderBack:nil];
    [placeholder display];
    // macOS lists a window only once its first drawing has been handed over.
    SCWindow *own = nil;
    for (double end = now()+2000; !own && now() < end;) {
        [CATransaction flush];
        own = ownedWindow((CGWindowID)placeholder.windowNumber, getpid());
        if (!own) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.05]];
    }
    if (!own) finish(@"recorder window unavailable", nil);
    // The first capture after a long pause can take macOS several seconds.
    // No app runs yet, so trying again favours nobody.
    for (int tries = 1; tries <= 3; tries++) {
        pictures.failure = nil;
        pictures.placeholder = nil;
        pictures.warm = dispatch_semaphore_create(0);
        SCStream *stream = startStream(own, pictures, queue);
        if (!dispatch_semaphore_wait(pictures.warm, dispatch_time(DISPATCH_TIME_NOW, 5*NSEC_PER_SEC)) && !pictures.failure) {
            out[@"stream_ready"] = @YES;
            out[@"stream_tries"] = @(tries);
            return stream;
        }
        [stream removeStreamOutput:pictures type:SCStreamOutputTypeScreen error:nil];
        [stream stopCaptureWithCompletionHandler:nil];
        dispatch_sync(queue, ^{});
    }
    finish(pictures.failure ?: @"recorder did not start", nil);
}

static double recordWord(SCStream *stream, Pictures *pictures, dispatch_queue_t queue,
                         SCWindow *window, double absent, double end) {
    SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
    dispatch_sync(queue, ^{ pictures.switched = now(); });
    out[@"filter_request_ms"] = @(pictures.switched-t0);
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    [stream updateContentFilter:filter completionHandler:^(NSError *error) {
        if (error) pictures.failure = @"window switch failed";
        dispatch_semaphore_signal(done);
    }];
    if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 5*NSEC_PER_SEC)))
        finish(@"window switch timeout", nil);
    geometry(window, filter, MaxWidth, MaxHeight);
    [placeholder orderOut:nil];
    while (now() < end && !pictures.failure) { @autoreleasepool {
        check();
        BOOL covered = NO;
        int n = windows(&covered);
        if (n > 1) finish(@"dialog", @"more than one window");
        if (!n || target != window.windowID) finish(@"window changed", nil);
        if (covered) finish(@"covered window", nil);
        usleep(50000);
    } }
    stopStream(stream, pictures, queue);
    return firstWord(pictures, absent);
}

// Verify that the note stayed open. This picture never supplies a timing.
static CGImageRef copyWindowPicture(void) {
    SCWindow *window = appWindow();
    if (!window && !listed) finish(@"capture failed", nil);
    if (!window) return NULL;
    SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
    SCStreamConfiguration *config = [SCStreamConfiguration new];
    config.width = window.frame.size.width * filter.pointPixelScale;
    config.height = window.frame.size.height * filter.pointPixelScale;
    config.showsCursor = NO;
    config.ignoreShadowsSingleWindow = YES;
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    __block CGImageRef frame = NULL;
    [SCScreenshotManager captureImageWithFilter:filter configuration:config completionHandler:^(CGImageRef image, NSError *e) {
        if (image) frame = CGImageRetain(image);
        dispatch_semaphore_signal(done);
    }];
    if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 5*NSEC_PER_SEC)))
        finish(@"capture timeout", nil);
    // No picture at all says nothing about the app.
    if (!frame) finish(@"capture failed", nil);
    if (out[@"recording_width_px"] == NSNull.null)
        geometry(window, filter, CGImageGetWidth(frame), CGImageGetHeight(frame));
    return frame;
}

static BOOL snapshot(CGRect *middle) {
    CGImageRef frame = copyWindowPicture();
    if (!frame) return NO;
    BOOL found = locate(frame, middle);
    CGImageRelease(frame);
    return found;
}

#include "typing.inc"
#include "scroll.inc"

// Losing a helper can hide CPU time. Start the quiet interval over whenever
// membership changes, counters go backwards, or a sample was delayed.
static BOOL quietCPU(NSDictionary *before, NSDictionary *after, double elapsed) {
    if (before.count != after.count || elapsed <= 0) return NO;
    double used = 0;
    for (NSNumber *pid in after) {
        double delta = [after[pid] doubleValue] - [before[pid] doubleValue];
        if (!before[pid] || delta < 0) return NO;
        used += delta;
    }
    return used < .05 * elapsed;
}

enum MemoryDecision { MemoryRetry, MemoryInvalid, MemoryKeep };
static enum MemoryDecision memoryDecision(BOOL readable, double checked, double deadline) {
    if (readable) return MemoryKeep;
    return checked < deadline ? MemoryRetry : MemoryInvalid;
}

static BOOL sameWindow(CGWindowID original) {
    BOOL covered = NO;
    int n = windows(&covered);
    if (n > 1) finish(@"dialog", @"more than one window");
    if (!n || target != original) finish(@"memory window changed", nil);
    return covered;
}

static void measureMemory(double anchor) {
    CGWindowID original = target;
    double deadline = anchor + 30000;
    NSMutableArray *attempts = [NSMutableArray new];
    out[@"memory_checks"] = attempts;
    out[@"memory_anchor_ms"] = @(anchor-t0);
    rest(anchor + 3000 - now());
    systemPrompt();
    BOOL covered = NO;
    int n = windows(&covered);
    out[@"windows"] = @(n);
    if (n == 1 && target != original) finish(@"memory window changed", nil);
    if (n != 1) finish(n ? @"dialog" : @"no window", n ? @"more than one window" : @"it closed again");
    NSSet *all = family();
    if (!all) finish(@"incomplete process list", nil);
    NSMutableDictionary *initial = [NSMutableDictionary new];
    double mb = footprint(all, initial), from = now();
    if (initial.count != all.count || !isfinite(mb) || mb <= 0) finish(@"incomplete footprint", nil);
    double winMs = anchor - t0, atMs = from - t0, after3s = atMs - winMs;
    if (isfinite(atMs)) out[@"memory_3s_ms"] = @(atMs);
    if (isfinite(after3s) && after3s >= 2999 && after3s <= 3300) {
        out[@"memory_3s_mb"] = @(mb);
    }
    NSMutableArray<NSDictionary *> *samples = [NSMutableArray arrayWithObject:initial];
    NSMutableArray<NSNumber *> *times = [NSMutableArray arrayWithObject:@(from)];
    NSMutableDictionary *latest = [initial mutableCopy];
    double last = from;
    // Retain the original ten-second CPU observation even if memory settles early.
    while (!out[@"memory_mb"] || !out[@"cpu_ms_in_10s"]) { @autoreleasepool {
        double next = last + 500;
        if (!out[@"memory_mb"]) next = MIN(next, deadline);
        rest(next - now());
        systemPrompt();
        NSSet *sample = family();
        if (!sample) finish(@"incomplete process list", nil);
        NSMutableDictionary *cpu = [NSMutableDictionary new];
        double size = footprint(sample, cpu), stamp = now();
        if (!cpu[@(app)]) finish(@"incomplete CPU sample", nil);
        if (!out[@"memory_mb"]) {
            // Compare cumulative counters over the whole trailing interval.
            // Never average across a missing sample or a change of helpers.
            if (stamp-last > 750 || ![samples.lastObject.allKeys count] ||
                ![sample isEqualToSet:[NSSet setWithArray:samples.lastObject.allKeys]]) {
                [samples removeAllObjects];
                [times removeAllObjects];
            }
            if (sample.count == cpu.count) {
                [samples addObject:cpu];
                [times addObject:@(stamp)];
            } else {
                [samples removeAllObjects];
                [times removeAllObjects];
            }
            while (times.count > 1 && stamp-times[1].doubleValue >= 2000) {
                [times removeObjectAtIndex:0];
                [samples removeObjectAtIndex:0];
            }
            double span = stamp-times.firstObject.doubleValue;
            BOOL settled = times.count && span >= 2000 && quietCPU(samples.firstObject, cpu, span);
            if (settled || stamp >= deadline) {
                if (sample.count != cpu.count || !isfinite(size) || size <= 0) finish(@"incomplete footprint", nil);
                sameWindow(original);
                double checked = now();
                BOOL readable = snapshot(NULL);
                [attempts addObject:@{@"read_ms": @(stamp-t0), @"check_ms": @(checked-t0),
                                      @"readable": @(readable), @"settled": @(settled)}];
                switch (memoryDecision(readable, now(), deadline)) {
                    case MemoryInvalid:
                        finish(@"no word", @"heading missing after footprint");
                    case MemoryRetry:
                        // A quiet blank window proves nothing. Collect a new
                        // interval after recognition, under the original deadline.
                        [samples removeAllObjects];
                        [times removeAllObjects];
                        break;
                    case MemoryKeep:
                        out[@"settled"] = @(settled);
                        out[@"memory_ms"] = @(stamp-t0);
                        out[@"memory_mb"] = @(size);
                        out[@"processes"] = @(sample.count);
                        out[@"programs"] = names(sample);
                        out[@"quiet_interval_ms"] = @(span);
                        out[@"memory_check_ms"] = @(checked-t0);
                        out[@"memory_readable"] = @YES;
                        break;
                }
            }
        }
        if (!out[@"cpu_ms_in_10s"]) {
            [latest addEntriesFromDictionary:cpu]; // Include the last observation of helpers that exited.
            double elapsed = stamp-from;
            if (elapsed >= 10000) {
                double used = 0;
                for (NSNumber *p in latest) used += [latest[p] doubleValue] - [initial[p] doubleValue];
                out[@"cpu_interval_ms"] = @(elapsed);
                out[@"cpu_ms_in_10s"] = @(used * 10000 / elapsed);
            }
        }
        last = stamp;
    } }
    out[@"covered"] = @(sameWindow(original));
}

int main(int argc, char **argv) { @autoreleasepool {
#ifdef LOCAL_MAC
    if (strcmp(getenv("LOCAL_MEASURE") ?: "", "quiet")) return 2;
#else
    if (strcmp(getenv("GITHUB_ACTIONS") ?: "", "true") ||
        strcmp(getenv("RUNNER_ENVIRONMENT") ?: "", "github-hosted")) return 2;
#endif
    if (argc == 2 && !strcmp(argv[1], "--reader")) {
        if (CGPreflightScreenCaptureAccess()) puts("picture");
        else if (AXIsProcessTrusted()) puts("accessibility");
        else puts("unavailable");
        return 0;
    }
    BOOL calibration = NO, split = NO;
    BOOL typing = NO, edit = NO, document = NO, checkFiles = NO, screen = NO, memory = NO, front = NO, recents = YES; double after = 0, limit = 60, capture = 25000; const char *log = "/dev/null", *pids = NULL;
    char *env[64]; int envs = 0, i = 1;
    for (; i < argc && strcmp(argv[i], "--"); i++) {
        if (!strcmp(argv[i], "--memory")) memory = YES;
#ifdef LOCAL_MAC
        else if (!strcmp(argv[i], "--scroll")) scrolling = YES;
        else if (!strcmp(argv[i], "--calibrate")) calibration = scrolling = YES;
        else if (!strcmp(argv[i], "--split")) split = YES;
#endif
        else if (!strcmp(argv[i], "--typing")) typing = YES;
        else if (!strcmp(argv[i], "--edit")) edit = YES;
        else if (!strcmp(argv[i], "--document")) document = YES;
        else if (!strcmp(argv[i], "--check-files")) checkFiles = YES;
        else if (!strcmp(argv[i], "--picture")) screen = YES;
        else if (!strcmp(argv[i], "--front")) front = YES;
        else if (!strcmp(argv[i], "--no-recents")) recents = NO;
        else if (i + 1 >= argc) return 2;
        else if (!strcmp(argv[i], "--last")) lastPath = @(argv[++i]);
        else if (!strcmp(argv[i], "--capture")) capture = atof(argv[++i]);
        else if (!strcmp(argv[i], "--after")) after = atof(argv[++i]);
        else if (!strcmp(argv[i], "--limit")) limit = atof(argv[++i]);
        else if (!strcmp(argv[i], "--word")) word = @(argv[++i]);
        else if (!strcmp(argv[i], "--pids")) pids = argv[++i];
        else if (!strcmp(argv[i], "--log")) log = argv[++i];
        else if (!strcmp(argv[i], "--env") && envs < 63) env[envs++] = argv[++i];
        else return 2;
    }
    env[envs] = NULL; argv += i + 1;
    if (i + 1 >= argc || (document && !argv[1])) return 2;
    out = [@{@"program": @(argv[0]), @"mode": scrolling ? @"scroll" : memory ? @"memory" : typing ? @"typing" : @"word"} mutableCopy];
    for (NSString *key in @[@"window_width_pt", @"window_height_pt", @"window_scale",
                             @"recording_width_px", @"recording_height_px", @"onscreen_to_first_picture_ms"])
        out[key] = NSNull.null;
    out[@"unreadable_other_users"] = @0;
    scrollingDocument = scrolling && !calibration;
    if (memory && screen) return 2;
    if (scrolling && (!screen || typing || memory || (!calibration && !CGPreflightPostEventAccess()))) finish(@"scrolling unavailable", nil);
    if (typing && (!screen || memory)) finish(@"typing needs pictures", nil);
    if (typing && !CGPreflightPostEventAccess()) finish(@"posting keys unavailable", nil);
    if ((screen || memory) && !CGPreflightScreenCaptureAccess()) finish(@"capture unavailable", nil);
    if (!screen && !memory && !AXIsProcessTrusted()) finish(@"no accessibility", @"the program this runs from may not use accessibility");
    diagnostic = checkFiles && screen;
    known = prompts();
#ifdef IDLE_FILE
    if (idle() < 900000) finish(@"not quiet", nil);
#endif
    signal(SIGTERM, tell); signal(SIGINT, tell); signal(SIGHUP, tell);
    if (front) {
        [NSApplication sharedApplication]; NSApp.activationPolicy = NSApplicationActivationPolicyAccessory; [NSApp finishLaunching];
        for (int k = 0; k < 20 && !NSApp.active; k++) {
            [NSApp activateIgnoringOtherApps:YES];
            NSEvent *ev = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:[NSDate dateWithTimeIntervalSinceNow:.05] inMode:NSDefaultRunLoopMode dequeue:YES];
            if (ev) [NSApp sendEvent:ev];
        }
    }
    posix_spawnattr_t a; posix_spawnattr_init(&a);
    // Its own responsible program, as when Finder starts it: macOS then charges WebKit's helpers to it.
    int (*disclaim)(posix_spawnattr_t *, int) = dlsym(RTLD_DEFAULT, "responsibility_spawnattrs_setdisclaim");
    BOOL separate = disclaim && !disclaim(&a, 1);
    if (memory && ((!document && !separate) || !dlsym(RTLD_DEFAULT, "responsibility_get_pid_responsible_for_pid")))
        finish(@"helper accounting unavailable", nil);
    posix_spawn_file_actions_t f; posix_spawn_file_actions_init(&f);
    posix_spawn_file_actions_addopen(&f, 0, "/dev/null", O_RDONLY, 0);
    posix_spawn_file_actions_addopen(&f, 1, log, O_WRONLY | O_CREAT | O_TRUNC, 0600);
    posix_spawn_file_actions_adddup2(&f, 1, 2);
    if (!recents) {      // sandbox-exec turns into the app: same process id, about 5 ms
        char **with = calloc(argc + 4, sizeof *with); int n = 0;
        with[n++] = "/usr/bin/sandbox-exec"; with[n++] = "-p";
        with[n++] = "(version 1)(allow default)(deny mach-lookup (global-name \"com.apple.coreservices.sharedfilelistd.xpc\"))";
        for (char **p = argv; *p; p++) with[n++] = *p;
        argv = with;
    }
#ifdef LOCAL_MAC
    if (told || getppid() == 1) finish(@"input", nil);
    NSString *path = @(argv[0]);
    if ([path containsString:@"/Contents/MacOS/"]) {
        NSString *ident = [NSBundle bundleWithPath:[path componentsSeparatedByString:@"/Contents/"].firstObject].bundleIdentifier;
        if (!ident || [NSRunningApplication runningApplicationsWithBundleIdentifier:ident].count)
            finish(@"app already running or unidentified", nil);
    }
#endif
    Pictures *pictures = nil;
    dispatch_queue_t queue = nil;
    SCStream *stream = nil;
    if (screen && !typing && !scrolling) {
        pictures = [Pictures new];
        queue = dispatch_queue_create("pictures", DISPATCH_QUEUE_SERIAL);
        stream = prime(pictures, queue);
        if (told || getppid() == 1) finish(@"input", nil);
    }
    // rounds launches us in the generated profile home. Read the exact note
    // before the app runs, including for apps opened via their workspace.
    NSString *scrollBody = nil;
    if (scrolling && !calibration) {
        scrollBody = [NSString stringWithContentsOfFile:@"notes/five/note.md" encoding:NSUTF8StringEncoding error:nil];
        if (!scrollBody) finish(@"not scrolled", @"source note unavailable");
    }
    if (document) openDocument(argv, env);
    else {
        beginLaunch();
        if (posix_spawn(&app, argv[0], &f, &a, argv, env)) { app = 0; finish(@"died", @"could not start"); }
    }
    if (pids) { FILE *p = fopen(pids, "a"); if (p) { fprintf(p, "%d\n", app); fclose(p); } }
    BOOL covered = NO, handed = !front;
    AXUIElementRef ax = (memory || screen) ? NULL : AXUIElementCreateApplication(app);
    if (ax) AXUIElementSetMessagingTimeout(ax, 1);
    double end = t0 + limit * 1000, seen = 0, read = 0, before = 0, absent = t0;
    while (now() < end && (!seen || (!memory && !typing && !scrolling && !read))) { @autoreleasepool {
        check();
        if (!handed) {
            NSRunningApplication *r = [NSRunningApplication runningApplicationWithProcessIdentifier:app];
            if (r) handed = r.active || [r activateFromApplication:NSRunningApplication.currentApplication options:0];
        }
        BOOL blocked = NO;
        double look = now();
        int n = windows(&blocked);
        // Use the beginning of the last negative query. If launch completed
        // after the first window, only the launch request is a safe bound.
        if (!n && !seen) absent = look;
        if (n > 1) finish(@"dialog", @"more than one window");
        if (n && !blocked && !seen) out[@"window_ms"] = @((seen = now()) - t0);
        if (n && !blocked && screen && !memory && !typing && !scrolling) {
            SCWindow *window = appWindow();
            if (window) {
                read = recordWord(stream, pictures, queue, window, absent, MIN(end, seen + capture));
                break;
            }
        }
        if (n && !blocked && ax) {
            AXUIElementSetAttributeValue(ax, CFSTR("AXManualAccessibility"), kCFBooleanTrue);   // Electron; others refuse it
            double start = now();
            if (readable(ax)) {
                read = now(); out[@"word_ms"] = @(read - t0);
                out[@"word_step_ms"] = @(read - (before ?: start));      // the word came at most this much earlier
            }
            before = start;
        }
        // windows() also checks prompts. Avoid a second window-server query
        // between negative looks and poll more often until the stream switches.
        usleep(stream ? 500 : seen ? 10000 : 4000);
    } }
    if (!seen) finish(@"no window", nil);
    if (scrolling) scrollNote(calibration, split, after, scrollBody);
    if (typing) typeLetters(edit, after);
    if (!memory) {
        if (read) {
            systemPrompt();
            if (!(screen ? snapshot(NULL) : readable(ax))) finish(@"no word", nil);
        }
        int n = windows(&covered); out[@"covered"] = @(covered); out[@"windows"] = @(n);
        NSString *ours = [[[out[@"program"] componentsSeparatedByString:@"/Contents/"][0] stringByDeletingLastPathComponent] stringByDeletingLastPathComponent];
        NSSet *pids = family();
        recordCensus(pids);
        if (pids) {
            if (checkFiles) out[@"outside"] = outside(ours, pids);
            out[@"programs"] = names(pids);
        }
        if (!n) finish(@"no window", nil);
        if (n > 1) finish(@"dialog", @"more than one window");
        // The window was there, but macOS never named it to the recorder.
        if (!read && screen && !out[@"filter_request_ms"] && !listed) finish(@"capture failed", nil);
        finish(read ? @"ok" : @"no word", nil);
    }
    measureMemory(seen);
    finish(@"ok", nil);
} }
