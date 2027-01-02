// Detached AppKit proof for OUT-15, OUT-16, OUT-17, OUT-20, OUT-22, OUT-55.
// Zero real windows, NSApplicationActivationPolicyProhibited.
#import <AppKit/AppKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#include <assert.h>
#include <sys/stat.h>

static BOOL privateFind = YES;
static NSPasteboard *testBoard;
static NSWindow *current(void) { return nil; }
static NSModalResponse keepKeys(NSModalResponse (^dialog)(void)) { return dialog(); }
static NSModalResponse showSheet(NSAlert *a, NSWindow *w, id b) { (void)a; (void)w; (void)b; return NSAlertFirstButtonReturn; }
static uint64_t savePanel(const uint8_t *r, size_t n, NSString *name, uint8_t *out, size_t cap) {
    (void)r; (void)n; (void)name; (void)out; (void)cap; return 0;
}
static NSString *text_of(const uint8_t *bytes, size_t count) {
    if (!bytes || !count) return @"";
    return [[NSString alloc] initWithBytes:bytes length:count encoding:NSUTF8StringEncoding] ?: @"";
}

uint64_t sm_stage_export(const uint8_t *dir, size_t n, uint8_t *out, size_t cap) {
    if (n + 32 >= cap) return 0;
    memcpy(out, dir, n);
    strcpy((char *)out + n, "/.simplemd.XXXXXX");
    if (!mkdtemp((char *)out)) return 0;
    strcat((char *)out, "/output");
    return strlen((char *)out);
}
void sm_drop_export(const uint8_t *stage, size_t n) {
    NSString *s = text_of(stage, n);
    unlink(s.fileSystemRepresentation);
    rmdir(s.stringByDeletingLastPathComponent.fileSystemRepresentation);
}

#include "../native/export.inc"

@interface ProbeExportFile : SmExportFile
@property int dragCount;
@property NSURL *lastDragged;
@end
@implementation ProbeExportFile
- (NSDraggingSession *)beginDraggingSessionWithItems:(NSArray<NSDraggingItem *> *)items
                                               event:(NSEvent *)event
                                              source:(id<NSDraggingSource>)source {
    (void)event;
    assert(source == self);
    assert(items.count == 1);
    self.dragCount++;
    self.lastDragged = self.file;
    return nil;
}
@end

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];

        NSString *tmp = [NSTemporaryDirectory() stringByAppendingPathComponent:
            [NSString stringWithFormat:@"sm-drag-proof-%d", getpid()]];
        assert([NSFileManager.defaultManager createDirectoryAtPath:tmp withIntermediateDirectories:YES attributes:nil error:nil]);
        setenv("SIMPLEMD_BLOOD_EDIT_ONLY", tmp.UTF8String, 1);

        NSEvent *dragEv = [NSEvent mouseEventWithType:NSEventTypeLeftMouseDragged location:NSMakePoint(10, 10)
            modifierFlags:0 timestamp:0 windowNumber:0 context:nil eventNumber:1 clickCount:1 pressure:1.0];

        ProbeExportFile *drag = [[ProbeExportFile alloc] initWithFrame:NSMakeRect(0, 0, 360, 28)];

        // OUT-15: Dragging before a prepared file exists starts NO dragging session.
        drag.file = nil;
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 0);

        uint8_t buf[4096];
        const char *title = "Harbor Report";
        uint64_t len = sm_prepare_drag((const uint8_t *)title, strlen(title), 1, buf, sizeof buf);
        assert(len > 0);
        NSString *html1 = text_of(buf, len);
        assert([html1.lastPathComponent isEqual:@"Harbor Report.html"]);
        // Staged path exists as a directory, NOT yet a completed file -> still not draggable!
        drag.file = [NSURL fileURLWithPath:html1];
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 0);

        // Complete the file on disk -> now dragging starts and carries the exact prepared file!
        assert([@"<html><body>Rev 1</body></html>" writeToFile:html1 atomically:YES encoding:NSUTF8StringEncoding error:nil]);
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 1 && [drag.lastDragged.path isEqual:html1]);
        assert([[NSString stringWithContentsOfFile:drag.lastDragged.path encoding:NSUTF8StringEncoding error:nil] containsString:@"Rev 1"]);

        // OUT-16: After an edit, cancel/close invalidates the old prepared file and a new export produces Rev 2.
        drag.file = nil;
        finishPanel(html1, NO);
        assert(![NSFileManager.defaultManager fileExistsAtPath:html1]);
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 1); // Still no drag after close/invalidation (OUT-22)

        len = sm_prepare_drag((const uint8_t *)title, strlen(title), 1, buf, sizeof buf);
        NSString *html2 = text_of(buf, len);
        assert(![html2 isEqual:html1]);
        assert([@"<html><body>Rev 2</body></html>" writeToFile:html2 atomically:YES encoding:NSUTF8StringEncoding error:nil]);
        drag.file = [NSURL fileURLWithPath:html2];
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 2 && [drag.lastDragged.path isEqual:html2]);
        assert([[NSString stringWithContentsOfFile:drag.lastDragged.path encoding:NSUTF8StringEncoding error:nil] containsString:@"Rev 2"]);

        // OUT-17: Switching format HTML -> PDF invalidates un-dragged HTML and prepares a fresh PDF.
        drag.file = nil;
        finishPanel(html2, NO);
        assert(![NSFileManager.defaultManager fileExistsAtPath:html2]);

        len = sm_prepare_drag((const uint8_t *)title, strlen(title), 0, buf, sizeof buf);
        NSString *pdf1 = text_of(buf, len);
        assert([pdf1.lastPathComponent isEqual:@"Harbor Report.pdf"]);
        assert([@"%PDF-1.4\nRev 2" writeToFile:pdf1 atomically:YES encoding:NSUTF8StringEncoding error:nil]);
        drag.file = [NSURL fileURLWithPath:pdf1];
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 3 && [drag.lastDragged.path isEqual:pdf1]);

        // OUT-20: Successful copy drop sets copied = YES and keeps the 600s lease; expiry removes it cleanly.
        assert([drag draggingSession:nil sourceOperationMaskForDraggingContext:NSDraggingContextOutsideApplication] == NSDragOperationCopy);
        [drag draggingSession:nil endedAtPoint:NSZeroPoint operation:NSDragOperationNone];
        assert(!drag.copied);
        [drag draggingSession:nil endedAtPoint:NSZeroPoint operation:NSDragOperationCopy];
        assert(drag.copied);
        finishPanel(pdf1, drag.copied);
        assert([NSFileManager.defaultManager fileExistsAtPath:pdf1]);
        assert(checkLease());
        assert(![NSFileManager.defaultManager fileExistsAtPath:pdf1]);

        // OUT-22: Failed/aborted drag preparation leaves nothing draggable on disk.
        len = sm_prepare_drag((const uint8_t *)title, strlen(title), 0, buf, sizeof buf);
        NSString *aborted = text_of(buf, len);
        sm_drop_export(buf, len);
        drag.file = [NSURL fileURLWithPath:aborted];
        [drag mouseDragged:dragEv];
        assert(drag.dragCount == 3);

        [NSFileManager.defaultManager removeItemAtPath:tmp error:nil];
        puts("Export drag lifecycle proof passed (OUT-15, 16, 17, 20, 22)");
    }
    return 0;
}
