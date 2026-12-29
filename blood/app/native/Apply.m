// Runs out of the old, signed bundle. Read only the unlinked ZIP inherited
// from the reader. Do not touch the installed app until its process has exited.
#import <AppKit/AppKit.h>
#import <CommonCrypto/CommonDigest.h>
#include <unistd.h>
#include "release.h"
#include "../shared/update_config.h"

int main(int argc,const char **argv) {
    @autoreleasepool {
        if(argc!=6) return 1;
        NSArray<NSString *> *args=NSProcessInfo.processInfo.arguments;
        NSURL *app=[NSURL fileURLWithPath:args[1] isDirectory:YES];
        pid_t pid=args[2].intValue;
        if(pid<=1 || ![app.lastPathComponent isEqual:@"SimpleMD Blood.app"]) return 1;
        for(unsigned i=0;i<600 && !kill(pid,0);i++) usleep(100000);
        if(kill(pid,0)==0 || errno!=ESRCH) return 1;
        NSData *zip=[NSFileHandle.fileHandleWithStandardInput readDataOfLength:64*1024*1024+1];
        if(!zip.length || zip.length>64*1024*1024) return 1;
        unsigned char hash[CC_SHA256_DIGEST_LENGTH];
        CC_SHA256(zip.bytes,(CC_LONG)zip.length,hash);
        NSMutableString *digest=[NSMutableString string];
        for(unsigned i=0;i<sizeof hash;i++) [digest appendFormat:@"%02x",hash[i]];
        if(![digest isEqual:args[3]]) return 1;
        NSFileManager *fm=NSFileManager.defaultManager;
        NSURL *work=[app.URLByDeletingLastPathComponent URLByAppendingPathComponent:NSUUID.UUID.UUIDString isDirectory:YES];
        if(![fm createDirectoryAtURL:work withIntermediateDirectories:NO attributes:@{NSFilePosixPermissions:@0700} error:nil]) return 1;
        NSURL *archive=[work URLByAppendingPathComponent:@"update.zip"];
        NSURL *next=[work URLByAppendingPathComponent:app.lastPathComponent];
        BOOL installed=NO;
        @try {
            if(![zip writeToURL:archive options:NSDataWritingWithoutOverwriting error:nil]) return 1;
            NSTask *ditto=[NSTask new];
            ditto.executableURL=[NSURL fileURLWithPath:@"/usr/bin/ditto"];
            ditto.arguments=@[@"-x",@"-k",archive.path,work.path];
            if(![ditto launchAndReturnError:nil]) return 1;
            for(unsigned i=0;i<600 && ditto.running;i++) usleep(100000);
            if(ditto.running) { [ditto terminate]; return 1; }
            if(ditto.terminationStatus || !bloodSigned(next) || !bloodSigned(app)) return 1;
            NSString *from=[NSBundle bundleWithURL:app].infoDictionary[@"CFBundleShortVersionString"];
            NSString *to=[NSBundle bundleWithURL:next].infoDictionary[@"CFBundleShortVersionString"];
            if(![from isEqual:@SM_UPDATE_VERSION] || ![to isEqual:args[4]] ||
               [to compare:from options:NSNumericSearch]!=NSOrderedDescending) return 1;
            if(renamex_np(app.fileSystemRepresentation,next.fileSystemRepresentation,RENAME_SWAP)) return 1;
            installed=YES;
            if([args[5] isEqual:@"yes"]) {
                NSTask *reopen=[NSTask new];
                reopen.executableURL=[NSURL fileURLWithPath:@"/usr/bin/open"];
                reopen.arguments=@[app.path];
                if(![reopen launchAndReturnError:nil]) return 1;
                [reopen waitUntilExit];
                if(reopen.terminationStatus) return 1;
            }
        } @finally {
            if(installed) [fm trashItemAtURL:next resultingItemURL:nil error:nil];
            [fm removeItemAtURL:archive error:nil];
            if(!installed) [fm removeItemAtURL:next error:nil];
            rmdir(work.fileSystemRepresentation);
        }
        return 0;
    }
}
