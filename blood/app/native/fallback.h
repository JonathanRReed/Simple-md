#pragma once
#include "apply-order.h"

static NSURL *fallbackFolder(NSURL *app) {
    return [app.URLByDeletingLastPathComponent URLByAppendingPathComponent:@".SimpleMD Blood.previous" isDirectory:YES];
}

static void clearReceipt(NSURL *work) {
    NSFileManager *fm=NSFileManager.defaultManager;
    [fm removeItemAtURL:[work URLByAppendingPathComponent:@"pending.plist"] error:nil];
    [fm removeItemAtURL:[work URLByAppendingPathComponent:@"started"] error:nil];
    rmdir(work.fileSystemRepresentation);
}

static BOOL retireFallback(NSURL *app) {
    NSURL *work=fallbackFolder(app);
    NSURL *backup=[work URLByAppendingPathComponent:app.lastPathComponent];
    if(![NSFileManager.defaultManager trashItemAtURL:backup resultingItemURL:nil error:nil]) {
        // This version has already confirmed startup. Let a later start
        // retry cleanup instead of waiting forever for a helper that exited.
        NSURL *marker=[work URLByAppendingPathComponent:@"pending.plist"];
        NSMutableDictionary *pending=[[NSDictionary dictionaryWithContentsOfURL:marker error:nil] mutableCopy];
        pending[@"restart"]=@(NO);
        [pending writeToURL:marker error:nil];
        return NO;
    }
    clearReceipt(work);
    return YES;
}
