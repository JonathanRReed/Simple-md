// A local gap in the NSTextInputClient mirror. Keep AppKit's UTF-16 indexing,
// but move the suffix only when typing moves to another part of the note.
@interface UiEditorBuffer : NSMutableString {
    unichar *units;
    NSUInteger length, gap, spare;
}
@end

@implementation UiEditorBuffer
- (instancetype)initWithCapacity:(NSUInteger)capacity {
    self = [super init];
    if (self) {
        // Reserve address space proportionally for long notes without
        // touching the unused pages.
        NSUInteger room = MAX(8192, MIN(capacity / 16, 2 * 1024 * 1024));
        if (capacity > NSUIntegerMax / sizeof(unichar) - room) return nil;
        spare = capacity + room;
        units = malloc(spare * sizeof(unichar));
        if (!units) return nil;
    }
    return self;
}
- (void)dealloc { free(units); }
- (NSUInteger)length { return length; }
- (unichar)characterAtIndex:(NSUInteger)i {
    if (i >= length) [NSException raise:NSRangeException format:@"Editor index %lu",i];
    return units[i < gap ? i : i + spare];
}
- (void)getCharacters:(unichar *)out range:(NSRange)r {
    if (r.location > length || r.length > length-r.location)
        [NSException raise:NSRangeException format:@"Editor range %@",NSStringFromRange(r)];
    NSUInteger left = r.location < gap ? MIN(gap-r.location,r.length) : 0;
    if (left) memcpy(out,units+r.location,left*sizeof(unichar));
    if (r.length > left) memcpy(out+left,units+r.location+left+spare,(r.length-left)*sizeof(unichar));
}
- (void)replaceCharactersInRange:(NSRange)r withString:(NSString *)s {
    if (r.location > length || r.length > length-r.location)
        [NSException raise:NSRangeException format:@"Editor range %@",NSStringFromRange(r)];
    if (s == self) s = [s copy];
    NSUInteger n = s.length;
    if (n > NSUIntegerMax / sizeof(unichar) - length - 8192)
        [NSException raise:NSMallocException format:@"Editor text too long"];
    if (n > spare+r.length) {
        NSUInteger extra = n - (spare+r.length) + 8192;
        unichar *next = realloc(units,(length+spare+extra)*sizeof(unichar));
        if (!next) [NSException raise:NSMallocException format:@"Editor mirror allocation failed"];
        units = next;
        memmove(units+gap+spare+extra,units+gap+spare,(length-gap)*sizeof(unichar));
        spare += extra;
    }
    if (r.location < gap) memmove(units+r.location+spare,units+r.location,(gap-r.location)*sizeof(unichar));
    if (r.location > gap) memmove(units+gap,units+gap+spare,(r.location-gap)*sizeof(unichar));
    [s getCharacters:units+r.location range:NSMakeRange(0,n)];
    gap = r.location+n;
    length = length-r.length+n;
    spare = spare+r.length-n;
}
@end
