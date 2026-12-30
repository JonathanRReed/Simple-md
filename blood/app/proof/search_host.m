// Run in a generated home. The recorder is the receiver of launchAndReturnError:.
// No system search is launched.
#import <Foundation/Foundation.h>
#include <fcntl.h>
#include <stdatomic.h>
#include <unistd.h>
#include <sys/stat.h>
static dispatch_semaphore_t entered,releaseRead,done;
static atomic_int launches,opens;
static NSString *home;
static NSMutableArray *events;
@interface IndexRecorder : NSObject
@property NSURL *executableURL,*currentDirectoryURL;
@property NSArray *arguments;
@property NSDictionary *environment;
@property id standardInput,standardError,standardOutput;
@property BOOL running;
@property int terminationStatus;
@end
@implementation IndexRecorder
- (BOOL)launchAndReturnError:(NSError **)error {
    (void)error;
    assert([self.executableURL.path isEqual:@"/usr/bin/mdfind"]);
    assert(([self.environment isEqual:@{@"HOME":home,@"PATH":@"/usr/bin:/bin"}]));
    assert(([self.arguments isEqual:@[@"-0",@"-onlyin",home,
        @"kMDItemFSName == '*.md'cd || kMDItemFSName == '*.mdx'cd || kMDItemFSName == '*.markdown'cd || kMDItemFSName == '*.mdown'cd || kMDItemFSName == '*.mkd'cd"]]));
    atomic_fetch_add(&launches,1);
    dispatch_semaphore_signal(entered);
    dispatch_semaphore_wait(releaseRead,DISPATCH_TIME_FOREVER);
    NSFileHandle *writer=[self.standardOutput fileHandleForWriting];
    for (NSString *suffix in @[@"Library/Hidden.md",@"Trip.md",@"Other.md",@"Third.md"]) {
        NSString *path=[home stringByAppendingPathComponent:suffix];
        [writer writeData:[NSData dataWithBytes:path.UTF8String length:strlen(path.UTF8String)+1]];
    }
    [writer closeFile];
    return YES;
}
- (void)terminate { abort(); }
@end

static dispatch_semaphore_t checking, resumeCheck, removed, released;
static int delayedCheck(const char *path,struct stat *st) {
    if (strstr(path,"offline/Slow.md")) {
        dispatch_semaphore_signal(checking);
        dispatch_semaphore_wait(resumeCheck,DISPATCH_TIME_FOREVER);
        dispatch_semaphore_signal(released);
    }
    return lstat(path,st);
}
static int delayed(const char *path,int flags) {
    if (!strcmp(path,"folder")) {
        atomic_fetch_add(&opens,1);
        dispatch_semaphore_signal(entered);
        dispatch_semaphore_wait(releaseRead,DISPATCH_TIME_FOREVER);
    }
    return open(path,flags);
}
void blood_ui_document_picker(uint64_t host,bool open) { (void)host;(void)open; }
static NSString *text_of(const uint8_t *s,size_t n) { return [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding]; }
static void add(int kind,int tag,uint64_t host,NSString *text) {
    if (host==2) {
        assert(kind==7 && tag==-8 && [text hasPrefix:@"-"] && [text hasSuffix:@"/folder/Gone.md"]);
        dispatch_semaphore_signal(removed);
        return;
    }
    assert(host==1 && tag==9);
    [events addObject:@[@(kind),text ?: @""]];
    if (kind==7 && !text) dispatch_semaphore_signal(done);
}
uint64_t sm_project(const uint8_t *p,size_t n,uint8_t *out,size_t size) { (void)p;(void)n;(void)out;(void)size;return 0; }
#define NSTask IndexRecorder
static NSString *fakeHome(void) { return home; }
#define NSHomeDirectory() fakeHome()
#define open delayed
#define lstat delayedCheck
#include "picker.inc"
#undef lstat
#undef open
#undef NSHomeDirectory
#undef NSTask
static void expect(dispatch_semaphore_t signal) {
    assert(!dispatch_semaphore_wait(signal,dispatch_time(DISPATCH_TIME_NOW,3*NSEC_PER_SEC)));
}
int main(void) {
    @autoreleasepool {
        home=NSFileManager.defaultManager.currentDirectoryPath;
        assert([home.lastPathComponent isEqual:@"search-proof"]);
        entered=dispatch_semaphore_create(0);
        releaseRead=dispatch_semaphore_create(0);
        done=dispatch_semaphore_create(0);
        events=[NSMutableArray new];
        FolderReply both=^(NSArray *names,NSString *error){
            assert(!error && ([names isEqual:@[@"A.md",@"B.mdx"]]));
            dispatch_semaphore_signal(done);
        };
        listFolder(@"folder",NO,both);
        expect(entered);
        listFolder(@"folder",NO,both);
        dispatch_sync(folderReplies(),^{});
        assert(dispatch_semaphore_wait(done,DISPATCH_TIME_NOW)!=0);
        dispatch_semaphore_signal(releaseRead);
        expect(done);expect(done);
        assert(atomic_load(&opens)==1);
        checking=dispatch_semaphore_create(0);
        resumeCheck=dispatch_semaphore_create(0);
        released=dispatch_semaphore_create(0);
        removed=dispatch_semaphore_create(0);
        NSString *recent=[NSString stringWithFormat:@"%@/offline/Slow.md\n%@/folder/Gone.md\n",home,home];
        sm_nearby(2,-8,2,(const uint8_t *)recent.UTF8String,strlen(recent.UTF8String));
        expect(checking);
        expect(removed);
        NSString *folder=[home stringByAppendingPathComponent:@"folder"];
        sm_nearby(1,9,1,(const uint8_t *)folder.UTF8String,strlen(folder.UTF8String));
        expect(entered);
        assert(events.count==2 && [events[0][1] containsString:@"A.md"] && [events[1][0] intValue]==18);
        dispatch_semaphore_signal(releaseRead);
        expect(done);
        sm_cancel_nearby(2);
        dispatch_semaphore_signal(resumeCheck);
        expect(released);
        puts("History filtered a deletion and search returned while another path was stalled.");
        assert(events.count==4 && [events[2][1] containsString:@"Other.md"] && ![events[2][1] containsString:@"Hidden.md"]);
        dispatch_semaphore_signal(releaseRead);
        NSArray *limited=spotlightNotes(nil,2);
        assert(limited.count==2 && [limited[1] hasSuffix:@"Other.md"] && atomic_load(&launches)==2);
        puts("One complete shared read, repository before Spotlight, arguments, environment and result limit passed.");
    }
}
