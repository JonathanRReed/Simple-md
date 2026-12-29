// The receiver supplies generated file URLs, never the system pasteboard.
@interface DropSource : NSObject
@property NSArray *urls;
@end
@implementation DropSource
- (id)draggingPasteboard { return self; }
- (NSArray *)readObjectsForClasses:(NSArray *)classes options:(NSDictionary *)options {
    assert([classes containsObject:NSURL.class] && [options[NSPasteboardURLReadingFileURLsOnlyKey] boolValue]);
    return self.urls;
}
@end

@interface DropSurface : NSObject
@end
@implementation DropSurface
- (NSWindow *)window { return (id)recorder.keyWindow; }
@end
@interface EditorSurface : DropSurface
@property int accepted;
@end
@implementation EditorSurface
- (BOOL)performDragOperation:(id<NSDraggingInfo>)info {
    assert([info.draggingPasteboard readObjectsForClasses:@[NSURL.class]
        options:@{NSPasteboardURLReadingFileURLsOnlyKey:@YES}].count>0);
    self.accepted++;
    return YES;
}
@end

uint32_t sm_document_probe(uint64_t host,const uint8_t *action,size_t n,const uint8_t *raw,size_t m) {
    @autoreleasepool {
        NSString *step=text_of(action,n), *value=text_of(raw,m);
        if ([step isEqual:@"record-recents"]) {
            assert(recorder && !recorder.keyWindow);
            recorder.keyWindow=[TestWindow new];
            recorder.keyWindow.delegate=target;
            objc_setAssociatedObject(recorder.keyWindow,&HostKey,@(host),OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            recorder.recentDocumentURLs=[NSMutableArray new];
            return 1;
        }
        if ([step isEqual:@"drop-files"]) {
            DropSource *source=[DropSource new];
            NSMutableArray *urls=[NSMutableArray new];
            for (NSString *path in [value componentsSeparatedByString:@"|"]) {
                assert([path hasPrefix:[@(getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) stringByAppendingString:@"/"]]);
                [urls addObject:[NSURL fileURLWithPath:path]];
            }
            source.urls=urls;
            installDropHandlers(DropSurface.class);
            installDropHandlers(EditorSurface.class);
            EditorSurface *editor=[EditorSurface new];
            assert([editor performDragOperation:(id)source] && editor.accepted==1 && !orders.count);
            NSView *view=(id)[DropSurface new];
            return [view draggingEntered:(id)source]==NSDragOperationCopy && [view performDragOperation:(id)source];
        }
        if ([step isEqual:@"title-path"]) {
            NSURL *url=captionWindow.representedURL;
            fprintf(stderr,"Window title %s for %s\n",captionWindow.title.UTF8String,url.path.UTF8String);
            return [url.path isEqual:value] && [captionWindow.title isEqual:value.lastPathComponent.stringByDeletingPathExtension];
        }
        if ([step isEqual:@"recent-order"]) {
            NSArray *fields=[value componentsSeparatedByString:@"|"];
            // Reading enables the split command. Source disables it.
            assert(find_item(recorder.mainMenu,92).enabled==[fields[0] boolValue]);
            assert(recorder.recentDocumentURLs.count==fields.count-1 && recorder.writes==fields.count-1);
            for (NSUInteger i=1;i<fields.count;i++) {
                assert([[recorder.recentDocumentURLs[i-1] path] isEqual:fields[i]]);
                assert([[recent itemAtIndex:i-1].representedObject isEqual:fields[i]]);
            }
            return 1;
        }
        return 0;
    }
}
