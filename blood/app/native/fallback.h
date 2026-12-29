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
    if(![NSFileManager.defaultManager trashItemAtURL:backup resultingItemURL:nil error:nil]) return NO;
    clearReceipt(work);
    return YES;
}
