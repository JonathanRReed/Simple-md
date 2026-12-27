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

void sm_siblings(uint64_t host, int32_t turn, int32_t direction, const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSString *file = text_of(path, n);
        NSString *folder = (direction == 2 || direction == 3) ? file : file.stringByDeletingLastPathComponent;
        NSString *currentName = (direction == 2 || direction == 3) ? @"" : file.lastPathComponent;
        dispatch_async(folderQueue(), ^{
            @autoreleasepool {
                int fd = open(folder.fileSystemRepresentation,O_RDONLY|O_DIRECTORY|O_CLOEXEC|(direction==3 ? O_NOFOLLOW : 0));
                DIR *dir = fd<0 ? NULL : fdopendir(fd);
                if (!dir && fd>=0) close(fd);
                NSMutableArray<NSString *> *names = [NSMutableArray array];
                if (dir) {
                    struct dirent *entry;
                    unsigned count = 0;
                    while ((entry = readdir(dir))) {
                        if (++count > 20002) { [names removeAllObjects]; break; }
                        if (entry->d_name[0] == '.') continue;
                        if ((direction==0 || direction==3) && entry->d_type==DT_DIR) {
                            NSString *name = [NSString stringWithUTF8String:entry->d_name];
                            if (name && ![name.pathExtension.lowercaseString isEqual:@"app"] && ![name isEqual:@"node_modules"])
                                [names addObject:[name stringByAppendingString:@"/"]];
                            continue;
                        }
                        if (entry->d_type != DT_REG && entry->d_type != DT_LNK) continue;
                        NSString *name = [NSString stringWithUTF8String:entry->d_name];
                        if (name && [@[@"md",@"mdx",@"markdown",@"mdown",@"mkd"] containsObject:name.pathExtension.lowercaseString])
                            [names addObject:name];
                    }
                    closedir(dir);
                }
                [names sortUsingSelector:@selector(localizedStandardCompare:)];
                NSUInteger count = names.count;
                NSUInteger index = [names indexOfObject:currentName];
                BOOL listed = index != NSNotFound;
                if (!listed) {
                    index = 0;
                    while (index < count && [names[index] localizedStandardCompare:currentName] == NSOrderedAscending) index++;
                }
                if (direction == 1 || direction == -1) {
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
                add(6, turn, host, nil);
            }
        });
    }
}

// A bounded fallback for folders without an index. Read directory entries
// only. Never follow a link or enter a package, hidden folder or dependency.
static void collectNotes(int fd, NSString *folder, unsigned depth, unsigned *left,
                         NSMutableArray<NSString *> *paths) {
    if (fd < 0) return;
    DIR *dir = fdopendir(fd);
    if (!dir) { close(fd); return; }
    struct dirent *entry;
    while (*left && (entry = readdir(dir))) {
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
            collectNotes(child,path,depth+1,left,paths);
        }
    }
    closedir(dir);
}

// Check both the requested directory and the descriptor's physical path.
// A document at the home boundary never grants a search of that tree.
static BOOL nearbyRoot(NSString *path, NSString *home) {
    if (!path.isAbsolutePath || path.length < 2 || !home.isAbsolutePath) return NO;
    NSString *folder = [path.lowercaseString stringByAppendingString:@"/"];
    NSString *base = [home.lowercaseString stringByAppendingString:@"/"];
    return ![base hasPrefix:folder] && ![folder hasPrefix:[base stringByAppendingString:@"library/"]];
}

uint64_t sm_project(const uint8_t *, size_t, uint8_t *, size_t);

void sm_nearby(uint64_t host, int32_t turn, const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSArray *folders = [text_of(path,n) componentsSeparatedByString:@"\n"];
        dispatch_async(folderQueue(), ^{
            @autoreleasepool {
                unsigned left = 20000;
                NSMutableArray *paths = [NSMutableArray array];
                NSString *home = NSHomeDirectory();
                NSMutableSet *indexed = [NSMutableSet set];
                for (NSString *base in folders) {
                    if (!left || indexed.count >= 32) break;
                    if (!nearbyRoot(base.stringByStandardizingPath,home)) continue;
                    uint8_t project[PATH_MAX+1];
                    size_t size = sm_project((const uint8_t *)base.UTF8String,strlen(base.UTF8String),project,sizeof project);
                    NSString *folder = size ? text_of(project+1,size-1) : base;
                    if ([indexed containsObject:folder]) continue;
                    [indexed addObject:folder];
                    int fd = open(folder.fileSystemRepresentation,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
                    char physical[PATH_MAX];
                    if (fd >= 0) {
                        if (!fcntl(fd,F_GETPATH,physical) && nearbyRoot([NSString stringWithUTF8String:physical],home))
                            collectNotes(fd,folder,0,&left,paths);
                        else close(fd);
                    }
                }
                [paths sortUsingSelector:@selector(localizedStandardCompare:)];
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
                add(7,turn,host,nil);
            }
        });
    }
}
