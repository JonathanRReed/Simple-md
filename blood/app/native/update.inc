#include "release.h"
#define SM_SYSTEM SM_MAC
static bool sm_release(void) {
    NSBundle *app=NSBundle.mainBundle;
    NSString *path=app.bundlePath;
    return [path.lastPathComponent isEqual:@"SimpleMD Blood.app"] && !blockedInstallPath(path) &&
        [NSFileManager.defaultManager isWritableFileAtPath:path.stringByDeletingLastPathComponent] &&
        bloodSigned(app.bundleURL) &&
        load_signatures([app.privateFrameworksPath stringByAppendingPathComponent:@"libsodium.dylib"].fileSystemRepresentation);
}
void sm_update_label(const uint8_t *p,size_t n) {
    find_item(NSApp.mainMenu,328).title=text_of(p,n);
}
uint32_t sm_update_prompt(void) {
    if(sm_update_status()!=SM_READY) return 0;
    NSAlert *alert=[NSAlert new];
    alert.messageText=[NSString stringWithFormat:@"SimpleMD Blood %s is ready to install.",sm_package.version];
    alert.informativeText=@"If you choose Later, the update will install when you quit.";
    [alert addButtonWithTitle:@"Later"].keyEquivalent=@"\r";
    [alert addButtonWithTitle:@"Restart Now"];
    return [alert runModal]==NSAlertSecondButtonReturn;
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
