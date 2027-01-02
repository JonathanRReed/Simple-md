#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#import "PreviewColors.h"

NS_ASSUME_NONNULL_BEGIN

@interface SMPreviewPictures : NSObject
@property (nonatomic, readonly) NSUInteger remainingBytes;
@property (nonatomic, readonly) NSUInteger remainingPixels;
@property (nonatomic) double deadlineMs;

- (instancetype)initWithFolder:(nullable NSURL *)folder
                          dark:(BOOL)dark
                    deadlineMs:(double)deadlineMs;

// YES when `#gh-light-mode-only` or `#gh-dark-mode-only` hides this image in current mode.
- (BOOL)isHiddenTarget:(NSString *)rawTarget;

// Loads a local relative raster image (PNG/JPEG/GIF/WebP) within byte/pixel/time budgets.
// Never makes network requests or traverses outside `folder`.
- (nullable NSImage *)loadLocalImageForTarget:(NSString *)rawTarget nowMs:(double)nowMs;

// Quiet empty frame used whenever an image cannot be read (sandbox EPERM, remote URL, missing).
+ (NSImage *)quietEmptyFrameWithLabel:(NSString *)label
                             maxWidth:(CGFloat)maxWidth
                              palette:(SMPreviewPalette)palette;
@end

NS_ASSUME_NONNULL_END
