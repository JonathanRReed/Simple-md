#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

// Default bounded read for fast previews of multi-megabyte notes (256 KiB).
extern const NSUInteger SMPreviewByteLimit;

// Reads up to `limit` bytes from a regular local file (O_NOFOLLOW on the file
// itself, allowing normal files inside symlinked parent directories like /tmp).
NSData * _Nullable SMReadRegularFile(NSURL *url, NSUInteger limit, NSError **error);

#ifndef SM_THUMBNAIL_ONLY
@interface SMPreviewSource : NSObject
@property (nonatomic, copy, readonly) NSData *utf8Bytes;
@property (nonatomic, copy, readonly) NSString *text;
@property (nonatomic, readonly) NSUInteger bytesRead;
@property (nonatomic, readonly) BOOL truncated;
@property (nonatomic, readonly) BOOL invalidUtf8;
@property (nonatomic, readonly) BOOL hasNul;

+ (nullable instancetype)readURL:(NSURL *)url
                           limit:(NSUInteger)byteLimit
                           error:(NSError **)error;
@end
#endif

NS_ASSUME_NONNULL_END
