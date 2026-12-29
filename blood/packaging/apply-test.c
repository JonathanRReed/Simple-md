// Exercise the production replacement decisions. Never invoke an app or Trash.
#include "../app/native/apply-order.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    char installed, other;
    char trace[12];
    unsigned count, failures;
    bool started;
} Fixture;

static bool perform(void *context,ApplyStep action) {
    Fixture *f=context;
    f->trace[f->count++]="SOABRT"[action];
    assert(f->installed=='1' || f->installed=='2');
    if(action==TrashOld) assert(f->started && f->installed=='2' && f->other=='1');
    if(action==OpenOld) assert(f->installed=='1');
    if(action==OpenNew) assert(f->installed=='2');
    if(f->failures & (1u<<action)) return false;
    if(action==SwapIn || action==SwapBack) {
        char old=f->installed;
        f->installed=f->other;
        f->other=old;
    }
    if(action==AwaitStart) f->started=true;
    if(action==TrashOld) f->other=0;
    return true;
}

static Fixture check(unsigned failures,bool restart,ApplyResult want,const char *trace,char installed,char other) {
    Fixture f={.installed='1',.other='2',.failures=failures};
    ApplyResult result=applyUpdate(&f,perform,restart);
    assert(result==want && !strcmp(trace,f.trace));
    if(candidateCanBeRemoved(result)) {
        assert(f.other=='2');
        f.other=0;
    }
    assert(f.installed==installed && f.other==other);
    return f;
}

int main(void) {
    check(0,true,Updated,"SOAT",'2',0);
    check(1u<<SwapIn,true,Unchanged,"S",'1',0);
    check(1u<<OpenNew,true,Restored,"SOBR",'1',0);
    check(1u<<AwaitStart,true,Restored,"SOABR",'1',0);
    check((1u<<OpenNew)|(1u<<SwapBack),true,RestoreFailed,"SOB",'2','1');
    check((1u<<AwaitStart)|(1u<<OpenOld),true,OldStartFailed,"SOABR",'1',0);
    check(1u<<TrashOld,true,Retained,"SOAT",'2','1');
    Fixture f=check(0,false,Deferred,"S",'2','1');
    assert(startedUpdate(false,false)==IgnoreStart && startedUpdate(false,true)==IgnoreStart);
    assert(startedUpdate(true,true)==ConfirmToHelper);
    assert(startedUpdate(true,false)==RetireOnStart);
    f.started=true;
    assert(perform(&f,TrashOld) && f.other==0 && f.installed=='2');
    puts("Swap, start confirmation, rollback, second launch, deferred start and cleanup passed.");
}
