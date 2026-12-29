#pragma once
#include <stdbool.h>

// No AppKit or filesystem dependencies. The helper owns cleanup until
// it hands the fallback to the next launch of a deferred update.
typedef enum { SwapIn, OpenNew, AwaitStart, SwapBack, OpenOld, TrashOld } ApplyStep;
typedef enum { Unchanged, Deferred, Updated, Retained, Restored, OldStartFailed, RestoreFailed } ApplyResult;
typedef bool (*ApplyAction)(void *,ApplyStep);

static inline ApplyResult applyUpdate(void *context,ApplyAction act,bool restart) {
    if(!act(context,SwapIn)) return Unchanged;
    if(!restart) return Deferred;
    if(act(context,OpenNew) && act(context,AwaitStart))
        return act(context,TrashOld) ? Updated : Retained;
    if(!act(context,SwapBack)) return RestoreFailed;
    return act(context,OpenOld) ? Restored : OldStartFailed;
}

static inline bool candidateCanBeRemoved(ApplyResult result) {
    return result==Unchanged || result==Restored || result==OldStartFailed;
}

typedef enum { IgnoreStart, ConfirmToHelper, RetireOnStart } StartupAction;
static inline StartupAction startedUpdate(bool expectedVersion,bool restart) {
    if(!expectedVersion) return IgnoreStart;
    return restart ? ConfirmToHelper : RetireOnStart;
}
