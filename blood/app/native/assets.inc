// File picker, private test board and exclusive creation under a pinned directory.
static NSArray<NSString *> *insertTypes(void) {
    return @[@"png",@"jpg",@"jpeg",@"gif",@"webp",@"svg",@"avif"];
}

uint32_t sm_insert_filter(const uint8_t *types,size_t count) {
    return privateFind && [[insertTypes() componentsJoinedByString:@" "] isEqual:text_of(types,count)];
}

// Also accept a HEIC or TIFF handed over directly by a Mac service.
static NSArray<NSString *> *assetTypes(void) {
    return [insertTypes() arrayByAddingObjectsFromArray:@[@"heic",@"tiff"]];
}

uint32_t sm_test_image(const uint8_t *path,size_t n,uint32_t panel) {
    @autoreleasepool {
        const char *root=getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
        if (!privateFind || !root || !sm_allowed((const uint8_t *)root,strlen(root),path,n)) return 0;
        NSString *file=text_of(path,n);
        if (panel) { panelPath=file; return 1; }
        if (!testBoard) testBoard=[NSPasteboard pasteboardWithUniqueName];
        NSData *data=[NSData dataWithContentsOfFile:file];
        [testBoard clearContents];
        return data && [testBoard setData:data forType:NSPasteboardTypePNG];
    }
}

uint64_t sm_board_image(uint8_t *out,size_t cap) {
    @autoreleasepool {
        NSPasteboard *board=privateFind ? testBoard : NSPasteboard.generalPasteboard;
        if (!board || [board availableTypeFromArray:@[NSPasteboardTypeString,NSPasteboardTypeHTML]]) return 0;
        NSData *data=[board dataForType:NSPasteboardTypePNG];
        if (!cap) return data.length;
        if (!data.length || data.length!=cap) return 0;
        memcpy(out,data.bytes,cap);
        return cap;
    }
}

// A note cannot choose a path. Only the profile supplies subdirectories.
// Refuse a symlink at any step, even if the directory is swapped mid-import.
uint32_t sm_asset(const uint8_t *root,size_t n,const uint8_t *relative,size_t len,const uint8_t *bytes,size_t size) {
    @autoreleasepool {
        if (!size || size>25u*1024*1024 || memchr(relative,0,len) || memchr(root,0,n)) return 0;
        NSString *folder=text_of(root,n);
        NSArray *parts=[text_of(relative,len) componentsSeparatedByString:@"/"];
        if (!folder.isAbsolutePath || parts.count<2) return 0;
        for (NSString *part in parts) if (!part.length || [part isEqual:@"."] || [part isEqual:@".."]) return 0;
        int dir=open(folder.fileSystemRepresentation,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW_ANY);
        if (dir<0) return 0;
        for (NSUInteger i=0;i+1<parts.count;i++) {
            const char *name=[parts[i] fileSystemRepresentation];
            BOOL made=!mkdirat(dir,name,0755);
            if (!made && errno!=EEXIST) { close(dir); return 0; }
            if (made) fsync(dir);
            int next=openat(dir,name,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
            close(dir);
            if (next<0) return 0;
            dir=next;
        }
        const char *name=[parts.lastObject fileSystemRepresentation];
        int fd=openat(dir,name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
        if (fd<0) { close(dir); return 0; }
        size_t at=0;
        while (at<size) {
            ssize_t wrote=write(fd,bytes+at,size-at);
            if (wrote<0 && errno==EINTR) continue;
            if (wrote<=0) break;
            at+=wrote;
        }
        // The note that links to this picture is flushed when it is saved, so the picture goes first.
        // Some network volumes only know the plain flush.
        BOOL whole=at==size && (!fcntl(fd,F_FULLFSYNC) || !fsync(fd));
        whole=close(fd)==0 && whole;
        // The file is ours: O_EXCL made it above.
        if (!whole) unlinkat(dir,name,0);
        fsync(dir);
        close(dir);
        return whole;
    }
}
