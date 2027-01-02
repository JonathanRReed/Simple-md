#import "BloodPreview.h"
#import "PreviewPieces.h"
#import "PreviewPictures.h"
#import "PreviewSource.h"

// MARK: - Custom Layout Manager (Code Cards, Inline Code Pills, Quote Bars, Rules)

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
                                 origin.y + minY - 6.0,
                                 maxW,
                                 (maxY - minY) + 12.0);
        NSBezierPath *path = [NSBezierPath bezierPathWithRoundedRect:card xRadius:6.0 yRadius:6.0];
        [styles.codeBackColor setFill];
        [path fill];
        [styles.borderColor setStroke];
        path.lineWidth = 0.75;
        [path stroke];
    }];

    // 2. Inline code rounded pills locked to the actual glyph baseline
    // (never NSBackgroundColorAttributeName, which expands upward with lineHeightMultiple).
    if (tc) {
        [storage enumerateAttribute:SMInlineCodeAttributeName
                            inRange:charRange
                            options:0
                         usingBlock:^(id value, NSRange range, BOOL *stop) {
            if (!value) return;
            NSRange gRange = [self glyphRangeForCharacterRange:range actualCharacterRange:NULL];
            if (gRange.length == 0) return;
            NSFont *codeFont = (range.location < storage.length)
                ? [storage attribute:NSFontAttributeName atIndex:range.location effectiveRange:NULL]
                : nil;
            if (!codeFont) codeFont = styles.inlineCodeFont;
            CGFloat asc = codeFont.ascender;
            CGFloat desc = fabs(codeFont.descender);

            NSUInteger g = gRange.location;
            NSUInteger gEnd = NSMaxRange(gRange);
            while (g < gEnd) {
                NSRange lineGlyphRange = NSMakeRange(0, 0);
                NSRect lineRect = [self lineFragmentRectForGlyphAtIndex:g effectiveRange:&lineGlyphRange];
                NSUInteger segEnd = MIN(gEnd, NSMaxRange(lineGlyphRange));
                NSRange seg = NSMakeRange(g, segEnd - g);
                NSRect bounds = [self boundingRectForGlyphRange:seg inTextContainer:tc];
                NSPoint glyphLoc = [self locationForGlyphAtIndex:g];
                if (bounds.size.width > 0.5) {
                    CGFloat baselineY = origin.y + lineRect.origin.y + glyphLoc.y;
                    CGFloat pillTop = baselineY - asc - 1.5;
                    CGFloat pillHeight = asc + desc + 3.0;
                    NSRect pill = NSMakeRect(origin.x + bounds.origin.x - 2.5,
                                             pillTop,
                                             bounds.size.width + 5.0,
                                             pillHeight);
                    NSBezierPath *path = [NSBezierPath bezierPathWithRoundedRect:pill xRadius:3.5 yRadius:3.5];
                    [styles.codeBackColor setFill];
                    [path fill];
                }
                g = segEnd;
            }
        }];
    }

    // 3. Blockquote / alert left bars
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

    // 4. Horizontal rules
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

// MARK: - Root Container View (Appearance Tracking + Resize)

@interface SMPreviewRootView : NSView
@property (nonatomic, copy, nullable) void (^onAppearanceChange)(BOOL dark);
@property (nonatomic, copy, nullable) void (^onWillResizeOrLayout)(void);
@property (nonatomic, copy, nullable) void (^onDidResizeOrLayout)(NSSize size);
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
    if (self.onWillResizeOrLayout) self.onWillResizeOrLayout();
    [super setFrameSize:newSize];
    if (self.onDidResizeOrLayout) self.onDidResizeOrLayout(newSize);
}

- (void)layout {
    if (self.onWillResizeOrLayout) self.onWillResizeOrLayout();
    [super layout];
    if (self.onDidResizeOrLayout) self.onDidResizeOrLayout(self.bounds.size);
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
@property (nonatomic, strong, nullable) NSURL *currentURL;
@property (nonatomic, strong, nullable) SMPreviewSource *currentSource;
@property (nonatomic) NSUInteger requestToken;
@property (nonatomic) BOOL currentDark;
@property (nonatomic) BOOL hasRendered;
@property (nonatomic) BOOL pinnedToTop;
@property (nonatomic) NSInteger programmaticScrollDepth;
@end

@implementation BloodPreview

- (instancetype)initWithNibName:(NSNibName)nibNameOrNil bundle:(NSBundle *)nibBundleOrNil {
    if ((self = [super initWithNibName:nil bundle:nil])) {
        self.preferredContentSize = NSMakeSize(720.0, 820.0);
    }
    return self;
}

- (void)dealloc {
    [[NSNotificationCenter defaultCenter] removeObserver:self];
}

- (void)loadView {
    NSRect frame = NSMakeRect(0, 0, 720.0, 820.0);
    SMPreviewRootView *root = [[SMPreviewRootView alloc] initWithFrame:frame];
    root.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    root.wantsLayer = YES;

    NSTextStorage *storage = [NSTextStorage new];
    SMPreviewLayoutManager *lm = [SMPreviewLayoutManager new];
    // Contiguous layout on our bounded preview guarantees exact top-of-document
    // geometry with zero scroll jumps when Quick Look resizes the panel.
    lm.allowsNonContiguousLayout = NO;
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
    tv.textContainerInset = NSMakeSize(48.0, 28.0);

    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:frame];
    scroll.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    scroll.hasVerticalScroller = YES;
    scroll.hasHorizontalScroller = NO;
    scroll.borderType = NSNoBorder;
    scroll.drawsBackground = YES;
    scroll.automaticallyAdjustsContentInsets = NO;
    scroll.contentInsets = NSEdgeInsetsZero;
    scroll.documentView = tv;
    scroll.contentView.postsBoundsChangedNotifications = YES;

    [root addSubview:scroll];

    self.rootView = root;
    self.scrollView = scroll;
    self.textView = tv;
    self.textStorage = storage;
    self.layoutManager = lm;
    self.textContainer = tc;
    self.view = root;

    [[NSNotificationCenter defaultCenter] addObserver:self
                                             selector:@selector(clipBoundsDidChange:)
                                                 name:NSViewBoundsDidChangeNotification
                                               object:scroll.contentView];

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
    root.onWillResizeOrLayout = ^{
        __strong typeof(self) strongSelf = weakSelf;
        if (!strongSelf) return;
        strongSelf.programmaticScrollDepth++;
    };
    root.onDidResizeOrLayout = ^(NSSize size) {
        __strong typeof(self) strongSelf = weakSelf;
        if (!strongSelf) return;
        [strongSelf updateInsetsForWidth:size.width];
        strongSelf.textView.minSize = NSMakeSize(0.0, strongSelf.scrollView.contentSize.height);
        if (strongSelf.pinnedToTop) {
            [strongSelf scrollToTop];
        }
        if (strongSelf.programmaticScrollDepth > 0) {
            strongSelf.programmaticScrollDepth--;
        }
    };

    [self applyAppearanceDark:[root isDarkAppearance]];
    [self updateInsetsForWidth:frame.size.width];
}

- (void)clipBoundsDidChange:(NSNotification *)note {
    (void)note;
    if (self.programmaticScrollDepth > 0) return;
    if (self.scrollView.contentView.bounds.origin.y > 2.0) {
        self.pinnedToTop = NO;
    }
}

- (void)scrollToTop {
    if (!self.scrollView || !self.textView) return;
    self.programmaticScrollDepth++;
    if (self.textStorage.length > 0) {
        [self.layoutManager ensureLayoutForTextContainer:self.textContainer];
    }
    [self.textView scrollRangeToVisible:NSMakeRange(0, 0)];
    [self.scrollView.contentView scrollToPoint:NSZeroPoint];
    [self.scrollView reflectScrolledClipView:self.scrollView.contentView];
    self.programmaticScrollDepth--;
}

- (void)viewWillAppear {
    [super viewWillAppear];
    if (self.pinnedToTop) [self scrollToTop];
}

- (void)viewDidAppear {
    [super viewDidAppear];
    if (self.pinnedToTop) [self scrollToTop];
}

- (void)viewDidLayout {
    [super viewDidLayout];
    if (self.pinnedToTop) [self scrollToTop];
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
    CGFloat maxMeasure = 640.0;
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
    SMPreviewSource *source = self.currentSource;
    NSURL *url = self.currentURL;
    BOOL dark = self.currentDark;
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:dark];
    CGFloat width = [self effectiveContentWidth];
    BOOL isMDX = [url.pathExtension.lowercaseString isEqualToString:@"mdx"];
    SMPreviewPictures *pics = [[SMPreviewPictures alloc] initWithFolder:url.URLByDeletingLastPathComponent
                                                                   dark:dark
                                                             deadlineMs:SMPreviewNowMs() + 180.0];

    NSAttributedString *attr = SMRenderPreviewFromSource(source, isMDX, width, styles, pics);

    self.pinnedToTop = YES;
    self.programmaticScrollDepth++;
    [self.textStorage beginEditing];
    [self.textStorage setAttributedString:attr];
    [self.textStorage endEditing];
    [self.textView setSelectedRange:NSMakeRange(0, 0)];
    [self.layoutManager ensureLayoutForTextContainer:self.textContainer];
    [self.textView scrollRangeToVisible:NSMakeRange(0, 0)];
    [self.scrollView.contentView scrollToPoint:NSZeroPoint];
    [self.scrollView reflectScrolledClipView:self.scrollView.contentView];
    self.programmaticScrollDepth--;
    self.hasRendered = YES;

    // Re-pin on the next runloop turn in case Quick Look resizes the host view
    // immediately after completionHandler runs.
    NSUInteger token = self.requestToken;
    __weak typeof(self) weakSelf = self;
    dispatch_async(dispatch_get_main_queue(), ^{
        __strong typeof(self) strongSelf = weakSelf;
        if (strongSelf && strongSelf.requestToken == token && strongSelf.pinnedToTop) {
            [strongSelf scrollToTop];
        }
    });
}

- (void)preparePreviewOfFileAtURL:(NSURL *)url completionHandler:(void (^)(NSError * _Nullable))handler {
    NSUInteger token = ++self.requestToken;
    // Read and parse off the main queue? No — pkg/markdown parses 256 KiB in ~1-3 ms,
    // and keeping prepare synchronous guarantees zero stale-file race conditions on
    // rapid arrow-key flipping in Finder!
    NSError *readErr = nil;
    SMPreviewSource *source = [SMPreviewSource readURL:url limit:SMPreviewByteLimit error:&readErr];

    void (^finish)(void) = ^{
        if (self.requestToken != token) {
            handler(nil);
            return;
        }
        (void)self.view;
        if (!source) {
            self.currentURL = nil;
            self.currentSource = nil;
            [self.textStorage beginEditing];
            [self.textStorage setAttributedString:[NSAttributedString new]];
            [self.textStorage endEditing];
            self.hasRendered = NO;
            handler(readErr ?: [NSError errorWithDomain:NSCocoaErrorDomain code:NSFileReadUnknownError userInfo:nil]);
            return;
        }
        self.currentURL = url;
        self.currentSource = source;
        [self applyAppearanceDark:[self.rootView isDarkAppearance]];
        [self renderCurrentSource];
        handler(nil);
    };

    if ([NSThread isMainThread]) {
        finish();
    } else {
        dispatch_async(dispatch_get_main_queue(), finish);
    }
}

#ifdef SM_PREVIEW_TESTING
// MARK: - Headless Testing Helpers

- (void)waitForBackgroundWorkForTesting {
    [[NSRunLoop mainRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.01]];
}

- (CGFloat)currentScrollYForTesting {
    return self.scrollView ? self.scrollView.contentView.bounds.origin.y : 0.0;
}

- (NSString *)currentRenderedStringForTesting {
    return [self.textStorage.string copy] ?: @"";
}

+ (nullable NSAttributedString *)renderAttributedStringForURL:(NSURL *)url
                                                         dark:(BOOL)dark
                                                   deadlineMs:(double)budgetMs
                                                     maxWidth:(CGFloat)maxWidth
                                                        error:(NSError **)error {
    SMPreviewSource *source = [SMPreviewSource readURL:url limit:SMPreviewByteLimit error:error];
    if (!source) return nil;
    SMPreviewStyleCache *styles = [SMPreviewStyleCache sharedForDark:dark];
    BOOL isMDX = [url.pathExtension.lowercaseString isEqualToString:@"mdx"];
    SMPreviewPictures *pics = [[SMPreviewPictures alloc] initWithFolder:url.URLByDeletingLastPathComponent
                                                                   dark:dark
                                                             deadlineMs:SMPreviewNowMs() + budgetMs];
    return SMRenderPreviewFromSource(source, isMDX, maxWidth, styles, pics);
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
    [vc renderCurrentSource];
    [vc.rootView layoutSubtreeIfNeeded];
    [vc scrollToTop];

    NSBitmapImageRep *rep = [vc.rootView bitmapImageRepForCachingDisplayInRect:vc.rootView.bounds];
    if (!rep) return nil;
    [vc.rootView cacheDisplayInRect:vc.rootView.bounds toBitmapImageRep:rep];
    return rep;
}
#endif

@end
