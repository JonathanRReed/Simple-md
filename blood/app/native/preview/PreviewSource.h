#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

// Default bounded read for fast previews of multi-megabyte notes.
extern const NSUInteger SMPreviewByteLimit;
// Character budget for Phase 1 so the first screens render at once before resuming the rest.
extern const NSUInteger SMPreviewInitialCharBudget;

// Reads up to `limit` bytes from a regular local file only (never FIFOs, dirs, or symlinks).
NSData * _Nullable SMReadRegularFile(NSURL *url, NSUInteger limit, NSError **error);

@interface SMPreviewSource : NSObject
@property (nonatomic, copy, readonly) NSString *text;
@property (nonatomic, readonly) NSUInteger bytesRead;
@property (nonatomic, readonly) BOOL truncated;
@property (nonatomic, readonly) BOOL invalidUtf8;
@property (nonatomic, readonly) BOOL hasNul;

+ (nullable instancetype)readURL:(NSURL *)url
                           limit:(NSUInteger)byteLimit
                           error:(NSError **)error;

// Strips BOM, closed YAML frontmatter, and (for MDX) leading import/export lines.
- (NSString *)bodyForMDX:(BOOL)isMDX;
@end

NS_ASSUME_NONNULL_END
