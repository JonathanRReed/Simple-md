// Loaded only by real_windows.py into its own test process. Use AppKit's
// local event queue and render our own views, never the desktop or global input.
#import <AppKit/AppKit.h>
#include <stdarg.h>

static NSString *folder,*scenario;
static NSWindow *doc,*settings;
static NSPopUpButton *options;
static NSInteger step;
static NSTimeInterval deadline;
static BOOL retriedAfterResize;

static id view(NSView *root,NSString *name) {
    if ([root isKindOfClass:NSClassFromString(name)]) return root;
    for (NSView *child in root.subviews) {
        id match=view(child,name);
        if (match) return match;
    }
    return nil;
}

static BOOL failed;
static void logState(NSString *format,...) NS_FORMAT_FUNCTION(1,2);
static void logState(NSString *format,...) {
    va_list args;
    va_start(args,format);
    NSString *description=[[NSString alloc] initWithFormat:format arguments:args];
    va_end(args);
    fprintf(stderr,"%s step %ld: %s\n",scenario.UTF8String,(long)step,description.UTF8String);
}

static BOOL capture(NSView *v,NSString *name) {
    if (!v || NSIsEmptyRect(v.bounds)) return NO;
    @try {
        [v layoutSubtreeIfNeeded];
        NSBitmapImageRep *image=[v bitmapImageRepForCachingDisplayInRect:v.bounds];
        if (!image) return NO;
        [v cacheDisplayInRect:v.bounds toBitmapImageRep:image];
        NSData *png=[image representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        if (![png writeToFile:[folder stringByAppendingPathComponent:name] atomically:YES]) return NO;
        logState(@"%@ %@ %lu bytes",name,NSStringFromRect(v.bounds),(unsigned long)png.length);
        return png.length>500;
    } @catch (NSException *error) {
        logState(@"capture %@: %@",name,error);
        return NO;
    }
}

static void failure(int line,const char *condition) {
    failed=YES;
    logState(@"FAIL line %d: %s, policy=%ld key=%@ modal=%@",line,condition,
        (long)NSApp.activationPolicy,NSApp.keyWindow,NSApp.modalWindow);
    int i=0;
    for (NSWindow *w in NSApp.windows) {
        if (!w.visible && w!=doc && w!=settings) continue;
        logState(@"window %@ frame=%@ visible=%d key=%d responder=%@",w,NSStringFromRect(w.frame),
                 w.visible,w.keyWindow,w.firstResponder);
        NSString *name=[NSString stringWithFormat:@"failure-%d-%d.png",line,i++];
        if (![w isKindOfClass:NSSavePanel.class]) {
            if (!capture(w.contentView.superview,name)) capture(w.contentView,name);
        } else capture(((NSSavePanel *)w).accessoryView,name);
    }
}
#define CHECK(condition) do { if (!(condition)) failure(__LINE__,#condition); } while (0)
#define REQUIRE(condition) do { if (!(condition)) { failure(__LINE__,#condition); exit(2); } } while (0)

static void finish(void) {
    logState(@"finished, failed=%d",failed);
    if (failed) exit(2);
    fprintf(stderr,"%s passed\n",scenario.UTF8String);
    exit(0);
}

static NSMenuItem *mainItem(NSMenu *menu,NSInteger tag) {
    for (NSMenuItem *item in menu.itemArray) {
        if (item.tag==tag && !item.submenu) return item;
        NSMenuItem *found=mainItem(item.submenu,tag);
        if (found) return found;
    }
    return nil;
}

static void describe(NSMenuItem *item,NSInteger tag) {
    logState(@"tag=%ld title=%@ enabled=%d hidden=%d target=%@ action=%@ main enabled=%d",
        (long)tag,item.title,item.enabled,item.hidden,item.target,NSStringFromSelector(item.action),
        mainItem(NSApp.mainMenu,tag).enabled);
}

static void press(NSMenu *menu,NSInteger tag) {
    [menu update];
    NSMenuItem *item=[menu itemWithTag:tag];
    describe(item,tag);
    REQUIRE(item && item.enabled && !item.hidden && item.target && item.action);
    [menu performActionForItemAtIndex:[menu indexOfItem:item]];
}

static NSEvent *key(NSWindow *w,unsigned short code) {
    NSString *characters=code==53 ? @"\033" : [NSString stringWithFormat:@"%C",
        (unichar)(code==123 ? NSLeftArrowFunctionKey : code==124 ? NSRightArrowFunctionKey :
                  code==115 ? NSHomeFunctionKey : NSEndFunctionKey)];
    return [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0
        timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil
        characters:characters charactersIgnoringModifiers:characters isARepeat:NO keyCode:code];
}

static NSEvent *mouse(NSView *v,NSEventType type) {
    NSPoint pt=[v convertPoint:NSMakePoint(NSMidX(v.bounds),NSMidY(v.bounds)) toView:nil];
    return [NSEvent mouseEventWithType:type location:pt modifierFlags:0
        timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:v.window.windowNumber
        context:nil eventNumber:1 clickCount:1 pressure:1];
}

// A native pop-up can keep tracking after mouseDown returns. Observe its
// whole lifetime and check focus once the document loop runs again.
static NSResponder *writing;
static NSMenu *tracked;
static BOOL opened,posted,closed;
static void menuState(void) {
    logState(@"opened=%d posted=%d closed=%d key=%d responderBefore=%@ responderAfter=%@ same=%d",
             opened,posted,closed,doc.keyWindow,writing,doc.firstResponder,doc.firstResponder==writing);
}
static void dismiss(NSPopUpButton *button,BOOL outside) {
    NSNotificationCenter *center=NSNotificationCenter.defaultCenter;
    writing=doc.firstResponder;
    menuState();
    REQUIRE(writing && writing!=button);
    NSInteger tag=[scenario hasPrefix:@"menu-aa-"] ? 97 : 194;
    [center addObserverForName:NSMenuDidBeginTrackingNotification object:nil queue:nil
        usingBlock:^(NSNotification *note) {
            NSMenu *menu=note.object;
            logState(@"tracking began %@ sameMenu=%d item=%@",menu,menu==button.menu,[menu itemWithTag:tag]);
            if (menu!=button.menu && [menu itemWithTag:tag].target!=button.superview) return;
            tracked=menu;
            opened=YES;
            NSTimer *event=[NSTimer timerWithTimeInterval:0.1 repeats:NO block:^(NSTimer *timer) {
                if (closed) return;
                posted=YES;
                if (outside) {
                    [NSApp postEvent:mouse(doc.contentView,NSEventTypeLeftMouseDown) atStart:NO];
                    [NSApp postEvent:mouse(doc.contentView,NSEventTypeLeftMouseUp) atStart:NO];
                } else [NSApp postEvent:key(doc,53) atStart:NO];
                menuState();
            }];
            [NSRunLoop.mainRunLoop addTimer:event forMode:NSRunLoopCommonModes];
            [NSRunLoop.mainRunLoop addTimer:event forMode:NSEventTrackingRunLoopMode];
        }];
    [center addObserverForName:NSMenuDidEndTrackingNotification object:nil queue:nil
        usingBlock:^(NSNotification *note) {
            logState(@"tracking ended %@ sameMenu=%d",note.object,note.object==tracked);
            if (tracked && note.object==tracked) closed=YES;
        }];
    // Use the application's own event pump so AppKit sees a complete click
    // and sets currentEvent, just as for a click on the title bar.
    [NSApp postEvent:mouse(button,NSEventTypeLeftMouseDown) atStart:NO];
    [NSApp postEvent:mouse(button,NSEventTypeLeftMouseUp) atStart:NO];
}

// The room beside the Dock when the window opened. On a fresh Mac the Dock can still change its height afterwards.
static CGFloat room;
static void inspectSettings(void) {
    NSRect screen=settings.screen.visibleFrame;
    NSScrollView *controls=view(settings.contentView,@"NSScrollView");
    CGFloat wanted=MIN(ceil(controls.documentView.fittingSize.height+NSHeight(settings.frame)-NSHeight(controls.frame)),room);
    logState(@"Settings frame=%@ expected=540 x %.2f min=%@ content=%@ screen=%@ scale=%.1f "
             "style=%lu zoomEnabled=%d collectionBehavior=%lu",
             NSStringFromRect(settings.frame),wanted,NSStringFromSize(settings.minSize),
             NSStringFromRect(settings.contentView.bounds),NSStringFromRect(screen),settings.backingScaleFactor,
             (unsigned long)settings.styleMask,[settings standardWindowButton:NSWindowZoomButton].enabled,
             (unsigned long)settings.collectionBehavior);
    CHECK(capture(settings.contentView,@"settings.png"));
    CHECK(settings!=doc && settings.keyWindow && settings.visible && doc.visible);
    CHECK(NSEqualSizes(settings.contentMinSize,NSMakeSize(440,120)));
    CHECK(NSWidth(settings.frame)==540 && NSHeight(settings.frame)==wanted);
    CHECK(!(settings.styleMask & NSWindowStyleMaskMiniaturizable));
    CHECK(![settings standardWindowButton:NSWindowZoomButton].enabled);
    CHECK(settings.collectionBehavior & NSWindowCollectionBehaviorFullScreenNone);
    NSSegmentedControl *sections=view(settings.contentView,@"SmSections");
    logState(@"sections=%@ responder=%@ selected=%ld",sections,settings.firstResponder,(long)sections.selectedSegment);
    REQUIRE(sections);
    CHECK(settings.firstResponder==sections && sections.selectedSegment==0);
    for (NSArray *pair in @[@[@123,@3],@[@124,@0],@[@119,@3],@[@115,@0],@[@124,@1],@[@124,@2]]) {
        [settings sendEvent:key(settings,[pair[0] intValue])];
        logState(@"key=%@ expected=%@ selected=%ld",pair[0],pair[1],(long)sections.selectedSegment);
        CHECK(sections.selectedSegment==[pair[1] intValue]);
    }
    NSRect frame=settings.frame;
    frame.size=settings.minSize;
    [settings setFrame:frame display:YES];
    [settings.contentView layoutSubtreeIfNeeded];
    logState(@"resized frame=%@ min=%@",NSStringFromRect(settings.frame),NSStringFromSize(settings.minSize));
    CHECK(NSEqualSizes(settings.frame.size,settings.minSize));
    NSScrollView *scroll=view(settings.contentView,@"NSScrollView");
    NSTextField *notice=nil;
    for (NSView *v in settings.contentView.subviews)
        if ([v isKindOfClass:NSTextField.class]) notice=(id)v;
    logState(@"scroll=%@ document=%@ notice=%@ hidden=%d text=%@",NSStringFromRect(scroll.frame),
             NSStringFromRect(scroll.documentView.frame),notice,notice.hidden,notice.stringValue);
    CHECK(scroll && notice && !notice.hidden && [notice.stringValue containsString:@"Line"]);
    NSRect before=notice.frame;
    [scroll.contentView scrollToPoint:NSMakePoint(0,300)];
    [scroll reflectScrolledClipView:scroll.contentView];
    logState(@"clip=%@ notice before=%@ after=%@ content=%@",NSStringFromRect(scroll.contentView.bounds),
             NSStringFromRect(before),NSStringFromRect(notice.frame),NSStringFromRect(settings.contentView.bounds));
    CHECK(NSMinY(scroll.contentView.bounds)>0 && NSEqualRects(before,notice.frame));
    CHECK(NSContainsRect(settings.contentView.bounds,notice.frame) && !NSIntersectsRect(scroll.frame,notice.frame));
    CHECK(capture(settings.contentView,@"scrolled.png"));
}

static void quitFromStatus(NSStatusBarButton *button) {
    logState(@"status=%@ window=%@ action=%@",button,button.window,NSStringFromSelector(button.action));
    REQUIRE(button && button.window && button.action==NSSelectorFromString(@"showStatus:"));
    // Select the item from the actual menu that the status button opens.
    [NSNotificationCenter.defaultCenter addObserverForName:NSMenuDidBeginTrackingNotification
        object:nil queue:nil usingBlock:^(NSNotification *note) {
            NSMenu *menu=note.object;
            if (![[menu itemWithTag:7].title isEqual:@"Quit SimpleMD"]) return;
            dispatch_async(dispatch_get_main_queue(),^{
                [menu cancelTracking];
                press(menu,7);
                fprintf(stderr,"status quit dispatched\n");
            });
        }];
    [NSApp postEvent:mouse(button,NSEventTypeRightMouseDown) atStart:NO];
    [NSApp postEvent:mouse(button,NSEventTypeRightMouseUp) atStart:NO];
}

static BOOL advance(void) {
    NSInteger documents=0,panels=0;
    NSWindow *panel=nil;
    NSStatusBarButton *status=nil;
    for (NSWindow *w in NSApp.windows) {
        if ([w isKindOfClass:NSClassFromString(@"SmSettingsWindow")]) { panel=w; panels++; }
        if (!w.visible) continue;
        NSView *bar=view(w.contentView.superview,@"SmToolbar");
        if (bar) {
            documents++;
            if (!doc && !bar.hidden) {
                doc=w;
                options=[bar valueForKey:@"gear"];
            }
        }
        NSStatusBarButton *candidate=view(w.contentView,@"NSStatusBarButton");
        if ([candidate.toolTip isEqual:@"SimpleMD"]) status=candidate;
    }
    logState(@"documents=%ld panels=%ld policy=%ld key=%@ modal=%@ status=%@",
             (long)documents,(long)panels,(long)NSApp.activationPolicy,NSApp.keyWindow,NSApp.modalWindow,status);
    if (options) {
        NSSegmentedControl *modes=[options.superview valueForKey:@"modes"];
        logState(@"doc=%@ file=%@ key=%d optionsHidden=%d enabled modes=%d/%d/%d/%d",
                 doc,doc.representedURL.lastPathComponent,doc.keyWindow,options.hidden,
                 [modes isEnabledForSegment:0],[modes isEnabledForSegment:1],
                 [modes isEnabledForSegment:2],[modes isEnabledForSegment:3]);
        for (NSNumber *n in @[@97,@47,@46]) describe([options.menu itemWithTag:n.integerValue],n.integerValue);
    }
    if ([scenario isEqual:@"background"]) {
        if (!step) {
            REQUIRE(NSApp && NSApp.activationPolicy==NSApplicationActivationPolicyAccessory && !documents && !panels);
            for (NSWindow *w in NSApp.windows) {
                logState(@"%@ visible=%d canBecomeKey=%d",w,w.visible,w.canBecomeKeyWindow);
                REQUIRE(!w.visible || !w.canBecomeKeyWindow);
            }
            fprintf(stderr,"hidden and accessory\n");
        } else if (step==1) {
            if (documents!=1) return NO;
            REQUIRE(NSApp.activationPolicy==NSApplicationActivationPolicyRegular);
            fprintf(stderr,"second launch revealed first process\n");
        } else if (step==2) {
            if (documents!=2) return NO;
            fprintf(stderr,"new window in first process\n");
            for (NSWindow *w in NSApp.windows)
                if (w.visible && view(w.contentView.superview,@"SmToolbar")) [w performClose:nil];
        } else if (step==3) {
            if (documents) return NO;
            fprintf(stderr,"last window closed\n");
        } else if (step==4) {
            REQUIRE(documents==0 && status);
            quitFromStatus(status);
        } else return NO;
    } else if (!step) {
        if (!doc || !doc.keyWindow || options.hidden || ![options.menu itemWithTag:97].enabled) return NO;
        CHECK(NSApp.activationPolicy==NSApplicationActivationPolicyRegular && documents==1);
        NSView *bar=options.superview;
        logState(@"title=%@ toolbar=%@",NSStringFromRect(bar.superview.frame),NSStringFromRect(bar.frame));
        CHECK(NSHeight(bar.frame)==28 && NSHeight(bar.superview.frame)>=28);
        CHECK(capture(bar.superview,@"toolbar.png"));
    } else if ([scenario isEqual:@"editing"]) {
        NSSegmentedControl *modes=[options.superview valueForKey:@"modes"];
        NSFileManager *files=NSFileManager.defaultManager;
        NSString *path=doc.representedURL.path;
        NSDictionary *info=path ? [files attributesOfItemAtPath:path error:nil] : nil;
        // Toggle Task (67) also depends on a writable reader. Distinguish
        // an unavailable note from a toolbar that missed the last update.
        logState(@"file writable=%d links=%@ folder writable=%d toggleTask=%d reader=%d",
                 path && [files isWritableFileAtPath:path],info[NSFileReferenceCount],
                 path && [files isWritableFileAtPath:path.stringByDeletingLastPathComponent],
                 mainItem(NSApp.mainMenu,67).enabled,mainItem(NSApp.mainMenu,47).enabled);
        BOOL ready=[path.lastPathComponent isEqual:@"Pier.md"] && mainItem(NSApp.mainMenu,47).enabled;
        for (NSInteger i=0;i<4;i++) ready=ready && [modes isEnabledForSegment:i];
        if (!ready) {
            if (!retriedAfterResize && deadline-NSProcessInfo.processInfo.systemUptime<4) {
                // Record a failure first. If an ordinary resize fixes it, the
                // next frame will tell us that a repaint was missing.
                failure(__LINE__,"editing controls were not ready before resize");
                retriedAfterResize=YES;
                NSRect frame=doc.frame;
                frame.size.width-=8;
                [doc setFrame:frame display:YES];
            }
            return NO;
        }
        logState(@"editing ready, required resize=%d",retriedAfterResize);
        CHECK(capture(options.superview.superview,@"enabled.png"));
        finish();
    } else if ([scenario hasPrefix:@"menu-"]) {
        if (step==1) {
            dismiss(options,[scenario hasSuffix:@"outside"]);
        } else {
            if (!closed) return NO;
            menuState();
            CHECK(opened && posted && closed && doc.keyWindow && doc.firstResponder==writing);
            finish();
        }
    } else if ([scenario hasPrefix:@"export-"]) {
        BOOL html=[scenario hasSuffix:@"html"];
        NSInteger tag=html ? 47 : 46;
        if (step==1) {
            // File menu commands become available only after the full read.
            // Export requires a reader, even when editing is unavailable.
            NSMenuItem *item=[options.menu itemWithTag:tag];
            if (!mainItem(NSApp.mainMenu,tag).enabled || !item.enabled) return NO;
            CHECK(capture(options.superview.superview,@"ready.png"));
            press(options.menu,tag);
        } else if (step==2) {
            NSSavePanel *save=(id)NSApp.modalWindow;
            if (![save isKindOfClass:NSSavePanel.class]) return NO;
            NSView *drag=save.accessoryView;
            logState(@"panel=%@ drag=%@",save,drag);
            REQUIRE([drag isKindOfClass:NSClassFromString(@"SmExportFile")]);
            NSURL *url=[drag valueForKey:@"file"];
            NSData *data=[NSData dataWithContentsOfURL:url];
            logState(@"file=%@ bytes=%lu",url.lastPathComponent,(unsigned long)data.length);
            CHECK([url.pathExtension isEqual:html ? @"html" : @"pdf"]);
            REQUIRE(data.length>100);
            if (html) {
                NSString *content=[[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding];
                logState(@"HTML contains Pier=%d",[content containsString:@"Pier"]);
                CHECK([content containsString:@"Pier"]);
            } else {
                logState(@"PDF signature=%@",[data subdataWithRange:NSMakeRange(0,4)]);
                CHECK(!memcmp(data.bytes,"%PDF",4));
            }
            CHECK(capture(drag,html ? @"html.png" : @"pdf.png"));
            [save cancel:nil];
        } else {
            if (NSApp.modalWindow) return NO;
            finish();
        }
    } else if (step==1) {
        room=NSHeight(doc.screen.visibleFrame);
        press(options.menu,97);
    } else if (step==2) {
        if (!panel.keyWindow) return NO;
        CHECK(panels==1);
        settings=panel;
        inspectSettings();
        [doc makeKeyAndOrderFront:nil];
    } else if (step==3) {
        if (!doc.keyWindow) return NO;
        press(options.menu,97);
    } else {
        if (!panel.keyWindow) return NO;
        logState(@"refocused=%d visible=%d count=%ld",panel==settings,settings.visible,(long)panels);
        CHECK(panel==settings && panels==1 && settings.visible);
        finish();
    }
    return YES;
}

static void tick(void) {
    @autoreleasepool {
        if (NSProcessInfo.processInfo.systemUptime>deadline) {
            if ([scenario hasPrefix:@"menu-"]) menuState();
            failure(__LINE__,"timeout");
            exit(2);
        }
        @try {
            if (advance()) {
                logState(@"step complete, failures=%d",failed);
                step++;
            }
        } @catch (NSException *error) {
            logState(@"exception %@",error);
            failure(__LINE__,"AppKit exception");
            exit(2);
        }
        // Both menu tracking and NSSavePanel run a nested event loop.
        NSTimer *next=[NSTimer timerWithTimeInterval:0.2 repeats:NO block:^(NSTimer *timer) { tick(); }];
        [NSRunLoop.mainRunLoop addTimer:next forMode:NSRunLoopCommonModes];
        [NSRunLoop.mainRunLoop addTimer:next forMode:NSModalPanelRunLoopMode];
        [NSRunLoop.mainRunLoop addTimer:next forMode:NSEventTrackingRunLoopMode];
    }
}

__attribute__((constructor)) static void startWindowProof(void) {
    if (!getenv("BLOOD_WINDOW_CASE") || !getenv("GITHUB_ACTIONS") || !getenv("BLOOD_WINDOW_SHOTS")) return;
    unsetenv("DYLD_INSERT_LIBRARIES");
    dispatch_async(dispatch_get_main_queue(),^{
        folder=[NSString stringWithUTF8String:getenv("BLOOD_WINDOW_SHOTS")];
        scenario=[NSString stringWithUTF8String:getenv("BLOOD_WINDOW_CASE")];
        deadline=NSProcessInfo.processInfo.systemUptime+23;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,NSEC_PER_SEC),dispatch_get_main_queue(),^{ tick(); });
    });
}
