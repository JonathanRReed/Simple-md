// Synthetic events target the inactive app's own view. No global input.
static BOOL tabStep(NSWindow *w, NSString *value) {
    SmTabs *bar = tabsFor(w);
    NSArray<NSString *> *args = [value componentsSeparatedByString:@" "];
    NSString *op = args.firstObject;
    NSUInteger i = args.lastObject.integerValue;
    if ([op isEqual:@"prefer"]) {
        testPreference = i ? NSWindowUserTabbingPreferenceAlways : NSWindowUserTabbingPreferenceManual;
        return YES;
    }
    if ([op isEqual:@"windows"]) {
        NSUInteger count = 0;
        for (NSWindow *other in NSApp.windows) if (window_of(host_of(other))==other) count++;
        fprintf(stderr,"windows %lu expected %lu, %lu tabs on %s\n",count,i,bar.count,w.title.UTF8String);
        return count==i;
    }
    if ([op isEqual:@"count"]) return bar.count==i && bar.hidden==(i<2);
    if ([op isEqual:@"menu"]) {
        NSMenu *list = NSApp.windowsMenu;
        [list.delegate menuNeedsUpdate:list];
        for (NSMenuItem *item in list.itemArray) {
            if (item.action==@selector(choose:) && [item.title isEqual:[value substringFromIndex:5]]) {
                [list performActionForItemAtIndex:[list indexOfItem:item]];
                return YES;
            }
        }
        return NO;
    }
    if ([op isEqual:@"ax"]) {
        if (bar.hidden || ![bar.accessibilityRole isEqual:NSAccessibilityTabGroupRole] ||
            bar.accessibilityTabs.count!=bar.count) return NO;
        NSMutableSet *names = [NSMutableSet new];
        NSUInteger selected = 0;
        for (SmTab *tab in bar.tabs) {
            if (![tab.accessibilitySubrole isEqual:NSAccessibilityTabButtonSubrole]) return NO;
            [names addObject:tab.accessibilityLabel];
            if (tab.accessibilitySelected) selected++;
        }
        return selected==1 && names.count==bar.count && bar.selected==i;
    }
    if ([op isEqual:@"name"]) {
        for (SmTab *tab in bar.tabs) if ([shortName(bar,tab) isEqual:[value substringFromIndex:5]]) return YES;
        return NO;
    }
    if ([op isEqual:@"no-strip"]) return bar.count==i && !bar.superview;
    if ([op isEqual:@"geometry"]) {
        NSRect r = [bar tabRect:bar.selected];
        NSRect slot = [bar actionSlot:bar.selected];
        return bar.superview && !bar.hidden && NSHeight(r)==28 && NSWidth(r)<=225 &&
            NSWidth(bar.superview.bounds)-NSMaxX(bar.frame)>=27 &&
            NSWidth(slot)==18 && NSHeight(slot)==18 && NSContainsRect(r,slot) &&
            NSEqualRects(r,[bar visibleTab:bar.selected]) && NSMaxX(r)<=NSWidth(bar.bounds)-27;
    }
    if ([op isEqual:@"fragments"]) {
        NSMutableArray *labels = [NSMutableArray array];
        for (SmTab *tab in bar.tabs) if (tab.pinned) [labels addObject:tab.caption ?: @""];
        NSString *got = [labels componentsJoinedByString:@"|"];
        if (![got isEqual:args.lastObject]) fprintf(stderr,"pinned %s\n",got.UTF8String);
        return [got isEqual:args.lastObject];
    }
    if ([op isEqual:@"captions"]) {
        // An inactive window can defer drawing past the resize. Read the
        // labels from a fresh draw at this width, never the previous frame.
        NSBitmapImageRep *frame=[bar bitmapImageRepForCachingDisplayInRect:bar.bounds];
        [bar cacheDisplayInRect:bar.bounds toBitmapImageRep:frame];
        NSMutableSet *seen = [NSMutableSet new];
        for (NSUInteger j=bar.pins;j<bar.count;j++) {
            if (NSWidth([bar visibleTab:j])<bar.width-1) continue;
            NSString *caption=bar.tabs[j].caption;
            if (![caption hasPrefix:[NSString stringWithFormat:@"%lu · ",j]] ||
                ![caption hasSuffix:@"dule.md"] || [seen containsObject:caption]) return NO;
            [seen addObject:caption];
        }
        return seen.count>=3;
    }
    if ([op isEqual:@"pin"]) {
        NSRect pin=[bar tabRect:0];
        return bar.pins==1 && NSMinX(pin)==0 && NSWidth(pin)==62 && bar.leading-NSMaxX(pin)>=12 &&
            [bar.tabs[0].accessibilityHelp containsString:@"Pinned"] && [bar index:NSMakePoint(30,14)]==0;
    }
    if ([op isEqual:@"press"]) return i<bar.count && [bar.tabs[i] accessibilityPerformPress];
    if ([op isEqual:@"close"]) {
        if (i>=bar.count) return NO;
        NSAccessibilityCustomAction *action = bar.tabs[i].accessibilityCustomActions.firstObject;
        return action && [action.name isEqual:@"Close Tab"] && action.handler();
    }
    if ([op isEqual:@"edited"]) return w.documentEdited==!!i;
    if ([op isEqual:@"scroll"]) {
        CGEventRef event = CGEventCreateScrollWheelEvent(NULL,kCGScrollEventUnitLine,1,-1);
        CGFloat first = bar.offset;
        [bar scrollWheel:[NSEvent eventWithCGEvent:event]];
        CFRelease(event);
        return bar.offset>first;
    }
    if (bar.hidden) return NO;
    NSPoint start = NSMakePoint(NSMidX([bar tabRect:bar.selected]),14);
    if ([op isEqual:@"plus"]) start.x = NSWidth(bar.bounds)-14;
    if ([op isEqual:@"hover"]) start.x = NSMinX([bar tabRect:bar.selected])+12;
    NSEvent *(^mouse)(NSEventType,NSPoint) = ^NSEvent *(NSEventType type,NSPoint pt) {
        return [NSEvent mouseEventWithType:type location:[bar convertPoint:pt toView:nil] modifierFlags:0
            timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil
            eventNumber:1 clickCount:1 pressure:1];
    };
    if ([op isEqual:@"context"]) {
        if (args.count!=3 || i>=bar.count) return NO;
        start.x=NSMidX([bar visibleTab:i]);
        NSMenu *m=[bar menuForEvent:mouse(NSEventTypeRightMouseDown,start)];
        NSMenuItem *item=[m itemWithTag:args[1].integerValue];
        if (!item || m.numberOfItems!=10) return NO;
        if (!bar.tabs[i].path.isAbsolutePath) return !item.enabled;
        if (!item.enabled) return NO;
        [m performActionForItemAtIndex:[m indexOfItem:item]];
        return YES;
    }
    if ([op isEqual:@"middle"]) {
        if (args.count>1) {
            if (i>=bar.count) return NO;
            start.x=NSMidX([bar visibleTab:i]);
        }
        CGEventRef event = mouse(NSEventTypeOtherMouseDown,start).CGEvent;
        CGEventSetIntegerValueField(event,kCGMouseEventButtonNumber,2);
        [bar otherMouseDown:[NSEvent eventWithCGEvent:event]];
        return YES;
    }
    [bar mouseMoved:mouse(NSEventTypeMouseMoved,start)];
    if ([op isEqual:@"tooltip"]) return [bar.toolTip isEqual:bar.tabs[bar.selected].path] && bar.toolTip.isAbsolutePath;
    [bar mouseDown:mouse(NSEventTypeLeftMouseDown,start)];
    NSPoint end = start;
    if ([op isEqual:@"drag"]) end.x = NSMidX([bar tabRect:i]);
    if ([op isEqual:@"out"]) end.y = 95;
    if ([op isEqual:@"into"]) {
        for (NSWindow *other in NSApp.orderedWindows) {
            if (other==w || !host_of(other)) continue;
            NSPoint pt = NSMakePoint(NSMidX(other.frame),NSMidY(other.frame));
            end = [bar convertPoint:[w convertPointFromScreen:pt] fromView:nil];
            break;
        }
    }
    if (!NSEqualPoints(start,end)) [bar mouseDragged:mouse(NSEventTypeLeftMouseDragged,end)];
    [bar mouseUp:mouse(NSEventTypeLeftMouseUp,end)];
    return YES;
}

// The document layer isn't an AppKit drawing. Put its own offscreen
// picture above it, below the native controls, for this one test frame.
static BOOL framePicture(NSWindow *window, NSString *path, BOOL page) {
    NSView *content = window.contentView, *frame = content.superview;
    NSImageView *paper = nil;
    if (page) {
        NSImage *image = [[NSImage alloc] initWithContentsOfFile:[path stringByAppendingString:@".page.png"]];
        if (!image) return NO;
        paper = [NSImageView imageViewWithImage:image];
        paper.imageScaling = NSImageScaleAxesIndependently;
        NSView *view=blood_ui_editor_view(host_of(window));
        paper.frame = view.frame;
        paper.wantsLayer = YES;
        paper.layer.cornerRadius = view.layer.cornerRadius;
        paper.layer.masksToBounds = view.layer.masksToBounds;
        [content addSubview:paper positioned:NSWindowAbove relativeTo:view];
    }
    [frame layoutSubtreeIfNeeded];
    NSBitmapImageRep *bitmap = [frame bitmapImageRepForCachingDisplayInRect:frame.bounds];
    [frame cacheDisplayInRect:frame.bounds toBitmapImageRep:bitmap];
    [paper removeFromSuperview];
    return [[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:path atomically:YES];
}
