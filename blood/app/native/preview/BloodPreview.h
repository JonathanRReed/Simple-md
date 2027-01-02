#import <AppKit/AppKit.h>
#import <QuickLookUI/QuickLookUI.h>
#import "PreviewColors.h"

NS_ASSUME_NONNULL_BEGIN

@interface BloodPreview : NSViewController <QLPreviewingController>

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

// Drains any pending background Phase 2 work (used by TSan and concurrency tests).
- (void)waitForBackgroundWorkForTesting;

// Returns the current text storage string (used by concurrency / failed-read tests).
- (NSString *)currentRenderedStringForTesting;

@end

NS_ASSUME_NONNULL_END
