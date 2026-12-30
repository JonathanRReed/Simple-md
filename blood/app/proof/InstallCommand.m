// Use the real installer and the dialog's decision code. Neither AppKit
// nor a system pasteboard is present in this executable.
#import <Foundation/Foundation.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>

static NSString *text_of(const uint8_t *s,size_t n) {
    return [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding];
}
#include "../native/cli.inc"

static NSMutableArray<NSString *> *buttons;
static NSString *message,*detail,*copied;
static NSInteger dialogResponse;
enum { NSAlertFirstButtonReturn=1000, NSAlertSecondButtonReturn=1001 };
static NSString *NSPasteboardTypeString=@"text";
@interface NSAlert : NSObject
@property(copy) NSString *messageText,*informativeText;
- (void)addButtonWithTitle:(NSString *)title;
@end
@implementation NSAlert
- (void)addButtonWithTitle:(NSString *)title { [buttons addObject:title]; }
@end
static id current(void) { return nil; }
static NSInteger showSheet(NSAlert *alert,id parent,id picture) {
    message=alert.messageText;
    detail=alert.informativeText;
    return dialogResponse;
}
@interface NSPasteboard : NSObject
+ (instancetype)generalPasteboard;
@end
@implementation NSPasteboard
+ (instancetype)generalPasteboard { return [self new]; }
- (void)clearContents { copied=nil; }
- (BOOL)setString:(NSString *)s forType:(NSString *)type {
    assert([type isEqual:NSPasteboardTypeString]);
    copied=s;
    return YES;
}
@end
#include "../native/install.inc"

int main(int argc,char **argv) {
    @autoreleasepool {
        NSString *home=NSProcessInfo.processInfo.environment[@"SIMPLEMD_BLOOD_HOME"];
        assert(argc==2 && home.length && [home isEqual:NSFileManager.defaultManager.currentDirectoryPath]);
        NSString *path=[home stringByAppendingPathComponent:@".local/bin/simplemd-blood"];
        BOOL blocked=!strcmp(argv[1],"blocked"), offer=!strcmp(argv[1],"offer");
        buttons=[NSMutableArray array];
        dialogResponse=NSAlertFirstButtonReturn;
        copied=@"unchanged";
        installCommandDialog();
        assert([copied isEqual:@"unchanged"]);
        assert(buttons.count==(offer ? 2 : 1) && [buttons.firstObject isEqual:@"OK"]);
        if (blocked) {
            assert([message containsString:@"Couldn"] && [[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil] isEqual:@"mine"]);
        } else {
            assert([detail containsString:path] && [[NSFileManager.defaultManager destinationOfSymbolicLinkAtPath:path error:nil] isEqual:cliExecutable()]);
            if (offer) {
                assert([buttons.lastObject isEqual:@"Copy PATH Line"]);
                [buttons removeAllObjects];
                dialogResponse=NSAlertSecondButtonReturn;
                installCommandDialog();
                assert([copied isEqual:@"export PATH=\"$HOME/.local/bin:$PATH\""]);
            } else assert(![detail containsString:@"export PATH"]);
        }
        printf("%s passed\n",argv[1]);
    }
}
