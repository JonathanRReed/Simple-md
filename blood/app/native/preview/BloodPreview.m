#import "BloodPreview.h"
#import "PreviewMarkdown.h"
#import "PreviewPictures.h"
#import "PreviewSource.h"

// MARK: - Custom Layout Manager for Code Cards, Blockquote Bars, and Rules

@interface SMPreviewLayoutManager : NSLayoutManager
@property (nonatomic) BOOL dark;
@end

@implementation SMPreviewLayoutManager

- (void)drawBackgroundForGlyphRange:(NSRange)glyphsToShow atPoint:(NSPoint)origin {
    [super drawBackgroundForGlyphRange:glyphsToShow atPoint:origin];

    NSTextStorage *storage = self.textStorage;
    if (!storage || storage.length == 0 || glyphsToShow.length == 0) return;

    NSRange charRange = [self characterRangeForGlyphRange:glyphsToShow actualGlyphRange:NULL];
    if (charRange.location == NSNotFound || charRange.length == 0) return;

    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:self.dark];
    NSTextContainer *tc = self.textContainers.firstObject;
    CGFloat containerWidth = tc ? tc.containerSize.width : 640.0;

    // 1. Code block rounded cards
    [storage enumerateAttribute:SMCodeBlockAttributeName
                        inRange:charRange
                        options:0
                     usingBlock:^(id value, NSRange range, BOOL *stop) {
        if (!value) return;
        NSRange gRange = [self glyphRangeForCharacterRange:range actualCharacterRange:NULL];
        if (gRange.length == 0) return;
        __block CGFloat minY = CGFLOAT_MAX;
        __block CGFloat maxY = -CGFLOAT_MAX;
        __block CGFloat maxW = containerWidth;
        [self enumerateLineFragmentsForGlyphRange:gRange
                                       usingBlock:^(NSRect rect, NSRect usedRect, NSTextContainer *c, NSRange gr, BOOL *s) {
            NSRange cr = [self characterRangeForGlyphRange:gr actualGlyphRange:NULL];
            NSParagraphStyle *ps = (cr.location < storage.length)
                ? [storage attribute:NSParagraphStyleAttributeName atIndex:cr.location effectiveRange:NULL]
                : nil;
            CGFloat top = usedRect.origin.y;
            CGFloat bot = NSMaxY(usedRect);
            // Exclude paragraphSpacingBefore on first line and paragraphSpacing on last line.
            if (ps && gr.location == gRange.location && ps.paragraphSpacingBefore > 0 && rect.size.height > ps.paragraphSpacingBefore) {
                top = MAX(top, rect.origin.y + ps.paragraphSpacingBefore);
            }
            if (ps && NSMaxRange(gr) == NSMaxRange(gRange) && ps.paragraphSpacing > 0) {
                bot = MIN(bot, NSMaxY(rect) - ps.paragraphSpacing);
            }
            if (top < minY) minY = top;
            if (bot > maxY) maxY = bot;
            if (rect.size.width > maxW) maxW = rect.size.width;
        }];
        if (minY >= maxY) return;
        NSRect card = NSMakeRect(origin.x,
                                 origin.y + minY - 8.0,
                                 maxW,
                                 (maxY - minY) + 16.0);
        NSBezierPath *path = [NSBezierPath bezierPathWithRoundedRect:card xRadius:6.0 yRadius:6.0];
        [styles.codeBackColor setFill];
        [path fill];
        [styles.borderColor setStroke];
        path.lineWidth = 0.75;
        [path stroke];
    }];

    // 2. Blockquote / MDX callout left bars
    [storage enumerateAttribute:SMQuoteDepthAttributeName
                        inRange:charRange
                        options:0
                     usingBlock:^(NSNumber *depthVal, NSRange range, BOOL *stop) {
        if (!depthVal || depthVal.integerValue <= 0) return;
        NSNumber *alertVal = [storage attribute:SMQuoteAlertAttributeName atIndex:range.location effectiveRange:NULL];
        NSColor *barColor = (alertVal && alertVal.integerValue > 0) ? styles.accentColor : styles.borderColor;

        NSRange gRange = [self glyphRangeForCharacterRange:range actualCharacterRange:NULL];
        if (gRange.length == 0) return;
        __block CGFloat minY = CGFLOAT_MAX;
        __block CGFloat maxY = -CGFLOAT_MAX;
        [self enumerateLineFragmentsForGlyphRange:gRange
                                       usingBlock:^(NSRect rect, NSRect usedRect, NSTextContainer *c, NSRange gr, BOOL *s) {
            NSRange cr = [self characterRangeForGlyphRange:gr actualGlyphRange:NULL];
            NSParagraphStyle *ps = (cr.location < storage.length)
                ? [storage attribute:NSParagraphStyleAttributeName atIndex:cr.location effectiveRange:NULL]
                : nil;
            CGFloat top = usedRect.origin.y;
            CGFloat bot = NSMaxY(usedRect);
            if (ps && gr.location == gRange.location && ps.paragraphSpacingBefore > 0) {
                top = MAX(top, rect.origin.y + ps.paragraphSpacingBefore);
            }
            if (ps && NSMaxRange(gr) == NSMaxRange(gRange) && ps.paragraphSpacing > 0) {
                bot = MIN(bot, NSMaxY(rect) - ps.paragraphSpacing);
            }
            if (top < minY) minY = top;
            if (bot > maxY) maxY = bot;
        }];
        if (minY >= maxY) return;
        NSInteger depth = MIN(depthVal.integerValue, 4);
        [barColor setFill];
        for (NSInteger d = 0; d < depth; d++) {
            NSRect bar = NSMakeRect(origin.x + 2.0 + d * 14.0,
                                    origin.y + minY + 2.0,
                                    3.0,
                                    MAX(4.0, (maxY - minY) - 4.0));
            [[NSBezierPath bezierPathWithRoundedRect:bar xRadius:1.5 yRadius:1.5] fill];
        }
    }];

    // 3. Horizontal rules
    [storage enumerateAttribute:SMRuleBlockAttributeName
                        inRange:charRange
                        options:0
                     usingBlock:^(id value, NSRange range, BOOL *stop) {
        if (!value) return;
        NSRange gRange = [self glyphRangeForCharacterRange:range actualCharacterRange:NULL];
        if (gRange.length == 0) return;
        NSRect rect = [self lineFragmentRectForGlyphAtIndex:gRange.location effectiveRange:NULL];
        NSRect line = NSMakeRect(origin.x,
                                 origin.y + floor(NSMidY(rect)),
                                 containerWidth,
                                 1.0);
        [styles.borderColor setFill];
        NSRectFill(line);
    }];
}

@end

// MARK: - Root Container View (Appearance Tracking + Centered Measure)

@interface SMPreviewRootView : NSView
@property (nonatomic, copy, nullable) void (^onAppearanceChange)(BOOL dark);
@property (nonatomic, copy, nullable) void (^onResize)(NSSize size);
@end

@implementation SMPreviewRootView

- (BOOL)isDarkAppearance {
    NSAppearanceName best = [self.effectiveAppearance bestMatchFromAppearancesWithNames:@[
        NSAppearanceNameAqua,
        NSAppearanceNameDarkAqua,
    ]];
    return [best isEqualToString:NSAppearanceNameDarkAqua];
}

- (void)viewDidChangeEffectiveAppearance {
    [super viewDidChangeEffectiveAppearance];
    if (self.onAppearanceChange) {
        self.onAppearanceChange([self isDarkAppearance]);
    }
}

- (void)setFrameSize:(NSSize)newSize {
    [super setFrameSize:newSize];
    if (self.onResize) {
        self.onResize(newSize);
    }
}

@end

// MARK: - BloodPreview View Controller

@interface BloodPreview ()
@property (nonatomic, strong) SMPreviewRootView *rootView;
@property (nonatomic, strong) NSScrollView *scrollView;
@property (nonatomic, strong) NSTextView *textView;
@property (nonatomic, strong) NSTextStorage *textStorage;
@property (nonatomic, strong) SMPreviewLayoutManager *layoutManager;
@property (nonatomic, strong) NSTextContainer *textContainer;
@property (nonatomic, strong) dispatch_queue_t bgQueue;
@property (nonatomic, strong, nullable) NSURL *currentURL;
@property (nonatomic, strong, nullable) SMPreviewSource *currentSource;
@property (nonatomic) NSUInteger requestToken;
@property (nonatomic) BOOL currentDark;
@property (nonatomic) BOOL hasRendered;
@end

@implementation BloodPreview

- (instancetype)initWithNibName:(NSNibName)nibNameOrNil bundle:(NSBundle *)nibBundleOrNil {
    // Zero nib lookup, zero eager font/theme/document work before loadView/request.
    if ((self = [super initWithNibName:nil bundle:nil])) {
        self.preferredContentSize = NSMakeSize(720.0, 820.0);
    }
    return self;
}

- (void)loadView {
    NSRect frame = NSMakeRect(0, 0, 720.0, 820.0);
    SMPreviewRootView *root = [[SMPreviewRootView alloc] initWithFrame:frame];
    root.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    root.wantsLayer = YES;

    // Explicitly build a TextKit 1 stack (NSTextStorage + NSLayoutManager + NSTextContainer)
    // so custom block backgrounds and tables work with minimal overhead.
    NSTextStorage *storage = [NSTextStorage new];
    SMPreviewLayoutManager *lm = [SMPreviewLayoutManager new];
    lm.allowsNonContiguousLayout = YES;
    [storage addLayoutManager:lm];

    NSTextContainer *tc = [[NSTextContainer alloc] initWithSize:NSMakeSize(640.0, CGFLOAT_MAX)];
    tc.widthTracksTextView = YES;
    tc.lineFragmentPadding = 0.0;
    [lm addTextContainer:tc];

    NSTextView *tv = [[NSTextView alloc] initWithFrame:frame textContainer:tc];
    tv.minSize = NSMakeSize(0.0, frame.size.height);
    tv.maxSize = NSMakeSize(CGFLOAT_MAX, CGFLOAT_MAX);
    tv.verticallyResizable = YES;
    tv.horizontallyResizable = NO;
    tv.autoresizingMask = NSViewWidthSizable;

    // Selectable text, non-editable, non-clickable links, zero background detectors/spellcheck.
    tv.editable = NO;
    tv.selectable = YES;
    tv.richText = YES;
    tv.importsGraphics = NO;
    tv.allowsUndo = NO;
    tv.usesFindBar = NO;
    tv.automaticLinkDetectionEnabled = NO;
    tv.automaticDataDetectionEnabled = NO;
    tv.automaticQuoteSubstitutionEnabled = NO;
    tv.automaticDashSubstitutionEnabled = NO;
    tv.automaticTextReplacementEnabled = NO;
    tv.automaticSpellingCorrectionEnabled = NO;
    tv.continuousSpellCheckingEnabled = NO;
    tv.grammarCheckingEnabled = NO;
    tv.smartInsertDeleteEnabled = NO;
    tv.drawsBackground = YES;
    tv.textContainerInset = NSMakeSize(40.0, 28.0);

    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:frame];
    scroll.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    scroll.hasVerticalScroller = YES;
    scroll.hasHorizontalScroller = NO;
    scroll.borderType = NSNoBorder;
    scroll.drawsBackground = YES;
    scroll.documentView = tv;

    [root addSubview:scroll];

    self.rootView = root;
    self.scrollView = scroll;
    self.textView = tv;
    self.textStorage = storage;
    self.layoutManager = lm;
    self.textContainer = tc;
    self.view = root;

    __weak typeof(self) weakSelf = self;
    root.onAppearanceChange = ^(BOOL dark) {
        __strong typeof(self) strongSelf = weakSelf;
        if (!strongSelf) return;
        if (strongSelf.hasRendered && strongSelf.currentDark != dark) {
            [strongSelf applyAppearanceDark:dark];
            [strongSelf renderCurrentSource];
        } else {
            [strongSelf applyAppearanceDark:dark];
        }
    };
    root.onResize = ^(NSSize size) {
        __strong typeof(self) strongSelf = weakSelf;
        if (strongSelf) [strongSelf updateInsetsForWidth:size.width];
    };

    [self applyAppearanceDark:[root isDarkAppearance]];
    [self updateInsetsForWidth:frame.size.width];
}

- (void)applyAppearanceDark:(BOOL)dark {
    self.currentDark = dark;
    self.layoutManager.dark = dark;
    SMPreviewPalette pal = SMPreviewPaletteForDark(dark);
    NSColor *pageColor = SMColorFromRGB(pal.page);
    self.scrollView.backgroundColor = pageColor;
    self.textView.backgroundColor = pageColor;
    self.textView.selectedTextAttributes = @{
        NSBackgroundColorAttributeName: SMColorFromRGB(pal.select),
    };
    if (self.rootView.layer) {
        CGColorRef bg = SMCGColorCreateRGB(pal.page);
        self.rootView.layer.backgroundColor = bg;
        CGColorRelease(bg);
    }
}

- (void)updateInsetsForWidth:(CGFloat)width {
    // Keep a comfortable Editorial reading measure (~660 pt) centered in wide panels.
    CGFloat maxMeasure = 660.0;
    CGFloat side = MAX(32.0, floor((width - maxMeasure) * 0.5));
    self.textView.textContainerInset = NSMakeSize(side, 28.0);
}

- (CGFloat)effectiveContentWidth {
    CGFloat w = self.rootView.bounds.size.width;
    if (w < 100.0) w = 720.0;
    CGFloat side = self.textView.textContainerInset.width;
    return MAX(260.0, w - 2.0 * side);
}

- (void)renderCurrentSource {
    if (!self.currentSource || !self.currentURL) return;
    NSUInteger token = ++self.requestToken;
    SMPreviewSource *source = self.currentSource;
    NSURL *url = self.currentURL;
    BOOL dark = self.currentDark;
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:dark];
    CGFloat width = [self effectiveContentWidth];

    if (source.invalidUtf8) {
        NSAttributedString *lit = SMBuildLiteralFallback(source, styles);
        [self.textStorage beginEditing];
        [self.textStorage setAttributedString:lit];
        [self.textStorage endEditing];
        [self.textView scrollPoint:NSZeroPoint];
        self.hasRendered = YES;
        return;
    }

    BOOL isMDX = [url.pathExtension.lowercaseString isEqualToString:@"mdx"];
    NSString *body = [source bodyForMDX:isMDX];
    NSUInteger split = [SMPreviewSource splitPointInBody:body targetChars:SMPreviewInitialChunkLimit];
    BOOL hasRest = (split < body.length);
    NSString *firstPart = hasRest ? [body substringToIndex:split] : body;

    double phase1Deadline = SMPreviewNowMs() + 140.0;
    NSURL *folder = url.URLByDeletingLastPathComponent;
    SMPreviewPictures *pics = [[SMPreviewPictures alloc] initWithFolder:folder dark:dark deadlineMs:phase1Deadline];
    BOOL timedOut = NO;
    NSAttributedString *firstAttr = SMRenderMarkdownChunk(firstPart,
                                                          isMDX,
                                                          NO,
                                                          !hasRest && source.truncated,
                                                          width,
                                                          styles,
                                                          pics,
                                                          phase1Deadline,
                                                          &timedOut);
    if (timedOut) {
        firstAttr = SMBuildLiteralFallback(source, styles);
        hasRest = NO;
    }

    [self.textStorage beginEditing];
    [self.textStorage setAttributedString:firstAttr];
    [self.textStorage endEditing];
    [self.textView scrollPoint:NSZeroPoint];
    self.hasRendered = YES;

    if (!hasRest) return;

    NSString *restPart = [body substringFromIndex:split];
    if (!self.bgQueue) {
        self.bgQueue = dispatch_queue_create("com.jonathanrreed.simplemd-blood.preview.tail", DISPATCH_QUEUE_SERIAL);
    }
    __weak typeof(self) weakSelf = self;
    dispatch_async(self.bgQueue, ^{
        double phase2Deadline = SMPreviewNowMs() + 300.0;
        SMPreviewPictures *tailPics = [[SMPreviewPictures alloc] initWithFolder:folder dark:dark deadlineMs:phase2Deadline];
        BOOL tailTimedOut = NO;
        NSAttributedString *tailAttr = SMRenderMarkdownChunk(restPart,
                                                             isMDX,
                                                             YES,
                                                             source.truncated,
                                                             width,
                                                             styles,
                                                             tailPics,
                                                             phase2Deadline,
                                                             &tailTimedOut);
        if (tailTimedOut) {
            NSMutableAttributedString *m = [tailAttr mutableCopy];
            [m appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n… (truncated; open in SimpleMD for the full note)\n" attributes:@{
                NSFontAttributeName: styles.labelFont,
                NSForegroundColorAttributeName: styles.mutedColor,
            }]];
            tailAttr = m;
        }
        dispatch_async(dispatch_get_main_queue(), ^{
            __strong typeof(self) strongSelf = weakSelf;
            if (!strongSelf || strongSelf.requestToken != token) return;
            [strongSelf.textStorage beginEditing];
            [strongSelf.textStorage appendAttributedString:tailAttr];
            [strongSelf.textStorage endEditing];
        });
    });
}

- (void)preparePreviewOfFileAtURL:(NSURL *)url completionHandler:(void (^)(NSError * _Nullable))handler {
    // Ensure view hierarchy exists.
    (void)self.view;

    NSError *readErr = nil;
    SMPreviewSource *source = [SMPreviewSource readURL:url limit:SMPreviewByteLimit error:&readErr];
    if (!source) {
        handler(readErr ?: [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadUnknownError userInfo:nil]);
        return;
    }

    self.currentURL = url;
    self.currentSource = source;
    [self applyAppearanceDark:[self.rootView isDarkAppearance]];
    [self renderCurrentSource];
    handler(nil);
}

// MARK: - Headless Testing Helpers

+ (nullable NSAttributedString *)renderAttributedStringForURL:(NSURL *)url
                                                         dark:(BOOL)dark
                                                   deadlineMs:(double)budgetMs
                                                     maxWidth:(CGFloat)maxWidth
                                                        error:(NSError **)error {
    SMPreviewSource *source = [SMPreviewSource readURL:url limit:SMPreviewByteLimit error:error];
    if (!source) return nil;
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:dark];
    if (source.invalidUtf8) {
        return SMBuildLiteralFallback(source, styles);
    }
    BOOL isMDX = [url.pathExtension.lowercaseString isEqualToString:@"mdx"];
    NSString *body = [source bodyForMDX:isMDX];
    double deadline = SMPreviewNowMs() + budgetMs;
    SMPreviewPictures *pics = [[SMPreviewPictures alloc] initWithFolder:url.URLByDeletingLastPathComponent
                                                                   dark:dark
                                                             deadlineMs:deadline];
    BOOL timedOut = NO;
    NSAttributedString *attr = SMRenderMarkdownChunk(body,
                                                     isMDX,
                                                     NO,
                                                     source.truncated,
                                                     maxWidth,
                                                     styles,
                                                     pics,
                                                     deadline,
                                                     &timedOut);
    if (timedOut) return SMBuildLiteralFallback(source, styles);
    return attr;
}

+ (nullable NSBitmapImageRep *)renderSnapshotForURL:(NSURL *)url
                                               dark:(BOOL)dark
                                               size:(NSSize)size
                                              error:(NSError **)error {
    BloodPreview *vc = [[BloodPreview alloc] initWithNibName:nil bundle:nil];
    (void)vc.view;
    vc.rootView.frame = NSMakeRect(0, 0, size.width, size.height);
    vc.scrollView.frame = vc.rootView.bounds;
    [vc updateInsetsForWidth:size.width];

    SMPreviewSource *source = [SMPreviewSource readURL:url limit:SMPreviewByteLimit error:error];
    if (!source) return nil;

    vc.currentURL = url;
    vc.currentSource = source;
    [vc applyAppearanceDark:dark];

    // Synchronous full-bounded render for deterministic snapshots.
    NSAttributedString *attr = [self renderAttributedStringForURL:url
                                                             dark:dark
                                                       deadlineMs:400.0
                                                         maxWidth:[vc effectiveContentWidth]
                                                            error:error];
    if (!attr) return nil;
    [vc.textStorage beginEditing];
    [vc.textStorage setAttributedString:attr];
    [vc.textStorage endEditing];
    vc.textView.frame = NSMakeRect(0, 0, size.width, size.height);
    [vc.layoutManager ensureLayoutForTextContainer:vc.textContainer];
    [vc.rootView layoutSubtreeIfNeeded];

    NSBitmapImageRep *rep = [vc.rootView bitmapImageRepForCachingDisplayInRect:vc.rootView.bounds];
    if (!rep) return nil;
    [vc.rootView cacheDisplayInRect:vc.rootView.bounds toBitmapImageRep:rep];
    return rep;
}

@end
