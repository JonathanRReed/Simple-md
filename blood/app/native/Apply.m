// Runs out of the old, signed bundle. Read only the unlinked ZIP inherited
// from the reader. Do not touch the installed app until its process has exited.
#import <AppKit/AppKit.h>
#import <CommonCrypto/CommonDigest.h>
#include <unistd.h>
#include <sys/stat.h>
#include "fallback.h"
#include "release.h"
#include "../shared/update_config.h"

static bool performStep(void *context,ApplyStep step) {
    NSURL *app=(__bridge NSURL *)context;
    NSURL *work=fallbackFolder(app);
    NSURL *other=[work URLByAppendingPathComponent:app.lastPathComponent];
    switch(step) {
        case SwapIn:
        case SwapBack:
            return renamex_np(app.fileSystemRepresentation,other.fileSystemRepresentation,RENAME_SWAP)==0;
        case OpenNew:
        case OpenOld: {
            NSTask *open=[NSTask new];
            open.executableURL=[NSURL fileURLWithPath:@"/usr/bin/open"];
            open.arguments=@[@"-n",app.path];
            if(![open launchAndReturnError:nil]) return false;
            for(unsigned i=0;i<600 && open.running;i++) usleep(100000);
            if(open.running) { [open terminate]; return false; }
            return open.terminationStatus==0;
        }
        case AwaitStart: {
            NSURL *receipt=[work URLByAppendingPathComponent:@"started"];
            for(unsigned i=0;i<600;i++) {
                if([NSFileManager.defaultManager fileExistsAtPath:receipt.path]) return true;
                usleep(100000);
            }
            return false;
        }
        case TrashOld:
            return retireFallback(app);
    }
    return false;
}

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
        // Exclusive creation also prevents overwriting an unconfirmed fallback.
        NSURL *work=fallbackFolder(app);
        if(mkdir(work.fileSystemRepresentation,0700)) return 1;
        NSURL *archive=[work URLByAppendingPathComponent:@"update.zip"];
        NSURL *next=[work URLByAppendingPathComponent:app.lastPathComponent];
        BOOL safeToDiscard=YES;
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
            BOOL restart=[args[5] isEqual:@"yes"];
            NSDictionary *pending=@{@"from":from,@"to":to,@"restart":@(restart)};
            NSURL *marker=[work URLByAppendingPathComponent:@"pending.plist"];
            if(![pending writeToURL:marker error:nil]) return 1;
            // An exception or an unsuccessful swap back must leave both copies.
            safeToDiscard=NO;
            ApplyResult result=applyUpdate((__bridge void *)app,performStep,restart);
            safeToDiscard=candidateCanBeRemoved(result);
            if(result==Restored || result==OldStartFailed || result==RestoreFailed) {
                [NSApplication sharedApplication];
                NSAlert *alert=[NSAlert new];
                alert.messageText=@"SimpleMD Blood could not finish the update.";
                if(result==RestoreFailed) alert.informativeText=[NSString stringWithFormat:@"Your previous version is in %@.",work.path];
                else if(result==OldStartFailed) alert.informativeText=@"Your previous version is back in place. Open it from Applications.";
                else alert.informativeText=[NSString stringWithFormat:@"Version %@ is back in place. If it doesn’t open, start it from Applications.",from];
                [alert runModal];
                return 1;
            }
            return result==Unchanged ? 1 : 0;
        } @finally {
            [fm removeItemAtURL:archive error:nil];
            if(safeToDiscard) {
                [fm removeItemAtURL:next error:nil];
                clearReceipt(work);
            }
            rmdir(work.fileSystemRepresentation);
        }
    }
}
