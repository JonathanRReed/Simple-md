#import "PreviewMarkdown.h"
#include <ctype.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

NSAttributedStringKey const SMCodeBlockAttributeName = @"SMCodeBlock";
NSAttributedStringKey const SMQuoteDepthAttributeName = @"SMQuoteDepth";
NSAttributedStringKey const SMQuoteAlertAttributeName = @"SMQuoteAlert";
NSAttributedStringKey const SMRuleBlockAttributeName = @"SMRuleBlock";

double SMPreviewNowMs(void) {
    return (double)clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6;
}

static NSFont *loadFont(NSString *name, CGFloat size, NSFont *fallback) {
    NSFont *f = [NSFont fontWithName:name size:size];
    return f ?: fallback;
}

static CGImageRef createCheckboxCGImage(BOOL checked, SMPreviewPalette pal) {
    const CGFloat pt = 14.5;
    const size_t px = 29;
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef ctx = CGBitmapContextCreate(NULL, px, px, 8, px * 4, cs,
                                             (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    CGColorSpaceRelease(cs);
    if (!ctx) return NULL;

    CGContextScaleCTM(ctx, (CGFloat)px / pt, (CGFloat)px / pt);
    CGRect box = CGRectInset(CGRectMake(0, 0, pt, pt), 1.0, 1.0);
    CGPathRef path = CGPathCreateWithRoundedRect(box, 3.0, 3.0, NULL);

    if (checked) {
        CGColorRef accent = SMCGColorCreateRGB(pal.accent);
        CGColorRef page = SMCGColorCreateRGB(pal.page);
        CGContextAddPath(ctx, path);
        CGContextSetFillColorWithColor(ctx, accent);
        CGContextFillPath(ctx);

        CGContextBeginPath(ctx);
        CGContextMoveToPoint(ctx, 3.6, 7.2);
        CGContextAddLineToPoint(ctx, 6.2, 4.4);
        CGContextAddLineToPoint(ctx, 11.0, 10.2);
        CGContextSetStrokeColorWithColor(ctx, page);
        CGContextSetLineWidth(ctx, 1.8);
        CGContextSetLineCap(ctx, kCGLineCapRound);
        CGContextSetLineJoin(ctx, kCGLineJoinRound);
        CGContextStrokePath(ctx);
        CGColorRelease(accent);
        CGColorRelease(page);
    } else {
        CGColorRef page = SMCGColorCreateRGB(pal.page);
        CGColorRef border = SMCGColorCreateRGB(pal.border);
        CGContextAddPath(ctx, path);
        CGContextSetFillColorWithColor(ctx, page);
        CGContextFillPath(ctx);
        CGContextAddPath(ctx, path);
        CGContextSetStrokeColorWithColor(ctx, border);
        CGContextSetLineWidth(ctx, 1.3);
        CGContextStrokePath(ctx);
        CGColorRelease(page);
        CGColorRelease(border);
    }
    CGPathRelease(path);
    CGImageRef img = CGBitmapContextCreateImage(ctx);
    CGContextRelease(ctx);
    return img;
}

// MARK: - Immutable Thread-Safe Style Cache

@implementation SMPreviewStyleCache {
    NSFont *_headingFonts[6];
    NSFont *_tableFontReg;
    NSFont *_tableFontBold;
    CGImageRef _checkboxOffCG;
    CGImageRef _checkboxOnCG;
}

+ (instancetype)sharedForDark:(BOOL)dark {
    static SMPreviewStyleCache *lightCache = nil;
    static SMPreviewStyleCache *darkCache = nil;
    static dispatch_once_t onceLight;
    static dispatch_once_t onceDark;
    if (dark) {
        dispatch_once(&onceDark, ^{
            darkCache = [[self alloc] initWithDark:YES];
        });
        return darkCache;
    } else {
        dispatch_once(&onceLight, ^{
            lightCache = [[self alloc] initWithDark:NO];
        });
        return lightCache;
    }
}

- (instancetype)initWithDark:(BOOL)dark {
    if ((self = [super init])) {
        _dark = dark;
        _palette = SMPreviewPaletteForDark(dark);

        // Pre-populate every font, color, and checkbox bitmap eagerly before any
        // background thread can access this object (100% immutable after init).
        NSFont *sysReg = [NSFont systemFontOfSize:17.5 weight:NSFontWeightRegular];
        NSFont *sysBold = [NSFont systemFontOfSize:17.5 weight:NSFontWeightBold];
        _bodyFont = loadFont(@"Charter-Roman", 17.5, sysReg);
        _boldFont = loadFont(@"Charter-Bold", 17.5, sysBold);
        _italicFont = loadFont(@"Charter-Italic", 17.5, _bodyFont);
        _boldItalicFont = loadFont(@"Charter-BoldItalic", 17.5, _boldFont);
        _codeFont = loadFont(@"Menlo-Regular", 13.5, [NSFont monospacedSystemFontOfSize:13.5 weight:NSFontWeightRegular]);
        _inlineCodeFont = loadFont(@"Menlo-Regular", 14.5, [NSFont monospacedSystemFontOfSize:14.5 weight:NSFontWeightRegular]);
        _labelFont = [NSFont systemFontOfSize:12.5 weight:NSFontWeightMedium];
        _labelBoldFont = [NSFont systemFontOfSize:13.0 weight:NSFontWeightSemibold];

        static const CGFloat ratios[6] = { 2.05, 1.55, 1.25, 1.08, 0.83, 0.67 };
        for (NSUInteger i = 0; i < 6; i++) {
            CGFloat sz = round(17.5 * ratios[i] * 2.0) * 0.5;
            if (sz < 13.0) sz = 13.0;
            _headingFonts[i] = loadFont(@"Charter-Bold", sz, [NSFont systemFontOfSize:sz weight:NSFontWeightBold]);
        }
        _tableFontReg = loadFont(@"Charter-Roman", 15.0, _bodyFont);
        _tableFontBold = loadFont(@"Charter-Bold", 15.0, _boldFont);

        _pageColor = SMColorFromRGB(_palette.page);
        _textColor = SMColorFromRGB(_palette.text);
        _mutedColor = SMColorFromRGB(_palette.muted);
        _codeBackColor = SMColorFromRGB(_palette.codeBack);
        _tableHeadColor = SMColorFromRGB(_palette.tableHead);
        _borderColor = SMColorFromRGB(_palette.border);
        _linkColor = SMColorFromRGB(_palette.link);
        _accentColor = SMColorFromRGB(_palette.accent);
        _selectColor = SMColorFromRGB(_palette.select);
        _kwColor = SMColorFromRGB(_palette.codeKeyword);
        _strColor = SMColorFromRGB(_palette.codeString);
        _numColor = SMColorFromRGB(_palette.codeNumber);
        _funcColor = SMColorFromRGB(_palette.codeFunc);
        _typeColor = SMColorFromRGB(_palette.codeType);
        _commentColor = SMColorFromRGB(_palette.codeComment);

        _checkboxOffCG = createCheckboxCGImage(NO, _palette);
        _checkboxOnCG = createCheckboxCGImage(YES, _palette);
    }
    return self;
}

- (void)dealloc {
    if (_checkboxOffCG) CGImageRelease(_checkboxOffCG);
    if (_checkboxOnCG) CGImageRelease(_checkboxOnCG);
}

- (NSFont *)headingFontForLevel:(NSUInteger)level {
    NSUInteger idx = (level >= 1 && level <= 6) ? (level - 1) : 0;
    return _headingFonts[idx];
}

- (NSFont *)tableFontBold:(BOOL)bold {
    return bold ? _tableFontBold : _tableFontReg;
}

- (NSImage *)makeCheckboxImageChecked:(BOOL)checked {
    CGImageRef cg = checked ? _checkboxOnCG : _checkboxOffCG;
    if (!cg) return [[NSImage alloc] initWithSize:NSMakeSize(14.5, 14.5)];
    return [[NSImage alloc] initWithCGImage:cg size:NSMakeSize(14.5, 14.5)];
}

@end

// MARK: - Helpers & Whole-Tag Scanner

static NSString *trimWS(NSString *s) {
    return [s stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
}

static NSString *decodeEntitiesOnce(NSString *s) {
    if ([s rangeOfString:@"&"].location == NSNotFound) return s;
    NSMutableString *m = [s mutableCopy];
    [m replaceOccurrencesOfString:@"&lt;" withString:@"<" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&gt;" withString:@">" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&quot;" withString:@"\"" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&#39;" withString:@"'" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&apos;" withString:@"'" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&nbsp;" withString:@" " options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&ndash;" withString:@"\u2013" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&mdash;" withString:@"\u2014" options:0 range:NSMakeRange(0, m.length)];
    [m replaceOccurrencesOfString:@"&amp;" withString:@"&" options:0 range:NSMakeRange(0, m.length)];
    return m;
}

typedef struct {
    NSUInteger end;       // index of '>'
    NSUInteger nameStart;
    NSUInteger nameLen;
    BOOL isClose;
    BOOL isSelfClose;
} SMTagInfo;

static inline BOOL isAsciiAlpha(unichar c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
}
static inline BOOL isAsciiAlnum(unichar c) {
    return isAsciiAlpha(c) || (c >= '0' && c <= '9');
}
static inline BOOL isTagNameChar(unichar c) {
    return isAsciiAlnum(c) || c == '-' || c == '_' || c == '.' || c == ':';
}

// Parses a single HTML/JSX tag starting at `start` (`<...>`).
// Guarantees O(1) abort on unquoted `<` so `<<<<...` stays strictly O(N).
static BOOL scanTagBuf(const unichar *buf, NSUInteger endLimit, NSUInteger start, SMTagInfo *out) {
    if (start + 2 >= endLimit || buf[start] != '<') return NO;
    NSUInteger p = start + 1;
    BOOL isClose = NO;
    if (buf[p] == '/') {
        isClose = YES;
        p++;
    }
    if (p >= endLimit || !isAsciiAlpha(buf[p])) return NO;
    NSUInteger nameStart = p;
    while (p < endLimit && isTagNameChar(buf[p])) p++;
    NSUInteger nameLen = p - nameStart;
    if (nameLen == 0) return NO;

    // Require whole-tag-name boundary after the name.
    if (p < endLimit) {
        unichar after = buf[p];
        if (after != '>' && after != '/' && after != ' ' && after != '\t' && after != '\n' && after != '\r') {
            return NO;
        }
    }

    unichar quote = 0;
    while (p < endLimit) {
        unichar ch = buf[p];
        if (quote) {
            if (ch == quote) quote = 0;
        } else if (ch == '"' || ch == '\'') {
            quote = ch;
        } else if (ch == '<') {
            // Unquoted '<' inside tag means the outer '<' was not a valid tag.
            return NO;
        } else if (ch == '>') {
            BOOL isSelfClose = NO;
            if (!isClose) {
                NSUInteger k = p;
                while (k > nameStart + nameLen && (buf[k - 1] == ' ' || buf[k - 1] == '\t')) k--;
                if (k > nameStart + nameLen && buf[k - 1] == '/') isSelfClose = YES;
            }
            if (out) {
                out->end = p;
                out->nameStart = nameStart;
                out->nameLen = nameLen;
                out->isClose = isClose;
                out->isSelfClose = isSelfClose;
            }
            return YES;
        }
        p++;
    }
    return NO;
}

static BOOL tagNameEqualsCI(const unichar *buf, SMTagInfo tag, const char *lit) {
    size_t litLen = strlen(lit);
    if (tag.nameLen != litLen) return NO;
    for (size_t i = 0; i < litLen; i++) {
        unichar a = buf[tag.nameStart + i];
        if (a >= 'A' && a <= 'Z') a = (unichar)(a + ('a' - 'A'));
        if (a != (unichar)(unsigned char)lit[i]) return NO;
    }
    return YES;
}

// Finds `</name>` (exact whole tag name, case-insensitive) starting at `from`.
// Returns index right AFTER `>`, or NSNotFound if no closing tag exists.
static NSUInteger findClosingTagCI(const unichar *buf, NSUInteger endLimit, NSUInteger from, const char *lit) {
    size_t litLen = strlen(lit);
    NSUInteger i = from;
    while (i + litLen + 3 <= endLimit) {
        if (buf[i] == '<' && buf[i + 1] == '/') {
            NSUInteger p = i + 2;
            BOOL ok = YES;
            for (size_t k = 0; k < litLen; k++) {
                unichar a = buf[p + k];
                if (a >= 'A' && a <= 'Z') a = (unichar)(a + ('a' - 'A'));
                if (a != (unichar)(unsigned char)lit[k]) { ok = NO; break; }
            }
            if (ok) {
                NSUInteger q = p + litLen;
                while (q < endLimit && (buf[q] == ' ' || buf[q] == '\t')) q++;
                if (q < endLimit && buf[q] == '>') return q + 1;
            }
        }
        i++;
    }
    return NSNotFound;
}

// Finds exact closing tag `</CompName>` (case-sensitive) on a line starting at `from`.
// Returns range of the closing tag, or {NSNotFound, 0}.
static NSRange findClosingTagExactInString(NSString *s, NSUInteger from, NSString *name) {
    NSString *prefix = [@"</" stringByAppendingString:name];
    NSUInteger len = s.length;
    NSUInteger pos = from;
    while (pos < len) {
        NSRange r = [s rangeOfString:prefix options:0 range:NSMakeRange(pos, len - pos)];
        if (r.location == NSNotFound) return NSMakeRange(NSNotFound, 0);
        NSUInteger q = NSMaxRange(r);
        while (q < len && ([s characterAtIndex:q] == ' ' || [s characterAtIndex:q] == '\t')) q++;
        if (q < len && [s characterAtIndex:q] == '>') {
            return NSMakeRange(r.location, (q + 1) - r.location);
        }
        pos = r.location + 1;
    }
    return NSMakeRange(NSNotFound, 0);
}

// Finds `-->` in `buf[from..endLimit)`. Returns index right after `-->`, or NSNotFound.
static NSUInteger findCommentCloseBuf(const unichar *buf, NSUInteger endLimit, NSUInteger from) {
    for (NSUInteger i = from; i + 2 < endLimit; i++) {
        if (buf[i] == '-' && buf[i + 1] == '-' && buf[i + 2] == '>') return i + 3;
    }
    return NSNotFound;
}

// Plain component labels matching blood/pkg/page/mdx.blood `preview_name`.
static NSString *mdxComponentLabel(NSString *name) {
    if ([name hasSuffix:@"Installation"] || [name hasSuffix:@"InstallationWrapper"]) {
        return @"Installation steps unavailable offline";
    }
    static NSDictionary<NSString *, NSString *> *map = nil;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        map = @{
            @"ExampleTabs": @"Example",
            @"Example": @"Example",
            @"SnackInline": @"Example",
            @"ComponentPreview": @"Interactive example",
            @"LivePreview": @"Interactive example",
            @"Demo": @"Interactive example",
            @"Codesandbox": @"Interactive example",
            @"CodeSandbox": @"Interactive example",
            @"InteractiveExample": @"Interactive example",
            @"SandpackEmbed": @"Interactive example",
            @"Play": @"Interactive example",
            @"ThreadingSimulation": @"Thread simulation unavailable offline",
            @"PromptCta": @"Prompt unavailable offline",
            @"ApiMeta": @"API details unavailable",
            @"LogEndpoint": @"Log endpoint unavailable",
            @"LogVerify": @"Verification steps unavailable",
            @"LogSource": @"Log source unavailable",
            @"LogTroubleshooting": @"Troubleshooting steps unavailable",
            @"Since": @"Since",
            @"Optional": @"Optional",
            @"ProfileContributor": @"Profile",
            @"ProfileMember": @"Profile",
            @"PostAuthor": @"Author",
            @"DonationItem": @"Donation",
            @"MiddlewareInfo": @"Version",
            @"Gated": @"Restricted content",
            @"ExampleCode": @"Source",
            @"ComponentSource": @"Source",
            @"Code": @"Source",
            @"CodeBlock": @"Source",
            @"Explorer": @"Playground",
            @"Playground": @"Playground",
            @"RulePlaygroundLink": @"Playground",
            @"PropTable": @"Properties",
            @"PropsTable": @"Properties",
            @"APIPropsTable": @"Properties",
            @"APISection": @"API reference",
            @"ApiTable": @"API reference",
            @"APIInstallSection": @"Installation",
            @"InstallPackages": @"Install",
            @"ForkButton": @"Fork example",
            @"iframe": @"Embedded content unavailable offline",
            @"embed": @"Embedded content unavailable offline",
            @"object": @"Embedded content unavailable offline",
            @"YouTube": @"YouTube video unavailable offline",
            @"YoutubeIframe": @"YouTube video unavailable offline",
            @"YoutubeVideo": @"YouTube video unavailable offline",
            @"video": @"Video unavailable offline",
            @"Video": @"Video unavailable offline",
            @"MuxVideo": @"Video unavailable offline",
            @"audio": @"Audio unavailable offline",
        };
    });
    return map[name] ?: name;
}

static BOOL isMDXCalloutName(NSString *name) {
    static NSSet<NSString *> *set = nil;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        set = [NSSet setWithArray:@[
            @"Callout", @"Aside", @"Admonition", @"Info", @"Note",
            @"Banner", @"Alert", @"Tip", @"Warning", @"Danger", @"Caution"
        ]];
    });
    return [set containsObject:name];
}

static NSString *extractAttrValue(NSString *tagBody, NSString *attrName) {
    NSString *needle = [attrName stringByAppendingString:@"="];
    NSRange r = [tagBody rangeOfString:needle];
    if (r.location == NSNotFound) return nil;
    NSUInteger i = NSMaxRange(r);
    while (i < tagBody.length && [tagBody characterAtIndex:i] <= ' ') i++;
    if (i >= tagBody.length) return nil;
    unichar q = [tagBody characterAtIndex:i];
    if (q != '"' && q != '\'') return nil;
    NSUInteger start = i + 1;
    NSRange end = [tagBody rangeOfString:[NSString stringWithCharacters:&q length:1]
                                 options:0
                                   range:NSMakeRange(start, tagBody.length - start)];
    if (end.location == NSNotFound) return nil;
    return [tagBody substringWithRange:NSMakeRange(start, end.location - start)];
}

// MARK: - Linear O(N) Inline Scanner

typedef struct {
    BOOL noTick[17];
    BOOL noLongTick;
    BOOL noStar[4];
    BOOL noUnder[4];
    BOOL noTilde;
    BOOL noCloseBracket;
    BOOL noCloseParen;
    BOOL noCloseAngle;
    BOOL noCloseBrace;
    BOOL noScriptClose;
    BOOL noStyleClose;
    BOOL noCommentClose;
} SMInlineScanLimits;

static NSAttributedString *makeImageAttachment(NSString *alt,
                                               NSString *target,
                                               CGFloat maxWidth,
                                               SMPreviewStyleCache *styles,
                                               SMPreviewPictures * _Nullable pictures) {
    if (pictures && [pictures isHiddenTarget:target]) {
        return [NSAttributedString new];
    }
    NSImage *img = nil;
    if (pictures) {
        img = [pictures loadLocalImageForTarget:target nowMs:SMPreviewNowMs()];
    }
    if (img) {
        NSSize sz = img.size;
        CGFloat scale = 1.0;
        if (sz.width > maxWidth && sz.width > 0) scale = maxWidth / sz.width;
        if (sz.height * scale > 440.0 && sz.height > 0) scale = MIN(scale, 440.0 / sz.height);
        img.size = NSMakeSize(MAX(1.0, floor(sz.width * scale)), MAX(1.0, floor(sz.height * scale)));
    } else {
        NSString *label = alt.length > 0 ? alt : target.lastPathComponent;
        img = [SMPreviewPictures quietEmptyFrameWithLabel:label maxWidth:maxWidth palette:styles.palette];
    }
    NSTextAttachment *att = [NSTextAttachment new];
    att.image = img;
    att.bounds = NSMakeRect(0, -3.0, img.size.width, img.size.height);
    return [NSAttributedString attributedStringWithAttachment:att];
}

static NSFont *resolveInlineFont(NSFont *baseFont, BOOL b, BOOL it, SMPreviewStyleCache *styles) {
    if (baseFont == styles.bodyFont || baseFont == styles.boldFont ||
        baseFont == styles.italicFont || baseFont == styles.boldItalicFont) {
        if (b && it) return styles.boldItalicFont;
        if (b) return styles.boldFont;
        if (it) return styles.italicFont;
        return styles.bodyFont;
    }
    if (!b && !it) return baseFont;
    NSFontDescriptorSymbolicTraits traits = baseFont.fontDescriptor.symbolicTraits;
    if (b) traits |= NSFontDescriptorTraitBold;
    if (it) traits |= NSFontDescriptorTraitItalic;
    NSFontDescriptor *desc = [baseFont.fontDescriptor fontDescriptorWithSymbolicTraits:traits];
    return (desc ? [NSFont fontWithDescriptor:desc size:baseFont.pointSize] : nil) ?: baseFont;
}

typedef struct {
    NSUInteger loc;
    NSUInteger len;
    uint8_t kind; // 1 = inlineCode, 2 = mdxExpr
} SMFastSpan;

typedef struct {
    __unsafe_unretained NSMutableString *text;
    SMFastSpan *spans;
    NSUInteger count;
    NSUInteger cap;
} SMFastBuf;

static void fastBufPush(SMFastBuf *fb, NSUInteger loc, NSUInteger len, uint8_t kind) {
    if (len == 0) return;
    if (fb->count == fb->cap) {
        NSUInteger newCap = fb->cap ? fb->cap * 2 : 64;
        fb->spans = (SMFastSpan *)realloc(fb->spans, newCap * sizeof(SMFastSpan));
        fb->cap = newCap;
    }
    fb->spans[fb->count++] = (SMFastSpan){ loc, len, kind };
}

static inline void flushPlainSpan(NSMutableAttributedString *out,
                                  const unichar *buf,
                                  NSUInteger *plainStart,
                                  NSUInteger upto,
                                  NSDictionary<NSAttributedStringKey, id> *baseAttrs) {
    if (upto <= *plainStart) return;
    NSString *chunk = [[NSString alloc] initWithCharacters:buf + *plainStart length:upto - *plainStart];
    NSString *decoded = decodeEntitiesOnce(chunk);
    [out appendAttributedString:[[NSAttributedString alloc] initWithString:decoded attributes:baseAttrs]];
    *plainStart = upto;
}

static void appendInlineRange(NSMutableAttributedString *out,
                              const unichar *buf,
                              NSUInteger start,
                              NSUInteger end,
                              NSFont *baseFont,
                              NSColor *baseColor,
                              BOOL isBold,
                              BOOL isItalic,
                              BOOL isStrike,
                              BOOL isMDX,
                              CGFloat maxWidth,
                              SMPreviewStyleCache *styles,
                              SMPreviewPictures * _Nullable pictures,
                              int depth) {
    if (start >= end) return;
    NSDictionary<NSAttributedStringKey, id> *baseAttrs = isStrike
        ? @{
            NSFontAttributeName: baseFont,
            NSForegroundColorAttributeName: baseColor,
            NSStrikethroughStyleAttributeName: @(NSUnderlineStyleSingle),
        }
        : @{
            NSFontAttributeName: baseFont,
            NSForegroundColorAttributeName: baseColor,
        };

    if (depth > 4) {
        NSString *s = [[NSString alloc] initWithCharacters:buf + start length:end - start];
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:decodeEntitiesOnce(s) attributes:baseAttrs]];
        return;
    }

    SMInlineScanLimits limits;
    memset(&limits, 0, sizeof(limits));

    // One fast C pre-scan on long spans immediately eliminates wasted closer lookups.
    if (end - start > 128) {
        BOOL sawRB = NO, sawRP = NO, sawGT = NO, sawRC = NO;
        for (NSUInteger k = start; k < end; k++) {
            unichar ch = buf[k];
            if (ch == ']') sawRB = YES;
            else if (ch == ')') sawRP = YES;
            else if (ch == '>') sawGT = YES;
            else if (ch == '}') sawRC = YES;
        }
        limits.noCloseBracket = !sawRB;
        limits.noCloseParen = !sawRP;
        limits.noCloseAngle = !sawGT;
        limits.noCloseBrace = !sawRC;
    }

    // Fast path for giant single-line inputs (> 16 KB) with no nested markdown formatting:
    // accumulate text in a single NSMutableString and apply inline-code spans in batch,
    // capping styled runs at 2,000 so NSTextStorage never stalls on 40,000+ font switches.
    const NSUInteger maxInlineRuns = (end - start > 16384) ? 2000 : NSUIntegerMax;
    NSUInteger emittedRuns = 0;

    __block NSDictionary<NSAttributedStringKey, id> *inlineCodeAttrs = nil;
    __block NSDictionary<NSAttributedStringKey, id> *mdxExprAttrs = nil;

    // For top-level long lines, stage plain + inlineCode runs in one string before creating the attributed string.
    BOOL useFastBuf = (depth == 0 && end - start > 4096);
    __block SMFastBuf fb = { nil, NULL, 0, 0 };
    NSMutableString *fbStr = useFastBuf ? [NSMutableString stringWithCapacity:(end - start)] : nil;
    fb.text = fbStr;

    void (^commitFastBuf)(void) = ^{
        if (!useFastBuf || fbStr.length == 0) return;
        NSUInteger baseLoc = out.length;
        NSString *decoded = decodeEntitiesOnce(fbStr);
        BOOL sameLen = (decoded.length == fbStr.length);
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:decoded attributes:baseAttrs]];
        if (sameLen && fb.count > 0) {
            if (!inlineCodeAttrs) {
                inlineCodeAttrs = @{
                    NSFontAttributeName: styles.inlineCodeFont,
                    NSForegroundColorAttributeName: baseColor,
                    NSBackgroundColorAttributeName: styles.codeBackColor,
                };
            }
            if (!mdxExprAttrs) {
                mdxExprAttrs = @{
                    NSFontAttributeName: styles.inlineCodeFont,
                    NSForegroundColorAttributeName: styles.mutedColor,
                    NSBackgroundColorAttributeName: styles.codeBackColor,
                };
            }
            for (NSUInteger k = 0; k < fb.count; k++) {
                SMFastSpan sp = fb.spans[k];
                [out setAttributes:(sp.kind == 1 ? inlineCodeAttrs : mdxExprAttrs)
                             range:NSMakeRange(baseLoc + sp.loc, sp.len)];
            }
        }
        [fbStr setString:@""];
        fb.count = 0;
    };

    NSUInteger i = start;
    __block NSUInteger plainStart = start;

    void (^flushPlain)(NSUInteger) = ^(NSUInteger upto) {
        if (upto <= plainStart) return;
        if (useFastBuf) {
            NSString *chunk = [[NSString alloc] initWithCharacters:buf + plainStart length:upto - plainStart];
            [fbStr appendString:chunk];
            plainStart = upto;
        } else {
            flushPlainSpan(out, buf, &plainStart, upto, baseAttrs);
        }
    };

    while (i < end) {
        unichar c = buf[i];

        // 1. Backslash escape of ASCII punctuation.
        if (c == '\\' && i + 1 < end) {
            unichar nxt = buf[i + 1];
            if (nxt >= '!' && nxt <= '~' && !isAsciiAlnum(nxt)) {
                flushPlain(i);
                NSString *esc = [[NSString alloc] initWithCharacters:&nxt length:1];
                if (useFastBuf) {
                    [fbStr appendString:esc];
                } else {
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:esc attributes:baseAttrs]];
                }
                i += 2;
                plainStart = i;
                continue;
            }
        }

        // 2. Inline code: `...` or ``...`` (strictly O(N) via per-length noTick flags).
        if (c == '`') {
            NSUInteger ticks = 0;
            while (i + ticks < end && buf[i + ticks] == '`') ticks++;
            BOOL blocked = (ticks <= 16) ? limits.noTick[ticks] : limits.noLongTick;
            if (!blocked) {
                NSUInteger p = i + ticks;
                NSUInteger found = NSNotFound;
                while (p < end) {
                    if (buf[p] == '`') {
                        NSUInteger run = 0;
                        while (p + run < end && buf[p + run] == '`') run++;
                        if (run == ticks) { found = p; break; }
                        p += run;
                    } else {
                        p++;
                    }
                }
                if (found != NSNotFound) {
                    flushPlain(i);
                    NSUInteger cs = i + ticks;
                    NSUInteger ce = found;
                    if (ce - cs >= 2 && buf[cs] == ' ' && buf[ce - 1] == ' ') {
                        BOOL allSpaces = YES;
                        for (NSUInteger k = cs; k < ce; k++) {
                            if (buf[k] != ' ') { allSpaces = NO; break; }
                        }
                        if (!allSpaces) { cs++; ce--; }
                    }
                    NSString *code = [[NSString alloc] initWithCharacters:buf + cs length:ce - cs];
                    if (useFastBuf) {
                        NSUInteger loc = fbStr.length;
                        [fbStr appendString:code];
                        if (emittedRuns < maxInlineRuns) {
                            fastBufPush(&fb, loc, code.length, 1);
                            emittedRuns++;
                        }
                    } else {
                        if (!inlineCodeAttrs) {
                            inlineCodeAttrs = @{
                                NSFontAttributeName: styles.inlineCodeFont,
                                NSForegroundColorAttributeName: baseColor,
                                NSBackgroundColorAttributeName: styles.codeBackColor,
                            };
                        }
                        [out appendAttributedString:[[NSAttributedString alloc] initWithString:code attributes:inlineCodeAttrs]];
                    }
                    i = found + ticks;
                    plainStart = i;
                    continue;
                } else {
                    if (ticks <= 16) limits.noTick[ticks] = YES;
                    else limits.noLongTick = YES;
                }
            }
            i += ticks;
            continue;
        }

        // 3. Image: ![alt](target)
        if (c == '!' && i + 1 < end && buf[i + 1] == '[' && !limits.noCloseBracket && !limits.noCloseParen) {
            NSUInteger scan = i + 2;
            int bDepth = 0;
            BOOL aborted = NO;
            while (scan < end) {
                unichar sc = buf[scan];
                if (sc == '\\' && scan + 1 < end) { scan += 2; continue; }
                if (sc == '[') {
                    bDepth++;
                    if (bDepth > 4) { aborted = YES; break; }
                } else if (sc == ']') {
                    if (bDepth == 0) break;
                    bDepth--;
                }
                scan++;
            }
            if (!aborted && scan >= end && bDepth == 0) {
                limits.noCloseBracket = YES;
            } else if (!aborted && scan + 1 < end && buf[scan] == ']' && buf[scan + 1] == '(') {
                NSUInteger p = scan + 2;
                int pDepth = 0;
                BOOL pAborted = NO;
                while (p < end) {
                    unichar pc = buf[p];
                    if (pc == '\\' && p + 1 < end) { p += 2; continue; }
                    if (pc == '(') {
                        pDepth++;
                        if (pDepth > 4) { pAborted = YES; break; }
                    } else if (pc == ')') {
                        if (pDepth == 0) break;
                        pDepth--;
                    }
                    p++;
                }
                if (!pAborted && p >= end && pDepth == 0) {
                    limits.noCloseParen = YES;
                } else if (!pAborted && p < end && buf[p] == ')') {
                    flushPlain(i);
                    commitFastBuf();
                    NSString *alt = [[NSString alloc] initWithCharacters:buf + i + 2 length:scan - (i + 2)];
                    NSString *rawUrl = trimWS([[NSString alloc] initWithCharacters:buf + scan + 2 length:p - (scan + 2)]);
                    NSRange sp = [rawUrl rangeOfCharacterFromSet:[NSCharacterSet whitespaceCharacterSet]];
                    if (sp.location != NSNotFound && ![rawUrl hasPrefix:@"<"]) {
                        rawUrl = [rawUrl substringToIndex:sp.location];
                    }
                    [out appendAttributedString:makeImageAttachment(alt, rawUrl, maxWidth, styles, pictures)];
                    i = p + 1;
                    plainStart = i;
                    continue;
                }
            }
        }

        // 4. Link: [label](url) -- styled like Read view, NOT clickable (no NSLinkAttributeName).
        if (c == '[' && !limits.noCloseBracket && !limits.noCloseParen) {
            NSUInteger scan = i + 1;
            int bDepth = 0;
            BOOL aborted = NO;
            while (scan < end) {
                unichar sc = buf[scan];
                if (sc == '\\' && scan + 1 < end) { scan += 2; continue; }
                if (sc == '[') {
                    bDepth++;
                    if (bDepth > 4) { aborted = YES; break; }
                } else if (sc == ']') {
                    if (bDepth == 0) break;
                    bDepth--;
                }
                scan++;
            }
            if (!aborted && scan >= end && bDepth == 0) {
                limits.noCloseBracket = YES;
            } else if (!aborted && scan + 1 < end && buf[scan] == ']' && buf[scan + 1] == '(') {
                NSUInteger p = scan + 2;
                int pDepth = 0;
                BOOL pAborted = NO;
                while (p < end) {
                    unichar pc = buf[p];
                    if (pc == '\\' && p + 1 < end) { p += 2; continue; }
                    if (pc == '(') {
                        pDepth++;
                        if (pDepth > 4) { pAborted = YES; break; }
                    } else if (pc == ')') {
                        if (pDepth == 0) break;
                        pDepth--;
                    }
                    p++;
                }
                if (!pAborted && p >= end && pDepth == 0) {
                    limits.noCloseParen = YES;
                } else if (!pAborted && p < end && buf[p] == ')') {
                    flushPlain(i);
                    commitFastBuf();
                    NSUInteger startLoc = out.length;
                    NSColor *lColor = styles.palette.editorialLinks ? baseColor : styles.linkColor;
                    appendInlineRange(out, buf, i + 1, scan, baseFont, lColor, isBold, isItalic, isStrike, isMDX, maxWidth, styles, pictures, depth + 1);
                    if (out.length > startLoc) {
                        NSRange lr = NSMakeRange(startLoc, out.length - startLoc);
                        [out addAttribute:NSUnderlineStyleAttributeName value:@(NSUnderlineStyleSingle) range:lr];
                        [out addAttribute:NSUnderlineColorAttributeName value:styles.accentColor range:lr];
                    }
                    i = p + 1;
                    plainStart = i;
                    continue;
                }
            }
        }

        // 5. Bold-italic (*** / ___), bold (** / __), italic (* / _), strikethrough (~~).
        if (c == '*' || c == '_' || c == '~') {
            NSUInteger run = 0;
            while (i + run < end && buf[i + run] == c && run < 3) run++;
            BOOL blocked = NO;
            if (c == '*') blocked = limits.noStar[run];
            else if (c == '_') blocked = limits.noUnder[run];
            else blocked = (run != 2) || limits.noTilde;

            BOOL allow = !blocked;
            if (allow && c == '_' && i > start && isAsciiAlnum(buf[i - 1])) allow = NO;
            if (allow && (i + run >= end || buf[i + run] <= ' ')) allow = NO;

            if (allow) {
                NSUInteger found = NSNotFound;
                NSUInteger p = i + run;
                while (p + run <= end) {
                    if (buf[p] == c) {
                        BOOL matchRun = YES;
                        for (NSUInteger k = 1; k < run; k++) {
                            if (buf[p + k] != c) { matchRun = NO; break; }
                        }
                        if (matchRun) {
                            BOOL goodEnd = (p > i + run) && (buf[p - 1] > ' ');
                            if (goodEnd && c == '_' && p + run < end && isAsciiAlnum(buf[p + run])) {
                                goodEnd = NO;
                            }
                            if (goodEnd) { found = p; break; }
                        }
                    }
                    p++;
                }
                if (found != NSNotFound) {
                    flushPlain(i);
                    commitFastBuf();
                    BOOL nb = isBold || (c != '~' && (run == 2 || run == 3));
                    BOOL ni = isItalic || (c != '~' && (run == 1 || run == 3));
                    BOOL ns = isStrike || (c == '~' && run == 2);
                    NSFont *nf = resolveInlineFont(baseFont, nb, ni, styles);
                    appendInlineRange(out, buf, i + run, found, nf, baseColor, nb, ni, ns, isMDX, maxWidth, styles, pictures, depth + 1);
                    i = found + run;
                    plainStart = i;
                    continue;
                } else {
                    if (c == '*') limits.noStar[run] = YES;
                    else if (c == '_') limits.noUnder[run] = YES;
                    else limits.noTilde = YES;
                }
            }
            i += run;
            continue;
        }

        // 6. MDX inline expression `{...}` rendered safely as muted literal text (never evaluated).
        if (isMDX && c == '{' && !limits.noCloseBrace) {
            NSUInteger j = i + 1;
            int braces = 1;
            BOOL aborted = NO;
            while (j < end && braces > 0) {
                unichar ch = buf[j];
                if (ch == '{') {
                    braces++;
                    if (braces > 8) { aborted = YES; break; }
                } else if (ch == '}') {
                    braces--;
                }
                j++;
            }
            if (!aborted && braces == 0) {
                flushPlain(i);
                NSString *expr = [[NSString alloc] initWithCharacters:buf + i length:j - i];
                if (useFastBuf) {
                    NSUInteger loc = fbStr.length;
                    [fbStr appendString:expr];
                    if (emittedRuns < maxInlineRuns) {
                        fastBufPush(&fb, loc, expr.length, 2);
                        emittedRuns++;
                    }
                } else {
                    if (!mdxExprAttrs) {
                        mdxExprAttrs = @{
                            NSFontAttributeName: styles.inlineCodeFont,
                            NSForegroundColorAttributeName: styles.mutedColor,
                            NSBackgroundColorAttributeName: styles.codeBackColor,
                        };
                    }
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:expr attributes:mdxExprAttrs]];
                }
                i = j;
                plainStart = i;
                continue;
            } else if (!aborted && j >= end && braces == 1) {
                limits.noCloseBrace = YES;
            }
        }

        // 7. Inline HTML comments, autolinks, <script>/<style>, MDX inline components, and raw HTML tags.
        if (c == '<' && !limits.noCloseAngle) {
            if (i + 3 < end && buf[i + 1] == '!' && buf[i + 2] == '-' && buf[i + 3] == '-') {
                if (!limits.noCommentClose) {
                    NSUInteger afterC = findCommentCloseBuf(buf, end, i + 4);
                    if (afterC != NSNotFound) {
                        flushPlain(i);
                        i = afterC;
                        plainStart = i;
                        continue;
                    }
                    limits.noCommentClose = YES;
                }
                i++;
                continue;
            }

            NSUInteger angleEnd = NSNotFound;
            {
                NSUInteger j = i + 1;
                while (j < end) {
                    unichar ch = buf[j];
                    if (ch == '>') { angleEnd = j; break; }
                    if (ch == '<' || ch == ' ' || ch == '\t' || ch == '\n') break;
                    j++;
                }
                if (j >= end) limits.noCloseAngle = YES;
            }
            if (angleEnd != NSNotFound && angleEnd > i + 7) {
                NSString *inside = [[NSString alloc] initWithCharacters:buf + i + 1 length:angleEnd - (i + 1)];
                if ([inside hasPrefix:@"http://"] || [inside hasPrefix:@"https://"] || [inside hasPrefix:@"mailto:"]) {
                    flushPlain(i);
                    commitFastBuf();
                    NSColor *lColor = styles.palette.editorialLinks ? baseColor : styles.linkColor;
                    NSDictionary *la = @{
                        NSFontAttributeName: baseFont,
                        NSForegroundColorAttributeName: lColor,
                        NSUnderlineStyleAttributeName: @(NSUnderlineStyleSingle),
                        NSUnderlineColorAttributeName: styles.accentColor,
                    };
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:inside attributes:la]];
                    i = angleEnd + 1;
                    plainStart = i;
                    continue;
                }
            }

            SMTagInfo tag;
            if (scanTagBuf(buf, end, i, &tag)) {
                BOOL isScript = !tag.isClose && tagNameEqualsCI(buf, tag, "script");
                BOOL isStyle = !tag.isClose && tagNameEqualsCI(buf, tag, "style");
                if (isScript || isStyle) {
                    if (tag.isSelfClose) {
                        flushPlain(i);
                        i = tag.end + 1;
                        plainStart = i;
                        continue;
                    }
                    BOOL blocked = isScript ? limits.noScriptClose : limits.noStyleClose;
                    if (!blocked) {
                        NSUInteger afterClose = findClosingTagCI(buf, end, tag.end + 1, isScript ? "script" : "style");
                        if (afterClose != NSNotFound) {
                            flushPlain(i);
                            i = afterClose;
                            plainStart = i;
                            continue;
                        }
                        if (isScript) limits.noScriptClose = YES;
                        else limits.noStyleClose = YES;
                    }
                    i++;
                    continue;
                }

                if (isMDX && tag.isSelfClose && isupper((int)buf[tag.nameStart])) {
                    flushPlain(i);
                    commitFastBuf();
                    NSString *comp = [[NSString alloc] initWithCharacters:buf + tag.nameStart length:tag.nameLen];
                    NSDictionary *pill = @{
                        NSFontAttributeName: styles.labelFont,
                        NSForegroundColorAttributeName: styles.mutedColor,
                        NSBackgroundColorAttributeName: styles.codeBackColor,
                    };
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@" %@ ", mdxComponentLabel(comp)] attributes:pill]];
                    i = tag.end + 1;
                    plainStart = i;
                    continue;
                }

                flushPlain(i);
                if (!tag.isClose && tagNameEqualsCI(buf, tag, "br")) {
                    if (useFastBuf) [fbStr appendString:@"\n"];
                    else [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:baseAttrs]];
                }
                i = tag.end + 1;
                plainStart = i;
                continue;
            }
        }

        i++;
    }
    flushPlain(end);
    commitFastBuf();
    if (fb.spans) free(fb.spans);
}

static void appendInline(NSMutableAttributedString *out,
                         NSString *rawText,
                         NSFont *baseFont,
                         NSColor *baseColor,
                         BOOL isBold,
                         BOOL isItalic,
                         BOOL isStrike,
                         BOOL isMDX,
                         CGFloat maxWidth,
                         SMPreviewStyleCache *styles,
                         SMPreviewPictures * _Nullable pictures) {
    NSUInteger len = rawText.length;
    if (len == 0) return;
    unichar stackBuf[2048];
    unichar *buf = (len <= 2048) ? stackBuf : (unichar *)malloc(len * sizeof(unichar));
    if (!buf) return;
    [rawText getCharacters:buf range:NSMakeRange(0, len)];
    [out beginEditing];
    appendInlineRange(out, buf, 0, len, baseFont, baseColor, isBold, isItalic, isStrike, isMDX, maxWidth, styles, pictures, 0);
    [out endEditing];
    if (buf != stackBuf) free(buf);
}

// MARK: - Lightweight O(N) Code Syntax Highlighter

static BOOL isKeyword(NSString *word) {
    static NSSet<NSString *> *kws = nil;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        kws = [NSSet setWithArray:@[
            @"fn", @"pub", @"priv", @"let", @"mut", @"const", @"var", @"static", @"struct", @"enum",
            @"class", @"interface", @"implementation", @"protocol", @"import", @"export", @"from",
            @"return", @"if", @"else", @"elif", @"for", @"while", @"in", @"match", @"switch", @"case",
            @"break", @"continue", @"def", @"async", @"await", @"try", @"catch", @"throw", @"throws",
            @"true", @"false", @"nil", @"null", @"None", @"True", @"False", @"YES", @"NO", @"self",
            @"super", @"void", @"int", @"char", @"bool", @"double", @"float", @"long", @"unsigned",
            @"typedef", @"sizeof", @"func", @"guard", @"defer", @"package", @"namespace", @"use",
            @"local", @"then", @"fi", @"done", @"do", @"echo", @"exit", @"SELECT", @"FROM", @"WHERE"
        ]];
    });
    return [kws containsObject:word];
}

static NSAttributedString *highlightCode(NSString *code, NSString *lang, SMPreviewStyleCache *styles) {
    NSMutableAttributedString *out = [[NSMutableAttributedString alloc] initWithString:code attributes:@{
        NSFontAttributeName: styles.codeFont,
        NSForegroundColorAttributeName: styles.textColor,
    }];
    NSUInteger len = code.length;
    if (len == 0 || len > 24000) return out;

    NSString *lowLang = lang.lowercaseString;
    BOOL hashComment = [lowLang isEqualToString:@"py"] || [lowLang isEqualToString:@"python"] ||
                       [lowLang isEqualToString:@"sh"] || [lowLang isEqualToString:@"bash"] ||
                       [lowLang isEqualToString:@"zsh"] || [lowLang isEqualToString:@"shell"] ||
                       [lowLang isEqualToString:@"yaml"] || [lowLang isEqualToString:@"yml"] ||
                       [lowLang isEqualToString:@"toml"] || [lowLang isEqualToString:@"rb"] ||
                       [lowLang isEqualToString:@"ruby"];

    unichar stackBuf[2048];
    unichar *buf = (len <= 2048) ? stackBuf : (unichar *)malloc(len * sizeof(unichar));
    if (!buf) return out;
    [code getCharacters:buf range:NSMakeRange(0, len)];

    BOOL noBlockCommentClose = NO;
    NSUInteger i = 0;
    while (i < len) {
        unichar c = buf[i];
        if ((c == '/' && i + 1 < len && buf[i + 1] == '/') || (hashComment && c == '#')) {
            NSUInteger start = i;
            while (i < len && buf[i] != '\n') i++;
            [out addAttribute:NSForegroundColorAttributeName value:styles.commentColor range:NSMakeRange(start, i - start)];
            continue;
        }
        if (c == '/' && i + 1 < len && buf[i + 1] == '*' && !noBlockCommentClose) {
            NSUInteger start = i;
            NSUInteger p = i + 2;
            BOOL closed = NO;
            while (p + 1 < len) {
                if (buf[p] == '*' && buf[p + 1] == '/') { p += 2; closed = YES; break; }
                p++;
            }
            if (!closed) {
                noBlockCommentClose = YES;
                p = len;
            }
            [out addAttribute:NSForegroundColorAttributeName value:styles.commentColor range:NSMakeRange(start, p - start)];
            i = p;
            continue;
        }
        if (c == '"' || c == '\'') {
            NSUInteger start = i;
            unichar q = c;
            i++;
            while (i < len) {
                unichar ch = buf[i];
                if (ch == '\\' && i + 1 < len) { i += 2; continue; }
                if (ch == q || ch == '\n') { if (ch == q) i++; break; }
                i++;
            }
            [out addAttribute:NSForegroundColorAttributeName value:styles.strColor range:NSMakeRange(start, i - start)];
            continue;
        }
        if (isdigit((int)c) && (i == 0 || !isAsciiAlnum(buf[i - 1]))) {
            NSUInteger start = i;
            while (i < len && (isAsciiAlnum(buf[i]) || buf[i] == '.' || buf[i] == '_')) i++;
            [out addAttribute:NSForegroundColorAttributeName value:styles.numColor range:NSMakeRange(start, i - start)];
            continue;
        }
        if (isAsciiAlpha(c) || c == '_') {
            NSUInteger start = i;
            while (i < len && (isAsciiAlnum(buf[i]) || buf[i] == '_')) i++;
            NSString *word = [[NSString alloc] initWithCharacters:buf + start length:i - start];
            if (isKeyword(word)) {
                [out addAttribute:NSForegroundColorAttributeName value:styles.kwColor range:NSMakeRange(start, i - start)];
            } else if (c >= 'A' && c <= 'Z' && (i - start) >= 2) {
                [out addAttribute:NSForegroundColorAttributeName value:styles.typeColor range:NSMakeRange(start, i - start)];
            }
            continue;
        }
        i++;
    }
    if (buf != stackBuf) free(buf);
    return out;
}

// MARK: - Table & Block Helpers

static NSArray<NSString *> *splitTableRow(NSString *line) {
    NSString *s = trimWS(line);
    if ([s hasPrefix:@"|"]) s = [s substringFromIndex:1];
    if ([s hasSuffix:@"|"] && !(s.length >= 2 && [s characterAtIndex:s.length - 2] == '\\')) {
        s = [s substringToIndex:s.length - 1];
    }
    NSMutableArray<NSString *> *cells = [NSMutableArray new];
    NSMutableString *cur = [NSMutableString new];
    BOOL inCode = NO;
    for (NSUInteger i = 0; i < s.length; i++) {
        unichar c = [s characterAtIndex:i];
        if (c == '\\' && i + 1 < s.length && [s characterAtIndex:i + 1] == '|') {
            [cur appendString:@"|"];
            i++;
        } else if (c == '`') {
            inCode = !inCode;
            [cur appendFormat:@"%C", c];
        } else if (c == '|' && !inCode) {
            [cells addObject:trimWS(cur)];
            [cur setString:@""];
        } else {
            [cur appendFormat:@"%C", c];
        }
    }
    [cells addObject:trimWS(cur)];
    return cells;
}

static NSArray<NSNumber *> * _Nullable parseTableDelimiter(NSString *line) {
    if ([line rangeOfString:@"|"].location == NSNotFound &&
        [line rangeOfString:@"-"].location == NSNotFound) return nil;
    NSArray<NSString *> *parts = splitTableRow(line);
    if (parts.count == 0 || parts.count > 64) return nil;
    NSMutableArray<NSNumber *> *aligns = [NSMutableArray arrayWithCapacity:parts.count];
    for (NSString *p in parts) {
        if (p.length == 0) return nil;
        BOOL left = [p hasPrefix:@":"];
        BOOL right = [p hasSuffix:@":"];
        NSUInteger s = left ? 1 : 0;
        NSUInteger e = right ? p.length - 1 : p.length;
        if (e <= s) return nil;
        for (NSUInteger k = s; k < e; k++) {
            if ([p characterAtIndex:k] != '-') return nil;
        }
        NSTextAlignment a = NSTextAlignmentLeft;
        if (left && right) a = NSTextAlignmentCenter;
        else if (right) a = NSTextAlignmentRight;
        [aligns addObject:@(a)];
    }
    return aligns;
}

static BOOL isHorizontalRule(NSString *trimmed) {
    if (trimmed.length < 3) return NO;
    unichar mark = [trimmed characterAtIndex:0];
    if (mark != '-' && mark != '*' && mark != '_') return NO;
    NSUInteger count = 0;
    for (NSUInteger i = 0; i < trimmed.length; i++) {
        unichar c = [trimmed characterAtIndex:i];
        if (c == mark) count++;
        else if (c != ' ' && c != '\t') return NO;
    }
    return count >= 3;
}

static BOOL isSetextUnderline(NSString *trimmed, int *levelOut) {
    if (trimmed.length < 2) return NO;
    unichar c = [trimmed characterAtIndex:0];
    if (c != '=' && c != '-') return NO;
    for (NSUInteger i = 1; i < trimmed.length; i++) {
        if ([trimmed characterAtIndex:i] != c) return NO;
    }
    *levelOut = (c == '=') ? 1 : 2;
    return YES;
}

static BOOL lineStartsList(NSString *line, NSUInteger *visualSpacesOut, BOOL *isOrderedOut,
                           NSString **markerOut, NSString **bodyOut) {
    NSUInteger charPos = 0;
    NSUInteger visual = 0;
    NSUInteger len = line.length;
    while (charPos < len) {
        unichar sc = [line characterAtIndex:charPos];
        if (sc == ' ') { charPos++; visual += 1; }
        else if (sc == '\t') { charPos++; visual += 2; }
        else break;
    }
    if (charPos >= len) return NO;
    NSString *afterIndent = [line substringFromIndex:charPos];
    if (afterIndent.length >= 2) {
        unichar m = [afterIndent characterAtIndex:0];
        unichar sp = [afterIndent characterAtIndex:1];
        if ((m == '-' || m == '*' || m == '+') && (sp == ' ' || sp == '\t')) {
            if (visualSpacesOut) *visualSpacesOut = visual;
            if (isOrderedOut) *isOrderedOut = NO;
            if (markerOut) *markerOut = @"•";
            if (bodyOut) *bodyOut = trimWS([afterIndent substringFromIndex:2]);
            return YES;
        }
        if (isdigit((int)m)) {
            NSUInteger d = 0;
            while (d < afterIndent.length && d < 9 && isdigit((int)[afterIndent characterAtIndex:d])) d++;
            if (d > 0 && d + 1 < afterIndent.length &&
                ([afterIndent characterAtIndex:d] == '.' || [afterIndent characterAtIndex:d] == ')') &&
                ([afterIndent characterAtIndex:d + 1] == ' ' || [afterIndent characterAtIndex:d + 1] == '\t')) {
                if (visualSpacesOut) *visualSpacesOut = visual;
                if (isOrderedOut) *isOrderedOut = YES;
                if (markerOut) *markerOut = [afterIndent substringToIndex:d + 1];
                if (bodyOut) *bodyOut = trimWS([afterIndent substringFromIndex:d + 2]);
                return YES;
            }
        }
    }
    return NO;
}

static NSParagraphStyle *makeParaStyle(CGFloat before, CGFloat after, CGFloat lineMult,
                                       CGFloat headIndent, CGFloat firstIndent,
                                       NSTextAlignment align) {
    NSMutableParagraphStyle *p = [NSMutableParagraphStyle new];
    p.paragraphSpacingBefore = before;
    p.paragraphSpacing = after;
    p.lineHeightMultiple = lineMult;
    p.headIndent = headIndent;
    p.firstLineHeadIndent = firstIndent;
    p.alignment = align;
    return p;
}

// Scans a line's trimmed text to see if it begins with a valid HTML/JSX tag.
static BOOL scanLineLeadingTag(NSString *trimmed, SMTagInfo *tagOut, NSString **nameOut) {
    NSUInteger len = trimmed.length;
    if (len < 3 || [trimmed characterAtIndex:0] != '<') return NO;
    unichar stackBuf[512];
    unichar *buf = (len <= 512) ? stackBuf : (unichar *)malloc(len * sizeof(unichar));
    if (!buf) return NO;
    [trimmed getCharacters:buf range:NSMakeRange(0, len)];
    BOOL ok = scanTagBuf(buf, len, 0, tagOut);
    if (ok && nameOut) {
        *nameOut = [[NSString alloc] initWithCharacters:buf + tagOut->nameStart length:tagOut->nameLen];
    }
    if (buf != stackBuf) free(buf);
    return ok;
}

// Finds a line index >= startLine containing closing tag `</tagName>` (CI or exact).
static NSUInteger findClosingTagLine(NSArray<NSString *> *lines, NSUInteger startLine,
                                     NSString *tagName, BOOL caseInsensitive, NSRange *matchOut) {
    NSUInteger count = lines.count;
    NSString *needle = [@"</" stringByAppendingString:tagName];
    NSStringCompareOptions opts = caseInsensitive ? NSCaseInsensitiveSearch : 0;
    for (NSUInteger j = startLine; j < count; j++) {
        NSString *l = lines[j];
        NSUInteger pos = 0;
        while (pos < l.length) {
            NSRange r = [l rangeOfString:needle options:opts range:NSMakeRange(pos, l.length - pos)];
            if (r.location == NSNotFound) break;
            NSUInteger q = NSMaxRange(r);
            while (q < l.length && ([l characterAtIndex:q] == ' ' || [l characterAtIndex:q] == '\t')) q++;
            if (q < l.length && [l characterAtIndex:q] == '>') {
                if (matchOut) *matchOut = NSMakeRange(r.location, (q + 1) - r.location);
                return j;
            }
            pos = r.location + 1;
        }
    }
    return NSNotFound;
}

// MARK: - Resumable Single-Pass Block Parser

@interface SMMarkdownParser ()
@property (nonatomic, copy) NSArray<NSString *> *lines;
@property (nonatomic) NSUInteger lineIndex;
@property (nonatomic) BOOL isMDX;
@property (nonatomic) BOOL truncated;
@property (nonatomic) BOOL firstBlock;
@property (nonatomic) BOOL emittedFooter;
@property (nonatomic) NSUInteger blocksEmitted;
@property (nonatomic) CGFloat contentWidth;
@property (nonatomic, strong) SMPreviewStyleCache *styles;
@property (nonatomic, strong, nullable) SMPreviewPictures *pictures;
@end

@implementation SMMarkdownParser

- (instancetype)initWithBody:(NSString *)body
                       isMDX:(BOOL)isMDX
                   truncated:(BOOL)truncated
                contentWidth:(CGFloat)contentWidth
                      styles:(SMPreviewStyleCache *)styles
                    pictures:(nullable SMPreviewPictures *)pictures {
    if ((self = [super init])) {
        _lines = body.length > 0 ? [body componentsSeparatedByString:@"\n"] : @[];
        _lineIndex = 0;
        _isMDX = isMDX;
        _truncated = truncated;
        _firstBlock = YES;
        _emittedFooter = NO;
        _blocksEmitted = 0;
        _contentWidth = contentWidth;
        _styles = styles;
        _pictures = pictures;
    }
    return self;
}

- (BOOL)isFinished {
    return self.lineIndex >= self.lines.count && (!self.truncated || self.emittedFooter);
}

- (void)emitParagraphText:(NSString *)text to:(NSMutableAttributedString *)out maxImgWidth:(CGFloat)maxImgWidth {
    NSMutableAttributedString *block = [NSMutableAttributedString new];
    appendInline(block, text, self.styles.bodyFont, self.styles.textColor,
                 NO, NO, NO, self.isMDX, maxImgWidth, self.styles, self.pictures);
    if (block.length > 0) {
        [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: self.styles.bodyFont }]];
        NSParagraphStyle *ps = makeParaStyle(0.0, 11.0, 1.62, 0, 0, NSTextAlignmentLeft);
        [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
        [out appendAttributedString:block];
        self.firstBlock = NO;
        self.blocksEmitted++;
    }
}

- (NSAttributedString *)parseNextWithCharBudget:(NSUInteger)charBudget
                                     deadlineMs:(double)deadlineMs
                                       timedOut:(BOOL * _Nullable)timedOut {
    if (timedOut) *timedOut = NO;
    NSMutableAttributedString *out = [NSMutableAttributedString new];
    NSArray<NSString *> *lines = self.lines;
    NSUInteger count = lines.count;
    const NSUInteger maxBlocks = 3500;
    CGFloat maxImgWidth = MAX(220.0, self.contentWidth - 12.0);
    SMPreviewStyleCache *styles = self.styles;
    BOOL isMDX = self.isMDX;
    SMPreviewPictures *pictures = self.pictures;

    while (self.lineIndex < count) {
        if (charBudget != NSUIntegerMax && out.length >= charBudget) {
            return out;
        }
        if (pictures) pictures.deadlineMs = deadlineMs;
        if ((self.blocksEmitted & 15) == 0 && SMPreviewNowMs() >= deadlineMs) {
            if (timedOut) *timedOut = YES;
            return out;
        }
        if (self.blocksEmitted >= maxBlocks) {
            if (timedOut) *timedOut = YES;
            return out;
        }

        NSUInteger i = self.lineIndex;
        NSString *line = lines[i];
        NSString *trimmed = trimWS(line);
        if (trimmed.length == 0) {
            self.lineIndex = i + 1;
            continue;
        }

        // 1. Fenced code block (``` or ~~~)
        if ([trimmed hasPrefix:@"```"] || [trimmed hasPrefix:@"~~~"]) {
            unichar fenceChar = [trimmed characterAtIndex:0];
            NSUInteger fenceLen = 0;
            while (fenceLen < trimmed.length && [trimmed characterAtIndex:fenceLen] == fenceChar) fenceLen++;
            NSString *lang = trimWS([trimmed substringFromIndex:fenceLen]);
            NSRange sp = [lang rangeOfCharacterFromSet:[NSCharacterSet whitespaceCharacterSet]];
            if (sp.location != NSNotFound) lang = [lang substringToIndex:sp.location];

            i++;
            NSMutableArray<NSString *> *codeLines = [NSMutableArray new];
            while (i < count) {
                NSString *cl = lines[i];
                NSString *ct = trimWS(cl);
                NSUInteger cLen = 0;
                while (cLen < ct.length && [ct characterAtIndex:cLen] == fenceChar) cLen++;
                if (cLen >= fenceLen && trimWS([ct substringFromIndex:cLen]).length == 0) {
                    i++;
                    break;
                }
                [codeLines addObject:cl];
                i++;
            }
            self.lineIndex = i;

            NSString *codeBody = [codeLines componentsJoinedByString:@"\n"];
            NSMutableAttributedString *block = [NSMutableAttributedString new];
            if (lang.length > 0 && lang.length <= 24) {
                NSParagraphStyle *lps = makeParaStyle(self.firstBlock ? 6.0 : 12.0, 4.0, 1.25, 14.0, 14.0, NSTextAlignmentLeft);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:[lang stringByAppendingString:@"\n"] attributes:@{
                    NSFontAttributeName: styles.labelFont,
                    NSForegroundColorAttributeName: styles.mutedColor,
                    NSParagraphStyleAttributeName: lps,
                }]];
            }
            NSUInteger codeStart = block.length;
            [block appendAttributedString:highlightCode(codeBody, lang, styles)];
            [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.codeFont }]];

            NSParagraphStyle *innerPs = makeParaStyle(0.0, 0.0, 1.48, 14.0, 14.0, NSTextAlignmentLeft);
            [block addAttribute:NSParagraphStyleAttributeName value:innerPs range:NSMakeRange(codeStart, block.length - codeStart)];
            if (codeStart == 0) {
                NSRange firstLineR = [block.string lineRangeForRange:NSMakeRange(0, 0)];
                NSParagraphStyle *topPs = makeParaStyle(self.firstBlock ? 6.0 : 12.0, 0.0, 1.48, 14.0, 14.0, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:topPs range:firstLineR];
            }
            if (block.length > 0) {
                NSRange lastLineR = [block.string lineRangeForRange:NSMakeRange(block.length - 1, 0)];
                NSParagraphStyle *prev = [block attribute:NSParagraphStyleAttributeName atIndex:lastLineR.location effectiveRange:NULL];
                NSMutableParagraphStyle *botPs = [prev mutableCopy] ?: [NSMutableParagraphStyle new];
                botPs.paragraphSpacing = 14.0;
                [block addAttribute:NSParagraphStyleAttributeName value:botPs range:lastLineR];
            }
            [block addAttribute:SMCodeBlockAttributeName value:@YES range:NSMakeRange(0, block.length)];
            [out appendAttributedString:block];
            self.firstBlock = NO;
            self.blocksEmitted++;
            continue;
        }

        // 2. ATX Heading (# .. ######)
        if ([trimmed hasPrefix:@"#"]) {
            NSUInteger level = 0;
            while (level < trimmed.length && level < 6 && [trimmed characterAtIndex:level] == '#') level++;
            if (level > 0 && (level == trimmed.length || [trimmed characterAtIndex:level] == ' ' || [trimmed characterAtIndex:level] == '\t')) {
                NSString *hText = trimWS([trimmed substringFromIndex:level]);
                while ([hText hasSuffix:@"#"] && hText.length > 1) {
                    NSString *cand = [hText substringToIndex:hText.length - 1];
                    if ([cand hasSuffix:@" "] || [cand hasSuffix:@"#"]) hText = trimWS(cand);
                    else break;
                }
                NSFont *hf = [styles headingFontForLevel:level];
                CGFloat before = self.firstBlock ? 0.0 : MAX(14.0, hf.pointSize * 1.15);
                NSMutableAttributedString *block = [NSMutableAttributedString new];
                appendInline(block, hText, hf, styles.textColor, YES, NO, NO, isMDX, maxImgWidth, styles, pictures);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: hf }]];
                NSParagraphStyle *ps = makeParaStyle(before, 8.0, 1.18, 0, 0, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
                [out appendAttributedString:block];
                self.firstBlock = NO;
                self.blocksEmitted++;
                self.lineIndex = i + 1;
                continue;
            }
        }

        // 3. Horizontal Rule
        if (isHorizontalRule(trimmed)) {
            NSParagraphStyle *ps = makeParaStyle(self.firstBlock ? 6.0 : 14.0, 14.0, 1.0, 0, 0, NSTextAlignmentLeft);
            [out appendAttributedString:[[NSAttributedString alloc] initWithString:@" \n" attributes:@{
                NSFontAttributeName: [NSFont systemFontOfSize:6.0],
                NSParagraphStyleAttributeName: ps,
                SMRuleBlockAttributeName: @YES,
            }]];
            self.firstBlock = NO;
            self.blocksEmitted++;
            self.lineIndex = i + 1;
            continue;
        }

        // 4. GFM Pipe Table (header + delimiter; preserves all columns, including 13+).
        if (i + 1 < count && [trimmed rangeOfString:@"|"].location != NSNotFound) {
            NSArray<NSNumber *> *aligns = parseTableDelimiter(lines[i + 1]);
            if (aligns != nil) {
                NSArray<NSString *> *headers = splitTableRow(line);
                NSUInteger cols = MAX(aligns.count, headers.count);
                i += 2;

                NSMutableArray<NSArray<NSString *> *> *rows = [NSMutableArray new];
                [rows addObject:headers];
                while (i < count && rows.count < 200) {
                    NSString *rt = trimWS(lines[i]);
                    if (rt.length == 0 || [rt rangeOfString:@"|"].location == NSNotFound) break;
                    NSArray<NSString *> *cells = splitTableRow(lines[i]);
                    if (cells.count > cols) cols = cells.count;
                    [rows addObject:cells];
                    i++;
                }
                self.lineIndex = i;

                if (cols <= 64) {
                    NSTextTable *table = [NSTextTable new];
                    table.numberOfColumns = cols;
                    table.collapsesBorders = YES;
                    table.layoutAlgorithm = NSTextTableAutomaticLayoutAlgorithm;
                    [table setContentWidth:100.0 type:NSTextBlockPercentageValueType];

                    for (NSUInteger r = 0; r < rows.count; r++) {
                        BOOL isHead = (r == 0);
                        NSArray<NSString *> *cells = rows[r];
                        for (NSUInteger c = 0; c < cols; c++) {
                            NSString *cellText = (c < cells.count) ? cells[c] : @"";
                            NSTextAlignment align = (c < aligns.count) ? (NSTextAlignment)aligns[c].integerValue : NSTextAlignmentLeft;

                            NSTextTableBlock *tb = [[NSTextTableBlock alloc] initWithTable:table
                                                                               startingRow:(NSInteger)r
                                                                                   rowSpan:1
                                                                            startingColumn:(NSInteger)c
                                                                                columnSpan:1];
                            tb.backgroundColor = isHead ? styles.tableHeadColor : styles.pageColor;
                            [tb setWidth:1.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder];
                            [tb setBorderColor:styles.borderColor];
                            [tb setWidth:9.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMinX];
                            [tb setWidth:9.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMaxX];
                            [tb setWidth:6.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMinY];
                            [tb setWidth:6.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMaxY];

                            NSMutableParagraphStyle *cps = [NSMutableParagraphStyle new];
                            cps.textBlocks = @[tb];
                            cps.alignment = align;
                            cps.lineHeightMultiple = 1.35;

                            NSFont *cf = [styles tableFontBold:isHead];
                            NSMutableAttributedString *cellAttr = [NSMutableAttributedString new];
                            if (cellText.length > 0) {
                                appendInline(cellAttr, cellText, cf, styles.textColor, isHead, NO, NO, isMDX, maxImgWidth / MAX(1.0, (CGFloat)cols), styles, pictures);
                            }
                            [cellAttr appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: cf }]];
                            [cellAttr addAttribute:NSParagraphStyleAttributeName value:cps range:NSMakeRange(0, cellAttr.length)];
                            [out appendAttributedString:cellAttr];
                        }
                    }
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{
                        NSFontAttributeName: [NSFont systemFontOfSize:6.0],
                    }]];
                } else {
                    // Ultra-wide table (>64 columns): keep every column readable without losing data.
                    for (NSArray<NSString *> *cells in rows) {
                        [self emitParagraphText:[cells componentsJoinedByString:@"  |  "] to:out maxImgWidth:maxImgWidth];
                    }
                }
                self.firstBlock = NO;
                self.blocksEmitted++;
                continue;
            }
        }

        // 5. Blockquote (`>`) and GitHub alerts (`> [!NOTE]`)
        if ([trimmed hasPrefix:@">"]) {
            NSMutableArray<NSString *> *qLines = [NSMutableArray new];
            NSUInteger qDepth = 1;
            int alertKind = 0;
            NSString *alertTitle = nil;

            while (i < count) {
                NSString *qt = trimWS(lines[i]);
                if (![qt hasPrefix:@">"]) break;
                NSUInteger d = 0;
                NSUInteger p = 0;
                while (p < qt.length && [qt characterAtIndex:p] == '>') {
                    d++;
                    p++;
                    if (p < qt.length && [qt characterAtIndex:p] == ' ') p++;
                }
                if (qLines.count == 0 && d > 0) qDepth = MIN(d, 4);
                NSString *rest = [qt substringFromIndex:p];
                if (qLines.count == 0 && [rest hasPrefix:@"[!"]) {
                    NSString *upper = trimWS(rest).uppercaseString;
                    if ([upper isEqualToString:@"[!NOTE]"]) { alertKind = 1; alertTitle = @"Note"; i++; continue; }
                    if ([upper isEqualToString:@"[!TIP]"]) { alertKind = 2; alertTitle = @"Tip"; i++; continue; }
                    if ([upper isEqualToString:@"[!IMPORTANT]"]) { alertKind = 1; alertTitle = @"Important"; i++; continue; }
                    if ([upper isEqualToString:@"[!WARNING]"]) { alertKind = 3; alertTitle = @"Warning"; i++; continue; }
                    if ([upper isEqualToString:@"[!CAUTION]"]) { alertKind = 4; alertTitle = @"Caution"; i++; continue; }
                }
                [qLines addObject:rest];
                i++;
            }
            self.lineIndex = i;

            CGFloat indent = 16.0 * (CGFloat)qDepth;
            NSMutableAttributedString *block = [NSMutableAttributedString new];
            if (alertTitle) {
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:[alertTitle stringByAppendingString:@"\n"] attributes:@{
                    NSFontAttributeName: styles.labelBoldFont,
                    NSForegroundColorAttributeName: styles.accentColor,
                }]];
            }
            NSString *joined = [qLines componentsJoinedByString:@" "];
            appendInline(block, joined, styles.bodyFont, alertTitle ? styles.textColor : styles.mutedColor,
                         NO, NO, NO, isMDX, maxImgWidth - indent, styles, pictures);
            [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
            NSParagraphStyle *ps = makeParaStyle(self.firstBlock ? 2.0 : 8.0, 12.0, 1.55, indent, indent, NSTextAlignmentLeft);
            NSRange full = NSMakeRange(0, block.length);
            [block addAttribute:NSParagraphStyleAttributeName value:ps range:full];
            [block addAttribute:SMQuoteDepthAttributeName value:@(qDepth) range:full];
            if (alertKind > 0) [block addAttribute:SMQuoteAlertAttributeName value:@(alertKind) range:full];
            [out appendAttributedString:block];
            self.firstBlock = NO;
            self.blocksEmitted++;
            continue;
        }

        // 6. Lists & Task Lists (-, *, +, or 1.), handling both spaces and tabs.
        {
            NSUInteger visualSpaces = 0;
            BOOL isOrdered = NO;
            NSString *marker = nil;
            NSString *itemBody = nil;
            if (lineStartsList(line, &visualSpaces, &isOrdered, &marker, &itemBody)) {
                NSUInteger nest = MIN(visualSpaces / 2, 5);
                CGFloat left = 8.0 + (CGFloat)nest * 20.0;
                CGFloat bodyIndent = left + (isOrdered ? 26.0 : 20.0);

                BOOL hasTask = NO;
                BOOL taskDone = NO;
                if (!isOrdered && itemBody.length >= 3) {
                    if ([itemBody hasPrefix:@"[ ]"]) {
                        hasTask = YES; taskDone = NO;
                        itemBody = trimWS([itemBody substringFromIndex:3]);
                    } else if ([itemBody hasPrefix:@"[x]"] || [itemBody hasPrefix:@"[X]"]) {
                        hasTask = YES; taskDone = YES;
                        itemBody = trimWS([itemBody substringFromIndex:3]);
                    }
                }

                NSMutableString *fullItem = [itemBody mutableCopy];
                i++;
                while (i < count) {
                    NSString *nl = lines[i];
                    NSString *nt = trimWS(nl);
                    if (nt.length == 0) break;
                    if ([nt hasPrefix:@"#"] || [nt hasPrefix:@">"] || [nt hasPrefix:@"```"] || [nt hasPrefix:@"~~~"]) break;
                    if (lineStartsList(nl, NULL, NULL, NULL, NULL)) break;
                    if ([nl hasPrefix:@" "] || [nl hasPrefix:@"\t"]) {
                        [fullItem appendFormat:@" %@", nt];
                        i++;
                    } else {
                        break;
                    }
                }
                self.lineIndex = i;

                NSMutableAttributedString *block = [NSMutableAttributedString new];
                if (hasTask) {
                    NSTextAttachment *cb = [NSTextAttachment new];
                    cb.image = [styles makeCheckboxImageChecked:taskDone];
                    cb.bounds = NSMakeRect(0, -2.5, 14.5, 14.5);
                    [block appendAttributedString:[NSAttributedString attributedStringWithAttachment:cb]];
                    [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"  " attributes:@{ NSFontAttributeName: styles.bodyFont }]];
                } else {
                    [block appendAttributedString:[[NSAttributedString alloc] initWithString:[marker stringByAppendingString:@"  "] attributes:@{
                        NSFontAttributeName: styles.bodyFont,
                        NSForegroundColorAttributeName: styles.mutedColor,
                    }]];
                }
                appendInline(block, fullItem, styles.bodyFont, taskDone ? styles.mutedColor : styles.textColor,
                             NO, NO, taskDone, isMDX, maxImgWidth - bodyIndent, styles, pictures);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
                NSParagraphStyle *ps = makeParaStyle(self.firstBlock ? 0.0 : 2.0, 5.0, 1.55, bodyIndent, left, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
                [out appendAttributedString:block];
                self.firstBlock = NO;
                self.blocksEmitted++;
                continue;
            }
        }

        // 7. HTML comments, <script>/<style>, and MDX component blocks (whole-tag names; unclosed never swallows file).
        if ([trimmed hasPrefix:@"<"]) {
            // 7a. Block HTML comment <!-- ... -->
            if ([trimmed hasPrefix:@"<!--"]) {
                NSRange sameEnd = [trimmed rangeOfString:@"-->" options:0 range:NSMakeRange(4, trimmed.length - 4)];
                if (sameEnd.location != NSNotFound) {
                    NSString *rest = trimWS([trimmed substringFromIndex:NSMaxRange(sameEnd)]);
                    self.lineIndex = i + 1;
                    if (rest.length > 0) [self emitParagraphText:rest to:out maxImgWidth:maxImgWidth];
                    continue;
                }
                // Search following lines for `-->`.
                NSUInteger closeIdx = NSNotFound;
                NSRange closeRange = NSMakeRange(NSNotFound, 0);
                for (NSUInteger j = i + 1; j < count; j++) {
                    NSRange r = [lines[j] rangeOfString:@"-->"];
                    if (r.location != NSNotFound) { closeIdx = j; closeRange = r; break; }
                }
                if (closeIdx != NSNotFound) {
                    NSString *rest = trimWS([lines[closeIdx] substringFromIndex:NSMaxRange(closeRange)]);
                    self.lineIndex = closeIdx + 1;
                    if (rest.length > 0) [self emitParagraphText:rest to:out maxImgWidth:maxImgWidth];
                    continue;
                }
                // Unclosed comment: show source line as-is so nothing vanishes.
                self.lineIndex = i + 1;
                [self emitParagraphText:trimmed to:out maxImgWidth:maxImgWidth];
                continue;
            }

            SMTagInfo leadTag;
            NSString *tagName = nil;
            if (scanLineLeadingTag(trimmed, &leadTag, &tagName)) {
                NSString *lowName = tagName.lowercaseString;

                // 7b. Exact <script> or <style> (never matches <scripture>!).
                if (!leadTag.isClose && ([lowName isEqualToString:@"script"] || [lowName isEqualToString:@"style"])) {
                    if (leadTag.isSelfClose) {
                        NSString *rest = trimWS([trimmed substringFromIndex:leadTag.end + 1]);
                        self.lineIndex = i + 1;
                        if (rest.length > 0) [self emitParagraphText:rest to:out maxImgWidth:maxImgWidth];
                        continue;
                    }
                    // Check same line after opening tag for closing tag.
                    NSRange closeR = NSMakeRange(NSNotFound, 0);
                    NSUInteger afterOpen = leadTag.end + 1;
                    NSUInteger closeLine = NSNotFound;
                    {
                        NSString *tail = [trimmed substringFromIndex:afterOpen];
                        NSRange r = [tail rangeOfString:[@"</" stringByAppendingString:lowName] options:NSCaseInsensitiveSearch];
                        if (r.location != NSNotFound) {
                            NSUInteger q = NSMaxRange(r);
                            while (q < tail.length && ([tail characterAtIndex:q] == ' ' || [tail characterAtIndex:q] == '\t')) q++;
                            if (q < tail.length && [tail characterAtIndex:q] == '>') {
                                closeLine = i;
                                closeR = NSMakeRange(afterOpen + r.location, (q + 1) - r.location);
                            }
                        }
                    }
                    if (closeLine == NSNotFound) {
                        closeLine = findClosingTagLine(lines, i + 1, lowName, YES, &closeR);
                    }
                    if (closeLine != NSNotFound) {
                        NSString *srcLine = (closeLine == i) ? trimmed : lines[closeLine];
                        NSString *rest = trimWS([srcLine substringFromIndex:NSMaxRange(closeR)]);
                        self.lineIndex = closeLine + 1;
                        if (rest.length > 0) [self emitParagraphText:rest to:out maxImgWidth:maxImgWidth];
                        continue;
                    }
                    // Unclosed <script>/<style>: show the source line literally; never swallow the rest of the file!
                    self.lineIndex = i + 1;
                    NSMutableAttributedString *lit = [[NSMutableAttributedString alloc] initWithString:[trimmed stringByAppendingString:@"\n"] attributes:@{
                        NSFontAttributeName: styles.bodyFont,
                        NSForegroundColorAttributeName: styles.textColor,
                        NSParagraphStyleAttributeName: makeParaStyle(0.0, 11.0, 1.62, 0, 0, NSTextAlignmentLeft),
                    }];
                    [out appendAttributedString:lit];
                    self.firstBlock = NO;
                    self.blocksEmitted++;
                    continue;
                }

                // 7c. MDX Component block (uppercase name or known media tags).
                if (isMDX && !leadTag.isClose &&
                    (isupper((int)[tagName characterAtIndex:0]) ||
                     [lowName isEqualToString:@"iframe"] || [lowName isEqualToString:@"video"] || [lowName isEqualToString:@"audio"])) {
                    if (leadTag.isSelfClose) {
                        NSString *label = mdxComponentLabel(tagName);
                        NSString *titleAttr = extractAttrValue([trimmed substringToIndex:leadTag.end + 1], @"title");
                        if (titleAttr.length > 0) label = [NSString stringWithFormat:@"%@: %@", label, titleAttr];
                        NSParagraphStyle *ps = makeParaStyle(self.firstBlock ? 2.0 : 8.0, 10.0, 1.35, 12.0, 12.0, NSTextAlignmentLeft);
                        [out appendAttributedString:[[NSAttributedString alloc] initWithString:[label stringByAppendingString:@"\n"] attributes:@{
                            NSFontAttributeName: styles.labelFont,
                            NSForegroundColorAttributeName: styles.mutedColor,
                            NSParagraphStyleAttributeName: ps,
                            SMCodeBlockAttributeName: @YES,
                        }]];
                        self.firstBlock = NO;
                        self.blocksEmitted++;
                        NSString *rest = trimWS([trimmed substringFromIndex:leadTag.end + 1]);
                        self.lineIndex = i + 1;
                        if (rest.length > 0) [self emitParagraphText:rest to:out maxImgWidth:maxImgWidth];
                        continue;
                    }

                    // Container component: check same line (including empty `<Callout></Callout>`) then following lines.
                    NSUInteger afterOpen = leadTag.end + 1;
                    NSRange sameClose = findClosingTagExactInString(trimmed, afterOpen, tagName);
                    NSUInteger closeLine = NSNotFound;
                    NSRange closeR = NSMakeRange(NSNotFound, 0);
                    if (sameClose.location != NSNotFound) {
                        closeLine = i;
                        closeR = sameClose;
                    } else {
                        closeLine = findClosingTagLine(lines, i + 1, tagName, NO, &closeR);
                    }

                    if (closeLine != NSNotFound) {
                        NSString *openHead = [trimmed substringToIndex:leadTag.end + 1];
                        NSString *typeAttr = extractAttrValue(openHead, @"type");
                        NSString *titleAttr = extractAttrValue(openHead, @"title");
                        NSString *innerText = @"";
                        NSString *afterClose = @"";

                        if (closeLine == i) {
                            innerText = [trimmed substringWithRange:NSMakeRange(afterOpen, closeR.location - afterOpen)];
                            afterClose = trimWS([trimmed substringFromIndex:NSMaxRange(closeR)]);
                        } else {
                            NSMutableArray<NSString *> *parts = [NSMutableArray new];
                            NSString *firstTail = trimWS([trimmed substringFromIndex:afterOpen]);
                            if (firstTail.length > 0) [parts addObject:firstTail];
                            for (NSUInteger k = i + 1; k < closeLine; k++) [parts addObject:lines[k]];
                            NSString *lastHead = trimWS([lines[closeLine] substringToIndex:closeR.location]);
                            if (lastHead.length > 0) [parts addObject:lastHead];
                            innerText = [parts componentsJoinedByString:@"\n"];
                            afterClose = trimWS([lines[closeLine] substringFromIndex:NSMaxRange(closeR)]);
                        }
                        self.lineIndex = closeLine + 1;

                        NSMutableAttributedString *block = [NSMutableAttributedString new];
                        NSString *header = titleAttr ?: (typeAttr ? typeAttr.capitalizedString : (isMDXCalloutName(tagName) ? tagName : mdxComponentLabel(tagName)));
                        [block appendAttributedString:[[NSAttributedString alloc] initWithString:[header stringByAppendingString:@"\n"] attributes:@{
                            NSFontAttributeName: styles.labelBoldFont,
                            NSForegroundColorAttributeName: styles.accentColor,
                        }]];
                        NSString *cleanInner = trimWS(innerText);
                        if (cleanInner.length > 0) {
                            appendInline(block, cleanInner, styles.bodyFont, styles.textColor,
                                         NO, NO, NO, isMDX, maxImgWidth - 16.0, styles, pictures);
                            [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
                        }
                        NSParagraphStyle *ps = makeParaStyle(self.firstBlock ? 2.0 : 8.0, 12.0, 1.55, 16.0, 16.0, NSTextAlignmentLeft);
                        NSRange full = NSMakeRange(0, block.length);
                        [block addAttribute:NSParagraphStyleAttributeName value:ps range:full];
                        [block addAttribute:SMQuoteDepthAttributeName value:@1 range:full];
                        [block addAttribute:SMQuoteAlertAttributeName value:@1 range:full];
                        [out appendAttributedString:block];
                        self.firstBlock = NO;
                        self.blocksEmitted++;
                        if (afterClose.length > 0) [self emitParagraphText:afterClose to:out maxImgWidth:maxImgWidth];
                        continue;
                    }
                    // Unclosed container component: never swallow following sections; emit this line and move on.
                    self.lineIndex = i + 1;
                    [self emitParagraphText:trimmed to:out maxImgWidth:maxImgWidth];
                    continue;
                }
            }
        }

        // 8. Setext Heading (paragraph line followed by === or ---)
        if (i + 1 < count) {
            int setextLevel = 0;
            if (isSetextUnderline(trimWS(lines[i + 1]), &setextLevel)) {
                NSFont *hf = [styles headingFontForLevel:(NSUInteger)setextLevel];
                CGFloat before = self.firstBlock ? 0.0 : MAX(14.0, hf.pointSize * 1.15);
                NSMutableAttributedString *block = [NSMutableAttributedString new];
                appendInline(block, trimmed, hf, styles.textColor, YES, NO, NO, isMDX, maxImgWidth, styles, pictures);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: hf }]];
                NSParagraphStyle *ps = makeParaStyle(before, 8.0, 1.18, 0, 0, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
                [out appendAttributedString:block];
                self.firstBlock = NO;
                self.blocksEmitted++;
                self.lineIndex = i + 2;
                continue;
            }
        }

        // 9. Regular Paragraph (collect until blank line or next block opener)
        NSMutableArray<NSString *> *paraLines = [NSMutableArray arrayWithObject:trimmed];
        i++;
        while (i < count) {
            NSString *nl = lines[i];
            NSString *nt = trimWS(nl);
            if (nt.length == 0) break;
            if ([nt hasPrefix:@"#"] || [nt hasPrefix:@">"] || [nt hasPrefix:@"```"] || [nt hasPrefix:@"~~~"] ||
                isHorizontalRule(nt) || lineStartsList(nl, NULL, NULL, NULL, NULL)) break;
            if (i + 1 < count && [nt rangeOfString:@"|"].location != NSNotFound && parseTableDelimiter(lines[i + 1]) != nil) break;
            if (i + 1 < count) {
                int sl = 0;
                if (isSetextUnderline(trimWS(lines[i + 1]), &sl)) break;
            }
            if ([nt hasPrefix:@"<!--"]) break;
            SMTagInfo ntTag;
            NSString *ntName = nil;
            if ([nt hasPrefix:@"<"] && scanLineLeadingTag(nt, &ntTag, &ntName)) {
                NSString *lowN = ntName.lowercaseString;
                if (!ntTag.isClose && ([lowN isEqualToString:@"script"] || [lowN isEqualToString:@"style"] ||
                    (isMDX && isupper((int)[ntName characterAtIndex:0])))) {
                    break;
                }
            }
            [paraLines addObject:nt];
            i++;
        }
        self.lineIndex = i;

        NSString *para = [paraLines componentsJoinedByString:@" "];
        [self emitParagraphText:para to:out maxImgWidth:maxImgWidth];
    }

    if (self.lineIndex >= count && self.truncated && !self.emittedFooter) {
        self.emittedFooter = YES;
        NSParagraphStyle *ps = makeParaStyle(12.0, 8.0, 1.4, 0, 0, NSTextAlignmentLeft);
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"… (truncated; open in SimpleMD for the full note)\n" attributes:@{
            NSFontAttributeName: styles.labelFont,
            NSForegroundColorAttributeName: styles.mutedColor,
            NSParagraphStyleAttributeName: ps,
        }]];
    }

    return out;
}

@end

NSAttributedString *SMBuildLiteralFallback(SMPreviewSource *source,
                                           SMPreviewStyleCache *styles) {
    const NSUInteger capChars = 128 * 1024;
    NSMutableString *buf = [NSMutableString new];
    if (source.invalidUtf8) {
        [buf appendString:@"Invalid UTF-8 bytes appear as replacement characters.\n\n"];
    }
    NSString *raw = source.text ?: @"";
    BOOL clipped = source.truncated || raw.length > capChars;
    if (raw.length > capChars) {
        [buf appendString:[raw substringToIndex:capChars]];
    } else {
        [buf appendString:raw];
    }
    if (clipped) {
        [buf appendString:@"\n\n… (truncated)"];
    }
    NSParagraphStyle *ps = makeParaStyle(0.0, 0.0, 1.45, 0, 0, NSTextAlignmentLeft);
    return [[NSAttributedString alloc] initWithString:buf attributes:@{
        NSFontAttributeName: styles.codeFont,
        NSForegroundColorAttributeName: styles.textColor,
        NSParagraphStyleAttributeName: ps,
    }];
}
