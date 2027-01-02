#import "PreviewSource.h"
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

const NSUInteger SMPreviewByteLimit = 256 * 1024;

NSData *SMReadRegularFile(NSURL *url, NSUInteger limit, NSError **error) {
    if (!url || !url.isFileURL) {
        if (error) *error = [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadUnsupportedSchemeError userInfo:nil];
        return nil;
    }
    const char *fsPath = url.fileSystemRepresentation;
    if (!fsPath || !fsPath[0]) {
        if (error) *error = [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadInvalidFileNameError userInfo:nil];
        return nil;
    }
    // Use O_NOFOLLOW (not O_NOFOLLOW_ANY) so regular files in directories
    // reached through a symlink (/tmp, /var, linked Documents) remain readable,
    // while symlink files themselves are refused.
    int fd = open(fsPath, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW | O_NOCTTY);
    if (fd < 0) {
        if (error) *error = [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadNoPermissionError userInfo:nil];
        return nil;
    }
    struct stat st;
    if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode)) {
        close(fd);
        if (error) *error = [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadUnsupportedSchemeError userInfo:nil];
        return nil;
    }

    NSUInteger allocHint = limit;
    if (st.st_size >= 0 && (uint64_t)st.st_size < limit) {
        allocHint = (NSUInteger)st.st_size;
    }
    NSMutableData *buf = [NSMutableData dataWithCapacity:allocHint];
    uint8_t chunk[32768];
    while (buf.length < limit) {
        NSUInteger want = limit - buf.length;
        if (want > sizeof(chunk)) want = sizeof(chunk);
        ssize_t n = read(fd, chunk, want);
        if (n > 0) {
            [buf appendBytes:chunk length:(NSUInteger)n];
        } else if (n == 0) {
            break;
        } else if (errno == EINTR) {
            continue;
        } else {
            close(fd);
            if (error) *error = [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadUnknownError userInfo:nil];
            return nil;
        }
    }
    close(fd);
    return buf;
}

#ifndef SM_THUMBNAIL_ONLY
// Trim a truncated buffer at the last complete UTF-8 scalar boundary when the
// lookahead byte shows a valid multi-byte sequence was split by the byte cap.
static NSUInteger utf8PrefixEnd(const uint8_t *bytes, NSUInteger size, NSUInteger totalCount) {
    if (size == 0 || totalCount <= size) return size;
    NSUInteger lead = size - 1;
    NSUInteger floorIdx = size > 3 ? size - 3 : 0;
    while (lead > floorIdx && (bytes[lead] & 0xC0) == 0x80) {
        lead--;
    }
    uint8_t b = bytes[lead];
    NSUInteger seqLen = 1;
    if (b >= 0xC2 && b <= 0xDF) seqLen = 2;
    else if (b >= 0xE0 && b <= 0xEF) seqLen = 3;
    else if (b >= 0xF0 && b <= 0xF4) seqLen = 4;

    if (size - lead >= seqLen) return size;
    for (NSUInteger i = lead + 1; i <= size; i++) {
        uint8_t c = bytes[i];
        if (c < 0x80 || c > 0xBF) return size;
        if (i == lead + 1) {
            if ((b == 0xE0 && c < 0xA0) ||
                (b == 0xED && c > 0x9F) ||
                (b == 0xF0 && c < 0x90) ||
                (b == 0xF4 && c > 0x8F)) {
                return size;
            }
        }
    }
    return lead;
}

static NSString *decodeLossyUTF8(const uint8_t *bytes, NSUInteger len) {
    NSMutableString *out = [NSMutableString stringWithCapacity:len];
    NSUInteger i = 0;
    while (i < len) {
        uint8_t b = bytes[i];
        if (b == 0) {
            [out appendString:@"\uFFFD"];
            i++;
            continue;
        }
        if (b < 0x80) {
            NSUInteger start = i;
            while (i < len && bytes[i] > 0 && bytes[i] < 0x80) i++;
            NSString *ascii = [[NSString alloc] initWithBytes:bytes + start
                                                       length:i - start
                                                     encoding:NSASCIIStringEncoding];
            if (ascii) [out appendString:ascii];
            continue;
        }
        NSUInteger seqLen = 0;
        if (b >= 0xC2 && b <= 0xDF) seqLen = 2;
        else if (b >= 0xE0 && b <= 0xEF) seqLen = 3;
        else if (b >= 0xF0 && b <= 0xF4) seqLen = 4;

        BOOL valid = (seqLen > 0 && i + seqLen <= len);
        if (valid) {
            for (NSUInteger k = 1; k < seqLen; k++) {
                uint8_t c = bytes[i + k];
                if ((c & 0xC0) != 0x80) { valid = NO; break; }
                if (k == 1) {
                    if ((b == 0xE0 && c < 0xA0) ||
                        (b == 0xED && c > 0x9F) ||
                        (b == 0xF0 && c < 0x90) ||
                        (b == 0xF4 && c > 0x8F)) {
                        valid = NO;
                        break;
                    }
                }
            }
        }
        if (valid) {
            NSString *ch = [[NSString alloc] initWithBytes:bytes + i
                                                    length:seqLen
                                                  encoding:NSUTF8StringEncoding];
            [out appendString:ch ?: @"\uFFFD"];
            i += seqLen;
        } else {
            [out appendString:@"\uFFFD"];
            i++;
        }
    }
    return out;
}

@implementation SMPreviewSource

- (instancetype)initWithUTF8Bytes:(NSData *)utf8Bytes
                             text:(NSString *)text
                        bytesRead:(NSUInteger)bytesRead
                        truncated:(BOOL)truncated
                      invalidUtf8:(BOOL)invalidUtf8
                           hasNul:(BOOL)hasNul {
    if ((self = [super init])) {
        _utf8Bytes = [utf8Bytes copy];
        _text = [text copy];
        _bytesRead = bytesRead;
        _truncated = truncated;
        _invalidUtf8 = invalidUtf8;
        _hasNul = hasNul;
    }
    return self;
}

+ (nullable instancetype)readURL:(NSURL *)url
                           limit:(NSUInteger)byteLimit
                           error:(NSError **)error {
    NSData *raw = SMReadRegularFile(url, byteLimit + 1, error);
    if (!raw) return nil;

    const uint8_t *bytes = (const uint8_t *)raw.bytes;
    BOOL truncated = raw.length > byteLimit;
    NSUInteger size = truncated ? byteLimit : raw.length;
    BOOL hasNul = (size > 0 && memchr(bytes, 0, size) != NULL);
    NSUInteger end = truncated ? utf8PrefixEnd(bytes, size, raw.length) : size;

    NSData *slice = [NSData dataWithBytes:bytes length:end];
    NSString *strict = nil;
    if (!hasNul) {
        strict = [[NSString alloc] initWithBytes:bytes length:end encoding:NSUTF8StringEncoding];
    }
    BOOL invalidUtf8 = (strict == nil);
    NSString *text = strict ?: decodeLossyUTF8(bytes, end);
    return [[self alloc] initWithUTF8Bytes:slice
                                      text:text
                                 bytesRead:end
                                 truncated:truncated
                               invalidUtf8:invalidUtf8
                                    hasNul:hasNul];
}

@end
#endif
