#import <AppKit/AppKit.h>
#import <QuickLookUI/QuickLookUI.h>
#import "PreviewColors.h"

NS_ASSUME_NONNULL_BEGIN

@interface BloodPreview : NSViewController <QLPreviewingController>

#ifdef SM_PREVIEW_TESTING
// Headless rendering helpers for local/CI proofs (no window required).
+ (nullable NSAttributedString *)renderAttributedStringForURL:(NSURL *)url
                                                         dark:(BOOL)dark
                                                   deadlineMs:(double)budgetMs
                                                     maxWidth:(CGFloat)maxWidth
                                                        error:(NSError **)error;

+ (nullable NSBitmapImageRep *)renderSnapshotForURL:(NSURL *)url
                                               dark:(BOOL)dark
                                               size:(NSSize)size
                                              error:(NSError **)error;

// Exposes current scroll origin Y and text storage for unit tests.
- (CGFloat)currentScrollYForTesting;
- (NSString *)currentRenderedStringForTesting;
- (void)waitForBackgroundWorkForTesting;
#endif

@end

NS_ASSUME_NONNULL_END
