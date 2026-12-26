static uint64_t host_of(NSWindow *w);
// Only in the inactive window driver.
static NSWindow *cover;
float probeScale;
bool denySurface;
unsigned submissions;
static bool sweeping;
void sm_resize(unsigned stage) {
    if (sweeping) fprintf(stderr,"phase %u %llu\n",stage,blood_ui_now_ns());
}
uint32_t sm_submissions(void) { return submissions; }

static BOOL transition(NSWindow *w, NSView *v, NSString *step) {
    if ([step isEqual:@"separate"]) {
        for (NSWindow *other in NSApp.windows)
            if (other!=w && host_of(other) && ![w.tabbedWindows containsObject:other] &&
                other.windowNumber!=w.windowNumber) return YES;
        return NO;
    }
    if ([step isEqual:@"sleep"] || [step isEqual:@"wake"]) {
        [NSWorkspace.sharedWorkspace.notificationCenter postNotificationName:[step isEqual:@"sleep"] ?
            NSWorkspaceScreensDidSleepNotification : NSWorkspaceScreensDidWakeNotification object:nil];
    } else if ([step isEqual:@"hide"]) [NSApp hide:nil];
    else if ([step isEqual:@"unhide"]) [NSApp unhideWithoutActivation];
    else if ([step isEqual:@"minimize"]) {
        w.animationBehavior=NSWindowAnimationBehaviorNone;
        [w miniaturize:nil];
    } else if ([step isEqual:@"restore"]) {
        [w deminiaturize:nil];
        [w orderBack:nil];
    } else if ([step isEqual:@"cover"]) {
        w.level=NSNormalWindowLevel-2;
        cover=[[NSWindow alloc] initWithContentRect:NSInsetRect(w.frame,-20,-20)
             styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
        cover.level=NSNormalWindowLevel-1;
        cover.opaque=YES;
        cover.ignoresMouseEvents=YES;
        [cover orderBack:nil];
    } else if ([step isEqual:@"uncover"]) {
        [cover orderOut:nil];
        cover=nil;
        w.level=NSNormalWindowLevel-1;
    } else if ([step isEqual:@"1x"] || [step isEqual:@"2x"]) {
        probeScale=step.floatValue;
        [v viewDidChangeBackingProperties];
    } else if ([step isEqual:@"full"] || [step isEqual:@"normal"]) {
        // Exercise the delegate and geometry without switching the user's Space.
        BOOL full=[step isEqual:@"full"];
        NSRect frame=w.frame;
        if (full) [w.delegate windowWillEnterFullScreen:[NSNotification notificationWithName:NSWindowWillEnterFullScreenNotification object:w]];
        frame.size=full ? NSMakeSize(1024,850) : NSMakeSize(900,820);
        [w setFrame:frame display:YES];
        if (full) [w.delegate windowDidEnterFullScreen:[NSNotification notificationWithName:NSWindowDidEnterFullScreenNotification object:w]];
        else [w.delegate windowDidExitFullScreen:[NSNotification notificationWithName:NSWindowDidExitFullScreenNotification object:w]];
    } else if ([step isEqual:@"resize-start"]) { sweeping=true; [v viewWillStartLiveResize]; }
    else if ([step isEqual:@"resize-end"]) { sweeping=false; [v viewDidEndLiveResize]; }
    else if ([step isEqual:@"deny"]) {
        denySurface=true;
        [w setContentSize:NSMakeSize(726,581)];
    } else if ([step isEqual:@"retry"]) denySurface=false;
    else return NO;
    return YES;
}
