// Only a normal, packaged launch can reach the system services.
#import <ServiceManagement/ServiceManagement.h>
static BOOL desktopServices(void) {
    return !privateFind && !getenv("SIMPLEMD_BLOOD_HOME") && !getenv("SIMPLEMD_BLOOD_EDIT_ONLY") &&
        [NSBundle.mainBundle.bundleIdentifier isEqual:@"com.jonathanrreed.simplemd-blood"] &&
        [NSBundle.mainBundle.bundleURL.pathExtension isEqual:@"app"];
}

// 0 unavailable, 1 off, 2 on, 3 awaiting approval. Bit 3 reports a failed request.
static uint32_t loginItem(SMAppService *service,uint32_t action) {
    NSError *error=nil;
    BOOL ok=action==2 ? [service registerAndReturnError:&error] :
        action==1 ? [service unregisterAndReturnError:&error] : YES;
    SMAppServiceStatus state=service.status;
    return (!ok ? 8 : 0) | (state==SMAppServiceStatusEnabled ? 2 :
        state==SMAppServiceStatusRequiresApproval ? 3 : state==SMAppServiceStatusNotRegistered ? 1 : 0);
}

uint32_t sm_login_item(uint32_t action) {
    @autoreleasepool { return desktopServices() ? loginItem(SMAppService.mainAppService,action) : 0; }
}

static UTType *markdownType(Class types,NSString *ext) {
    UTType *type=[types typeWithFilenameExtension:ext];
    // Never claim a more general type such as plain text.
    return [@[@"net.daringfireball.markdown",@"public.markdown",@"com.jonathanreed.simplemd.mdx",
        @"com.fluxmarkdown.mdx"] containsObject:type.identifier] ? type : nil;
}

static int handlerFor(NSWorkspace *workspace,UTType *type,NSURL *bundle) {
    NSURL *url=type ? [workspace URLForApplicationToOpenContentType:type] : nil;
    return !url ? 0 : [url.URLByResolvingSymlinksInPath isEqual:bundle.URLByResolvingSymlinksInPath] ? 2 : 1;
}

// One system confirmation per distinct content type. Several suffixes often share one.
static void setNext(NSWorkspace *workspace,NSURL *bundle,NSArray<UTType *> *types,
                    NSDictionary *groups,NSMutableArray *result,uint64_t ticket) {
    UTType *type=types.firstObject;
    if (!type) { add(25,0,ticket,[result componentsJoinedByString:@" "]); return; }
    __weak NSWorkspace *receiver=workspace;
    [workspace setDefaultApplicationAtURL:bundle toOpenContentType:type completionHandler:^(NSError *error) {
        @autoreleasepool {
            BOOL changed=!error && handlerFor(receiver,type,bundle)==2;
            for (NSString *ext in groups[type])
                [result addObject:[ext stringByAppendingString:changed ? @"=ok" : @"=refused"]];
            setNext(receiver,bundle,[types subarrayWithRange:NSMakeRange(1,types.count-1)],groups,result,ticket);
        }
    }];
}

static void association(NSWorkspace *workspace,Class resolver,NSURL *bundle,uint32_t change,uint64_t ticket) {
    if (!change) { add(24,handlerFor(workspace,markdownType(resolver,@"md"),bundle),ticket,nil); return; }
    NSMutableArray *types=[NSMutableArray new], *result=[NSMutableArray new];
    NSMutableDictionary *groups=[NSMutableDictionary new];
    for (NSString *ext in @[@"md",@"markdown",@"mdown",@"mkd",@"mdx"]) {
        UTType *type=markdownType(resolver,ext);
        if (!type) { [result addObject:[ext stringByAppendingString:@"=unregistered"]]; continue; }
        if (!groups[type]) { [types addObject:type]; groups[type]=[NSMutableArray new]; }
        [groups[type] addObject:ext];
    }
    setNext(workspace,bundle,types,groups,result,ticket);
}

void sm_association(uint32_t change,uint64_t ticket) {
    @autoreleasepool {
        if (!desktopServices()) return;
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{
            @autoreleasepool {
                association(NSWorkspace.sharedWorkspace,UTType.class,NSBundle.mainBundle.bundleURL,change,ticket);
            }
        });
    }
}

// The scheme must name a readable regular document. Resolve aliases before
// the Markdown extension check in Blood. Leave opening to the ordinary worker.
void sm_scheme_target(const uint8_t *path,size_t length,uint64_t ticket) {
    @autoreleasepool {
        NSString *input=text_of(path,length);
        static dispatch_queue_t checks;
        static dispatch_once_t once;
        dispatch_once(&once,^{ checks=dispatch_queue_create("SimpleMD.links",DISPATCH_QUEUE_SERIAL); });
        dispatch_async(checks,^{
            @autoreleasepool {
                char resolved[PATH_MAX];
                struct stat st;
                BOOL valid=input.isAbsolutePath && realpath(input.fileSystemRepresentation,resolved) &&
                    !stat(resolved,&st) && S_ISREG(st.st_mode) && !access(resolved,R_OK);
                add(28,0,ticket,valid ? [NSString stringWithUTF8String:resolved] : nil);
            }
        });
    }
}

// Copy regular files only, through fixed names below the supplied home. No cache walk.
uint64_t sm_old_profile(const uint8_t *home,size_t n,uint32_t which,uint8_t *out,size_t cap) {
    @autoreleasepool {
        NSString *root=text_of(home,n);
        if (!root.isAbsolutePath || memchr(home,0,n) || ![root isEqual:NSProcessInfo.processInfo.environment[@"HOME"]]) return 0;
        if (privateFind) {
            if (![root isEqual:NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_EDIT_ONLY"]] ||
                ![root.lastPathComponent isEqual:@"import-proof"]) return 0;
        } else if (!desktopServices()) return 0;
        NSString *suffix=which ? @"Library/Application Support/SimpleMD/settings.json" : @".config/simplemd/config";
        NSString *path=[root stringByAppendingPathComponent:suffix];
        int fd=open(path.fileSystemRepresentation,O_RDONLY|O_NONBLOCK|O_NOFOLLOW_ANY|O_CLOEXEC);
        if (fd<0) return 0;
        struct stat st;
        size_t used=0;
        if (!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size>0 && (uint64_t)st.st_size<cap) {
            while (used<cap) {
                ssize_t count=read(fd,out+used,cap-used);
                if (count==0) break;
                if (count<0) { used=0; break; }
                used+=count;
            }
        }
        close(fd);
        return used<cap ? used : 0;
    }
}

// NSDocumentController has a clear operation but no single-item removal.
// Only rebuild on an explicit removal, preserving the OS order and omissions.
static void changeRecents(NSDocumentController *controller,uint32_t action,NSString *path) {
    if (action==1 && path.isAbsolutePath) {
        [controller noteNewRecentDocumentURL:[NSURL fileURLWithPath:path isDirectory:NO]];
    } else if (action==2 && path.isAbsolutePath) {
        NSArray<NSURL *> *before=[controller.recentDocumentURLs copy];
        if (![[before valueForKey:@"path"] containsObject:path]) return;
        [controller clearRecentDocuments:nil];
        for (NSURL *url in before.reverseObjectEnumerator) {
            if (![url.path isEqual:path]) [controller noteNewRecentDocumentURL:url];
        }
    } else if (action==3) [controller clearRecentDocuments:nil];
}

void sm_change_recents(uint32_t action,const uint8_t *path,size_t n) {
    @autoreleasepool {
        if (desktopServices()) changeRecents(NSDocumentController.sharedDocumentController,action,text_of(path,n));
    }
}

static BOOL usablePosition(NSRect window,NSRect visible) {
    NSRect intersection=NSIntersectionRect(window,visible);
    return NSWidth(intersection)>120 && NSHeight(intersection)>80;
}
