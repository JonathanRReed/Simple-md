#include <sys/stat.h>
// Search only file names. Never run a shell, user aliases, hooks or a repository's file monitor.
#include <poll.h>
#include <signal.h>
static NSData *indexOutput(NSTask *task, NSUInteger limit, double seconds, NSProgress *scan) {
    NSPipe *pipe=[NSPipe pipe];
    task.standardInput=NSFileHandle.fileHandleWithNullDevice;
    task.standardError=NSFileHandle.fileHandleWithNullDevice;
    task.standardOutput=pipe;
    double deadline=NSProcessInfo.processInfo.systemUptime+seconds;
    if (![task launchAndReturnError:nil]) return nil;
    NSFileHandle *reader=pipe.fileHandleForReading;
    struct pollfd poller={.fd=reader.fileDescriptor,.events=POLLIN};
    NSMutableData *data=[NSMutableData data];
    BOOL eof=NO;
    while (!scan.cancelled && NSProcessInfo.processInfo.systemUptime<deadline) {
        if (eof) {
            if (!task.running) return task.terminationStatus==0 ? data : nil;
            usleep(1000);
            continue;
        }
        int ready=poll(&poller,1,25);
        if (ready==0 || (ready<0 && errno==EINTR)) continue;
        if (ready<0) break;
        char buf[16384];
        ssize_t n=read(poller.fd,buf,sizeof buf);
        if (n==0) { eof=YES; continue; }
        if (n<0 || data.length+(size_t)n>limit) break;
        [data appendBytes:buf length:(size_t)n];
    }
    [reader closeFile];
    if (task.running) [task terminate];
    return nil;
}

static BOOL gitNotes(int fd,NSString *folder,unsigned *left,NSMutableArray<NSString *> *paths,NSProgress *scan) {
    struct stat st;
    if (fstatat(fd,".git",&st,AT_SYMLINK_NOFOLLOW) || !S_ISDIR(st.st_mode)) return NO;
    // Avoid the command line tools installer stub on machines without Git.
    NSString *bin=@"/Library/Developer/CommandLineTools/usr/bin/git";
    if (access(bin.fileSystemRepresentation,X_OK)) bin=@"/Applications/Xcode.app/Contents/Developer/usr/bin/git";
    if (access(bin.fileSystemRepresentation,X_OK)) return NO;
    NSTask *task=[NSTask new];
    task.executableURL=[NSURL fileURLWithPath:bin];
    task.currentDirectoryURL=[NSURL fileURLWithPath:folder isDirectory:YES];
    task.environment=@{@"PATH":@"/usr/bin:/bin",@"GIT_CONFIG_NOSYSTEM":@"1",@"GIT_CONFIG_GLOBAL":@"/dev/null",
                       @"GIT_OPTIONAL_LOCKS":@"0",@"GIT_TERMINAL_PROMPT":@"0",@"GIT_NO_LAZY_FETCH":@"1",
                       @"GIT_ALLOW_PROTOCOL":@"",@"HOME":@"/var/empty"};
    task.arguments=@[@"--no-pager",@"-c",@"core.fsmonitor=false",@"-c",@"core.hooksPath=/dev/null",
                     @"ls-files",@"-z",@"--cached",@"--others",@"--exclude-standard",@"--",
                     @":(icase)*.md",@":(icase)*.mdx",@":(icase)*.markdown",@":(icase)*.mdown",@":(icase)*.mkd"];
    NSData *data=indexOutput(task,8u<<20,10,scan);
    if (!data) return NO;
    const char *bytes=data.bytes;
    for (NSUInteger at=0;at<data.length && *left && !scan.cancelled;) {
        const char *end=memchr(bytes+at,0,data.length-at);
        if (!end) break;
        size_t length=end-(bytes+at);
        NSString *name=[[NSString alloc] initWithBytes:bytes+at length:length encoding:NSUTF8StringEncoding];
        at+=length+1;
        if (!name.length || name.isAbsolutePath || [name.pathComponents containsObject:@".."] ||
            [name containsString:@"\n"] || [name containsString:@"\r"]) continue;
        NSString *parent=name.stringByDeletingLastPathComponent;
        int dir=parent.length ? openat(fd,parent.fileSystemRepresentation,O_RDONLY|O_DIRECTORY|O_NOFOLLOW_ANY|O_CLOEXEC) : fd;
        if (dir<0) continue;
        BOOL regular=!fstatat(dir,name.lastPathComponent.fileSystemRepresentation,&st,AT_SYMLINK_NOFOLLOW) && S_ISREG(st.st_mode);
        if (dir!=fd) close(dir);
        if (!regular) continue;
        [paths addObject:[folder stringByAppendingPathComponent:name]];
        --*left;
    }
    return YES;
}
