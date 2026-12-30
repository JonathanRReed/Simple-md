// Menu bar and Dock. Neither menu keeps a pointer into a document.
static NSStatusItem *statusItem;
static NSMenu *statusMenu, *dockMenu;
static NSMenu *dockForApp(id owner, SEL action, NSApplication *app) {
    (void)owner; (void)action; (void)app;
    return dockMenu;
}

static NSMenuItem *appItem(NSMenu *parent, NSString *title, NSInteger tag) {
    NSMenuItem *item=[parent addItemWithTitle:title action:@selector(pick:) keyEquivalent:@""];
    item.target=target;
    item.tag=tag;
    return item;
}

static void statusChoices(NSString *title, NSArray<NSString *> *names, NSInteger field, uint32_t selected) {
    NSMenu *choices=[[NSMenu alloc] initWithTitle:title];
    [statusMenu addItemWithTitle:title action:nil keyEquivalent:@""].submenu=choices;
    for (NSUInteger i=0;i<names.count;i++) {
        NSMenuItem *item=appItem(choices,names[i],field);
        item.action=@selector(selectPreference:);
        item.representedObject=@(i);
        item.state=i==selected ? NSControlStateValueOn : NSControlStateValueOff;
    }
}

static NSDictionary *aboutText(void) {
    return @{NSAboutPanelOptionApplicationName:@"SimpleMD Blood",@"Copyright":@"Jonathan Ray Reed\nMIT License"};
}

static BOOL hideOnClick(BOOL document,BOOL visible,BOOL active) {
    return document && visible && active;
}

@implementation SmTarget (AppMenus)
- (void)selectPreference:(NSMenuItem *)sender {
    add(9,(int32_t)sender.tag,[sender.representedObject unsignedLongLongValue],nil);
}
- (void)showStatus:(NSStatusBarButton *)sender {
    NSEvent *event=NSApp.currentEvent;
    if (event.type==NSEventTypeRightMouseUp || (event.modifierFlags & NSEventModifierFlagControl)) {
        [statusMenu popUpMenuPositioningItem:nil atLocation:NSMakePoint(0,NSHeight(sender.bounds)) inView:sender];
        return;
    }
    NSWindow *w=current();
    if (hideOnClick(host_of(w)!=0,w.visible,NSApp.active)) { [w orderOut:nil]; return; }
    for (NSWindow *candidate in NSApp.orderedWindows) if (host_of(candidate)) { w=candidate; break; }
    if (!host_of(w)) for (NSWindow *candidate in NSApp.windows) if (host_of(candidate)) { w=candidate; break; }
    if (!host_of(w)) { add(1,2,0,nil); return; }
    [NSApp activateIgnoringOtherApps:YES];
    [w makeKeyAndOrderFront:nil];
}
- (void)about:(id)sender {
    (void)sender;
    if (!privateFind) [NSApp orderFrontStandardAboutPanelWithOptions:aboutText()];
}
@end

void sm_status_menu(uint32_t enabled,uint32_t mode,uint32_t theme,uint32_t login) {
    @autoreleasepool {
        if (!enabled) {
            if (statusItem) [NSStatusBar.systemStatusBar removeStatusItem:statusItem];
            statusItem=nil;
            statusMenu=nil;
            return;
        }
        static uint32_t lastMode,lastTheme,lastLogin;
        if (statusMenu && mode==lastMode && theme==lastTheme && login==lastLogin) return;
        lastLogin=login;
        lastMode=mode;
        lastTheme=theme;
        if (!privateFind && !statusItem) {
            statusItem=[NSStatusBar.systemStatusBar statusItemWithLength:NSSquareStatusItemLength];
            NSStatusBarButton *button=statusItem.button;
            button.image=[NSImage imageWithSystemSymbolName:@"doc.text" accessibilityDescription:@"SimpleMD Blood"];
            button.toolTip=@"SimpleMD Blood";
            button.target=target;
            button.action=@selector(showStatus:);
            [button sendActionOn:NSEventMaskLeftMouseUp | NSEventMaskRightMouseUp];
        }
        statusMenu=[NSMenu new];
        statusMenu.autoenablesItems=NO;
        appItem(statusMenu,@"Settings…",97);
        [statusMenu addItem:NSMenuItem.separatorItem];
        appItem(statusMenu,@"New File",3);
        appItem(statusMenu,@"Open…",1);
        [statusMenu addItem:NSMenuItem.separatorItem];
        statusChoices(@"Editing Mode",@[@"Live Preview",@"Side by Side",@"Source"],8,mode);
        statusChoices(@"Appearance",@[@"System",@"Light",@"Dark"],0,theme);
        [statusMenu addItem:NSMenuItem.separatorItem];
        if (login) {
            NSString *title=login>=8 ? @"Launch at Login (Change Failed)" :
                login==3 ? @"Launch at Login (Needs Approval)" : @"Launch at Login";
            NSMenuItem *start=appItem(statusMenu,title,311);
            start.state=login%8==2 ? NSControlStateValueOn : login%8==3 ? NSControlStateValueMixed : NSControlStateValueOff;
        }
        appItem(statusMenu,@"Quit SimpleMD Blood",7);
    }
}

void sm_recent(const uint8_t *paths,size_t n,const uint8_t *labels,size_t count,int32_t clear) {
    @autoreleasepool {
        NSArray<NSString *> *titles=[text_of(labels,count) componentsSeparatedByString:@"\n"];
        if (privateFind && !recent) { recent=[NSMenu new]; recent.autoenablesItems=NO; }
        [recent removeAllItems];
        dockMenu=[NSMenu new];
        appItem(dockMenu,@"New Window",2);
        NSUInteger i=0;
        NSArray<NSString *> *known=[text_of(paths,n) componentsSeparatedByString:@"\n"];
        NSArray<NSString *> *files=desktopServices() ?
            [NSDocumentController.sharedDocumentController.recentDocumentURLs valueForKey:@"path"] : known;
        for (NSString *p in files) {
            if (i>=12) break;
            if (!p.isAbsolutePath) continue;
            NSUInteger at=[known indexOfObject:p];
            NSString *title=at<titles.count ? titles[at] : p.lastPathComponent;
            if (!i) [dockMenu addItem:NSMenuItem.separatorItem];
            for (NSMenu *parent in @[recent,dockMenu]) {
                NSMenuItem *item=appItem(parent,title,0);
                item.representedObject=p;
                item.toolTip=p.stringByDeletingLastPathComponent.stringByAbbreviatingWithTildeInPath;
            }
            i++;
        }
        if (!i) appItem(recent,@"No Recent Files",0).enabled=NO;
        [recent addItem:NSMenuItem.separatorItem];
        appItem(recent,@"Clear Menu",clear).enabled=i>0;
    }
}

void sm_background(uint32_t hidden) {
    if (privateFind) return;
    // With no initial document the shell has not created NSApp yet.
    // Its event pump must still service the menu bar and second launches.
    if (!NSApp) [NSApplication sharedApplication];
    [NSApp setActivationPolicy:hidden ? NSApplicationActivationPolicyAccessory : NSApplicationActivationPolicyRegular];
    // No shell will attach on a background-only launch. A message-port
    // callback must wake nextEventMatchingMask even before the first window.
    if (hidden) atomic_store(&attached,true);
}

void sm_share(uint64_t host,const uint8_t *path,size_t length,float x,float y) {
    @autoreleasepool {
        NSView *view=blood_ui_editor_view(host);
        if (privateFind || !view || !length) return;
        NSURL *url=[NSURL fileURLWithPath:text_of(path,length)];
        NSSharingServicePicker *picker=[[NSSharingServicePicker alloc] initWithItems:@[url]];
        [picker showRelativeToRect:NSMakeRect(x,y,1,1) ofView:view preferredEdge:NSRectEdgeMinY];
    }
}

void sm_announce(uint64_t host,const uint8_t *words,size_t length,uint32_t urgent) {
    @autoreleasepool {
        NSWindow *window=window_of(host);
        if (privateFind || !window.visible || !length) return;
        NSAccessibilityPostNotificationWithUserInfo(window,NSAccessibilityAnnouncementRequestedNotification,
            @{NSAccessibilityAnnouncementKey:text_of(words,length),
              NSAccessibilityPriorityKey:@(urgent ? NSAccessibilityPriorityHigh : NSAccessibilityPriorityLow)});
    }
}

// Inspect the same NSMenu objects without installing a status item or opening a menu.
uint32_t sm_menu_proof(uint32_t which,uint32_t index,const uint8_t *title,size_t length,int32_t tag,uint32_t enabled) {
    @autoreleasepool {
        if (!privateFind || statusItem) return 0;
        if (which==5) {
            NSDictionary *info=aboutText();
            NSString *words=[NSString stringWithFormat:@"%@ %@",info[NSAboutPanelOptionApplicationName],info[@"Copyright"]];
            return [[words stringByReplacingOccurrencesOfString:@"\n" withString:@" "] isEqual:text_of(title,length)];
        }
        if (which==6) {
            BOOL hide=hideOnClick(!!(index&1),!!(index&2),!!(index&4));
            return [text_of(title,length) isEqual:hide ? @"hide" : @"show"];
        }
        if (which==7) {
            if (index>=menu.numberOfItems || enabled!=1) return 0;
            NSMenuItem *row=[menu itemAtIndex:index];
            return row.target==target && row.action==@selector(pick:) && row.enabled &&
                row.tag==tag && [row.title isEqual:text_of(title,length)];
        }
        NSMenu *list=which==0 ? recent : which==1 ? dockMenu : statusMenu;
        if (which==3 || which==4) list=[list itemWithTitle:which==3 ? @"Editing Mode" : @"Appearance"].submenu;
        if (!length) return !list;
        if (index>=list.numberOfItems) return 0;
        NSMenuItem *item=[list itemAtIndex:index];
        if (item.target!=target || item.action!=(which<3 ? @selector(pick:) : @selector(selectPreference:))) return 0;
        if (enabled==2) {
            if (which<2 || which>4 || !item.enabled || item.tag!=tag || ![item.title isEqual:text_of(title,length)]) return 0;
            if (which==2 && ![@[@1,@3,@97,@311] containsObject:@(tag)]) return 0;
            // Detached NSMenu still routes its action through NSApplication.
            if (!NSApp) {
                [NSApplication sharedApplication];
                [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
            }
            [list performActionForItemAtIndex:index];
            return 1;
        }
        if (which<2 && tag==0) {
            NSString *path=item.representedObject;
            if (!path.isAbsolutePath || ![item.toolTip isEqual:path.stringByDeletingLastPathComponent.stringByAbbreviatingWithTildeInPath]) return 0;
        }
        return [item.title isEqual:text_of(title,length)] && item.enabled==(BOOL)enabled &&
            (tag<0 || item.tag==tag) && (which<3 || item.state==NSControlStateValueOn);
    }
}

// Only a reveal or an empty window can be requested. No paths, URLs, text
// or commands pass between processes. Scope it to this bundle and user.
static NSString *windowPortName(void) {
    NSString *bundle=NSBundle.mainBundle.bundleIdentifier;
    if (![bundle isEqual:@"com.jonathanrreed.simplemd-blood"] || getenv("SIMPLEMD_BLOOD_HOME")) return nil;
    return [NSString stringWithFormat:@"%@.%u.windows",bundle,getuid()];
}

static CFDataRef receiveWindow(CFMessagePortRef port,SInt32 message,CFDataRef data,void *context) {
    (void)port; (void)context;
    if ((message==1 || message==2) && (!data || !CFDataGetLength(data))) {
        add(4,message,0,nil);
        return CFDataCreate(NULL,(const UInt8 *)"ok",2);
    }
    return NULL;
}

static void listenForWindows(void) {
    NSString *name=windowPortName();
    if (!name || privateFind) return;
    CFMessagePortRef port=CFMessagePortCreateLocal(NULL,(__bridge CFStringRef)name,receiveWindow,NULL,NULL);
    if (!port) return;
    CFRunLoopSourceRef source=CFMessagePortCreateRunLoopSource(NULL,port,0);
    if (source) {
        CFRunLoopAddSource(CFRunLoopGetMain(),source,kCFRunLoopCommonModes);
        CFRelease(source);
    }
    CFRelease(port);
}

uint32_t sm_window_request(uint32_t action) {
    @autoreleasepool {
        NSString *name=windowPortName();
        if (!name || (action!=1 && action!=2)) return 0;
        CFMessagePortRef port=CFMessagePortCreateRemote(NULL,(__bridge CFStringRef)name);
        if (!port) return 0;
        CFDataRef response=NULL;
        SInt32 status=CFMessagePortSendRequest(port,(SInt32)action,NULL,0.25,0.5,kCFRunLoopDefaultMode,&response);
        BOOL ok=status==kCFMessagePortSuccess && response && CFDataGetLength(response)==2;
        if (response) CFRelease(response);
        CFRelease(port);
        return ok;
    }
}

uint32_t sm_login_launch(void) {
    if (privateFind) return 0;
    NSAppleEventDescriptor *event=NSAppleEventManager.sharedAppleEventManager.currentAppleEvent;
    return event.eventID==kAEOpenApplication && [event paramDescriptorForKeyword:keyAELaunchedAsLogInItem]!=nil;
}
