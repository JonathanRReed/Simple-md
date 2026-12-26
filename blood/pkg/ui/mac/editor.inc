#include "editor_buffer.inc"
// Main-thread bridge. The box belongs to MacClient.
static uint64_t query(UiMetalView *v, int op, NSRange r, float *rect) {
    return v.editorRequest(v.editorBox, op, r.location, r.length, 0, 0, 0,
                                   NULL, 0, NULL, 0, rect, rect ? 4 : 0);
}

uint64_t blood_ui_editor_attach(uint64_t host, uint64_t box, const void *bytes, uint64_t n, UiEditorRequest callback) {
    BORROW_SHELL(s, host);
    if (!s || !callback || !NSThread.isMainThread) return 0;
    UiMetalView *v = (UiMetalView *)s->metal_view;
    if (!v && s->headless && box) {
        v = [[UiMetalView alloc] initWithFrame:NSMakeRect(0, 0, s->w_pt, s->h_pt)];
        v.shellHandle = host;
        s->metal_view = v;
    }
    if (!v || (box && v.editorBox)) return 0;
    NSString *initial = box ? [[NSString alloc] initWithBytes:bytes length:n encoding:NSUTF8StringEncoding] : nil;
    if (box && !initial) return 0;
    v.buffer = box ? [[UiEditorBuffer alloc] initWithCapacity:initial.length] : nil;
    if (box) [v.buffer appendString:initial];
    if (box && !v.buffer) return 0;
    v.editorRequest = box ? callback : NULL;
    v.editorBox = box;
    if (!box && s->headless) s->metal_view = nil;
    return 1;
}

NSView *blood_ui_editor_view(uint64_t host) {
    BORROW_SHELL(s, host);
    return s ? s->metal_view : nil;
}

// Hidden documents keep their UTF-16 mirrors for disk changes and pending
// edits. Only the selected document has a callback on the input view.
static NSMutableDictionary<NSNumber *, NSMutableString *> *parked;
static UiEditorRequest request;
static NSMutableString *editor_buffer(uint64_t host) {
    // Slot zero is reserved by ui_host_table.
    if (!(host & 0xffff)) return parked[@(host)];
    return ((UiMetalView *)blood_ui_editor_view(host)).buffer;
}

uint64_t blood_ui_editor_park(uint64_t host) {
    @autoreleasepool {
        UiMetalView *v = (UiMetalView *)blood_ui_editor_view(host);
        if (v.editorBox && v.hasMarkedText) {
            [v editorBlur];
            [v.inputContext discardMarkedText];
        }
        if (!parked) parked = [NSMutableDictionary new];
        static uint64_t serial;
        uint64_t key = ++serial << 16;
        parked[@(key)] = v.buffer;
        request = v.editorRequest;
        v.editorBox = 0;
        v.editorRequest = NULL;
        v.buffer = nil;
        return key;
    }
}

void blood_ui_editor_resume(uint64_t host, uint64_t key, uint64_t box) {
    @autoreleasepool {
        if (host) {
            BORROW_SHELL(s, host);
            if (!s) return;
            if (s->headless && !s->metal_view) {
                UiMetalView *view = [[UiMetalView alloc] initWithFrame:NSMakeRect(0, 0, s->w_pt, s->h_pt)];
                view.shellHandle = host;
                s->metal_view = view;
            }
            UiMetalView *v = (UiMetalView *)s->metal_view;
            v.buffer = parked[@(key)];
            v.editorRequest = request;
            v.editorBox = box;
            [v.inputContext invalidateCharacterCoordinates];
        }
        [parked removeObjectForKey:@(key)];
    }
}

uint64_t blood_ui_editor_boundary(uint64_t host, uint64_t at) {
    NSString *s = editor_buffer(host);
    if (at == 0 || at == s.length) return 1;
    if (at > s.length) return 0;
    unichar c = [s characterAtIndex:at];
    return !CFStringIsSurrogateLowCharacter(c) && !(c == '\n' && [s characterAtIndex:at-1] == '\r');
}

uint64_t blood_ui_editor_splice(uint64_t host, uint64_t at, uint64_t len, const void *bytes, uint64_t n) {
    NSMutableString *s = editor_buffer(host);
    NSString *value = [[NSString alloc] initWithBytes:bytes length:n encoding:NSUTF8StringEncoding];
    if (!value || at > s.length || len > s.length - at) return 0;
    [s replaceCharactersInRange:NSMakeRange(at, len) withString:value];
    return 1;
}

uint64_t blood_ui_editor_read(uint64_t host, uint64_t at, uint64_t len, void *out, uint64_t cap) {
    NSString *s = editor_buffer(host);
    NSUInteger n = 0;
    if (len && ![s getBytes:out maxLength:cap usedLength:&n encoding:NSUTF8StringEncoding
                options:0 range:NSMakeRange(at, len) remainingRange:NULL]) return UINT64_MAX;
    return n;
}

uint64_t blood_ui_editor_notify(uint64_t host, uint64_t flags) {
    UiMetalView *v = (UiMetalView *)blood_ui_editor_view(host);
    if (v.window) {
        if (flags & 1) NSAccessibilityPostNotification(v, NSAccessibilityValueChangedNotification);
        if (flags & 2) NSAccessibilityPostNotification(v, NSAccessibilitySelectedTextChangedNotification);
        [v.inputContext invalidateCharacterCoordinates];
    }
    return 1;
}

static void editor_send(UiMetalView *v, int op, id input, NSRange sel, NSRange r) {
    NSString *s = plain_string_from_ime(input);
    NSData *data = [s dataUsingEncoding:NSUTF8StringEncoding];
    if (!data) { NSLog(@"Invalid UTF-16 input"); NSBeep(); return; }
    NSMutableData *runs = [NSMutableData data];
    if (op == 2 && [input isKindOfClass:NSAttributedString.class]) {
        [input enumerateAttributesInRange:NSMakeRange(0, s.length) options:0 usingBlock:
            ^(NSDictionary *a, NSRange part, BOOL *stop) {
                (void)stop;
                uint64_t fields[] = {part.location, part.length, [a[NSUnderlineStyleAttributeName] unsignedLongLongValue],
                    [a[NSMarkedClauseSegmentAttributeName] unsignedLongLongValue]};
                [runs appendBytes:fields length:sizeof(fields)];
            }];
    }
    if (sel.location == NSNotFound) sel = NSMakeRange(s.length, 0);
    uint64_t ok = v.editorRequest(v.editorBox, op, r.location, r.length, sel.location, sel.length,
        s.length, data.bytes, data.length, runs.bytes, runs.length / 8, NULL, 0);
    if (!ok) NSLog(@"Editor retained refused input for range %@", NSStringFromRange(r));
    BORROW_SHELL(shell, v.shellHandle);
    if (!shell) return;
    shell->ime_handled_key = true;
    shell->ime_key_repeat = false;
    if (ok) blood_ui_editor_notify(v.shellHandle, op == 5 ? 2 : 3);
    if (!shell->headless && !shell->ime_in_key && !tl_live_poll.in_appkit_send) post_wakeup_event();
}

static NSRect editor_rect(UiMetalView *v, NSRange r, NSRangePointer actual, int op) {
    float rect[4] = {};
    NSUInteger end = query(v, op, r, rect);
    if (actual) *actual = end == NSNotFound ? NSMakeRange(NSNotFound, 0) : NSMakeRange(r.location, end - r.location);
    if (end == NSNotFound) return NSZeroRect;
    BORROW_SHELL(s, v.shellHandle);
    CGFloat scale = s && s->ui_scale > 0 ? s->ui_scale : 1;
    NSRect local = NSMakeRect(rect[0]*scale, rect[1]*scale, rect[2]*scale, rect[3]*scale);
    return v.window ? [v.window convertRectToScreen:[v convertRect:local toView:nil]] : local;
}

uint64_t blood_ui_editor_line(uint64_t host, uint64_t at) {
    NSString *s = editor_buffer(host);
    NSUInteger end, contents;
    [s getLineStart:NULL end:&end contentsEnd:&contents forRange:NSMakeRange(at, 0)];
    return end > contents ? end : NSNotFound;
}

// Preserve the UTF-16 mirror across a Read interval. The main thread owns
// both the callback box and the corresponding buffer until detach.
uint64_t blood_ui_editor_activate(uint64_t host, uint64_t box) {
    UiMetalView *v = (UiMetalView *)blood_ui_editor_view(host);
    if (!NSThread.isMainThread || !v.buffer || !v.editorRequest || (box && v.editorBox)) return 0;
    v.editorBox = box;
    return 1;
}
