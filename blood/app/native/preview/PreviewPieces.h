#import <AppKit/AppKit.h>
#import "PreviewColors.h"
#import "PreviewPictures.h"
#import "PreviewSource.h"
#include <stdint.h>
#include <stddef.h>

NS_ASSUME_NONNULL_BEGIN

// Exported by shared libBloodPreview.dylib (built from blood/pkg/preview + pkg/markdown).
extern uint64_t sm_preview_parse(const uint8_t *src, size_t len, uint32_t flags, uint8_t *out, size_t cap);
extern uint64_t sm_preview_thumb(const uint8_t *src, size_t len, uint32_t flags, uint8_t *out, size_t cap);
extern int32_t blood_thread_enter(void);
extern void blood_thread_leave(void);

// Custom attributed-string attributes drawn by SMPreviewLayoutManager.
extern NSAttributedStringKey const SMCodeBlockAttributeName;
extern NSAttributedStringKey const SMInlineCodeAttributeName;
extern NSAttributedStringKey const SMQuoteDepthAttributeName;
extern NSAttributedStringKey const SMQuoteAlertAttributeName;
extern NSAttributedStringKey const SMRuleBlockAttributeName;

double SMPreviewNowMs(void);

// Immutable, eagerly-initialized typography & color cache for Editorial Light/Dark.
@interface SMPreviewStyleCache : NSObject
@property (nonatomic, readonly) BOOL dark;
@property (nonatomic, readonly) SMPreviewPalette palette;
@property (nonatomic, strong, readonly) NSColor *pageColor;
@property (nonatomic, strong, readonly) NSColor *textColor;
@property (nonatomic, strong, readonly) NSColor *mutedColor;
@property (nonatomic, strong, readonly) NSColor *codeBackColor;
@property (nonatomic, strong, readonly) NSColor *tableHeadColor;
@property (nonatomic, strong, readonly) NSColor *borderColor;
@property (nonatomic, strong, readonly) NSColor *linkColor;
@property (nonatomic, strong, readonly) NSColor *accentColor;

@property (nonatomic, strong, readonly) NSFont *bodyFont;
@property (nonatomic, strong, readonly) NSFont *boldFont;
@property (nonatomic, strong, readonly) NSFont *italicFont;
@property (nonatomic, strong, readonly) NSFont *boldItalicFont;
@property (nonatomic, strong, readonly) NSFont *inlineCodeFont;
@property (nonatomic, strong, readonly) NSFont *codeBlockFont;
@property (nonatomic, strong, readonly) NSFont *labelFont;
@property (nonatomic, strong, readonly) NSFont *supFont;

+ (instancetype)sharedForDark:(BOOL)dark;
- (NSFont *)headingFontForLevel:(NSInteger)level;
- (NSFont *)headingFontForLevel:(NSInteger)level italic:(BOOL)italic;
@end

// Literal monospace fallback for invalid UTF-8 / binary notes.
NSAttributedString *SMBuildLiteralFallback(SMPreviewSource *source, SMPreviewStyleCache *styles);

// Decodes a validated SMPV v1 wire stream into an NSAttributedString (Editorial Light/Dark).
NSAttributedString *SMBuildAttributedStringFromWire(const uint8_t *wire,
                                                    size_t wireLen,
                                                    CGFloat contentWidth,
                                                    SMPreviewStyleCache *styles,
                                                    SMPreviewPictures * _Nullable pictures);

// Parses raw UTF-8 Markdown/MDX through libBloodPreview.dylib (`pkg/markdown`)
// and builds the attributed string. Thread-safe via blood_thread_enter/leave.
NSAttributedString *SMRenderPreviewFromSource(SMPreviewSource *source,
                                              BOOL isMDX,
                                              CGFloat contentWidth,
                                              SMPreviewStyleCache *styles,
                                              SMPreviewPictures * _Nullable pictures);

NS_ASSUME_NONNULL_END
