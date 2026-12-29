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
// Decode UTF-8 directly into the suffix (gap = 0) so opening avoids a second
// full-document NSString and typing at the start of a huge note moves zero bytes.
- (instancetype)initWithUTF8Bytes:(const uint8_t *)src length:(size_t)n {
    self = [super init];
    if (!self) return nil;
    if (n && !src) return nil;
    size_t i = 0, utf16 = 0;
    while (i < n) {
        if (i + 8 <= n) {
            uint64_t chunk;
            memcpy(&chunk, src + i, 8);
            if (!(chunk & 0x8080808080808080ULL)) { i += 8; utf16 += 8; continue; }
        }
        uint8_t b0 = src[i];
        if (b0 < 0x80) { i++; utf16++; continue; }
        if (b0 >= 0xC2 && b0 <= 0xDF) {
            if (i + 1 >= n || (src[i + 1] & 0xC0) != 0x80) return nil;
            i += 2; utf16++;
        } else if (b0 >= 0xE0 && b0 <= 0xEF) {
            if (i + 2 >= n) return nil;
            uint8_t b1 = src[i + 1], b2 = src[i + 2];
            if ((b1 & 0xC0) != 0x80 || (b2 & 0xC0) != 0x80) return nil;
            if ((b0 == 0xE0 && b1 < 0xA0) || (b0 == 0xED && b1 >= 0xA0)) return nil;
            i += 3; utf16++;
        } else if (b0 >= 0xF0 && b0 <= 0xF4) {
            if (i + 3 >= n) return nil;
            uint8_t b1 = src[i + 1], b2 = src[i + 2], b3 = src[i + 3];
            if ((b1 & 0xC0) != 0x80 || (b2 & 0xC0) != 0x80 || (b3 & 0xC0) != 0x80) return nil;
            if ((b0 == 0xF0 && b1 < 0x90) || (b0 == 0xF4 && b1 >= 0x90)) return nil;
            i += 4; utf16 += 2;
        } else return nil;
    }
    NSUInteger room = MAX(8192, MIN(utf16 / 16, 2 * 1024 * 1024));
    if (utf16 > NSUIntegerMax / sizeof(unichar) - room) return nil;
    units = malloc((utf16 + room) * sizeof(unichar));
    if (!units) return nil;
    gap = 0;
    spare = room;
    length = utf16;
    unichar *dst = units + spare;
    if (utf16 == n) {
        for (size_t k = 0; k < n; k++) dst[k] = src[k];
    } else {
        size_t o = 0;
        for (size_t k = 0; k < n;) {
            uint8_t b0 = src[k];
            if (b0 < 0x80) { dst[o++] = b0; k++; }
            else if (b0 <= 0xDF) {
                dst[o++] = (unichar)(((b0 & 0x1Fu) << 6) | (src[k + 1] & 0x3Fu));
                k += 2;
            } else if (b0 <= 0xEF) {
                dst[o++] = (unichar)(((b0 & 0x0Fu) << 12) | ((src[k + 1] & 0x3Fu) << 6) | (src[k + 2] & 0x3Fu));
                k += 3;
            } else {
                uint32_t cp = ((uint32_t)(b0 & 0x07u) << 18) | ((uint32_t)(src[k + 1] & 0x3Fu) << 12) |
                              ((uint32_t)(src[k + 2] & 0x3Fu) << 6) | (uint32_t)(src[k + 3] & 0x3Fu);
                cp -= 0x10000u;
                dst[o++] = (unichar)(0xD800u + (cp >> 10));
                dst[o++] = (unichar)(0xDC00u + (cp & 0x3FFu));
                k += 4;
            }
        }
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
