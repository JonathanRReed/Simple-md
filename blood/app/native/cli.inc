#include <crt_externs.h>
#include <unistd.h>

uint32_t sm_launch(void) {
    for (int i = 1; i < *_NSGetArgc(); ++i)
        if (![NSString stringWithUTF8String:(*_NSGetArgv())[i]]) return 2;
    return getppid() == 1 && [NSBundle.mainBundle.bundlePath hasSuffix:@".app"];
}

uint64_t sm_cwd(uint8_t *out, size_t cap) {
    return getcwd((char *)out, cap) ? strlen((char *)out) : 0;
}

uint32_t sm_existing_export(const uint8_t *path, size_t n) {
    struct stat info;
    return !lstat(text_of(path,n).fileSystemRepresentation,&info);
}

// Render into a private sibling directory. A PNG encoder needs a path.
uint64_t sm_stage_export(const uint8_t *dir, size_t n, uint8_t *out, size_t cap) {
    if (n + 32 >= cap) return 0;
    memcpy(out,dir,n);
    strcpy((char *)out+n,"/.simplemd.XXXXXX");
    if (!mkdtemp((char *)out)) return 0;
    strcat((char *)out,"/output");
    return strlen((char *)out);
}

void sm_drop_export(const uint8_t *stage, size_t n) {
    NSString *s = text_of(stage,n);
    unlink(s.fileSystemRepresentation);
    rmdir(s.stringByDeletingLastPathComponent.fileSystemRepresentation);
}

uint32_t sm_publish_export(const uint8_t *input, size_t a, const uint8_t *out, size_t b,
                           const uint8_t *stage, size_t c, uint32_t force) {
    NSString *dest = text_of(out,b), *temp = text_of(stage,c);
    const char *path = dest.fileSystemRepresentation, *file = temp.fileSystemRepresentation;
    struct stat src, old;
    if (stat(text_of(input,a).fileSystemRepresentation,&src)) return 1;
    bool exists = !lstat(path,&old);
    if (!exists && errno != ENOENT) return 1;
    if (exists) {
        if (src.st_dev == old.st_dev && src.st_ino == old.st_ino) return 4;
        if (!force) return 2;
        if (!S_ISREG(old.st_mode)) return 3;
        if (chmod(file,old.st_mode & 0777)) return 1;
    }
    int fd = open(file,O_RDONLY | O_NOFOLLOW);
    if (fd < 0) return 1;
    int result = fsync(fd);
    if (close(fd) || result) return 1;
    if (renamex_np(file,path,exists ? 0 : RENAME_EXCL)) return errno == EEXIST ? 2 : 1;
    int dir = open(dest.stringByDeletingLastPathComponent.fileSystemRepresentation,O_RDONLY | O_DIRECTORY);
    if (dir >= 0) { fsync(dir); close(dir); }
    return 0;
}

// Poll instead of blocking a worker that has to join when the tab closes.
#include <poll.h>
int32_t sm_stdin_chunk(uint8_t *out,size_t cap) {
    struct pollfd p={.fd=STDIN_FILENO,.events=POLLIN};
    int ready=poll(&p,1,0);
    if (!ready || (ready<0 && errno==EINTR)) return 0;
    if (ready<0) return -2;
    ssize_t n=read(STDIN_FILENO,out,MIN(cap,32768));
    if (n<0 && (errno==EINTR || errno==EAGAIN)) return 0;
    if (n<0) return -2;
    return n ? (int32_t)n : -1;
}
