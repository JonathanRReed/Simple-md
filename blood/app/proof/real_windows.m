// Loaded only by real_windows.py into its own test process. Use AppKit's
// local event queue and render our own views, never the desktop or global input.
#import <AppKit/AppKit.h>
#include <assert.h>

static NSString *folder,*scenario;
static NSWindow *doc,*settings;
static NSPopUpButton *reading,*layout;
static NSInteger step;
static NSTimeInterval deadline;

static id view(NSView *root,NSString *name) {
    if ([root isKindOfClass:NSClassFromString(name)]) return root;
    for (NSView *child in root.subviews) {
        id match=view(child,name);
        if (match) return match;
    }
    return nil;
}

static void picture(NSView *v,NSString *name) {
    [v layoutSubtreeIfNeeded];
    NSBitmapImageRep *image=[v bitmapImageRepForCachingDisplayInRect:v.bounds];
    [v cacheDisplayInRect:v.bounds toBitmapImageRep:image];
    NSData *png=[image representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    assert(png.length>500 && [png writeToFile:[folder stringByAppendingPathComponent:name] atomically:YES]);
}

static void press(NSMenu *menu,NSInteger tag) {
    NSMenuItem *item=[menu itemWithTag:tag];
    assert(item && item.enabled && !item.hidden && item.target && item.action);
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

static void dismiss(NSPopUpButton *button,BOOL outside) {
    NSNotificationCenter *center=NSNotificationCenter.defaultCenter;
    NSResponder *writing=doc.firstResponder;
    assert(writing && writing!=button);
    __block BOOL opened=NO,posted=NO,closed=NO;
    id begin=[center addObserverForName:NSMenuDidBeginTrackingNotification object:button.menu queue:nil
        usingBlock:^(NSNotification *note) {
            opened=YES;
            NSTimer *event=[NSTimer timerWithTimeInterval:0.1 repeats:NO block:^(NSTimer *timer) {
                posted=YES;
                if (outside) {
                    [NSApp postEvent:mouse(doc.contentView,NSEventTypeLeftMouseDown) atStart:NO];
                    [NSApp postEvent:mouse(doc.contentView,NSEventTypeLeftMouseUp) atStart:NO];
                } else [NSApp postEvent:key(doc,53) atStart:NO];
            }];
            [NSRunLoop.mainRunLoop addTimer:event forMode:NSEventTrackingRunLoopMode];
        }];
    id end=[center addObserverForName:NSMenuDidEndTrackingNotification object:button.menu queue:nil
        usingBlock:^(NSNotification *note) { closed=YES; }];
    [button mouseDown:mouse(button,NSEventTypeLeftMouseDown)];
    // The next key goes on in the note, as after any menu on a Mac.
    [center removeObserver:begin];
    [center removeObserver:end];
    assert(opened && posted && closed && doc.keyWindow && doc.firstResponder==writing);
}

static void inspectSettings(void) {
    assert(settings!=doc && settings.keyWindow && settings.visible && doc.visible);
    assert(NSEqualSizes(settings.minSize,NSMakeSize(440,480)));
    assert(NSWidth(settings.frame)==540 && NSHeight(settings.frame)==MIN(720,NSHeight(settings.screen.visibleFrame)));
    assert(!(settings.styleMask & NSWindowStyleMaskMiniaturizable));
    assert(![settings standardWindowButton:NSWindowZoomButton].enabled);
    assert(settings.collectionBehavior & NSWindowCollectionBehaviorFullScreenNone);
    picture(settings.contentView,@"settings.png");
    NSSegmentedControl *sections=view(settings.contentView,@"SmSections");
    assert(sections && settings.firstResponder==sections && sections.selectedSegment==0);
    for (NSArray *pair in @[@[@123,@3],@[@124,@0],@[@119,@3],@[@115,@0],@[@124,@1],@[@124,@2]]) {
        [settings sendEvent:key(settings,[pair[0] intValue])];
        assert(sections.selectedSegment==[pair[1] intValue]);
    }
    NSRect frame=settings.frame;
    frame.size=settings.minSize;
    [settings setFrame:frame display:YES];
    [settings.contentView layoutSubtreeIfNeeded];
    assert(NSEqualSizes(settings.frame.size,settings.minSize));
    NSScrollView *scroll=view(settings.contentView,@"NSScrollView");
    NSTextField *notice=nil;
    for (NSView *v in settings.contentView.subviews)
        if ([v isKindOfClass:NSTextField.class]) notice=(id)v;
    assert(scroll && notice && !notice.hidden && [notice.stringValue containsString:@"Line"]);
    NSRect before=notice.frame;
    [scroll.contentView scrollToPoint:NSMakePoint(0,300)];
    [scroll reflectScrolledClipView:scroll.contentView];
    assert(NSMinY(scroll.contentView.bounds)>0 && NSEqualRects(before,notice.frame));
    assert(NSContainsRect(settings.contentView.bounds,notice.frame) && !NSIntersectsRect(scroll.frame,notice.frame));
    picture(settings.contentView,@"scrolled.png");
}

static void quitFromStatus(NSStatusBarButton *button) {
    assert(button && button.window && button.action==NSSelectorFromString(@"showStatus:"));
    // Select the item from the actual menu that the status button opens.
    [NSNotificationCenter.defaultCenter addObserverForName:NSMenuDidBeginTrackingNotification
        object:nil queue:nil usingBlock:^(NSNotification *note) {
            NSMenu *menu=note.object;
            if (![[menu itemWithTag:7].title isEqual:@"Quit SimpleMD Blood"]) return;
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
                reading=[bar valueForKey:@"reading"];
                layout=[bar valueForKey:@"layout"];
            }
        }
        NSStatusBarButton *candidate=view(w.contentView,@"NSStatusBarButton");
        if ([candidate.toolTip isEqual:@"SimpleMD Blood"]) status=candidate;
    }
    if ([scenario isEqual:@"background"]) {
        if (!step) {
            assert(NSApp && NSApp.activationPolicy==NSApplicationActivationPolicyAccessory && !documents && !panels);
            for (NSWindow *w in NSApp.windows) assert(!w.visible || !w.canBecomeKeyWindow);
            fprintf(stderr,"hidden and accessory\n");
        } else if (step==1) {
            if (documents!=1) return NO;
            assert(NSApp.activationPolicy==NSApplicationActivationPolicyRegular);
            fprintf(stderr,"second launch revealed first process\n");
        } else if (step==2) {
            if (documents!=2) return NO;
            fprintf(stderr,"new window in first process\n");
            for (NSWindow *w in NSApp.windows)
                if (w.visible && view(w.contentView.superview,@"SmToolbar")) [w performClose:nil];
        } else if (step==3) {
            if (documents) return NO;
            fprintf(stderr,"last window closed\n");
        } else {
            assert(documents==0 && status);
            quitFromStatus(status);
        }
    } else if (!step) {
        if (!doc || !doc.keyWindow || reading.hidden || ![reading.menu itemWithTag:97].enabled) return NO;
        assert(NSApp.activationPolicy==NSApplicationActivationPolicyRegular && documents==1);
        NSView *bar=reading.superview;
        assert(NSHeight(bar.frame)==28 && NSHeight(bar.superview.frame)>=28);
        fprintf(stderr,"document visible, native title %.1f row %.1f\n",NSHeight(bar.superview.frame),NSHeight(bar.frame));
        picture(bar.superview,@"toolbar.png");
    } else if ([scenario isEqual:@"menus"]) {
        if (step<=4) dismiss(step<3 ? reading : layout,step%2==0);
        else { fprintf(stderr,"menus passed\n"); exit(0); }
    } else if ([scenario isEqual:@"export"]) {
        if (step==1 || step==3) press(reading.menu,step==1 ? 47 : 46);
        else if (step==2 || step==4) {
            NSSavePanel *save=(id)NSApp.modalWindow;
            if (![save isKindOfClass:NSSavePanel.class]) return NO;
            NSView *drag=save.accessoryView;
            assert([drag isKindOfClass:NSClassFromString(@"SmExportFile")]);
            NSURL *url=[drag valueForKey:@"file"];
            assert([url.pathExtension isEqual:step==2 ? @"html" : @"pdf"]);
            NSData *data=[NSData dataWithContentsOfURL:url];
            assert(data.length>100);
            if (step==2) assert([[[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding] containsString:@"Pier"]);
            else assert(!memcmp(data.bytes,"%PDF",4));
            picture(drag,step==2 ? @"html.png" : @"pdf.png");
            [save cancel:nil];
        } else { fprintf(stderr,"export passed\n"); exit(0); }
    } else if (step==1) press(reading.menu,97);
    else if (step==2) {
        if (!panel.keyWindow) return NO;
        assert(panels==1);
        settings=panel;
        inspectSettings();
        [doc makeKeyAndOrderFront:nil];
    } else if (step==3) {
        if (!doc.keyWindow) return NO;
        press(reading.menu,97);
    } else {
        if (!panel.keyWindow) return NO;
        assert(panel==settings && panels==1 && settings.visible);
        fprintf(stderr,"settings passed\n");
        exit(0);
    }
    return YES;
}

static void tick(void) {
    @autoreleasepool {
        if (NSProcessInfo.processInfo.systemUptime>deadline) {
            fprintf(stderr,"timed out at step %ld\n",(long)step);
            exit(2);
        }
        if (advance()) {
            fprintf(stderr,"step %ld passed\n",(long)step);
            step++;
            if ([scenario isEqual:@"background"] && step==5) return;
        }
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,200*NSEC_PER_MSEC),dispatch_get_main_queue(),^{ tick(); });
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
