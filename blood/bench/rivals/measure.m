// measure: starts one app with one note, measures it, closes it by its process id. One line of JSON on stdout.
//   measure [--memory] [--after MS] [--limit S] [--front] [--no-recents] [--word W] [--pids FILE] [--log FILE] [--env K=V]... -- PROGRAM ARGS...
// Without --memory: time until the app's window is on the screen, and until WORD can be read in it by accessibility.
// With --memory: never uses accessibility. Footprint and CPU of the app and its helpers, 8 s after the window (or after --after).
// --front: this program takes the front first and hands it to the app, as a start from the Dock would.
// --no-recents: the app cannot reach macOS's list of recent documents. AppKit adds a note there even with a limit of 0.
//   Only for apps without a sandbox of their own inside: Chromium's helpers do not start in one.
// Starts only after 15 minutes without input. Input during a run closes the app at once: exit code 3.
#import <Cocoa/Cocoa.h>
#import <IOKit/IOKitLib.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <libproc.h>
#include <mach/mach_time.h>
#include <spawn.h>
#include <sys/wait.h>

static pid_t app;
static double t0;
static NSMutableDictionary *out;
static NSString *word = @"Quillwort", *stopWords =
    @"\\btrial\\b|licen[sc]e (agreement|key|code)|\\bactivate\\b|\\b(sign|log) in to\\b|\\bpurchase\\b|trust the authors|"
     "(can.t|cannot|could ?n.t|could not) (be )?open";
static double now(void) { return clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6; }

// ---- is anyone there
static double idle(void) {
#ifdef IDLE_FILE        // only in the build test.py makes: pretends that someone comes back
    return [NSString stringWithContentsOfFile:@IDLE_FILE encoding:NSUTF8StringEncoding error:nil].doubleValue;
#endif
    io_service_t s = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("IOHIDSystem"));
    NSNumber *n = CFBridgingRelease(IORegistryEntryCreateCFProperty(s, CFSTR("HIDIdleTime"), NULL, 0));
    IOObjectRelease(s);
    return n ? n.unsignedLongLongValue / 1e6 : 0;
}
static BOOL quiet(void) {
    NSDictionary *d = CFBridgingRelease(CGSessionCopyCurrentDictionary());
    return d && idle() >= 900000 && !CGDisplayIsAsleep(CGMainDisplayID()) && ![d[@"CGSSessionScreenIsLocked"] boolValue];
}

// ---- the app and its helpers: children, and what macOS charges to it (WebKit's helpers are not its children)
static NSMutableSet<NSNumber *> *family(void) {
    static pid_t (*owner)(pid_t);
    if (!owner) owner = dlsym(RTLD_DEFAULT, "responsibility_get_pid_responsible_for_pid");
    pid_t all[8192]; int n = proc_listallpids(all, sizeof all);
    NSMutableDictionary *parent = [NSMutableDictionary new];
    NSMutableSet *set = [NSMutableSet setWithObject:@(app)];
    for (int i = 0; i < n; i++) {
        struct proc_bsdshortinfo b;
        if (proc_pidinfo(all[i], PROC_PIDT_SHORTBSDINFO, 0, &b, sizeof b) == sizeof b) parent[@(all[i])] = @(b.pbsi_ppid);
        if (owner && owner(all[i]) == app) [set addObject:@(all[i])];
    }
    for (NSUInteger before = 0; before != set.count;) {
        before = set.count;
        for (NSNumber *p in parent) if ([set containsObject:parent[p]]) [set addObject:p];
    }
    return set;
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
static NSArray *outside(NSString *ours) {
    NSMutableSet *found = [NSMutableSet new];
    for (NSNumber *p in family()) {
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
static void closeApp(void) {
    if (app <= 0) return;
    NSSet *pids = family(); int status;
    kill(app, SIGTERM);
    for (int i = 0; i < 150 && !waitpid(app, &status, WNOHANG); i++) usleep(20000);
    kill(app, SIGKILL); waitpid(app, &status, 0);
    usleep(200000);
    // Helpers normally leave with the app. A number can be reused, so look at the program's path again.
    NSString *root = [out[@"program"] componentsSeparatedByString:@"/Contents/"][0];
    for (NSNumber *p in pids) {
        char path[PROC_PIDPATHINFO_MAXSIZE] = "";
        if (p.intValue != app && proc_pidpath(p.intValue, path, sizeof path) > 0 && [@(path) hasPrefix:root]) kill(p.intValue, SIGKILL);
    }
    app = 0;
}
static void finish(NSString *outcome, NSString *why) {
    out[@"outcome"] = outcome; if (why) out[@"why"] = why;
    closeApp();
    NSData *d = [NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingSortedKeys error:nil];
    fwrite(d.bytes, 1, d.length, stdout); puts(""); fflush(stdout);
    _exit([outcome isEqual:@"input"] || [outcome isEqual:@"not quiet"] ? 3 : 0);
}
static volatile sig_atomic_t told;
static void tell(int s) { told = 1; }
static void check(void) {
    static double last;
    int status;
    if (told || getppid() == 1) finish(@"input", @"asked to stop");
    if (waitpid(app, &status, WNOHANG) == app) { app = 0; finish(@"died", [NSString stringWithFormat:@"status %d", status]); }
    if (now() - last < 100) return;
    last = now();
    if (idle() < last - t0) finish(@"input", @"keyboard or mouse");
}
static void rest(double ms) { for (double end = now() + ms; now() < end; usleep(50000)) check(); }

// ---- windows, from the window list: no picture and no accessibility
static NSArray *prompts(void) {     // windows of the system's own question boxes
    NSMutableArray *a = [NSMutableArray new];
    NSSet *who = [NSSet setWithArray:@[@"SecurityAgent", @"UserNotificationCenter", @"CoreServicesUIAgent", @"universalAccessAuthWarn", @"coreautha"]];
    for (NSDictionary *w in CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, 0)))
        if ([who containsObject:w[(id)kCGWindowOwnerName] ?: @""]) [a addObject:w[(id)kCGWindowNumber]];
    return a;
}
static NSArray *known;
static int windows(BOOL *covered) {
    int n = 0; NSMutableArray *above = [NSMutableArray new];
    for (NSDictionary *w in CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, 0))) {
        CGRect r; CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r);
        int layer = [w[(id)kCGWindowLayer] intValue];
        if ([w[(id)kCGWindowAlpha] doubleValue] < .1 || r.size.width < 200 || r.size.height < 100) continue;
        if ([w[(id)kCGWindowOwnerPID] intValue] != app) { if (!layer) [above addObject:@(r)]; continue; }
        if (layer != 0 && layer != 3 && layer != 8) continue;     // normal, floating, modal panel
        if (!n++ && covered) for (NSValue *v in above) if (CGRectIntersectsRect(v.rectValue, r)) *covered = YES;
    }
    return n;
}
static void systemPrompt(void) {
    for (id w in prompts()) if (![known containsObject:w]) finish(@"dialog", @"a question from macOS itself");
}

// ---- reading the window's text by accessibility
typedef struct { int left; BOOL found; __unsafe_unretained NSMutableArray *texts; __unsafe_unretained NSMutableString *box; } Look;
static id attr(AXUIElementRef e, CFStringRef name) {
    CFTypeRef v = NULL; return AXUIElementCopyAttributeValue(e, name, &v) ? nil : CFBridgingRelease(v);
}
static void look(AXUIElementRef e, int depth, Look *l) {
    if (l->found || l->left-- <= 0 || depth > 45) return;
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
        if (depth && [s containsString:word]) { l->found = YES; return; }     // depth 0 is the window: its title does not count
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
    static double asked; NSString *question = nil; BOOL found = NO;
    for (id w in attr(ax, kAXWindowsAttribute)) {
        NSMutableArray *texts = [NSMutableArray new]; NSMutableString *box = [NSMutableString new];
        Look l = {3000, NO, texts, box};
        look((__bridge AXUIElementRef)w, 0, &l);
        if (l.found) found = YES;
        NSString *all = [texts componentsJoinedByString:@" | "];
        if (box.length || [attr((__bridge AXUIElementRef)w, CFSTR("AXModal")) boolValue])
            finish(@"dialog", [NSString stringWithFormat:@"%@: %@", box.length ? box : @"modal", [all substringToIndex:MIN(all.length, 300)]]);
        NSRange r = [all rangeOfString:stopWords options:NSRegularExpressionSearch | NSCaseInsensitiveSearch];
        if (!l.found && r.length) question = [all substringWithRange:NSMakeRange(r.location, MIN(all.length - r.location, 200))];
    }
    if (!question) asked = 0; else if (!asked) asked = now(); else if (now() - asked > 3000) finish(@"dialog", question);
    return found && !question;
}

int main(int argc, char **argv) { @autoreleasepool {
    BOOL memory = NO, front = NO, recents = YES; double after = 0, limit = 60; const char *log = "/dev/null", *pids = NULL;
    char *env[64]; int envs = 0, i = 1;
    for (; i < argc && strcmp(argv[i], "--"); i++) {
        if (!strcmp(argv[i], "--memory")) memory = YES;
        else if (!strcmp(argv[i], "--front")) front = YES;
        else if (!strcmp(argv[i], "--no-recents")) recents = NO;
        else if (i + 1 >= argc) return 2;
        else if (!strcmp(argv[i], "--after")) after = atof(argv[++i]);
        else if (!strcmp(argv[i], "--limit")) limit = atof(argv[++i]);
        else if (!strcmp(argv[i], "--word")) word = @(argv[++i]);
        else if (!strcmp(argv[i], "--pids")) pids = argv[++i];
        else if (!strcmp(argv[i], "--log")) log = argv[++i];
        else if (!strcmp(argv[i], "--env") && envs < 63) env[envs++] = argv[++i];
        else return 2;
    }
    env[envs] = NULL; argv += i + 1;
    if (i + 1 >= argc) return 2;
    out = [@{@"program": @(argv[0]), @"mode": memory ? @"memory" : @"word"} mutableCopy];
    if (!memory && !AXIsProcessTrusted()) finish(@"no accessibility", @"the program this runs from may not use accessibility");
    known = prompts();
    if (!quiet()) finish(@"not quiet", nil);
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
    if (disclaim) disclaim(&a, 1);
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
    t0 = now();
    if (posix_spawn(&app, argv[0], &f, &a, argv, env)) { app = 0; finish(@"died", @"could not start"); }
    if (pids) { FILE *p = fopen(pids, "a"); if (p) { fprintf(p, "%d\n", app); fclose(p); } }
    BOOL covered = NO, handed = !front;
    AXUIElementRef ax = memory ? NULL : AXUIElementCreateApplication(app);
    if (ax) AXUIElementSetMessagingTimeout(ax, 1);
    double end = t0 + limit * 1000, seen = 0, read = 0, before = 0;
    while (now() < end && (!seen || (!memory && !read))) { @autoreleasepool {
        check();
        if (!handed) {
            NSRunningApplication *r = [NSRunningApplication runningApplicationWithProcessIdentifier:app];
            if (r) handed = r.active || [r activateFromApplication:NSRunningApplication.currentApplication options:0];
        }
        if (!seen && windows(NULL)) out[@"window_ms"] = @(round((seen = now()) - t0));
        if (seen && ax) {
            AXUIElementSetAttributeValue(ax, CFSTR("AXManualAccessibility"), kCFBooleanTrue);   // Electron; others refuse it
            double start = now();
            if (readable(ax)) {
                read = now(); out[@"word_ms"] = @(round(read - t0));
                out[@"word_step_ms"] = @(round(read - (before ?: start)));      // the word came at most this much earlier
            }
            before = start;
        }
        systemPrompt();
        usleep(seen ? 10000 : 4000);
    } }
    if (!seen) finish(@"no window", nil);
    if (!memory) {
        if (read) { rest(1000); readable(ax); }          // a question that comes a moment later
        int n = windows(&covered); out[@"covered"] = @(covered); out[@"windows"] = @(n);
        NSString *ours = [[[out[@"program"] componentsSeparatedByString:@"/Contents/"][0] stringByDeletingLastPathComponent] stringByDeletingLastPathComponent];
        out[@"outside"] = outside(ours); out[@"programs"] = names(family());
        if (n > 1) finish(@"dialog", @"more than one window");
        finish(read ? @"ok" : @"no word", nil);
    }
    rest(MAX(seen, t0 + after) + 8000 - now());
    systemPrompt();
    int n = windows(&covered); out[@"covered"] = @(covered); out[@"windows"] = @(n);
    if (n != 1) finish(n ? @"dialog" : @"no window", n ? @"more than one window" : @"it closed again");
    NSMutableDictionary *c0 = [NSMutableDictionary new], *c1 = [NSMutableDictionary new];
    NSSet *all = family();
    out[@"memory_mb"] = @(round(footprint(all, c0) * 10) / 10); out[@"processes"] = @(all.count); out[@"programs"] = names(all);
    double from = now(); rest(10000); double took = now() - from, cpu = 0;
    footprint(family(), c1);
    for (id p in c1) cpu += [c1[p] doubleValue] - [c0[p] doubleValue];
    out[@"cpu_ms_in_10s"] = @(round(cpu * 10000 / took * 10) / 10);
    finish(@"ok", nil);
} }
