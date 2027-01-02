// Only the modal export panel owns a drag source. The document cannot change
// while it is open. The receiver gets a copy of a fully closed file.
@interface SmExportFile : NSTextField <NSDraggingSource>
@property NSURL *file;
@property BOOL copied;
@end
@implementation SmExportFile
- (NSDragOperation)draggingSession:(NSDraggingSession *)session sourceOperationMaskForDraggingContext:(NSDraggingContext)context {
    return NSDragOperationCopy;
}
- (void)mouseDown:(NSEvent *)event {
    NSEvent *next = [self.window nextEventMatchingMask:NSEventMaskLeftMouseDragged|NSEventMaskLeftMouseUp];
    if (next.type==NSEventTypeLeftMouseDragged) [self mouseDragged:next];
}
- (void)mouseDragged:(NSEvent *)event {
    if (!self.file || ![NSFileManager.defaultManager fileExistsAtPath:self.file.path]) return;
    NSDraggingItem *item = [[NSDraggingItem alloc] initWithPasteboardWriter:self.file];
    NSImage *icon = [NSWorkspace.sharedWorkspace iconForFile:self.file.path];
    [item setDraggingFrame:NSMakeRect(0,0,32,32) contents:icon];
    [self beginDraggingSessionWithItems:@[item] event:event source:self];
}
- (void)draggingSession:(NSDraggingSession *)session endedAtPoint:(NSPoint)point operation:(NSDragOperation)op {
    if (op == NSDragOperationCopy) {
        self.copied = YES;
        [(NSSavePanel *)self.window cancel:nil];
    }
}
@end

static NSString *exportName(NSString *title, BOOL html) {
    NSCharacterSet *unsafe = [NSCharacterSet characterSetWithCharactersInString:@"\\/:*?\"<>|"];
    NSMutableString *stem = [NSMutableString new];
    for (NSUInteger i=0;i<title.length && stem.length<120;i++) {
        unichar c = [title characterAtIndex:i];
        if (CFStringIsSurrogateHighCharacter(c) && stem.length==119) break;
        [stem appendFormat:@"%C", (unichar)(c<32 || [unsafe characterIsMember:c] ? '_' : c)];
    }
    NSString *name = [stem stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    while ([name hasSuffix:@"."] || [name hasSuffix:@" "]) name = [name substringToIndex:name.length-1];
    return [(name.length ? name : @"Untitled") stringByAppendingPathExtension:html ? @"html" : @"pdf"];
}

uint64_t sm_stage_export(const uint8_t *,size_t,uint8_t *,size_t);
void sm_drop_export(const uint8_t *,size_t);
static void discardDrag(NSString *file) {
    NSData *path = [file dataUsingEncoding:NSUTF8StringEncoding];
    sm_drop_export(path.bytes,path.length);
}

uint64_t sm_prepare_drag(const uint8_t *title,size_t n,uint32_t html,uint8_t *out,size_t cap) {
    @autoreleasepool {
        NSString *folder = privateFind ? NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_EDIT_ONLY"] : NSTemporaryDirectory();
        NSData *tmp = [folder dataUsingEncoding:NSUTF8StringEncoding];
        size_t len = sm_stage_export(tmp.bytes,tmp.length,out,cap);
        if (!len) return 0;
        NSString *dir = text_of(out,len).stringByDeletingLastPathComponent;
        NSString *name = exportName(text_of(title,n),html);
        NSData *path = [[dir stringByAppendingPathComponent:name] dataUsingEncoding:NSUTF8StringEncoding];
        if (!path.length || path.length > cap) { sm_drop_export(out,len); return 0; }
        memcpy(out,path.bytes,path.length);
        return path.length;
    }
}

// Retain only copies that left the panel. Cancelled and saved jobs need no lease.
static NSMutableDictionary<NSString *, NSNumber *> *expiry;
static void expireCopies(NSTimeInterval now) {
    for (NSString *path in expiry.allKeys) {
        if (expiry[path].doubleValue > now) continue;
        discardDrag(path);
        [expiry removeObjectForKey:path];
    }
}

static void finishPanel(NSString *file, BOOL copied) {
    if (!copied) { discardDrag(file); return; }
    if (!expiry) expiry = [NSMutableDictionary new];
    expiry[file] = @(NSProcessInfo.processInfo.systemUptime + 600);
    if (!testBoard) dispatch_after(dispatch_time(DISPATCH_TIME_NOW,600*NSEC_PER_SEC),dispatch_get_main_queue(),^{
        expireCopies(NSProcessInfo.processInfo.systemUptime);
    });
}

static BOOL checkLease(void) {
    NSString *file = expiry.allKeys.lastObject;
    if (!file) return NO;
    NSTimeInterval now = NSProcessInfo.processInfo.systemUptime;
    expireCopies(now+599);
    if (![NSFileManager.defaultManager fileExistsAtPath:file]) return NO;
    expireCopies(now+600);
    return ![NSFileManager.defaultManager fileExistsAtPath:file];
}

static NSTimeInterval startedOutput, imageTime, printDeadline;
static NSPanel *progress;
static BOOL printing, shown;

// Headless drives can replace the panels and clock without opening a window.
uint32_t sm_output_proof(void) {
    return privateFind && !testBoard && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") &&
        getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
}

static NSTimeInterval outputNow(void) {
    if (sm_output_proof()) {
        const char *clock = getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
        if (clock && startedOutput && *clock>='0' && *clock<='9')
            return startedOutput + strtod(clock,NULL)/1000.;
    }
    return NSProcessInfo.processInfo.systemUptime;
}

uint32_t sm_progress(uint32_t action) {
    if (action==1 || action==2) {
        startedOutput = 0;
        startedOutput = outputNow();
        printing = action==2;
        printDeadline = startedOutput + 15;
        imageTime = 0;
        shown = NO;
        return 0;
    }
    if (!startedOutput) return 0;
    NSTimeInterval now = outputNow();
    BOOL waiting = action==4;
    BOOL picturesLate = imageTime>=2 || (waiting && now>=startedOutput+2);
    BOOL late = now>=printDeadline;
    if (action==3 || late || picturesLate) {
        [progress orderOut:nil];
        progress = nil;
        if (action==3) startedOutput = 0;
        return picturesLate ? 2 : late;
    }
    if (now>=startedOutput+.3 && !shown) {
        shown = YES;
        NSString *message = printing ? @"Preparing to print…" : @"Preparing export…";
        if (privateFind) fprintf(stderr,"progress: %s\n",message.UTF8String);
        else {
            progress = [[NSPanel alloc] initWithContentRect:NSMakeRect(0,0,260,50)
                styleMask:NSWindowStyleMaskNonactivatingPanel backing:NSBackingStoreBuffered defer:NO];
            progress.releasedWhenClosed = NO;
            NSTextField *label = [NSTextField labelWithString:message];
            label.frame = NSMakeRect(20,14,220,22);
            [progress.contentView addSubview:label];
            [progress center];
            [progress orderFront:nil];
            [progress display];
        }
    }
    if (waiting) [NSThread sleepForTimeInterval:.01];
    return 0;
}

uint32_t sm_retry_export(const uint8_t *reason, size_t n) {
    @autoreleasepool {
        NSAlert *alert = [NSAlert new];
        alert.messageText = text_of(reason,n);
        [alert addButtonWithTitle:@"Try Again"].keyEquivalent = @"\r";
        [alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\033";
        if (sm_output_proof()) {
            static unsigned retries;
            fprintf(stderr,"export error: %s\n",alert.messageText.UTF8String);
            for (NSButton *button in alert.buttons)
                fprintf(stderr,"export key: %s %u\n",button.title.UTF8String,[button.keyEquivalent characterAtIndex:0]);
            return !strcmp(getenv("SIMPLEMD_BLOOD_OUTPUT_TEST"),"retry") && retries++==0;
        }
        if (testBoard) {
            fprintf(stderr,"export error: %s / %s / %s\n",alert.messageText.UTF8String,
                alert.buttons.firstObject.title.UTF8String,alert.buttons.lastObject.title.UTF8String);
            return 0;
        }
        return showSheet(alert,current(),nil)==NSAlertFirstButtonReturn;
    }
}

uint64_t sm_export_panel(const uint8_t *root,size_t n,const uint8_t *prepared,size_t m,uint8_t *out,size_t cap) {
    @autoreleasepool {
        NSString *file = text_of(prepared,m);
        NSString *name = file.lastPathComponent;
        NSURL *url = [NSURL fileURLWithPath:file];
        NSString *folder = n ? text_of(root,n) : [NSHomeDirectory() stringByAppendingPathComponent:@"Documents"];
        UTType *type = [name.pathExtension isEqual:@"html"] ? UTTypeHTML : UTTypePDF;
        if (sm_output_proof()) {
            NSString *rootPath = NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_EDIT_ONLY"];
            static unsigned calls;
            NSString *leaf = [NSString stringWithFormat:@"result%u.%@",++calls,name.pathExtension];
            NSData *path = [[rootPath stringByAppendingPathComponent:leaf] dataUsingEncoding:NSUTF8StringEncoding];
            fprintf(stderr,"prepared: %s in %s filter %s\n",file.UTF8String,folder.UTF8String,type.identifier.UTF8String);
            finishPanel(file,YES);
            if (path.length>cap) return 0;
            memcpy(out,path.bytes,path.length);
            return path.length;
        }
        if (testBoard) {
            [testBoard clearContents];
            if (![testBoard writeObjects:@[url]]) return 0;
            NSURL *read = [NSURL URLFromPasteboard:testBoard];
            fprintf(stderr,"prepared: %s in %s\n",read.path.UTF8String,folder.UTF8String);
            finishPanel(file,YES);
            return savePanel(root,n,name,out,cap) % cap;
        }
        NSSavePanel *panel = NSSavePanel.savePanel;
        panel.directoryURL = [NSURL fileURLWithPath:folder isDirectory:YES];
        panel.allowedContentTypes = @[type];
        panel.nameFieldStringValue = name;
        SmExportFile *drag = [[SmExportFile alloc] initWithFrame:NSMakeRect(0,0,360,28)];
        drag.editable = drag.selectable = drag.bordered = drag.drawsBackground = NO;
        drag.alignment = NSTextAlignmentCenter;
        drag.lineBreakMode = NSLineBreakByTruncatingMiddle;
        drag.stringValue = [@"Drag a copy of " stringByAppendingString:name];
        drag.file = url;
        panel.accessoryView = drag;
        NSModalResponse result = keepKeys(^{ return [panel runModal]; });
        drag.file = nil;
        finishPanel(file,drag.copied);
        if (result != NSModalResponseOK) return 0;
        NSData *path = [panel.URL.path dataUsingEncoding:NSUTF8StringEncoding];
        if (!path.length || path.length > cap) return 0;
        memcpy(out,path.bytes,path.length);
        return path.length;
    }
}
