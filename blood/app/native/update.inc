#include "release.h"
#include "fallback.h"
#define SM_SYSTEM SM_MAC

// Reaching the reader's main queue is a stronger signal than /usr/bin/open
// accepting a request. Never confirm another version or a command-only run.
static void confirmReaderStart(NSBundle *app) {
    NSURL *work=fallbackFolder(app.bundleURL);
    NSURL *marker=[work URLByAppendingPathComponent:@"pending.plist"];
    NSDictionary *pending=[NSDictionary dictionaryWithContentsOfURL:marker error:nil];
    if(!pending) return;
    NSURL *backup=[work URLByAppendingPathComponent:app.bundleURL.lastPathComponent];
    NSString *from=[NSBundle bundleWithURL:backup].infoDictionary[@"CFBundleShortVersionString"];
    NSString *current=app.infoDictionary[@"CFBundleShortVersionString"];
    BOOL expected=[current isEqual:pending[@"to"]] && [from isEqual:pending[@"from"]] &&
        [current compare:from options:NSNumericSearch]==NSOrderedDescending && bloodSigned(backup);
    switch(startedUpdate(expected,[pending[@"restart"] boolValue])) {
        case IgnoreStart: return;
        case ConfirmToHelper:
            [NSData.data writeToURL:[work URLByAppendingPathComponent:@"started"]
                           options:NSDataWritingWithoutOverwriting error:nil];
            return;
        case RetireOnStart:
            retireFallback(app.bundleURL);
            return;
    }
}

static bool sm_release(void) {
    NSBundle *app=NSBundle.mainBundle;
    NSString *path=app.bundlePath;
    BOOL signedRelease=[path.lastPathComponent isEqual:@"SimpleMD.app"] && !blockedInstallPath(path) &&
        [NSFileManager.defaultManager isWritableFileAtPath:path.stringByDeletingLastPathComponent] &&
        bloodSigned(app.bundleURL);
    if(signedRelease) dispatch_async(dispatch_get_main_queue(),^{ confirmReaderStart(app); });
    return signedRelease &&
        load_signatures([app.privateFrameworksPath stringByAppendingPathComponent:@"libsodium.dylib"].fileSystemRepresentation);
}
void sm_update_label(const uint8_t *p,size_t n) {
    find_item(NSApp.mainMenu,328).title=text_of(p,n);
}
uint32_t sm_update_prompt(void) {
    if(sm_update_status()!=SM_READY) return 0;
    NSAlert *alert=[NSAlert new];
    alert.messageText=[NSString stringWithFormat:@"SimpleMD %s is ready to install.",sm_package.version];
    alert.informativeText=@"If you choose Later, the update will install when you quit.";
    [alert addButtonWithTitle:@"Later"].keyEquivalent=@"\r";
    [alert addButtonWithTitle:@"Restart Now"];
    return keepKeys(^{ return [alert runModal]; })==NSAlertSecondButtonReturn;
}
uint32_t sm_update_install(uint32_t restart) {
    if(sm_update_status()!=SM_READY || !sm_package_matches(&sm_package)) return 0;
    NSBundle *app=NSBundle.mainBundle;
    NSString *name=[NSTemporaryDirectory() stringByAppendingPathComponent:NSUUID.UUID.UUIDString];
    int fd=open(name.fileSystemRepresentation,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    if(fd<0) return 0;
    NSFileHandle *archive=[[NSFileHandle alloc] initWithFileDescriptor:fd closeOnDealloc:YES];
    if(unlink(name.fileSystemRepresentation) || write(fd,sm_package.bytes,sm_package.size)!=(ssize_t)sm_package.size ||
       lseek(fd,0,SEEK_SET)) return 0;
    NSMutableString *digest=[NSMutableString string];
    for(unsigned i=0;i<32;i++) [digest appendFormat:@"%02x",sm_package.hash[i]];
    NSTask *task=[NSTask new];
    task.executableURL=[app URLForAuxiliaryExecutable:@"Apply"];
    task.arguments=@[app.bundlePath,@(getpid()).stringValue,digest,
        [NSString stringWithUTF8String:sm_package.version],restart?@"yes":@"no"];
    task.standardInput=archive;
    return [task launchAndReturnError:nil];
}
