"""Exercise the native folder reader with two stalled opens and real temporary entries."""
import os
from pathlib import Path
import subprocess
import tempfile

assert os.environ["MAC_SLOT_HELD"]
source=Path(__file__).resolve().parents[1]/"native/picker.inc"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"A.md"
    note.touch()
    (root/"B.md").symlink_to(note)
    harness=root/"folder.m"
    harness.write_text(r'''
#import <Foundation/Foundation.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdatomic.h>
#include <unistd.h>
static atomic_int calls, midScanCalls;
static dispatch_semaphore_t gate, midGate, midEntered;
static int delayed(const char *file,int flags) {
    if (!strcmp(file,"denied")) { errno=EACCES; return -1; }
    if (strstr(file,"stall")) {
        atomic_fetch_add(&calls,1);
        dispatch_semaphore_wait(gate,DISPATCH_TIME_FOREVER);
    }
    if (strstr(file,"midscan")) {
        int n=atomic_fetch_add(&midScanCalls,1);
        if (n==0) {
            dispatch_semaphore_signal(midEntered);
            dispatch_semaphore_wait(midGate,DISPATCH_TIME_FOREVER);
        }
    }
    return open(file,flags);
}
void blood_ui_document_picker(uint64_t host,bool open) {}
NSString *text_of(const uint8_t *s,size_t n) { return @""; }
void add(int kind,int tag,uint64_t host,NSString *text) {}
uint64_t sm_project(const uint8_t *a,size_t n,uint8_t *b,size_t m) { return 0; }
#define open delayed
#include "picker.inc"
#undef open
int main(void) {
    @autoreleasepool {
        gate=dispatch_semaphore_create(0);
        dispatch_semaphore_t done=dispatch_semaphore_create(0);
        FolderReply timeout=^(NSArray *names,NSString *error){
            assert(!names.count && [error containsString:@"too long"]);
            dispatch_semaphore_signal(done);
        };
        double start=NSProcessInfo.processInfo.systemUptime;
        listFolder(@"stall1",NO,timeout);
        listFolder(@"stall1",NO,timeout);
        listFolder(@"stall2",NO,timeout);
        invalidateFolder(@"stall1");
        listFolder(@"stall3",NO,^(NSArray *names,NSString *error){
            assert([error containsString:@"Two folders"]);
            dispatch_semaphore_signal(done);
        });
        for (int i=0;i<4;i++) assert(!dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,3*NSEC_PER_SEC)));
        double elapsed=NSProcessInfo.processInfo.systemUptime-start;
        assert(elapsed>=1.99 && elapsed<3 && atomic_load(&calls)==2);
        listFolder(@"stall2",NO,timeout);
        assert(!dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,NSEC_PER_SEC)));
        assert(atomic_load(&calls)==2);
        dispatch_semaphore_signal(gate);
        dispatch_semaphore_signal(gate);
        NSString *error=nil;
        assert(!readFolder(@"denied",NO,&error).count && [error containsString:@"Could not read"]);
        error=nil;
        assert(!readFolder(@"absent",NO,&error).count && !error);
        assert(readFolder(@"notes",NO,&error).count==20000 && !error);
        assert(!link("notes/0.md","notes/extra.md"));
        assert(!readFolder(@"notes",NO,&error).count && [error containsString:@"20,000"]);
        NSMutableArray *paths=[NSMutableArray array];
        unsigned left=20000;
        collectNotes(open("notes",O_RDONLY|O_DIRECTORY),@"notes",0,&left,paths,nil);
        assert(left==0 && paths.count<=20000 && paths.count>=19998);

        // OPEN-42: invalidating a folder mid-scan triggers a fresh read instead of returning stale results.
        midGate=dispatch_semaphore_create(0);
        midEntered=dispatch_semaphore_create(0);
        __block NSArray *firstNames=nil, *secondNames=nil;
        dispatch_semaphore_t midDone=dispatch_semaphore_create(0);
        listFolder(@"midscan",NO,^(NSArray *names,NSString *err){
            assert(!err);
            firstNames=names;
            dispatch_semaphore_signal(midDone);
        });
        assert(!dispatch_semaphore_wait(midEntered,dispatch_time(DISPATCH_TIME_NOW,2*NSEC_PER_SEC)));
        // Add a new file mid-scan and invalidate before scan #1 completes.
        int fd=open("midscan/b.md",O_CREAT|O_WRONLY,0600);
        assert(fd>=0); close(fd);
        invalidateFolder(@"midscan");
        listFolder(@"midscan",NO,^(NSArray *names,NSString *err){
            assert(!err);
            secondNames=names;
            dispatch_semaphore_signal(midDone);
        });
        dispatch_semaphore_signal(midGate);
        for (int i=0;i<2;i++) assert(!dispatch_semaphore_wait(midDone,dispatch_time(DISPATCH_TIME_NOW,3*NSEC_PER_SEC)));
        NSArray *want=@[@"a.md",@"b.md"];
        assert([firstNames isEqualToArray:want] && [secondNames isEqualToArray:want]);
        assert(atomic_load(&midScanCalls)==2);
    }
}
''')
    subprocess.run(["clang","-fobjc-arc","-framework","Foundation","-I",source.parent,harness,"-o",root/"test"],check=True)
    files=root/"notes"
    files.mkdir()
    for n in range(20000): os.link(note,files/f"{n}.md")
    mid=root/"midscan"
    mid.mkdir()
    (mid/"a.md").touch()
    subprocess.run([root/"test"],cwd=root,check=True,timeout=12)
    print("Two concurrent reads, shared timeout, retry, mid-scan invalidation (OPEN-42) and directory limits passed")
