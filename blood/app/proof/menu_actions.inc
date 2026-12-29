static NSEvent *chord(NSString *key,NSEventModifierFlags mask) {
    return [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:mask
        timestamp:0 windowNumber:0 context:nil characters:key charactersIgnoringModifiers:key isARepeat:NO keyCode:0];
}
static void systemCommand(NSString *group,NSString *title,NSString *key,NSEventModifierFlags mods,SEL action) {
    NSMenu *list=nil;
    for (NSMenuItem *item in recorder.mainMenu.itemArray) if ([item.submenu.title isEqual:group]) list=item.submenu;
    NSMenuItem *item=[list itemWithTitle:title];
    assert(item && item.enabled && [item.keyEquivalent isEqual:key]);
    if (item.action==@selector(about:)) assert(item.target==target);
    else {
        assert(item.action==action);
        if (action==@selector(arrangeInFront:)) assert(item.target==recorder);
        else { assert(!item.target); item.target=recorder; }
    }
    // The only responders here are the app's About target and our recorder.
    list.autoenablesItems=NO;
    recorder.received=nil;
    if (key.length) {
        assert(item.keyEquivalentModifierMask==mods);
        assert([list performKeyEquivalent:chord(key,mods)]);
    } else [list performActionForItemAtIndex:[list indexOfItem:item]];
    assert([recorder.received isEqual:NSStringFromSelector(action)]);
    fprintf(stderr,"received %s\n",recorder.received.UTF8String);
}
static void expectOrder(uint32_t kind,int tag) {
    SmOrder order={};
    uint8_t buf[256];
    assert(sm_take(&order,buf,sizeof buf) && order.kind==kind && order.tag==tag && !orders.count);
}
static void checkPanels(void) {
    panel=[TestPanel new];
    panel.URLs=@[[NSURL fileURLWithPath:@"/Generated/One.md"],[NSURL fileURLWithPath:@"/Generated/Two #%.mdx"]];
    panel.result=NSModalResponseCancel;
    sm_open_panel();
    assert(!orders.count);
    panel.result=NSModalResponseOK;
    sm_open_panel();
    assert(panel.allowsMultipleSelection && orders.count==2);
    for (NSURL *url in panel.URLs) {
        SmItem *item=orders.firstObject;
        assert(item->order.kind==2 && [item->text isEqual:url.path]);
        [orders removeObjectAtIndex:0];
    }
    for (NSString *path in @[@"/Generated/Two #%.mdx",@"/Generated/Chapter",@"/Generated/Sheet.pdf"]) {
        sm_reveal((const uint8_t *)path.UTF8String,strlen(path.UTF8String));
        assert(recorder.selection.count==1 && [recorder.selection.firstObject isFileURL] &&
               [[recorder.selection.firstObject path] isEqual:path]);
    }
}
static void checkCompactTabs(void) {
    TestWindow *win=[[TestWindow alloc] initWithContentRect:NSMakeRect(0,0,420,400) styleMask:0 backing:0 defer:NO];
    NSView *frame=[[NSView alloc] initWithFrame:win.frame];
    [frame addSubview:win.contentView];
    NSView *strip=[[NSView alloc] initWithFrame:NSMakeRect(0,368,420,32)];
    [frame addSubview:strip];
    win.close=[[NSButton alloc] initWithFrame:NSMakeRect(14,8,14,14)];
    win.zoom=[[NSButton alloc] initWithFrame:NSMakeRect(54,8,14,14)];
    [strip addSubview:win.close];
    [strip addSubview:win.zoom];
    tabWindow=win;
    sm_tabs(9876,2,2,0xffffff,0,0);
    NSString *first=@"/Generated/First.md",*second=@"/Generated/Tuesday departures and connections for the north crossing schedule.md";
    sm_tab(9876,1,(const uint8_t *)first.UTF8String,strlen(first.UTF8String),0,NULL,0);
    sm_tab(9876,2,(const uint8_t *)second.UTF8String,strlen(second.UTF8String),1,NULL,0);
    sm_toolbar(9876,0,1,1);
    SmTabs *bar=tabsFor((id)win);
    assert(bar.superview==strip && NSWidth(bar.bounds)>0 && NSWidth(bar.bounds)<340);
    NSRect selected=[bar tabRect:1];
    assert(NSEqualRects(selected,[bar visibleTab:1]));
    for (int reveal=0;reveal<2;reveal++) {
        if (reveal) {
            sm_zen(9876,1);
            assert(bar.hidden && strip.hidden);
            sm_zen(9876,0);
        }
        assert(!bar.hidden && !strip.hidden && NSEqualRects(selected,[bar visibleTab:1]));
        assert(bar.tabs[1].edited && win.documentEdited);
        NSRect slot=[bar actionSlot:1];
        assert(NSContainsRect(selected,slot));
        NSBitmapImageRep *rep=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
            pixelsWide:(NSInteger)NSWidth(bar.bounds)*2 pixelsHigh:56 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES
            isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
        rep.size=bar.bounds.size;
        [NSGraphicsContext saveGraphicsState];
        NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:rep];
        [bar drawRect:bar.bounds];
        [NSGraphicsContext restoreGraphicsState];
        NSString *label=bar.tabs[1].caption;
        assert([label containsString:@"…"] && [label hasSuffix:@"dule.md"]);
        CGFloat room=NSWidth(selected)-(NSWidth(selected)<104 ? 24 : 28);
        assert([label sizeWithAttributes:@{NSFontAttributeName:[NSFont systemFontOfSize:12]}].width<=room);
        NSInteger x=(NSInteger)(2*NSMidX(slot));
        assert([rep colorAtX:x y:28].brightnessComponent<[rep colorAtX:x+10 y:28].brightnessComponent);
    }
    tabWindow=nil;
}

void sm_menu_probe(uint32_t step) {
    @autoreleasepool {
        if (!step) {
            assert(privateFind && !testBoard);
            [NSApplication.sharedApplication setActivationPolicy:NSApplicationActivationPolicyProhibited];
            recorder=[TestDesktop new];
            build_native_menus(nil,@"SimpleMD Blood");
            return;
        }
        assert(recorder && !orders.count);
        if (step>=2) {
            assert(((TestWindow *)(id)preferences.window).shown==1);
            NSSegmentedControl *field=(id)preferences.fields[29];
            assert([field.accessibilityLabel isEqual:@"Tab position"]);
            assert([[field labelForSegment:0] isEqual:@"Top"] && [[field labelForSegment:1] isEqual:@"Sidebar"]);
            if (step==4) {
                assert(field.selectedSegment==0);
                recorder=nil;
                fprintf(stderr,"Detached menus passed\n");
                return;
            }
            assert(field.selectedSegment==(step==2 ? 0 : 1));
            field.selectedSegment=step==2 ? 1 : 0;
            assert([field sendAction:field.action to:field.target]);
            return;
        }
        privateFind=NO;
        NSEventModifierFlags cmd=NSEventModifierFlagCommand;
        NSString *app=@"SimpleMD Blood";
        systemCommand(app,@"About SimpleMD Blood",@"",0,@selector(orderFrontStandardAboutPanelWithOptions:));
        systemCommand(app,@"Hide SimpleMD Blood",@"h",cmd,@selector(hide:));
        systemCommand(app,@"Hide Others",@"h",cmd|NSEventModifierFlagOption,@selector(hideOtherApplications:));
        systemCommand(app,@"Show All",@"",0,@selector(unhideAllApplications:));
        systemCommand(@"View",@"Enter Full Screen",@"f",cmd|NSEventModifierFlagControl,@selector(toggleFullScreen:));
        systemCommand(@"Window",@"Minimize",@"m",cmd,@selector(performMiniaturize:));
        systemCommand(@"Window",@"Zoom",@"",0,@selector(performZoom:));
        systemCommand(@"Window",@"Bring All to Front",@"",0,@selector(arrangeInFront:));
        sm_state(194,1,1);
        assert([find_item(recorder.mainMenu,185).title isEqual:@"Close Tabs Below"]);
        sm_state(194,1,0);
        assert([find_item(recorder.mainMenu,184).title isEqual:@"Close Other Tabs"]);
        assert([find_item(recorder.mainMenu,185).title isEqual:@"Close Tabs to the Right"]);
        checkPanels();
        checkCompactTabs();
        privateFind=YES;
        TestWindow *doc=[TestWindow new];
        recorder.keyWindow=doc;
        for (int mode=0;mode<3;mode++) {
            recorder.modalWindow=mode==1 ? [TestWindow new] : nil;
            doc.attachedSheet=mode==2 ? [TestWindow new] : nil;
            for (int i=0;i<=9;i++) {
                int tag=i ? 107+i : 1;
                NSMenuItem *item=find_item(recorder.mainMenu,tag);
                assert(item && documentShortcut(item.menu,chord(i ? @(i).stringValue : @"o",cmd)));
                if (!mode) expectOrder(1,tag);
                assert(!orders.count);
            }
            assert(g_close_menu_item.target==target && g_close_menu_item.action==@selector(closeTab:));
            [target closeTab:g_close_menu_item];
            if (!mode) expectOrder(1,101);
            assert(!orders.count);
        }
        sm_status_menu(1,0,0,1);
        SmSettingsWindow *prefs=[SmSettingsWindow new];
        recorder.keyWindow=prefs;
        [prefs becomeKeyWindow];
        expectOrder(23,0);
        [target requestDefault:nil];
        expectOrder(23,1);
        for (NSNumber *tag in @[@309,@97,@1,@108,@51,@14]) {
            NSMenuItem *item=find_item(recorder.mainMenu,tag.intValue);
            assert(item && item.target==target && item.action==@selector(pick:));
            [target pick:item];
            if (tag.intValue==309 || tag.intValue==97) expectOrder(1,tag.intValue);
            assert(!orders.count);
        }
        assert(![prefs performKeyEquivalent:chord(@"n",cmd)] && ![prefs performKeyEquivalent:chord(@",",cmd)]);
        assert([prefs performKeyEquivalent:chord(@"1",cmd)] && [prefs performKeyEquivalent:chord(@"o",cmd)]);
        assert(!prefs.closes && [prefs performKeyEquivalent:chord(@"w",cmd)] && prefs.closes==1);
        [target closeTab:g_close_menu_item];
        assert(prefs.closes==2 && !orders.count);
        holdFonts=YES;
        recorder.keyWindow=nil;
        assert([[statusMenu itemAtIndex:0].title isEqual:@"Settings…"]);
        [statusMenu performActionForItemAtIndex:0];
        assert(orders.count==1 && orders.firstObject->order.tag==97);
    }
}
