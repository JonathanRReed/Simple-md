// While a picker owns the keyboard, text belongs to its filter, even over an editor.
extern void blood_ui_document_picker(uint64_t, bool);
void sm_picker(uint64_t host, uint32_t open) { blood_ui_document_picker(host, open != 0); }

#include <dirent.h>
void sm_siblings(uint64_t host, int32_t turn, const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSString *folder = text_of(path, n);
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
            @autoreleasepool {
                DIR *dir = opendir(folder.fileSystemRepresentation);
                NSMutableArray<NSString *> *names = [NSMutableArray array];
                if (dir) {
                    struct dirent *entry;
                    unsigned count = 0;
                    while ((entry = readdir(dir))) {
                        if (++count > 20002) { [names removeAllObjects]; break; }
                        if (entry->d_name[0] == '.' || (entry->d_type != DT_REG && entry->d_type != DT_LNK)) continue;
                        NSString *name = [NSString stringWithUTF8String:entry->d_name];
                        if (name && [@[@"md",@"mdx",@"markdown",@"mdown",@"mkd"] containsObject:name.pathExtension.lowercaseString])
                            [names addObject:name];
                    }
                    closedir(dir);
                }
                [names sortUsingSelector:@selector(localizedStandardCompare:)];
                NSUInteger sent = 0;
                for (NSString *name in names) {
                    add(6, turn, host, [folder stringByAppendingPathComponent:name]);
                    if (++sent == 300) break;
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

void sm_nearby(uint64_t host, int32_t turn, const uint8_t *path, size_t n) {
    @autoreleasepool {
        NSString *folder = text_of(path,n);
        dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0), ^{
            @autoreleasepool {
                unsigned left = 20000;
                NSMutableArray *paths = [NSMutableArray array];
                if (folder.length > 1 && ![folder isEqual:NSHomeDirectory()]) {
                    int fd = open(folder.fileSystemRepresentation,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
                    collectNotes(fd,folder,0,&left,paths);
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
