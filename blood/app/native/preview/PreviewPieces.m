#import "PreviewPieces.h"
#include <stdlib.h>
#include <string.h>
#include <time.h>

NSAttributedStringKey const SMCodeBlockAttributeName  = @"SMPreviewCodeBlock";
NSAttributedStringKey const SMInlineCodeAttributeName = @"SMPreviewInlineCode";
NSAttributedStringKey const SMQuoteDepthAttributeName = @"SMPreviewQuoteDepth";
NSAttributedStringKey const SMQuoteAlertAttributeName = @"SMPreviewQuoteAlert";
NSAttributedStringKey const SMRuleBlockAttributeName  = @"SMPreviewRuleBlock";

enum {
    SMFlagMDX            = 1u,
    SMFlagInputTruncated = 2u,

    SMRecBlockStart = 1,
    SMRecRun        = 2,
    SMRecImage      = 3,
    SMRecBreak      = 4,
    SMRecBlockEnd   = 5,
    SMRecTruncated  = 6,

    SMBlkPara       = 1,
    SMBlkHeading    = 2,
    SMBlkCode       = 3,
    SMBlkListItem   = 4,
    SMBlkRule       = 5,
    SMBlkTableStart = 6,
    SMBlkTableRow   = 7,
    SMBlkTableCell  = 8,
    SMBlkTableEnd   = 9,
    SMBlkFootnote   = 10,
    SMBlkMath       = 11,

    SMStyleBold   = 1,
    SMStyleItalic = 2,
    SMStyleCode   = 4,
    SMStyleStrike = 8,
    SMStyleLink   = 16,
    SMStyleMuted  = 32,
    SMStyleSup    = 64,
    SMStyleSub    = 128,
};

// Editorial base sizes matching blood/pkg/page/theme.blood (family 0).
static const CGFloat SMEditorialBodySize = 19.0;
static const CGFloat SMEditorialCodeSize = 14.0;
static const CGFloat SMEditorialLineMult = 1.68;
static const CGFloat SMEditorialHeadingScale[6] = { 2.05, 1.55, 1.25, 1.08, 0.83, 0.67 };
static const CGFloat SMEditorialHeadingLine[6]  = { 1.15, 1.22, 1.30, 1.40, 1.68, 1.68 };

double SMPreviewNowMs(void) {
    return (double)clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6;
}

static NSFont *loadFont(NSString *name, CGFloat size, NSFont *fallback) {
    NSFont *f = [NSFont fontWithName:name size:size];
    return f ?: fallback;
}

@interface SMPreviewStyleCache ()
@property (nonatomic, strong) NSArray<NSFont *> *headingFonts;
@property (nonatomic, strong) NSArray<NSFont *> *headingItalicFonts;
@end

@implementation SMPreviewStyleCache

+ (instancetype)sharedForDark:(BOOL)dark {
    static SMPreviewStyleCache *lightCache = nil;
    static SMPreviewStyleCache *darkCache = nil;
    static dispatch_once_t onceToken;
    dispatch_once(&onceToken, ^{
        lightCache = [[SMPreviewStyleCache alloc] initWithDark:NO];
        darkCache = [[SMPreviewStyleCache alloc] initWithDark:YES];
    });
    return dark ? darkCache : lightCache;
}

- (instancetype)initWithDark:(BOOL)dark {
    if ((self = [super init])) {
        _dark = dark;
        _palette = SMPreviewPaletteForDark(dark);
        _pageColor = SMColorFromRGB(_palette.page);
        _textColor = SMColorFromRGB(_palette.text);
        _mutedColor = SMColorFromRGB(_palette.muted);
        _codeBackColor = SMColorFromRGB(_palette.codeBack);
        _tableHeadColor = SMColorFromRGB(_palette.tableHead);
        _borderColor = SMColorFromRGB(_palette.border);
        _linkColor = SMColorFromRGB(_palette.link);
        _accentColor = SMColorFromRGB(_palette.accent);

        NSFont *sysBody = [NSFont systemFontOfSize:SMEditorialBodySize];
        NSFont *sysBold = [NSFont boldSystemFontOfSize:SMEditorialBodySize];
        NSFont *sysMono = [NSFont monospacedSystemFontOfSize:SMEditorialCodeSize weight:NSFontWeightRegular];

        _bodyFont = loadFont(@"Charter-Roman", SMEditorialBodySize, sysBody);
        _boldFont = loadFont(@"Charter-Bold", SMEditorialBodySize, sysBold);
        _italicFont = loadFont(@"Charter-Italic", SMEditorialBodySize, sysBody);
        _boldItalicFont = loadFont(@"Charter-BoldItalic", SMEditorialBodySize, sysBold);
        _inlineCodeFont = loadFont(@"Menlo-Regular", SMEditorialCodeSize, sysMono);
        _codeBlockFont = loadFont(@"Menlo-Regular", SMEditorialCodeSize, sysMono);
        _labelFont = [NSFont systemFontOfSize:12.0 weight:NSFontWeightMedium];
        _supFont = loadFont(@"Charter-Roman", 13.0, [NSFont systemFontOfSize:13.0]);

        NSMutableArray<NSFont *> *hf = [NSMutableArray arrayWithCapacity:6];
        NSMutableArray<NSFont *> *hif = [NSMutableArray arrayWithCapacity:6];
        for (NSInteger i = 0; i < 6; i++) {
            CGFloat sz = round(SMEditorialBodySize * SMEditorialHeadingScale[i] * 2.0) / 2.0;
            NSFont *fb = [NSFont boldSystemFontOfSize:sz];
            [hf addObject:loadFont(@"Charter-Bold", sz, fb)];
            [hif addObject:loadFont(@"Charter-BoldItalic", sz, fb)];
        }
        _headingFonts = [hf copy];
        _headingItalicFonts = [hif copy];
    }
    return self;
}

- (NSFont *)headingFontForLevel:(NSInteger)level {
    return [self headingFontForLevel:level italic:NO];
}

- (NSFont *)headingFontForLevel:(NSInteger)level italic:(BOOL)italic {
    NSInteger idx = level - 1;
    if (idx < 0) idx = 0;
    if (idx > 5) idx = 5;
    return italic ? self.headingItalicFonts[(NSUInteger)idx] : self.headingFonts[(NSUInteger)idx];
}

@end

static NSMutableParagraphStyle *makeParagraphStyle(CGFloat before, CGFloat after, CGFloat lineMult,
                                                   CGFloat headIndent, CGFloat firstIndent,
                                                   NSTextAlignment align) {
    NSMutableParagraphStyle *ps = [NSMutableParagraphStyle new];
    ps.paragraphSpacingBefore = before;
    ps.paragraphSpacing = after;
    ps.lineHeightMultiple = lineMult;
    ps.headIndent = headIndent;
    ps.firstLineHeadIndent = firstIndent;
    ps.alignment = align;
    return ps;
}

static NSTextAlignment alignmentForCode(uint8_t code) {
    switch (code) {
        case 1: return NSTextAlignmentLeft;
        case 2: return NSTextAlignmentRight;
        case 3: return NSTextAlignmentCenter;
        default: return NSTextAlignmentNatural;
    }
}

static NSDictionary<NSAttributedStringKey, id> *runAttributes(uint8_t styleBits,
                                                              uint8_t blockKind,
                                                              uint8_t headingLevel,
                                                              uint8_t quoteDepth,
                                                              uint8_t alertKind,
                                                              NSParagraphStyle *ps,
                                                              SMPreviewStyleCache *styles) {
    BOOL isHeading = (blockKind == SMBlkHeading);
    BOOL isCodeBlk = (blockKind == SMBlkCode || blockKind == SMBlkMath);
    BOOL isBold = (styleBits & SMStyleBold) != 0;
    BOOL isItalic = (styleBits & SMStyleItalic) != 0;
    BOOL isCode = (styleBits & SMStyleCode) != 0;
    BOOL isStrike = (styleBits & SMStyleStrike) != 0;
    BOOL isLink = (styleBits & SMStyleLink) != 0;
    BOOL isMuted = (styleBits & SMStyleMuted) != 0;
    BOOL isSup = (styleBits & SMStyleSup) != 0;
    BOOL isSub = (styleBits & SMStyleSub) != 0;

    NSFont *font = styles.bodyFont;
    if (isCodeBlk) {
        font = styles.codeBlockFont;
    } else if (isCode) {
        font = styles.inlineCodeFont;
    } else if (isHeading) {
        font = [styles headingFontForLevel:(NSInteger)headingLevel italic:isItalic];
    } else if (isSup || isSub) {
        font = styles.supFont;
    } else if (isBold && isItalic) {
        font = styles.boldItalicFont;
    } else if (isBold) {
        font = styles.boldFont;
    } else if (isItalic) {
        font = styles.italicFont;
    }

    NSColor *fg = styles.textColor;
    if (isMuted) fg = styles.mutedColor;
    else if (isLink) fg = styles.linkColor;
    else if (quoteDepth > 0 && alertKind == 0 && !isCodeBlk && !isHeading) fg = styles.mutedColor;

    NSMutableDictionary<NSAttributedStringKey, id> *attrs = [NSMutableDictionary dictionaryWithCapacity:8];
    attrs[NSFontAttributeName] = font;
    attrs[NSForegroundColorAttributeName] = fg;
    attrs[NSParagraphStyleAttributeName] = ps;

    if (isStrike) attrs[NSStrikethroughStyleAttributeName] = @(NSUnderlineStyleSingle);
    if (isLink) {
        attrs[NSUnderlineStyleAttributeName] = @(NSUnderlineStyleSingle);
        attrs[NSUnderlineColorAttributeName] = [styles.linkColor colorWithAlphaComponent:0.45];
    }
    if (isSup) attrs[NSBaselineOffsetAttributeName] = @(5.0);
    else if (isSub) attrs[NSBaselineOffsetAttributeName] = @(-3.0);

    // Inline code uses a custom attribute drawn around exact glyph metrics in
    // SMPreviewLayoutManager (never NSBackgroundColorAttributeName, which shifts
    // upward with lineHeightMultiple).
    if (isCode && !isCodeBlk) {
        attrs[SMInlineCodeAttributeName] = @YES;
    }
    if (isCodeBlk) {
        attrs[SMCodeBlockAttributeName] = @YES;
    }
    if (quoteDepth > 0) {
        attrs[SMQuoteDepthAttributeName] = @(quoteDepth);
        if (alertKind > 0) attrs[SMQuoteAlertAttributeName] = @(alertKind);
    }
    return attrs;
}

static NSString *utf8StringFromBytes(const uint8_t *ptr, size_t len) {
    if (!ptr || len == 0) return @"";
    NSString *s = [[NSString alloc] initWithBytes:ptr length:len encoding:NSUTF8StringEncoding];
    if (s) return s;
    NSMutableData *d = [NSMutableData dataWithBytes:ptr length:len];
    return [[NSString alloc] initWithData:d encoding:NSISOLatin1StringEncoding] ?: @"";
}

NSAttributedString *SMBuildLiteralFallback(SMPreviewSource *source, SMPreviewStyleCache *styles) {
    NSMutableAttributedString *out = [NSMutableAttributedString new];
    NSMutableParagraphStyle *ps = makeParagraphStyle(0, 4, 1.45, 0, 0, NSTextAlignmentLeft);
    NSString *note = source.invalidUtf8
        ? @"Plain text preview (file is not valid UTF-8)\n\n"
        : @"Plain text preview\n\n";
    [out appendAttributedString:[[NSAttributedString alloc] initWithString:note attributes:@{
        NSFontAttributeName: styles.labelFont,
        NSForegroundColorAttributeName: styles.mutedColor,
        NSParagraphStyleAttributeName: ps,
    }]];
    NSString *body = source.text.length > 65536 ? [source.text substringToIndex:65536] : source.text;
    [out appendAttributedString:[[NSAttributedString alloc] initWithString:body attributes:@{
        NSFontAttributeName: styles.codeBlockFont,
        NSForegroundColorAttributeName: styles.textColor,
        NSParagraphStyleAttributeName: ps,
    }]];
    if (source.truncated || source.text.length > 65536) {
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n… (truncated; open in SimpleMD for the full note)\n" attributes:@{
            NSFontAttributeName: styles.labelFont,
            NSForegroundColorAttributeName: styles.mutedColor,
            NSParagraphStyleAttributeName: ps,
        }]];
    }
    return out;
}

static void appendImageAttachment(NSMutableAttributedString *out,
                                  NSString *alt,
                                  NSString *src,
                                  CGFloat contentWidth,
                                  NSParagraphStyle *ps,
                                  SMPreviewStyleCache *styles,
                                  SMPreviewPictures * _Nullable pictures) {
    if (pictures && [pictures isHiddenTarget:src]) return;
    NSImage *img = nil;
    if (pictures && src.length > 0) {
        img = [pictures loadLocalImageForTarget:src nowMs:SMPreviewNowMs()];
    }
    if (!img) {
        NSString *label = alt.length > 0 ? alt : (src.length > 0 ? src.lastPathComponent : @"Image");
        img = [SMPreviewPictures quietEmptyFrameWithLabel:label maxWidth:contentWidth palette:styles.palette];
    }
    NSSize sz = img.size;
    if (sz.width > contentWidth && sz.width > 0) {
        CGFloat scale = contentWidth / sz.width;
        sz = NSMakeSize(floor(sz.width * scale), floor(sz.height * scale));
    }
    if (sz.width < 1.0 || sz.height < 1.0) return;

    NSTextAttachment *att = [NSTextAttachment new];
    att.image = img;
    att.bounds = NSMakeRect(0, 0, sz.width, sz.height);
    NSMutableAttributedString *attStr = [[NSAttributedString attributedStringWithAttachment:att] mutableCopy];
    [attStr addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, attStr.length)];
    [out appendAttributedString:attStr];
}

NSAttributedString *SMBuildAttributedStringFromWire(const uint8_t *wire,
                                                    size_t wireLen,
                                                    CGFloat contentWidth,
                                                    SMPreviewStyleCache *styles,
                                                    SMPreviewPictures * _Nullable pictures) {
    NSMutableAttributedString *out = [NSMutableAttributedString new];
    if (!wire || wireLen < 8 ||
        wire[0] != 'S' || wire[1] != 'M' || wire[2] != 'P' || wire[3] != 'V' ||
        wire[4] != 1) {
        return out;
    }

    BOOL sawTruncated = (wire[5] & 1u) != 0;
    BOOL appendedTruncatedLine = NO;

    uint8_t curBlock = 0;
    uint8_t curHeadingLevel = 1;
    uint8_t curQuoteDepth = 0;
    uint8_t curAlertKind = 0;
    NSParagraphStyle *curPS = makeParagraphStyle(0, 12, SMEditorialLineMult, 0, 0, NSTextAlignmentNatural);
    BOOL blockHasContent = NO;
    BOOL isFirstBlock = YES;

    // Active table state
    NSTextTable *curTable = nil;
    NSInteger curTableCols = 0;
    NSInteger curTableRow = -1;
    NSInteger curTableCol = 0;
    BOOL curCellHeader = NO;

    size_t pos = 8;
    NSUInteger safetyRecords = 0;
    while (pos + 8 <= wireLen && safetyRecords < 200000) {
        safetyRecords++;
        uint8_t kind = wire[pos];
        uint8_t a = wire[pos + 1];
        uint8_t b = wire[pos + 2];
        uint8_t c = wire[pos + 3];
        uint32_t rlen = (uint32_t)wire[pos + 4] |
                        ((uint32_t)wire[pos + 5] << 8) |
                        ((uint32_t)wire[pos + 6] << 16) |
                        ((uint32_t)wire[pos + 7] << 24);
        pos += 8;
        if (rlen > wireLen - pos) break;
        const uint8_t *payload = wire + pos;
        pos += rlen;

        if (kind == SMRecBlockStart) {
            if (a == SMBlkTableStart) {
                curTable = [NSTextTable new];
                curTableCols = MAX(1, MIN((NSInteger)b, 64));
                curTable.numberOfColumns = (NSUInteger)curTableCols;
                curTable.collapsesBorders = YES;
                curTable.hidesEmptyCells = NO;
                curTable.layoutAlgorithm = NSTextTableAutomaticLayoutAlgorithm;
                [curTable setContentWidth:100.0 type:NSTextBlockPercentageValueType];
                curTableRow = -1;
                curTableCol = 0;
                continue;
            }
            if (a == SMBlkTableRow) {
                if (curTable) {
                    curTableRow++;
                    curTableCol = 0;
                }
                continue;
            }
            if (a == SMBlkTableCell) {
                if (!curTable || curTableRow < 0 || curTableCol >= curTableCols) {
                    curBlock = 0;
                    continue;
                }
                curBlock = SMBlkTableCell;
                curCellHeader = (c != 0);
                curQuoteDepth = 0;
                curAlertKind = 0;
                blockHasContent = NO;

                NSTextTableBlock *tb = [[NSTextTableBlock alloc] initWithTable:curTable
                                                                  startingRow:curTableRow
                                                                      rowSpan:1
                                                               startingColumn:curTableCol
                                                                   columnSpan:1];
                curTableCol++;
                // Read-view table styling: thin horizontal bottom row rules only,
                // zero vertical borders between columns.
                [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMinX];
                [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMaxX];
                [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMinY];
                [tb setWidth:(curCellHeader ? 1.25 : 0.75) type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMaxY];
                [tb setBorderColor:styles.borderColor forEdge:NSRectEdgeMaxY];
                [tb setWidth:10.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMinX];
                [tb setWidth:10.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMaxX];
                [tb setWidth:7.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMinY];
                [tb setWidth:7.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMaxY];
                tb.backgroundColor = curCellHeader ? styles.tableHeadColor : styles.pageColor;
                tb.verticalAlignment = NSTextBlockMiddleAlignment;

                NSMutableParagraphStyle *cps = makeParagraphStyle(0, 0, 1.4, 0, 0, alignmentForCode(b));
                cps.textBlocks = @[tb];
                curPS = cps;
                continue;
            }

            curBlock = a;
            curQuoteDepth = (c >> 3) & 7;
            curAlertKind = c & 7;
            blockHasContent = NO;
            CGFloat qIndent = curQuoteDepth * 18.0;

            if (a == SMBlkHeading) {
                curHeadingLevel = MAX(1, MIN(b, 6));
                CGFloat before = isFirstBlock ? 0.0 : (curHeadingLevel == 1 ? 26.0 : curHeadingLevel == 2 ? 22.0 : 16.0);
                CGFloat after = (curHeadingLevel <= 2) ? 10.0 : 8.0;
                curPS = makeParagraphStyle(before, after, SMEditorialHeadingLine[curHeadingLevel - 1], qIndent, qIndent, NSTextAlignmentNatural);
            } else if (a == SMBlkCode || a == SMBlkMath) {
                curPS = makeParagraphStyle(isFirstBlock ? 4.0 : 14.0, 14.0, 1.55, qIndent + 14.0, qIndent + 14.0, NSTextAlignmentLeft);
                if (rlen > 0) {
                    NSString *lang = utf8StringFromBytes(payload, rlen);
                    NSMutableParagraphStyle *lps = makeParagraphStyle(isFirstBlock ? 4.0 : 14.0, 4.0, 1.2, qIndent + 14.0, qIndent + 14.0, NSTextAlignmentLeft);
                    NSMutableDictionary *la = [@{
                        NSFontAttributeName: styles.labelFont,
                        NSForegroundColorAttributeName: styles.mutedColor,
                        NSParagraphStyleAttributeName: lps,
                        SMCodeBlockAttributeName: @YES,
                    } mutableCopy];
                    if (curQuoteDepth > 0) la[SMQuoteDepthAttributeName] = @(curQuoteDepth);
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:[lang stringByAppendingString:@"\n"] attributes:la]];
                    curPS = makeParagraphStyle(0.0, 14.0, 1.55, qIndent + 14.0, qIndent + 14.0, NSTextAlignmentLeft);
                    blockHasContent = YES;
                }
            } else if (a == SMBlkListItem) {
                NSInteger listDepth = MAX(1, (NSInteger)((b >> 4) & 7));
                uint8_t task = b & 3;
                CGFloat indent = qIndent + listDepth * 22.0;
                curPS = makeParagraphStyle(isFirstBlock ? 0.0 : 3.0, 5.0, SMEditorialLineMult, indent, MAX(qIndent, indent - 18.0), NSTextAlignmentNatural);
                NSString *prefix = nil;
                if (task == 1) prefix = @"☐ ";
                else if (task == 2) prefix = @"☑ ";
                else prefix = (rlen > 0) ? utf8StringFromBytes(payload, rlen) : @"• ";
                NSMutableDictionary *pa = [runAttributes(SMStyleMuted, SMBlkPara, 0, curQuoteDepth, curAlertKind, curPS, styles) mutableCopy];
                if (task == 2) pa[NSForegroundColorAttributeName] = styles.accentColor;
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:prefix attributes:pa]];
                blockHasContent = YES;
            } else if (a == SMBlkRule) {
                curPS = makeParagraphStyle(14.0, 14.0, 1.0, qIndent, qIndent, NSTextAlignmentLeft);
                NSDictionary *ra = @{
                    NSFontAttributeName: [NSFont systemFontOfSize:4.0],
                    NSForegroundColorAttributeName: NSColor.clearColor,
                    NSParagraphStyleAttributeName: curPS,
                    SMRuleBlockAttributeName: @YES,
                };
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:@" \n" attributes:ra]];
                blockHasContent = YES;
                isFirstBlock = NO;
            } else if (a == SMBlkFootnote) {
                curPS = makeParagraphStyle(4.0, 6.0, 1.5, qIndent + 14.0, qIndent + 14.0, NSTextAlignmentNatural);
            } else {
                curPS = makeParagraphStyle(isFirstBlock ? 0.0 : 4.0, 12.0, SMEditorialLineMult, qIndent, qIndent, NSTextAlignmentNatural);
            }
            isFirstBlock = NO;
            continue;
        }

        if (kind == SMRecRun && curBlock != 0) {
            NSString *txt = utf8StringFromBytes(payload, rlen);
            if (txt.length > 0) {
                uint8_t st = a;
                if (curBlock == SMBlkTableCell && curCellHeader) st |= SMStyleBold;
                NSDictionary *attrs = runAttributes(st, curBlock, curHeadingLevel, curQuoteDepth, curAlertKind, curPS, styles);
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:txt attributes:attrs]];
                blockHasContent = YES;
            }
            continue;
        }

        if (kind == SMRecBreak && curBlock != 0) {
            NSDictionary *attrs = runAttributes(0, curBlock, curHeadingLevel, curQuoteDepth, curAlertKind, curPS, styles);
            [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:attrs]];
            blockHasContent = YES;
            continue;
        }

        if (kind == SMRecImage && curBlock != 0 && rlen >= 2) {
            uint16_t altLen = (uint16_t)payload[0] | ((uint16_t)payload[1] << 8);
            if (2u + (size_t)altLen <= rlen) {
                NSString *alt = utf8StringFromBytes(payload + 2, altLen);
                NSString *src = utf8StringFromBytes(payload + 2 + altLen, rlen - 2 - altLen);
                appendImageAttachment(out, alt, src, contentWidth, curPS, styles, pictures);
                blockHasContent = YES;
            }
            continue;
        }

        if (kind == SMRecBlockEnd) {
            if (a == SMBlkTableEnd) {
                // Separate table from following block cleanly.
                NSMutableParagraphStyle *gap = makeParagraphStyle(0, 10, 0.5, 0, 0, NSTextAlignmentLeft);
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{
                    NSFontAttributeName: [NSFont systemFontOfSize:4.0],
                    NSParagraphStyleAttributeName: gap,
                }]];
                curTable = nil;
                curTableCols = 0;
                curTableRow = -1;
                continue;
            }
            if (a == SMBlkTableRow) {
                // Pad missing trailing cells in short rows so NSTextTable stays aligned.
                while (curTable && curTableRow >= 0 && curTableCol < curTableCols) {
                    NSTextTableBlock *tb = [[NSTextTableBlock alloc] initWithTable:curTable
                                                                      startingRow:curTableRow
                                                                          rowSpan:1
                                                                   startingColumn:curTableCol
                                                                       columnSpan:1];
                    curTableCol++;
                    [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMinX];
                    [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMaxX];
                    [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMinY];
                    [tb setWidth:0.75 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMaxY];
                    [tb setBorderColor:styles.borderColor forEdge:NSRectEdgeMaxY];
                    tb.backgroundColor = styles.pageColor;
                    NSMutableParagraphStyle *cps = makeParagraphStyle(0, 0, 1.4, 0, 0, NSTextAlignmentLeft);
                    cps.textBlocks = @[tb];
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{
                        NSFontAttributeName: styles.bodyFont,
                        NSParagraphStyleAttributeName: cps,
                    }]];
                }
                continue;
            }
            if (curBlock != 0 && curBlock != SMBlkRule) {
                NSDictionary *endAttrs = runAttributes(0, curBlock, curHeadingLevel, curQuoteDepth, curAlertKind, curPS, styles);
                if (!blockHasContent && curBlock == SMBlkTableCell) {
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:@" \n" attributes:endAttrs]];
                } else if (blockHasContent) {
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:endAttrs]];
                }
            }
            curBlock = 0;
            curQuoteDepth = 0;
            curAlertKind = 0;
            curCellHeader = NO;
            blockHasContent = NO;
            continue;
        }

        if (kind == SMRecTruncated) {
            sawTruncated = YES;
        }
    }

    if (sawTruncated && !appendedTruncatedLine) {
        NSMutableParagraphStyle *tps = makeParagraphStyle(12.0, 8.0, 1.4, 0, 0, NSTextAlignmentLeft);
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"… (truncated; open in SimpleMD for the full note)\n" attributes:@{
            NSFontAttributeName: styles.labelFont,
            NSForegroundColorAttributeName: styles.mutedColor,
            NSParagraphStyleAttributeName: tps,
        }]];
    }
    return out;
}

NSAttributedString *SMRenderPreviewFromSource(SMPreviewSource *source,
                                              BOOL isMDX,
                                              CGFloat contentWidth,
                                              SMPreviewStyleCache *styles,
                                              SMPreviewPictures * _Nullable pictures) {
    if (!source) return [NSAttributedString new];
    if (source.invalidUtf8) {
        return SMBuildLiteralFallback(source, styles);
    }
    const size_t wireCap = 512 * 1024;
    uint8_t *wireBuf = (uint8_t *)malloc(wireCap);
    if (!wireBuf) return SMBuildLiteralFallback(source, styles);

    uint32_t flags = (isMDX ? SMFlagMDX : 0u) | (source.truncated ? SMFlagInputTruncated : 0u);
    const uint8_t *srcPtr = (const uint8_t *)source.utf8Bytes.bytes;
    size_t srcLen = source.utf8Bytes.length;

    blood_thread_enter();
    uint64_t written = sm_preview_parse(srcPtr ? srcPtr : (const uint8_t *)"", srcLen, flags, wireBuf, wireCap);
    blood_thread_leave();

    NSAttributedString *result = nil;
    if (written >= 8 && written <= wireCap) {
        result = SMBuildAttributedStringFromWire(wireBuf, (size_t)written, contentWidth, styles, pictures);
    } else {
        result = SMBuildLiteralFallback(source, styles);
    }
    free(wireBuf);
    return result;
}
