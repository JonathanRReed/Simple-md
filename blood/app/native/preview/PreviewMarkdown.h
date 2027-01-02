#import <AppKit/AppKit.h>
#import "PreviewColors.h"
#import "PreviewPictures.h"
#import "PreviewSource.h"

NS_ASSUME_NONNULL_BEGIN

// Custom paragraph/run attributes painted by SMPreviewLayoutManager.
extern NSAttributedStringKey const SMCodeBlockAttributeName;
extern NSAttributedStringKey const SMQuoteDepthAttributeName;
extern NSAttributedStringKey const SMQuoteAlertAttributeName;
extern NSAttributedStringKey const SMRuleBlockAttributeName;

double SMPreviewNowMs(void);

// Immutable after initialization; safe to read concurrently from main thread and bgQueue.
@interface SMPreviewStyleCache : NSObject
@property (nonatomic, readonly) SMPreviewPalette palette;
@property (nonatomic, readonly) BOOL dark;
@property (nonatomic, strong, readonly) NSFont *bodyFont;
@property (nonatomic, strong, readonly) NSFont *boldFont;
@property (nonatomic, strong, readonly) NSFont *italicFont;
@property (nonatomic, strong, readonly) NSFont *boldItalicFont;
@property (nonatomic, strong, readonly) NSFont *codeFont;
@property (nonatomic, strong, readonly) NSFont *inlineCodeFont;
@property (nonatomic, strong, readonly) NSFont *labelFont;
@property (nonatomic, strong, readonly) NSFont *labelBoldFont;
@property (nonatomic, strong, readonly) NSColor *pageColor;
@property (nonatomic, strong, readonly) NSColor *textColor;
@property (nonatomic, strong, readonly) NSColor *mutedColor;
@property (nonatomic, strong, readonly) NSColor *codeBackColor;
@property (nonatomic, strong, readonly) NSColor *tableHeadColor;
@property (nonatomic, strong, readonly) NSColor *borderColor;
@property (nonatomic, strong, readonly) NSColor *linkColor;
@property (nonatomic, strong, readonly) NSColor *accentColor;
@property (nonatomic, strong, readonly) NSColor *selectColor;
@property (nonatomic, strong, readonly) NSColor *kwColor;
@property (nonatomic, strong, readonly) NSColor *strColor;
@property (nonatomic, strong, readonly) NSColor *numColor;
@property (nonatomic, strong, readonly) NSColor *funcColor;
@property (nonatomic, strong, readonly) NSColor *typeColor;
@property (nonatomic, strong, readonly) NSColor *commentColor;

+ (instancetype)sharedForDark:(BOOL)dark;
- (NSFont *)headingFontForLevel:(NSUInteger)level;
- (NSFont *)tableFontBold:(BOOL)bold;
// Returns a fresh thread-safe NSImage backed by an immutable CGImage.
- (NSImage *)makeCheckboxImageChecked:(BOOL)checked;
@end

// Resumable single-pass block parser. Stopping after a completed block and resuming
// produces an attributed string identical (attribute-for-attribute) to one-step parsing.
@interface SMMarkdownParser : NSObject
@property (nonatomic, readonly) BOOL isFinished;

- (instancetype)initWithBody:(NSString *)body
                       isMDX:(BOOL)isMDX
                   truncated:(BOOL)truncated
                contentWidth:(CGFloat)contentWidth
                      styles:(SMPreviewStyleCache *)styles
                    pictures:(nullable SMPreviewPictures *)pictures;

// Parses complete blocks until `charBudget` characters are emitted, EOF, or `deadlineMs`.
// Pass NSUIntegerMax for `charBudget` to parse all remaining blocks.
- (NSAttributedString *)parseNextWithCharBudget:(NSUInteger)charBudget
                                     deadlineMs:(double)deadlineMs
                                       timedOut:(BOOL * _Nullable)timedOut;
@end

// Safe literal fallback (used for invalid UTF-8, NUL bytes, or deadline expiration).
NSAttributedString *SMBuildLiteralFallback(SMPreviewSource *source,
                                           SMPreviewStyleCache *styles);

NS_ASSUME_NONNULL_END
