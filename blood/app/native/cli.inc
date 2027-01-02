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

// Some filesystems cannot perform RENAME_EXCL. Open the destination
// exclusively before copying. Never reopen it for writing by name.
#include <copyfile.h>
static uint32_t exclusiveExport(int source, const char *path) {
    int out = open(path, O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC, 0600);
    if (out < 0) return errno == EEXIST ? 2 : 1;
    struct stat created = {0}, current;
    int failed = fstat(out,&created) || fcopyfile(source,out,NULL,COPYFILE_DATA) || fsync(out);
    if (close(out) || failed) {
        if (!lstat(path,&current) && current.st_ino == created.st_ino && current.st_dev == created.st_dev)
            unlink(path);
        return 1;
    }
    return 0;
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
    uint32_t result = 0;
    if (fsync(fd)) result = 1;
    else if (renamex_np(file,path,exists ? 0 : RENAME_EXCL)) {
        if (!exists && (errno == EPERM || errno == ENOTSUP || errno == EXDEV))
            result = exclusiveExport(fd,path);
        else result = errno == EEXIST ? 2 : 1;
    }
    close(fd);
    if (result) return result;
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

#include <mach-o/dyld.h>

static NSString *cliExecutable(void) {
    char path[PATH_MAX], resolved[PATH_MAX];
    uint32_t capacity=sizeof path;
    if (_NSGetExecutablePath(path,&capacity) || !realpath(path,resolved)) return nil;
    return [NSString stringWithUTF8String:resolved];
}

// Tests use the same search order under the disposable profile.
static NSString *commandFolder(NSString *profile) {
    for (NSString *folder in @[@"/opt/homebrew/bin",@"/usr/local/bin"]) {
        NSString *dir=profile.length ? [profile stringByAppendingPathComponent:folder] : folder;
        BOOL directory=NO;
        if ([NSFileManager.defaultManager fileExistsAtPath:dir isDirectory:&directory] && directory &&
            !access(dir.fileSystemRepresentation,W_OK|X_OK)) return dir;
    }
    return [(profile.length ? profile : NSHomeDirectory()) stringByAppendingPathComponent:@".local/bin"];
}

static BOOL blockedInstallPath(NSString *binary) {
    return [binary hasPrefix:@"/Volumes/SimpleMD"] || [binary containsString:@"/AppTranslocation/"];
}

static uint32_t linkCommand(const uint8_t *raw,size_t n,NSString *__strong *destination,NSString *__strong *line) {
    @autoreleasepool {
        NSDictionary *env=NSProcessInfo.processInfo.environment;
        NSString *binary=cliExecutable();
        if (env[@"SIMPLEMD_BLOOD_HOME"] && env[@"SIMPLEMD_BLOOD_EDIT_ONLY"] && env[@"SIMPLEMD_BLOOD_TEST_INSTALL_PATH"])
            binary=env[@"SIMPLEMD_BLOOD_TEST_INSTALL_PATH"];
        if (!binary) return 1;
        if (blockedInstallPath(binary)) return 2;
        NSString *dir=n ? text_of(raw,n) : commandFolder(env[@"SIMPLEMD_BLOOD_HOME"]);
        if (!dir.isAbsolutePath || ![NSFileManager.defaultManager createDirectoryAtPath:dir
            withIntermediateDirectories:YES attributes:nil error:nil]) return 1;
        NSString *dest=[dir stringByAppendingPathComponent:@"simplemd-blood"];
        const char *path=dest.fileSystemRepresentation;
        if (symlink(binary.fileSystemRepresentation,path)) {
            if (errno!=EEXIST) return 1;
            NSString *old=[NSFileManager.defaultManager destinationOfSymbolicLinkAtPath:dest error:nil];
            if (![old isEqual:binary]) {
                if (![old hasSuffix:@"/SimpleMD.app/Contents/MacOS/simplemd-blood"]) return 3;
                NSString *temp=[dir stringByAppendingPathComponent:NSUUID.UUID.UUIDString];
                if (symlink(binary.fileSystemRepresentation,temp.fileSystemRepresentation)) return 1;
                if (![[NSFileManager.defaultManager destinationOfSymbolicLinkAtPath:dest error:nil] isEqual:old] ||
                    rename(temp.fileSystemRepresentation,path)) {
                    unlink(temp.fileSystemRepresentation);
                    return 1;
                }
            }
        }
        *destination=dest;
        if (!n && [dir hasSuffix:@"/.local/bin"] && ![[env[@"PATH"] componentsSeparatedByString:@":"] containsObject:dir])
            *line=@"export PATH=\"$HOME/.local/bin:$PATH\"";
        return 0;
    }
}

uint32_t sm_install_cli(const uint8_t *raw,size_t n) {
    @autoreleasepool {
        NSString *dest=nil,*line=nil;
        uint32_t status=linkCommand(raw,n,&dest,&line);
        if (dest) puts(dest.UTF8String);
        if (line) puts(line.UTF8String);
        return status;
    }
}

// The command stays in the terminal's process group. The reader gets its
// own group, so Ctrl+C ends just this caller. No shared command server.
#include <spawn.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/wait.h>

static int replyFD=-1, streamSlot=-1;
static unsigned waitingTabs;
static NSMutableArray<NSFileHandle *> *observed;

static int lease(NSString *name) {
    NSString *profile=NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_HOME"];
    if (!profile.length) {
        char temp[PATH_MAX];
        size_t len=confstr(_CS_DARWIN_USER_TEMP_DIR,temp,sizeof temp);
        if (!len || len>sizeof temp) return -1;
        profile=[NSString stringWithUTF8String:temp];
    }
    NSString *folder=[profile stringByAppendingPathComponent:@"simplemd-blood-wait"];
    if (![NSFileManager.defaultManager createDirectoryAtPath:folder withIntermediateDirectories:YES
        attributes:@{NSFilePosixPermissions:@0700} error:nil]) return -1;
    int dir=open(folder.fileSystemRepresentation,O_DIRECTORY|O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    if (dir<0) return -1;
    struct stat st;
    int fd=-1;
    if (!fstat(dir,&st) && st.st_uid==geteuid() && !(st.st_mode&077)) {
        int flags=O_RDWR|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC;
        fd=openat(dir,name.UTF8String,flags|O_CREAT,0600);
        // Concurrent creators on macOS can get ENOENT for a slot another
        // reader just created. Reopen that entry once under the same checks.
        if (fd<0 && errno==ENOENT) {
            fd=openat(dir,name.UTF8String,flags);
            if (fd>=0 && getenv("SIMPLEMD_BLOOD_CALLER_TEST") && getenv("SIMPLEMD_BLOOD_CALLER_TRACE"))
                fprintf(stderr,"Reopened caller slot after concurrent creation\n");
        }
    }
    close(dir);
    if (fd>=0 && (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=geteuid() || st.st_nlink!=1 || (st.st_mode&077))) {
        close(fd);
        return -1;
    }
    return fd;
}

static BOOL readerChild(void) {
    const char *marker=getenv("SIMPLEMD_BLOOD_READER_PID");
    int type=0;
    socklen_t len=sizeof type;
    return marker && (atoi(marker)==getppid() || getppid()==1) &&
        !getsockopt(3,SOL_SOCKET,SO_TYPE,&type,&len) && type==SOCK_STREAM;
}

// The terminal opens a reference before launch. A reader holds the
// exclusive lock only while its tab exists. Observers need no window.
int32_t sm_wait_ticket(const uint8_t *path,size_t n) {
    @autoreleasepool {
        NSString *p = text_of(path, n);
        const char *fs = p.fileSystemRepresentation;
        struct stat st;
        NSString *key = nil;
        if (!stat(fs, &st)) {
            key = [NSString stringWithFormat:@"%u-%llu", st.st_dev, st.st_ino];
        } else if (errno == ENOENT) {
            if (!lstat(fs, &st)) return -1;
            NSString *dir = p.stringByDeletingLastPathComponent;
            NSString *base = p.lastPathComponent;
            if (!dir.length || !base.length || stat(dir.fileSystemRepresentation, &st) || !S_ISDIR(st.st_mode)) return -1;
            const char *name = base.UTF8String;
            uint64_t h = 14695981039346656037ULL;
            for (const unsigned char *q = (const unsigned char *)name; *q; ++q) { h ^= *q; h *= 1099511628211ULL; }
            key = [NSString stringWithFormat:@"draft-%u-%llu-%016llx", st.st_dev, st.st_ino, h];
        } else {
            return -1;
        }
        int fd=lease(key);
        if (fd<0) return -1;
        if (!readerChild()) {
            if (!observed) observed=[NSMutableArray new];
            [observed addObject:[[NSFileHandle alloc] initWithFileDescriptor:fd closeOnDealloc:YES]];
            return 1;
        }
        if (flock(fd,LOCK_EX|LOCK_NB)) {
            int error=errno;
            close(fd);
            return error==EWOULDBLOCK ? 0 : -1;
        }
        waitingTabs++;
        return fd+1;
    }
}

static void answer(uint8_t status) {
    if (replyFD<0) return;
    (void)send(replyFD,&status,1,0);
    close(replyFD);
    replyFD=-1;
}

void sm_wait_closed(int32_t ticket) {
    if (ticket == -1) { answer(0); return; } // --wait on stdin has no file lock.
    if (ticket<=0) return;
    close(ticket-1);
    if (!--waitingTabs) answer(0);
}

void sm_stream_done(uint32_t failed) {
    if (streamSlot<0) return;
    close(streamSlot);
    streamSlot=-1;
    // A different tab can keep the process alive after the producer stops.
    // Release our end of the pipe even when the 1 MiB limit ended the read.
    int empty=open("/dev/null",O_RDONLY);
    if (empty>=0 && empty!=STDIN_FILENO) { dup2(empty,STDIN_FILENO); close(empty); }
    answer(failed ? 1 : 0);
}

static void stopCaller(int sig) { (void)sig; _exit(1); }

static const int CLI_CONNECT_MS = 15000;

// Return 2 in the reader and an exit code in the calling process.
uint32_t sm_cli_client(uint32_t stream, uint32_t partial) {
    if (readerChild()) {
        if (getenv("SIMPLEMD_BLOOD_CALLER_TEST") && getenv("SIMPLEMD_BLOOD_TEST_STALL_READY")) {
            usleep(600000);
            _exit(1);
        }
        replyFD=3;
        int yes=1;
        setsockopt(replyFD,SOL_SOCKET,SO_NOSIGPIPE,&yes,sizeof yes);
        fcntl(replyFD,F_SETFD,FD_CLOEXEC);
        if (stream == 1) {
            for (int i=0;i<4;i++) {
                int fd=lease([NSString stringWithFormat:@"stdin-%d",i]);
                if (fd<0) { answer(1); return 1; }
                if (!flock(fd,LOCK_EX|LOCK_NB)) { streamSlot=fd; break; }
                int error=errno;
                close(fd);
                if (error!=EWOULDBLOCK) { answer(1); return 1; }
            }
            if (streamSlot<0) { answer(3); return 1; }
        }
        uint8_t ready=2;
        (void)send(replyFD,&ready,1,0);
        if (partial) answer(1);
        return 2;
    }
    int pair[2];
    if (socketpair(AF_UNIX,SOCK_STREAM,0,pair)) return 1;
    signal(SIGINT,stopCaller);
    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attr;
    posix_spawn_file_actions_init(&actions);
    posix_spawnattr_init(&attr);
    posix_spawn_file_actions_addclose(&actions,pair[0]);
    posix_spawn_file_actions_adddup2(&actions,pair[1],3);
    if (pair[1]!=3) posix_spawn_file_actions_addclose(&actions,pair[1]);
    if (!getenv("SIMPLEMD_BLOOD_CALLER_TEST")) {
        posix_spawn_file_actions_addopen(&actions,STDOUT_FILENO,"/dev/null",O_WRONLY,0);
        posix_spawn_file_actions_addopen(&actions,STDERR_FILENO,"/dev/null",O_WRONLY,0);
    }
    posix_spawnattr_setflags(&attr,POSIX_SPAWN_SETPGROUP);
    posix_spawnattr_setpgroup(&attr,0);
    char pidText[32];
    snprintf(pidText,sizeof pidText,"%d",getpid());
    setenv("SIMPLEMD_BLOOD_READER_PID",pidText,1);
    pid_t child;
    NSString *binary=cliExecutable();
    int error=binary ? posix_spawn(&child,binary.fileSystemRepresentation,&actions,&attr,*_NSGetArgv(),*_NSGetEnviron()) : EINVAL;
    unsetenv("SIMPLEMD_BLOOD_READER_PID");
    posix_spawn_file_actions_destroy(&actions);
    posix_spawnattr_destroy(&attr);
    close(pair[1]);
    if (error) { close(pair[0]); return 1; }
    struct pollfd p={.fd=pair[0],.events=POLLIN};
    int timeoutMs = CLI_CONNECT_MS;
    if (getenv("SIMPLEMD_BLOOD_CALLER_TEST") && getenv("SIMPLEMD_BLOOD_TEST_CONNECT_MS")) {
        int v = atoi(getenv("SIMPLEMD_BLOOD_TEST_CONNECT_MS"));
        if (v > 0 && v < CLI_CONNECT_MS) timeoutMs = v;
    }
    uint8_t status=1;
    if (poll(&p,1,timeoutMs)>0 && read(pair[0],&status,1)==1 && status==2) {
        if (read(pair[0],&status,1)!=1) {
            int result;
            status=waitpid(child,&result,0)==child && WIFEXITED(result) && !WEXITSTATUS(result) ? 0 : 1;
        }
    }
    close(pair[0]);
    if (!status) for (NSFileHandle *file in observed) {
        if (flock(file.fileDescriptor,LOCK_SH)) return 1;
        [file closeAndReturnError:nil];
    }
    return status;
}

#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <sys/socket.h>

// Used only by internal `--preview-probe` to confirm sandbox inheritance.
// Returns low 32 bits = file errno (0 = readable), high 32 bits = TCP connect errno (0 = connected).
uint64_t sm_preview_sandbox(const uint8_t *path, size_t n, const uint8_t *ip, size_t m, uint32_t port) {
    uint32_t fileErr = 0xffffffffu;
    if (n > 0 && n < 4096 && !(n == 1 && path[0] == '-')) {
        char pbuf[4096];
        memcpy(pbuf, path, n);
        pbuf[n] = '\0';
        int fd = open(pbuf, O_RDONLY | O_CLOEXEC);
        if (fd < 0) {
            fileErr = (uint32_t)errno;
        } else {
            uint8_t byte = 0;
            ssize_t r = read(fd, &byte, 1);
            fileErr = (r >= 0) ? 0u : (uint32_t)errno;
            close(fd);
        }
    }
    uint32_t netErr = 0xffffffffu;
    if (m > 0 && m < 64 && port > 0 && port <= 65535) {
        char ibuf[64];
        memcpy(ibuf, ip, m);
        ibuf[m] = '\0';
        struct sockaddr_in addr;
        memset(&addr, 0, sizeof(addr));
        addr.sin_family = AF_INET;
        addr.sin_port = htons((uint16_t)port);
        if (inet_pton(AF_INET, ibuf, &addr.sin_addr) != 1) {
            netErr = (uint32_t)EINVAL;
        } else {
            int s = socket(AF_INET, SOCK_STREAM, 0);
            if (s < 0) {
                netErr = (uint32_t)errno;
            } else {
                int fl = fcntl(s, F_GETFL, 0);
                if (fl >= 0) (void)fcntl(s, F_SETFL, fl | O_NONBLOCK);
                int rc = connect(s, (struct sockaddr *)&addr, sizeof(addr));
                if (rc == 0) {
                    netErr = 0u;
                } else if (errno == EINPROGRESS) {
                    struct pollfd p = { .fd = s, .events = POLLOUT };
                    int pr = poll(&p, 1, 300);
                    if (pr == 0) {
                        netErr = (uint32_t)ETIMEDOUT;
                    } else if (pr < 0) {
                        netErr = (uint32_t)errno;
                    } else {
                        int soErr = 0;
                        socklen_t slen = sizeof(soErr);
                        if (getsockopt(s, SOL_SOCKET, SO_ERROR, &soErr, &slen) < 0) netErr = (uint32_t)errno;
                        else netErr = (uint32_t)soErr;
                    }
                } else {
                    netErr = (uint32_t)errno;
                }
                close(s);
            }
        }
    }
    return (uint64_t)fileErr | ((uint64_t)netErr << 32);
}
