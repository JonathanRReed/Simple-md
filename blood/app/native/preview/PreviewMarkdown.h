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
@property (nonatomic, strong, readonly) NSImage *checkboxOff;
@property (nonatomic, strong, readonly) NSImage *checkboxOn;

+ (instancetype)sharedForDark:(BOOL)dark;
- (NSFont *)headingFontForLevel:(NSUInteger)level;
- (NSFont *)tableFontBold:(BOOL)bold;
@end

// Renders a Markdown/MDX slice into an NSAttributedString matching the app's Read view.
// Sets *timedOut = YES if the deadline expired before finishing.
NSAttributedString *SMRenderMarkdownChunk(NSString *markdown,
                                          BOOL isMDX,
                                          BOOL isContinuation,
                                          BOOL appendTruncatedNotice,
                                          CGFloat contentWidth,
                                          SMPreviewStyleCache *styles,
                                          SMPreviewPictures * _Nullable pictures,
                                          double deadlineMs,
                                          BOOL * _Nullable timedOut);

// Safe literal fallback (used for invalid UTF-8, NUL bytes, or deadline expiration).
NSAttributedString *SMBuildLiteralFallback(SMPreviewSource *source,
                                           SMPreviewStyleCache *styles);

NS_ASSUME_NONNULL_END
