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
