#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface SMThumbnailLine : NSObject
@property (nonatomic, copy, readonly) NSString *text;
@property (nonatomic, readonly) BOOL isCode;
- (instancetype)initWithText:(NSString *)text isCode:(BOOL)isCode;
@end

@interface SMThumbnailCard : NSObject
@property (nonatomic, copy, readonly) NSString *title;
@property (nonatomic, copy, readonly) NSArray<SMThumbnailLine *> *lines;
@property (nonatomic, copy, readonly) NSString *badge;

+ (nullable instancetype)cardForFileURL:(NSURL *)url
                              bytesRead:(NSUInteger * _Nullable)outBytesRead
                                  error:(NSError **)error;

- (void)drawInContext:(CGContextRef)context size:(CGSize)size dark:(BOOL)dark;
@end

NS_ASSUME_NONNULL_END
