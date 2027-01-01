// While a picker owns the keyboard, text belongs to its filter, even over an editor.
extern void blood_ui_document_picker(uint64_t, bool);
void sm_picker(uint64_t host, uint32_t open) { blood_ui_document_picker(host, open != 0); }

#include <dirent.h>
static dispatch_queue_t folderQueue(void) {
    static dispatch_queue_t queue;
    static dispatch_once_t once;
    dispatch_once(&once, ^{ queue = dispatch_queue_create("SimpleMD.folder", DISPATCH_QUEUE_SERIAL); });
    return queue;
}

// Serialize bookkeeping only. An unreachable volume must not hold the other
// reader, keep a picker waiting forever, or get a second worker on a retry.
typedef void (^FolderReply)(NSArray<NSString *> *,NSString *);
static dispatch_queue_t folderReplies(void) {
    static dispatch_queue_t queue;
    static dispatch_once_t once;
    dispatch_once(&once, ^{ queue=dispatch_queue_create("SimpleMD.siblings",DISPATCH_QUEUE_SERIAL); });
    return queue;
}

static NSArray *readFolder(NSString *folder, BOOL noFollow, NSString **failure) {
    int fd=open(folder.fileSystemRepresentation,O_RDONLY|O_DIRECTORY|O_CLOEXEC|(noFollow ? O_NOFOLLOW : 0));
    if (fd<0) {
        if (errno!=ENOENT && errno!=ENOTDIR) *failure=@"Could not read this folder.";
        return @[];
    }
    DIR *dir=fdopendir(fd);
    if (!dir) { close(fd); *failure=@"Could not read this folder."; return @[]; }
    NSMutableArray *names=[NSMutableArray array];
    unsigned count=0;
    for (;;) {
        errno=0;
        struct dirent *entry=readdir(dir);
        if (!entry) {
            if (errno) *failure=@"Could not read this folder.";
            break;
        }
        if (!strcmp(entry->d_name,".") || !strcmp(entry->d_name,"..")) continue;
        if (++count>20000) { *failure=@"This folder has more than 20,000 entries."; break; }
        if (entry->d_name[0]=='.') continue;
        NSString *name=[NSString stringWithUTF8String:entry->d_name];
        if (!name) continue;
        NSString *ext=name.pathExtension.lowercaseString;
        if (entry->d_type==DT_DIR) {
            if (![ext isEqual:@"app"] && ![name isEqual:@"node_modules"])
                [names addObject:[name stringByAppendingString:@"/"]];
        } else if ((entry->d_type==DT_REG || entry->d_type==DT_LNK) &&
                   [@[@"md",@"mdx",@"markdown",@"mdown",@"mkd"] containsObject:ext]) {
            [names addObject:name];
        }
    }
    closedir(dir);
    if (*failure) return @[];
    [names sortUsingSelector:@selector(localizedStandardCompare:)];
    return names;
}

static NSMutableDictionary *pendingFolders;
static NSMutableDictionary<NSString *, NSNumber *> *folderGen;
static NSUInteger inFlightScans;

static void invalidateFolder(NSString *folder) {
    if (!folder.length) return;
    dispatch_async(folderReplies(),^{
        if (!folderGen) folderGen=[NSMutableDictionary new];
        NSUInteger next=[folderGen[folder] unsignedIntegerValue]+1;
        folderGen[folder]=@(next);
        for (NSNumber *flag in @[@NO,@YES]) {
            NSArray *key=@[folder,flag];
            NSMutableDictionary *entry=pendingFolders[key];
            if (entry) entry[@"stale"]=@YES;
        }
    });
}

static void startFolderScan(NSString *folder,BOOL noFollow,NSMutableDictionary *entry,NSArray *key) {
    NSUInteger gen=[folderGen[folder] unsignedIntegerValue];
    inFlightScans++;
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{
        @autoreleasepool {
            NSString *failure=nil;
            NSArray *names=readFolder(folder,noFollow,&failure);
            dispatch_async(folderReplies(),^{
                inFlightScans--;
                NSMutableArray *listeners=entry[@"listeners"];
                if (!listeners.count) {
                    if (pendingFolders[key]==entry) [pendingFolders removeObjectForKey:key];
                    return;
                }
                if ([entry[@"stale"] boolValue] || [folderGen[folder] unsignedIntegerValue]!=gen) {
                    entry[@"stale"]=@NO;
                    pendingFolders[key]=entry;
                    startFolderScan(folder,noFollow,entry,key);
                    return;
                }
                if (pendingFolders[key]==entry) [pendingFolders removeObjectForKey:key];
                NSArray *sendList=[listeners copy];
                [listeners removeAllObjects];
                for (FolderReply send in sendList) send(names,failure);
            });
        }
    });
}

static void listFolder(NSString *folder,BOOL noFollow,FolderReply reply) {
    dispatch_async(folderReplies(),^{
        if (!pendingFolders) pendingFolders=[NSMutableDictionary new];
        if (!folderGen) folderGen=[NSMutableDictionary new];
        NSArray *key=@[folder,@(noFollow)];
        NSMutableDictionary *existing=pendingFolders[key];
        if (existing) {
            NSMutableArray *listeners=existing[@"listeners"];
            if (listeners.count) [listeners addObject:reply];
            else reply(@[],@"This folder took too long to open.");
            return;
        }
        if (inFlightScans>=2 || pendingFolders.count>=2) { reply(@[],@"Two folders are still loading."); return; }
        NSMutableArray *listeners=[NSMutableArray arrayWithObject:reply];
        NSMutableDictionary *entry=[NSMutableDictionary dictionaryWithDictionary:@{@"listeners":listeners,@"stale":@NO}];
        pendingFolders[key]=entry;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,2*NSEC_PER_SEC),folderReplies(),^{
            if (!listeners.count) return;
            for (FolderReply send in listeners) send(@[],@"This folder took too long to open.");
            [listeners removeAllObjects];
        });
        startFolderScan(folder,noFollow,entry,key);
    });
}

void sm_siblings(uint64_t host, int32_t turn, int32_t direction, const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSString *file=text_of(path,n);
        BOOL direct=direction==2 || direction==3;
        NSString *folder=direct ? file : file.stringByDeletingLastPathComponent;
        NSString *currentName=direct ? @"" : file.lastPathComponent;
        listFolder(folder,direction==3,^(NSArray *names,NSString *failure){
            if (failure) { add(15,turn,host,failure); return; }
            if (direction!=0 && direction!=3) {
                names=[names filteredArrayUsingPredicate:[NSPredicate predicateWithBlock:^BOOL(NSString *name,NSDictionary *values){
                    (void)values;
                    return ![name hasSuffix:@"/"];
                }]];
            }
            NSUInteger count = names.count;
            NSUInteger index = [names indexOfObject:currentName];
            BOOL listed = index != NSNotFound;
            if (!listed) {
                index = 0;
                while (index < count && [names[index] localizedStandardCompare:currentName] == NSOrderedAscending) index++;
            }
            if (direction == 1 || direction == -1) {
                if (count>300 && ((direction<0 && index==0) || (direction>0 && index+listed>=count))) {
                    add(15,turn,host,@"That’s the end of this list.");
                    return;
                }
                NSString *next = nil;
                if (count > (NSUInteger)listed) {
                    NSUInteger i = direction < 0 ? index + count - 1 : index + listed;
                    next = [folder stringByAppendingPathComponent:names[i % count]];
                }
                add(13, turn, host, next);
                return;
            }
            NSUInteger start = count > 300 && index > 150 ? MIN(index-150,count-300) : 0;
            for (NSUInteger i=start; i<MIN(count,start+300); i++) {
                NSString *path=[folder stringByAppendingPathComponent:names[i]];
                // AppKit normalizes away the trailing directory separator.
                if ([names[i] hasSuffix:@"/"] && ![path hasSuffix:@"/"]) path=[path stringByAppendingString:@"/"];
                add(6,turn,host,path);
            }
            add(direction==0 && count>300 ? 19 : 6, turn, host, nil);
        });
    }
}

// A bounded fallback for folders without an index. Read directory entries
// only. Never follow a link or enter a package, hidden folder or dependency.
static void collectNotes(int fd, NSString *folder, unsigned depth, unsigned *left,
                         NSMutableArray<NSString *> *paths, NSProgress *scan) {
    if (fd < 0) return;
    DIR *dir = fdopendir(fd);
    if (!dir) { close(fd); return; }
    struct dirent *entry;
    while (*left && !scan.cancelled && (entry = readdir(dir))) {
        --*left;
        if (entry->d_name[0] == '.') continue;
        NSString *name = [NSString stringWithUTF8String:entry->d_name];
        if (!name || [name containsString:@"\n"] || [name containsString:@"\r"]) continue;
        NSString *ext = name.pathExtension.lowercaseString;
        NSString *path = [folder stringByAppendingPathComponent:name];
        if (entry->d_type == DT_REG && [@[@"md",@"mdx",@"markdown",@"mdown",@"mkd"] containsObject:ext]) {
            [paths addObject:path];
        } else if (entry->d_type == DT_DIR && depth < 6 && ![name isEqual:@"node_modules"] && ![ext isEqual:@"app"]) {
            int child = openat(fd,entry->d_name,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
            collectNotes(child,path,depth+1,left,paths,scan);
        }
    }
    closedir(dir);
}

// Check both the requested directory and the descriptor's physical path.
// A document at the home boundary never grants a search of that tree.
static BOOL nearbyRoot(NSString *path, NSString *home) {
    if (!path.isAbsolutePath || path.length < 2 || !home.isAbsolutePath) return NO;
    NSString *folder = [path.decomposedStringWithCanonicalMapping.lowercaseString stringByAppendingString:@"/"];
    // Foundation follows no link in a path whose end is missing. Then the nearest folder that exists leads there.
    NSString *known = home;
    while (known.length > 1 && access(known.fileSystemRepresentation,F_OK)) known = known.stringByDeletingLastPathComponent;
    NSString *led = [known.stringByResolvingSymlinksInPath stringByAppendingPathComponent:[home substringFromIndex:known.length]];
    NSString *base = [led.decomposedStringWithCanonicalMapping.lowercaseString stringByAppendingString:@"/"];
    return ![base hasPrefix:folder] && ![folder hasPrefix:[base stringByAppendingString:@"library/"]];
}

#include "index.inc"
uint64_t sm_project(const uint8_t *, size_t, uint8_t *, size_t);

static NSMutableDictionary<NSNumber *,NSProgress *> *searches, *historyChecks;
static void checkHistory(uint64_t host,int32_t turn,NSString *names) {
    static NSOperationQueue *queue;
    NSProgress *check=[NSProgress discreteProgressWithTotalUnitCount:1];
    @synchronized (NSProgress.class) {
        if (!queue) {
            queue=[NSOperationQueue new];
            queue.maxConcurrentOperationCount=4;
            queue.qualityOfService=NSQualityOfServiceUtility;
            historyChecks=[NSMutableDictionary new];
        }
        [historyChecks[@(host)] cancel];
        historyChecks[@(host)]=check;
    }
    for (NSString *path in [names componentsSeparatedByString:@"\n"]) {
        if (!path.length) continue;
        [queue addOperationWithBlock:^{
            if (check.cancelled) return;
            struct stat st;
            // Never open a note to test existence. A missing parent could
            // be a disconnected volume. Only hide a confirmed missing leaf.
            if (!lstat(path.fileSystemRepresentation,&st)) return;
            BOOL gone=errno==ENOENT && !stat(path.stringByDeletingLastPathComponent.fileSystemRepresentation,&st)
                && S_ISDIR(st.st_mode);
            if (!check.cancelled) add(7,turn,host,[(gone ? @"-" : @"?") stringByAppendingString:path]);
        }];
    }
}

void sm_cancel_nearby(uint64_t host) {
    @synchronized (NSProgress.class) {
        [historyChecks[@(host)] cancel];
        [historyChecks removeObjectForKey:@(host)];
        [searches[@(host)] cancel];
        [searches removeObjectForKey:@(host)];
    }
}

static void publishNotes(uint64_t host,int32_t turn,NSArray *paths) {
    NSMutableString *batch = [NSMutableString string];
    for (NSString *name in paths) {
        if (batch.length && [batch lengthOfBytesUsingEncoding:NSUTF8StringEncoding]+
            [name lengthOfBytesUsingEncoding:NSUTF8StringEncoding]+1 > 8192) {
            add(7,turn,host,[batch copy]);
            [batch setString:@""];
        }
        [batch appendFormat:@"%@\n",name];
    }
    if (batch.length) add(7,turn,host,[batch copy]);
}

void sm_nearby(uint64_t host, int32_t turn, uint32_t everywhere, const uint8_t *path, size_t n) {
    @autoreleasepool {
        if (everywhere==2 && turn<0) {
            checkHistory(host,turn,text_of(path,n));
            return;
        }
        NSProgress *scan=[NSProgress discreteProgressWithTotalUnitCount:1];
        @synchronized (NSProgress.class) {
            if (!searches) searches=[NSMutableDictionary new];
            [searches[@(host)] cancel];
            searches[@(host)]=scan;
        }
        NSArray *folders = [text_of(path,n) componentsSeparatedByString:@"\n"];
        dispatch_async(folderQueue(), ^{
            @autoreleasepool {
                unsigned left = 20000;
                NSMutableArray *paths = [NSMutableArray array];
                NSString *home = NSHomeDirectory();
                NSMutableSet *indexed = [NSMutableSet set];
                for (NSString *base in folders) {
                    if (scan.cancelled || !left || indexed.count >= 32) break;
                    if (!nearbyRoot(base.stringByStandardizingPath,home)) continue;
                    uint8_t project[PATH_MAX+1];
                    size_t size = sm_project((const uint8_t *)base.UTF8String,strlen(base.UTF8String),project,sizeof project);
                    NSString *folder = size ? text_of(project+1,size-1) : base;
                    if ([indexed containsObject:folder]) continue;
                    [indexed addObject:folder];
                    int fd = open(folder.fileSystemRepresentation,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
                    char physical[PATH_MAX];
                    if (fd >= 0) {
                        if (!fcntl(fd,F_GETPATH,physical) && nearbyRoot([NSString stringWithUTF8String:physical],home)) {
                            if (size) add(17,turn,host,folder);
                            if (gitNotes(fd,folder,&left,paths,scan)) close(fd);
                            else collectNotes(fd,folder,0,&left,paths,scan);
                        } else close(fd);
                    }
                }
                if (scan.cancelled) return;
                [paths sortUsingSelector:@selector(localizedStandardCompare:)];
                publishNotes(host,turn,paths);
                if (everywhere && paths.count<20000) {
                    add(18,turn,host,nil);
                    NSArray *more=spotlightNotes(scan,20000-(unsigned)paths.count);
                    if (!scan.cancelled) publishNotes(host,turn,more);
                }
                @synchronized (NSProgress.class) {
                    if (searches[@(host)]!=scan) return;
                    [searches removeObjectForKey:@(host)];
                }
                add(7,turn,host,nil);
            }
        });
    }
}
