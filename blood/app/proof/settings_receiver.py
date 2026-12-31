"""Run the panel checks on real controls attached only to a detached NSView."""
from pathlib import Path
import os
import subprocess
import tempfile

assert os.environ["MAC_SLOT_HELD"]
proof = Path(__file__).resolve().parent
receivers = (proof/"menu_receivers.inc").read_text()
receiver = receivers[receivers.index("@interface TestWindow"):receivers.index("@interface TestDesktop")]
receiver = receiver.replace("@property NSSize contentMinSize;", """@property NSSize contentMinSize;
@property NSUInteger styleMask;
@property (readonly) NSSize minSize;""").replace("_frame=rect;", """_frame=rect;
    _frame.size.height+=32;
    _styleMask=mask;
    _zoom=[NSButton new];""").replace("- (void)center {}", """- (void)center {}
- (NSSize)minSize { return NSMakeSize(_contentMinSize.width,_contentMinSize.height+32); }""")
receiver = receiver.replace("NSHeight(frame));", "NSHeight(frame)-32);")
target = (proof.parent/"native/settings.inc").read_text()
target = target.replace("@interface SmSettingsWindow : NSWindow","@interface SmSettingsWindow : TestWindow")
target = target.replace("_window = [[SmSettingsWindow alloc]", "_window = (id)[[SmSettingsWindow alloc]")
test = (proof/"settings_panel.m").read_text().replace("[[NSWindow alloc]", "(id)[[TestWindow alloc]")
# Exercise the non-test branches of configAction without calling Finder or TextEdit.
start = target.index("- (void)configAction:")
end = target.index("- (void)change:", start)
action = target[start:end]
assert action.count("NSWorkspace.sharedWorkspace") == 3
action = action.replace("NSWorkspace.sharedWorkspace", "desktop")
assert "NSWorkspace." not in action
target = target[:start] + action + target[end:]
receiver += """
@interface ConfigDesktop : NSObject
@property NSURL *opened, *revealed;
@end
@implementation ConfigDesktop
- (NSURL *)URLForApplicationWithBundleIdentifier:(NSString *)name {
    assert([name isEqual:@"com.apple.TextEdit"]);
    return [NSURL fileURLWithPath:@"/Generated/Editor.app"];
}
- (void)activateFileViewerSelectingURLs:(NSArray *)urls { self.revealed=urls.firstObject; }
- (void)openURLs:(NSArray *)urls withApplicationAtURL:(NSURL *)editor configuration:(id)config
    completionHandler:(void (^)(NSRunningApplication *, NSError *))done {
    assert([editor.path isEqual:@"/Generated/Editor.app"]);
    self.opened=urls.firstObject;
    done(nil,[NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadUnknownError userInfo:nil]);
}
@end
static ConfigDesktop *desktop;
"""
test = test.replace("        sm_default_button(2);", """
        desktop=[ConfigDesktop new];
        preferences.config.stringValue=@(getenv("TEST_CONFIG_PATH"));
        preferences.notice.stringValue=@"";
        preferences.notice.hidden=YES;
        testBoard=NO;
        [preferences configAction:preferences.openConfig];
        [preferences configAction:preferences.revealConfig];
        testBoard=YES;
        assert([desktop.opened.path isEqual:preferences.config.stringValue]);
        assert([desktop.revealed isEqual:desktop.opened]);
        NSDate *until=[NSDate dateWithTimeIntervalSinceNow:5];
        while (preferences.notice.hidden && until.timeIntervalSinceNow>0)
            [NSRunLoop.mainRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.01]];
        assert(!preferences.notice.hidden && [preferences.notice.stringValue isEqual:@"Could not open the config file."]);
        sm_default_button(2);""")
# Let the real worker start, but stop it at the call to Core Text. If
# loading moves to the main thread or a reply waits for it, the test times out.
receiver += """
static dispatch_semaphore_t started, resume;
static dispatch_block_t timeout;
static dispatch_time_t fontDeadline(dispatch_time_t start, int64_t delay) {
    assert(start==DISPATCH_TIME_NOW && delay==15*NSEC_PER_SEC);
    return dispatch_time(start,delay);
}
static void captureTimeout(dispatch_time_t when, dispatch_queue_t queue, dispatch_block_t action) {
    assert(when!=DISPATCH_TIME_FOREVER && queue==dispatch_get_main_queue());
    timeout=action;
}

static CFArrayRef blockedFonts(void) {
    assert(!NSThread.isMainThread);
    dispatch_semaphore_signal(started);
    dispatch_semaphore_wait(resume,DISPATCH_TIME_FOREVER);
    return CFBridgingRetain(@[@"Delayed Font"]);
}
"""
target = target.replace("dispatch_after(", "captureTimeout(").replace("dispatch_time(", "fontDeadline(")
target = target.replace("CTFontManagerCopyAvailableFontFamilyNames()", "blockedFonts()")
test = test.replace("holdFonts = YES;", """started=dispatch_semaphore_create(0);
        resume=dispatch_semaphore_create(0);""")
test = test.replace("        NSWindow *firstWindow", """        assert(!dispatch_semaphore_wait(started,dispatch_time(DISPATCH_TIME_NOW,5*NSEC_PER_SEC)));
        holdFonts=YES;
        NSWindow *firstWindow""")
# Trigger the actual timeout while the worker is blocked. The next panel
# must also accept a successful worker reply before its timeout.
test = test.replace("        [second finishFonts:nil];", """
        timeout=nil;
        [second loadFonts];
        assert(timeout && !second.fontsDone);
        timeout();
        timeout=nil;""")
test = test.replace("        puts(", """
        SmPreferences *loaded=[SmPreferences new];
        [loaded loadFonts];
        for (int i=0;i<3;i++) dispatch_semaphore_signal(resume);
        NSDate *due=[NSDate dateWithTimeIntervalSinceNow:5];
        while (!loaded.fontsDone && due.timeIntervalSinceNow>0)
            [NSRunLoop.mainRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.01]];
        assert(loaded.fontsDone && !loaded.fontError);
        for (NSNumber *field in @[@10,@18,@19])
            assert([(NSPopUpButton *)loaded.fields[field.integerValue] itemWithTitle:@"Delayed Font"]);
        assert(![(NSPopUpButton *)second.fields[10] itemWithTitle:@"Delayed Font"]);
        assert(timeout);
        timeout();
        assert(!loaded.fontError);
        puts(""")
# Many config issues must scroll inside the initial window, even when
# the measured document and notice together need more than 720 points.
test = test.replace("        puts(", """
        preferences=nil;
        NSString *lines=[@"Line 1: Unknown setting.\\n" stringByPaddingToLength:550
            withString:@"Line 2: Unknown setting.\\n" startingAtIndex:0];
        sm_preferences(1,v,30,colors,24,(const uint8_t *)lines.UTF8String,
            strlen(lines.UTF8String),NULL,0,NULL,0,2,0);
        NSRect initial=preferences.window.frame;
        fprintf(stderr,"Long notice frame %s, notice %s\\n",NSStringFromRect(initial).UTF8String,
            NSStringFromRect(preferences.notice.frame).UTF8String);
        assert(NSWidth(initial)==540 && NSHeight(initial)==MIN(720,NSHeight(NSScreen.mainScreen.visibleFrame)));
        puts(""")
assert "desktop.opened.path" in test and "[second loadFonts]" in test and "[loaded loadFonts]" in test
source = test.replace('#include "../native/settings.inc"', receiver+target)
assert "[[NSWindow alloc]" not in source and "@interface SmSettingsWindow : TestWindow" in source
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/"receiver"
    subprocess.run(["clang", "-x", "objective-c", "-fobjc-arc", "-framework", "Cocoa",
                    "-framework", "CoreText", "-", "-o", exe], input=source.encode(), check=True)
    config = Path(tmp).resolve()/"Config file"
    config.touch()
    run = subprocess.run([exe], env=dict(os.environ, TEST_CONFIG_PATH=str(config)), timeout=30, stderr=subprocess.PIPE, text=True)
    assert not run.returncode, run.stderr
    print(run.stderr.strip())
    requests = [line for line in run.stderr.splitlines() if line.startswith("config action ")]
    assert requests==[f"config action {i} /tmp/fake-profile/config" for i in (0,1)],run.stderr
