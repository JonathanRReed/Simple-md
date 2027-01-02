#import "PreviewMarkdown.h"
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

static NSImage *makeCheckboxImage(BOOL checked, SMPreviewPalette pal) {
    NSSize sz = NSMakeSize(14.5, 14.5);
    return [NSImage imageWithSize:sz flipped:NO drawingHandler:^BOOL(NSRect r) {
        NSRect box = NSInsetRect(r, 1.0, 1.0);
        NSBezierPath *path = [NSBezierPath bezierPathWithRoundedRect:box xRadius:3.0 yRadius:3.0];
        if (checked) {
            [SMColorFromRGB(pal.accent) setFill];
            [path fill];
            NSBezierPath *tick = [NSBezierPath bezierPath];
            [tick moveToPoint:NSMakePoint(3.6, 7.2)];
            [tick lineToPoint:NSMakePoint(6.2, 4.4)];
            [tick lineToPoint:NSMakePoint(11.0, 10.2)];
            tick.lineWidth = 1.8;
            tick.lineCapStyle = NSLineCapStyleRound;
            tick.lineJoinStyle = NSLineJoinStyleRound;
            [SMColorFromRGB(pal.page) setStroke];
            [tick stroke];
        } else {
            [SMColorFromRGB(pal.page) setFill];
            [path fill];
            [SMColorFromRGB(pal.border) setStroke];
            path.lineWidth = 1.3;
            [path stroke];
        }
        return YES;
    }];
}

@implementation SMPreviewStyleCache {
    NSFont *_bodyFont;
    NSFont *_boldFont;
    NSFont *_italicFont;
    NSFont *_boldItalicFont;
    NSFont *_codeFont;
    NSFont *_inlineCodeFont;
    NSFont *_labelFont;
    NSFont *_labelBoldFont;
    NSFont *_headingFonts[6];
    NSFont *_tableFontReg;
    NSFont *_tableFontBold;
    NSImage *_checkboxOff;
    NSImage *_checkboxOn;
}

+ (instancetype)sharedForDark:(BOOL)dark {
    static SMPreviewStyleCache *lightCache = nil;
    static SMPreviewStyleCache *darkCache = nil;
    @synchronized(self) {
        if (dark) {
            if (!darkCache) darkCache = [[self alloc] initWithDark:YES];
            return darkCache;
        } else {
            if (!lightCache) lightCache = [[self alloc] initWithDark:NO];
            return lightCache;
        }
    }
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
        _selectColor = SMColorFromRGB(_palette.select);
        _kwColor = SMColorFromRGB(_palette.codeKeyword);
        _strColor = SMColorFromRGB(_palette.codeString);
        _numColor = SMColorFromRGB(_palette.codeNumber);
        _funcColor = SMColorFromRGB(_palette.codeFunc);
        _typeColor = SMColorFromRGB(_palette.codeType);
        _commentColor = SMColorFromRGB(_palette.codeComment);
    }
    return self;
}

- (NSFont *)bodyFont {
    if (!_bodyFont) _bodyFont = loadFont(@"Charter-Roman", 17.5, [NSFont systemFontOfSize:17.5 weight:NSFontWeightRegular]);
    return _bodyFont;
}
- (NSFont *)boldFont {
    if (!_boldFont) _boldFont = loadFont(@"Charter-Bold", 17.5, [NSFont systemFontOfSize:17.5 weight:NSFontWeightBold]);
    return _boldFont;
}
- (NSFont *)italicFont {
    if (!_italicFont) _italicFont = loadFont(@"Charter-Italic", 17.5, self.bodyFont);
    return _italicFont;
}
- (NSFont *)boldItalicFont {
    if (!_boldItalicFont) _boldItalicFont = loadFont(@"Charter-BoldItalic", 17.5, self.boldFont);
    return _boldItalicFont;
}
- (NSFont *)codeFont {
    if (!_codeFont) _codeFont = loadFont(@"Menlo-Regular", 13.5, [NSFont monospacedSystemFontOfSize:13.5 weight:NSFontWeightRegular]);
    return _codeFont;
}
- (NSFont *)inlineCodeFont {
    if (!_inlineCodeFont) _inlineCodeFont = loadFont(@"Menlo-Regular", 14.5, [NSFont monospacedSystemFontOfSize:14.5 weight:NSFontWeightRegular]);
    return _inlineCodeFont;
}
- (NSFont *)labelFont {
    if (!_labelFont) _labelFont = [NSFont systemFontOfSize:12.5 weight:NSFontWeightMedium];
    return _labelFont;
}
- (NSFont *)labelBoldFont {
    if (!_labelBoldFont) _labelBoldFont = [NSFont systemFontOfSize:13.0 weight:NSFontWeightSemibold];
    return _labelBoldFont;
}
- (NSFont *)headingFontForLevel:(NSUInteger)level {
    NSUInteger idx = (level >= 1 && level <= 6) ? (level - 1) : 0;
    if (!_headingFonts[idx]) {
        static const CGFloat ratios[6] = { 2.05, 1.55, 1.25, 1.08, 0.83, 0.67 };
        CGFloat sz = round(17.5 * ratios[idx] * 2.0) * 0.5;
        if (sz < 13.0) sz = 13.0;
        _headingFonts[idx] = loadFont(@"Charter-Bold", sz, [NSFont systemFontOfSize:sz weight:NSFontWeightBold]);
    }
    return _headingFonts[idx];
}
- (NSFont *)tableFontBold:(BOOL)bold {
    if (bold) {
        if (!_tableFontBold) _tableFontBold = loadFont(@"Charter-Bold", 15.0, self.boldFont);
        return _tableFontBold;
    }
    if (!_tableFontReg) _tableFontReg = loadFont(@"Charter-Roman", 15.0, self.bodyFont);
    return _tableFontReg;
}
- (NSImage *)checkboxOff {
    if (!_checkboxOff) _checkboxOff = makeCheckboxImage(NO, _palette);
    return _checkboxOff;
}
- (NSImage *)checkboxOn {
    if (!_checkboxOn) _checkboxOn = makeCheckboxImage(YES, _palette);
    return _checkboxOn;
}

@end

// MARK: - Helpers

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

// Strips <script>/<style> bodies and raw HTML tags iteratively (O(N), safe for 6,000+ nested tags).
static NSString *stripHTMLIteratively(NSString *html) {
    if ([html rangeOfString:@"<"].location == NSNotFound) return decodeEntitiesOnce(html);
    NSUInteger len = html.length;
    NSMutableString *out = [NSMutableString stringWithCapacity:len];
    NSUInteger i = 0;
    BOOL skippingRaw = NO;
    NSString *skipEndTag = nil;

    while (i < len) {
        if (skippingRaw) {
            NSRange endR = [html rangeOfString:skipEndTag
                                       options:NSCaseInsensitiveSearch
                                         range:NSMakeRange(i, len - i)];
            if (endR.location == NSNotFound) break;
            i = NSMaxRange(endR);
            skippingRaw = NO;
            continue;
        }
        unichar c = [html characterAtIndex:i];
        if (c == '<') {
            // Check for HTML comment <!-- ... -->
            if (i + 3 < len && [[html substringWithRange:NSMakeRange(i, 4)] isEqualToString:@"<!--"]) {
                NSRange endC = [html rangeOfString:@"-->" options:0 range:NSMakeRange(i + 4, len - (i + 4))];
                i = (endC.location == NSNotFound) ? len : NSMaxRange(endC);
                continue;
            }
            // Scan tag end respecting quotes.
            NSUInteger j = i + 1;
            unichar quote = 0;
            BOOL closed = NO;
            while (j < len) {
                unichar ch = [html characterAtIndex:j];
                if (quote) {
                    if (ch == quote) quote = 0;
                } else if (ch == '"' || ch == '\'') {
                    quote = ch;
                } else if (ch == '>') {
                    closed = YES;
                    break;
                }
                j++;
            }
            if (!closed) {
                [out appendString:[html substringFromIndex:i]];
                break;
            }
            NSString *inside = [html substringWithRange:NSMakeRange(i + 1, j - i - 1)];
            NSString *low = trimWS(inside).lowercaseString;
            if ([low hasPrefix:@"script"] && (low.length == 6 || [low characterAtIndex:6] <= ' ' || [low characterAtIndex:6] == '/')) {
                if (![low hasSuffix:@"/"]) { skippingRaw = YES; skipEndTag = @"</script>"; }
            } else if ([low hasPrefix:@"style"] && (low.length == 5 || [low characterAtIndex:5] <= ' ' || [low characterAtIndex:5] == '/')) {
                if (![low hasSuffix:@"/"]) { skippingRaw = YES; skipEndTag = @"</style>"; }
            } else if ([low isEqualToString:@"br"] || [low isEqualToString:@"br/"]) {
                [out appendString:@"\n"];
            }
            i = j + 1;
        } else {
            NSUInteger start = i;
            while (i < len && [html characterAtIndex:i] != '<') i++;
            [out appendString:[html substringWithRange:NSMakeRange(start, i - start)]];
        }
    }
    return decodeEntitiesOnce(out);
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

// MARK: - Inline Scanner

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
                         SMPreviewPictures * _Nullable pictures,
                         int depth) {
    if (rawText.length == 0) return;
    NSMutableDictionary<NSAttributedStringKey, id> *baseAttrs = [@{
        NSFontAttributeName: baseFont,
        NSForegroundColorAttributeName: baseColor,
    } mutableCopy];
    if (isStrike) baseAttrs[NSStrikethroughStyleAttributeName] = @(NSUnderlineStyleSingle);

    if (depth > 4) {
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:decodeEntitiesOnce(rawText) attributes:baseAttrs]];
        return;
    }

    NSUInteger len = rawText.length;
    NSUInteger i = 0;
    NSMutableString *plain = [NSMutableString new];

    void (^flushPlain)(void) = ^{
        if (plain.length == 0) return;
        NSString *decoded = decodeEntitiesOnce(plain);
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:decoded attributes:baseAttrs]];
        [plain setString:@""];
    };

    NSFont *(^resolveFont)(BOOL, BOOL) = ^NSFont *(BOOL b, BOOL it) {
        if (baseFont == styles.bodyFont || baseFont == styles.boldFont ||
            baseFont == styles.italicFont || baseFont == styles.boldItalicFont) {
            if (b && it) return styles.boldItalicFont;
            if (b) return styles.boldFont;
            if (it) return styles.italicFont;
            return styles.bodyFont;
        }
        NSFontDescriptorSymbolicTraits traits = baseFont.fontDescriptor.symbolicTraits;
        if (b) traits |= NSFontDescriptorTraitBold;
        if (it) traits |= NSFontDescriptorTraitItalic;
        NSFontDescriptor *desc = [baseFont.fontDescriptor fontDescriptorWithSymbolicTraits:traits];
        return (desc ? [NSFont fontWithDescriptor:desc size:baseFont.pointSize] : nil) ?: baseFont;
    };

    while (i < len) {
        unichar c = [rawText characterAtIndex:i];

        // Backslash escape of ASCII punctuation.
        if (c == '\\' && i + 1 < len) {
            unichar nxt = [rawText characterAtIndex:i + 1];
            if (nxt >= '!' && nxt <= '~' && !isalnum((int)nxt)) {
                [plain appendFormat:@"%C", nxt];
                i += 2;
                continue;
            }
        }

        // Inline code: `...` or ``...``
        if (c == '`') {
            NSUInteger ticks = 0;
            while (i + ticks < len && [rawText characterAtIndex:i + ticks] == '`') ticks++;
            NSString *delim = [rawText substringWithRange:NSMakeRange(i, ticks)];
            NSRange close = [rawText rangeOfString:delim options:0 range:NSMakeRange(i + ticks, len - (i + ticks))];
            if (close.location != NSNotFound) {
                flushPlain();
                NSString *code = [rawText substringWithRange:NSMakeRange(i + ticks, close.location - (i + ticks))];
                if (code.length >= 2 && [code hasPrefix:@" "] && [code hasSuffix:@" "] &&
                    [code stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]].length > 0) {
                    code = [code substringWithRange:NSMakeRange(1, code.length - 2)];
                }
                NSDictionary *codeAttrs = @{
                    NSFontAttributeName: styles.inlineCodeFont,
                    NSForegroundColorAttributeName: baseColor,
                    NSBackgroundColorAttributeName: styles.codeBackColor,
                };
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:code attributes:codeAttrs]];
                i = NSMaxRange(close);
                continue;
            }
        }

        // Image: ![alt](target)
        if (c == '!' && i + 1 < len && [rawText characterAtIndex:i + 1] == '[') {
            NSRange closeB = [rawText rangeOfString:@"](" options:0 range:NSMakeRange(i + 2, len - (i + 2))];
            if (closeB.location != NSNotFound) {
                NSUInteger urlStart = NSMaxRange(closeB);
                NSUInteger p = urlStart;
                int parenDepth = 0;
                while (p < len) {
                    unichar pc = [rawText characterAtIndex:p];
                    if (pc == '\\' && p + 1 < len) { p += 2; continue; }
                    if (pc == '(') parenDepth++;
                    else if (pc == ')') {
                        if (parenDepth == 0) break;
                        parenDepth--;
                    }
                    p++;
                }
                if (p < len) {
                    flushPlain();
                    NSString *alt = [rawText substringWithRange:NSMakeRange(i + 2, closeB.location - (i + 2))];
                    NSString *rawUrl = trimWS([rawText substringWithRange:NSMakeRange(urlStart, p - urlStart)]);
                    // Drop optional title after whitespace.
                    NSRange sp = [rawUrl rangeOfCharacterFromSet:[NSCharacterSet whitespaceCharacterSet]];
                    if (sp.location != NSNotFound && ![rawUrl hasPrefix:@"<"]) {
                        rawUrl = [rawUrl substringToIndex:sp.location];
                    }
                    [out appendAttributedString:makeImageAttachment(alt, rawUrl, maxWidth, styles, pictures)];
                    i = p + 1;
                    continue;
                }
            }
        }

        // Link: [label](url) -- styled like Read view, intentionally NOT clickable (no NSLinkAttributeName).
        if (c == '[') {
            NSUInteger scan = i + 1;
            int bracketDepth = 0;
            while (scan < len) {
                unichar sc = [rawText characterAtIndex:scan];
                if (sc == '\\' && scan + 1 < len) { scan += 2; continue; }
                if (sc == '[') bracketDepth++;
                else if (sc == ']') {
                    if (bracketDepth == 0) break;
                    bracketDepth--;
                }
                scan++;
            }
            if (scan + 1 < len && [rawText characterAtIndex:scan] == ']' && [rawText characterAtIndex:scan + 1] == '(') {
                NSUInteger p = scan + 2;
                int parenDepth = 0;
                while (p < len) {
                    unichar pc = [rawText characterAtIndex:p];
                    if (pc == '\\' && p + 1 < len) { p += 2; continue; }
                    if (pc == '(') parenDepth++;
                    else if (pc == ')') {
                        if (parenDepth == 0) break;
                        parenDepth--;
                    }
                    p++;
                }
                if (p < len) {
                    flushPlain();
                    NSString *label = [rawText substringWithRange:NSMakeRange(i + 1, scan - (i + 1))];
                    NSUInteger startLoc = out.length;
                    NSColor *lColor = styles.palette.editorialLinks ? baseColor : styles.linkColor;
                    appendInline(out, label, baseFont, lColor, isBold, isItalic, isStrike, isMDX, maxWidth, styles, pictures, depth + 1);
                    if (out.length > startLoc) {
                        NSRange lr = NSMakeRange(startLoc, out.length - startLoc);
                        [out addAttribute:NSUnderlineStyleAttributeName value:@(NSUnderlineStyleSingle) range:lr];
                        [out addAttribute:NSUnderlineColorAttributeName value:styles.accentColor range:lr];
                    }
                    i = p + 1;
                    continue;
                }
            }
        }

        // Bold-italic (*** / ___), bold (** / __), italic (* / _), strikethrough (~~).
        if (c == '*' || c == '_' || c == '~') {
            NSUInteger run = 0;
            while (i + run < len && [rawText characterAtIndex:i + run] == c && run < 3) run++;
            BOOL allow = YES;
            if (c == '~' && run != 2) allow = NO;
            if (c == '_' && i > 0 && isalnum((int)[rawText characterAtIndex:i - 1])) allow = NO;
            if (allow && i + run < len && [rawText characterAtIndex:i + run] > ' ') {
                NSString *marker = [rawText substringWithRange:NSMakeRange(i, run)];
                NSRange close = [rawText rangeOfString:marker options:0 range:NSMakeRange(i + run, len - (i + run))];
                while (close.location != NSNotFound) {
                    BOOL goodEnd = (close.location > i + run) &&
                                   ([rawText characterAtIndex:close.location - 1] > ' ');
                    if (goodEnd && c == '_' && NSMaxRange(close) < len &&
                        isalnum((int)[rawText characterAtIndex:NSMaxRange(close)])) {
                        goodEnd = NO;
                    }
                    if (goodEnd) break;
                    NSUInteger nxt = close.location + 1;
                    if (nxt >= len) { close.location = NSNotFound; break; }
                    close = [rawText rangeOfString:marker options:0 range:NSMakeRange(nxt, len - nxt)];
                }
                if (close.location != NSNotFound) {
                    flushPlain();
                    NSString *inner = [rawText substringWithRange:NSMakeRange(i + run, close.location - (i + run))];
                    BOOL nb = isBold || (c != '~' && (run == 2 || run == 3));
                    BOOL ni = isItalic || (c != '~' && (run == 1 || run == 3));
                    BOOL ns = isStrike || (c == '~' && run == 2);
                    appendInline(out, inner, resolveFont(nb, ni), baseColor, nb, ni, ns, isMDX, maxWidth, styles, pictures, depth + 1);
                    i = NSMaxRange(close);
                    continue;
                }
            }
        }

        // MDX inline expression `{...}` rendered safely as muted literal text (never evaluated).
        if (isMDX && c == '{') {
            NSUInteger j = i + 1;
            int braces = 1;
            while (j < len && braces > 0) {
                unichar ch = [rawText characterAtIndex:j];
                if (ch == '{') braces++;
                else if (ch == '}') braces--;
                j++;
            }
            if (braces == 0) {
                flushPlain();
                NSString *expr = [rawText substringWithRange:NSMakeRange(i, j - i)];
                NSDictionary *eAttrs = @{
                    NSFontAttributeName: styles.inlineCodeFont,
                    NSForegroundColorAttributeName: styles.mutedColor,
                    NSBackgroundColorAttributeName: styles.codeBackColor,
                };
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:expr attributes:eAttrs]];
                i = j;
                continue;
            }
        }

        // Inline raw HTML or autolink `<...>`
        if (c == '<') {
            NSUInteger j = i + 1;
            unichar quote = 0;
            BOOL closed = NO;
            while (j < len) {
                unichar ch = [rawText characterAtIndex:j];
                if (quote) {
                    if (ch == quote) quote = 0;
                } else if (ch == '"' || ch == '\'') {
                    quote = ch;
                } else if (ch == '>') {
                    closed = YES;
                    break;
                }
                j++;
            }
            if (closed) {
                NSString *inside = [rawText substringWithRange:NSMakeRange(i + 1, j - i - 1)];
                if ([inside hasPrefix:@"http://"] || [inside hasPrefix:@"https://"] || [inside hasPrefix:@"mailto:"]) {
                    flushPlain();
                    NSColor *lColor = styles.palette.editorialLinks ? baseColor : styles.linkColor;
                    NSDictionary *la = @{
                        NSFontAttributeName: baseFont,
                        NSForegroundColorAttributeName: lColor,
                        NSUnderlineStyleAttributeName: @(NSUnderlineStyleSingle),
                        NSUnderlineColorAttributeName: styles.accentColor,
                    };
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:inside attributes:la]];
                    i = j + 1;
                    continue;
                }
                // Check for <script> or <style> inline.
                NSString *low = trimWS(inside).lowercaseString;
                if ([low hasPrefix:@"script"] || [low hasPrefix:@"style"]) {
                    NSString *closeTag = [low hasPrefix:@"script"] ? @"</script>" : @"</style>";
                    NSRange endR = [rawText rangeOfString:closeTag options:NSCaseInsensitiveSearch range:NSMakeRange(j + 1, len - (j + 1))];
                    i = (endR.location == NSNotFound) ? len : NSMaxRange(endR);
                    continue;
                }
                // Self-closing MDX component inline: `<Badge ... />`
                if (isMDX && [inside hasSuffix:@"/"] && inside.length >= 2 && isupper((int)[inside characterAtIndex:0])) {
                    NSUInteger k = 0;
                    while (k < inside.length && (isalnum((int)[inside characterAtIndex:k]) || [inside characterAtIndex:k] == '.' || [inside characterAtIndex:k] == '_')) k++;
                    NSString *comp = [inside substringToIndex:k];
                    flushPlain();
                    NSDictionary *pill = @{
                        NSFontAttributeName: styles.labelFont,
                        NSForegroundColorAttributeName: styles.mutedColor,
                        NSBackgroundColorAttributeName: styles.codeBackColor,
                    };
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:[NSString stringWithFormat:@" %@ ", mdxComponentLabel(comp)] attributes:pill]];
                    i = j + 1;
                    continue;
                }
                // Strip any other HTML tag (`<span>`, `</a>`, `<br>`, etc.).
                if (inside.length > 0 && (isalpha((int)[inside characterAtIndex:0]) || [inside characterAtIndex:0] == '/' || [inside characterAtIndex:0] == '!')) {
                    if ([low isEqualToString:@"br"] || [low isEqualToString:@"br/"]) {
                        [plain appendString:@"\n"];
                    }
                    i = j + 1;
                    continue;
                }
            }
        }

        [plain appendFormat:@"%C", c];
        i++;
    }
    flushPlain();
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
    if (code.length == 0 || code.length > 24000) return out;
    NSString *lowLang = lang.lowercaseString;
    BOOL hashComment = [lowLang isEqualToString:@"py"] || [lowLang isEqualToString:@"python"] ||
                       [lowLang isEqualToString:@"sh"] || [lowLang isEqualToString:@"bash"] ||
                       [lowLang isEqualToString:@"zsh"] || [lowLang isEqualToString:@"shell"] ||
                       [lowLang isEqualToString:@"yaml"] || [lowLang isEqualToString:@"yml"] ||
                       [lowLang isEqualToString:@"toml"] || [lowLang isEqualToString:@"rb"] ||
                       [lowLang isEqualToString:@"ruby"];
    NSUInteger len = code.length;
    NSUInteger i = 0;
    while (i < len) {
        unichar c = [code characterAtIndex:i];
        // Line comment: // or #
        if ((c == '/' && i + 1 < len && [code characterAtIndex:i + 1] == '/') ||
            (hashComment && c == '#')) {
            NSUInteger start = i;
            while (i < len && [code characterAtIndex:i] != '\n') i++;
            [out addAttribute:NSForegroundColorAttributeName value:styles.commentColor range:NSMakeRange(start, i - start)];
            continue;
        }
        // Block comment: /* ... */
        if (c == '/' && i + 1 < len && [code characterAtIndex:i + 1] == '*') {
            NSUInteger start = i;
            NSRange end = [code rangeOfString:@"*/" options:0 range:NSMakeRange(i + 2, len - (i + 2))];
            i = (end.location == NSNotFound) ? len : NSMaxRange(end);
            [out addAttribute:NSForegroundColorAttributeName value:styles.commentColor range:NSMakeRange(start, i - start)];
            continue;
        }
        // String literal
        if (c == '"' || c == '\'') {
            NSUInteger start = i;
            unichar q = c;
            i++;
            while (i < len) {
                unichar ch = [code characterAtIndex:i];
                if (ch == '\\' && i + 1 < len) { i += 2; continue; }
                if (ch == q || ch == '\n') { if (ch == q) i++; break; }
                i++;
            }
            [out addAttribute:NSForegroundColorAttributeName value:styles.strColor range:NSMakeRange(start, i - start)];
            continue;
        }
        // Number
        if (isdigit((int)c) && (i == 0 || !isalnum((int)[code characterAtIndex:i - 1]))) {
            NSUInteger start = i;
            while (i < len && (isalnum((int)[code characterAtIndex:i]) || [code characterAtIndex:i] == '.' || [code characterAtIndex:i] == '_')) i++;
            [out addAttribute:NSForegroundColorAttributeName value:styles.numColor range:NSMakeRange(start, i - start)];
            continue;
        }
        // Identifier / keyword / capitalized Type
        if (isalpha((int)c) || c == '_') {
            NSUInteger start = i;
            while (i < len && (isalnum((int)[code characterAtIndex:i]) || [code characterAtIndex:i] == '_')) i++;
            NSString *word = [code substringWithRange:NSMakeRange(start, i - start)];
            if (isKeyword(word)) {
                [out addAttribute:NSForegroundColorAttributeName value:styles.kwColor range:NSMakeRange(start, i - start)];
            } else if (isupper((int)c) && word.length >= 2) {
                [out addAttribute:NSForegroundColorAttributeName value:styles.typeColor range:NSMakeRange(start, i - start)];
            }
            continue;
        }
        i++;
    }
    return out;
}

// MARK: - Table Parsing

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
    if (parts.count == 0 || parts.count > 16) return nil;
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

// MARK: - Main Block Parser

NSAttributedString *SMRenderMarkdownChunk(NSString *markdown,
                                          BOOL isMDX,
                                          BOOL isContinuation,
                                          BOOL appendTruncatedNotice,
                                          CGFloat contentWidth,
                                          SMPreviewStyleCache *styles,
                                          SMPreviewPictures * _Nullable pictures,
                                          double deadlineMs,
                                          BOOL * _Nullable timedOut) {
    if (timedOut) *timedOut = NO;
    NSMutableAttributedString *out = [NSMutableAttributedString new];
    if (markdown.length == 0 && !appendTruncatedNotice) return out;

    NSArray<NSString *> *lines = [markdown componentsSeparatedByString:@"\n"];
    NSUInteger count = lines.count;
    NSUInteger i = 0;
    BOOL firstBlock = !isContinuation;
    NSUInteger blocksEmitted = 0;
    const NSUInteger maxBlocks = 2500;
    CGFloat maxImgWidth = MAX(220.0, contentWidth - 12.0);

    while (i < count) {
        if ((blocksEmitted & 15) == 0 && SMPreviewNowMs() >= deadlineMs) {
            if (timedOut) *timedOut = YES;
            return out;
        }
        if (blocksEmitted >= maxBlocks) {
            if (timedOut) *timedOut = YES;
            return out;
        }

        NSString *line = lines[i];
        NSString *trimmed = trimWS(line);
        if (trimmed.length == 0) {
            i++;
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
            NSString *codeBody = [codeLines componentsJoinedByString:@"\n"];
            NSMutableAttributedString *block = [NSMutableAttributedString new];
            if (lang.length > 0 && lang.length <= 24) {
                NSParagraphStyle *lps = makeParaStyle(firstBlock ? 6.0 : 12.0, 4.0, 1.25, 14.0, 14.0, NSTextAlignmentLeft);
                NSAttributedString *langLine = [[NSAttributedString alloc] initWithString:[lang stringByAppendingString:@"\n"] attributes:@{
                    NSFontAttributeName: styles.labelFont,
                    NSForegroundColorAttributeName: styles.mutedColor,
                    NSParagraphStyleAttributeName: lps,
                }];
                [block appendAttributedString:langLine];
            }
            NSUInteger codeStart = block.length;
            [block appendAttributedString:highlightCode(codeBody, lang, styles)];
            [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.codeFont }]];

            // Tight line spacing inside the code block; spacing only before first / after last line.
            NSParagraphStyle *innerPs = makeParaStyle(0.0, 0.0, 1.48, 14.0, 14.0, NSTextAlignmentLeft);
            [block addAttribute:NSParagraphStyleAttributeName value:innerPs range:NSMakeRange(codeStart, block.length - codeStart)];
            if (codeStart == 0) {
                NSRange firstLineR = [block.string lineRangeForRange:NSMakeRange(0, 0)];
                NSParagraphStyle *topPs = makeParaStyle(firstBlock ? 6.0 : 12.0, 0.0, 1.48, 14.0, 14.0, NSTextAlignmentLeft);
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
            firstBlock = NO;
            blocksEmitted++;
            continue;
        }

        // 2. ATX Heading (# .. ######)
        if ([trimmed hasPrefix:@"#"]) {
            NSUInteger level = 0;
            while (level < trimmed.length && level < 6 && [trimmed characterAtIndex:level] == '#') level++;
            if (level > 0 && (level == trimmed.length || [trimmed characterAtIndex:level] == ' ' || [trimmed characterAtIndex:level] == '\t')) {
                NSString *hText = trimWS([trimmed substringFromIndex:level]);
                // Strip optional closing ###
                while ([hText hasSuffix:@"#"] && hText.length > 1) {
                    NSString *cand = [hText substringToIndex:hText.length - 1];
                    if ([cand hasSuffix:@" "] || [cand hasSuffix:@"#"]) hText = trimWS(cand);
                    else break;
                }
                NSFont *hf = [styles headingFontForLevel:level];
                CGFloat before = firstBlock ? 0.0 : MAX(14.0, hf.pointSize * 1.15);
                NSMutableAttributedString *block = [NSMutableAttributedString new];
                appendInline(block, hText, hf, styles.textColor, YES, NO, NO, isMDX, maxImgWidth, styles, pictures, 0);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: hf }]];
                NSParagraphStyle *ps = makeParaStyle(before, 8.0, 1.18, 0, 0, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
                [out appendAttributedString:block];
                firstBlock = NO;
                blocksEmitted++;
                i++;
                continue;
            }
        }

        // 3. Horizontal Rule
        if (isHorizontalRule(trimmed)) {
            NSParagraphStyle *ps = makeParaStyle(firstBlock ? 6.0 : 14.0, 14.0, 1.0, 0, 0, NSTextAlignmentLeft);
            NSAttributedString *rule = [[NSAttributedString alloc] initWithString:@" \n" attributes:@{
                NSFontAttributeName: [NSFont systemFontOfSize:6.0],
                NSParagraphStyleAttributeName: ps,
                SMRuleBlockAttributeName: @YES,
            }];
            [out appendAttributedString:rule];
            firstBlock = NO;
            blocksEmitted++;
            i++;
            continue;
        }

        // 4. GFM Pipe Table (header line + delimiter line)
        if (i + 1 < count && [trimmed rangeOfString:@"|"].location != NSNotFound) {
            NSArray<NSNumber *> *aligns = parseTableDelimiter(lines[i + 1]);
            if (aligns != nil) {
                NSArray<NSString *> *headers = splitTableRow(line);
                NSUInteger cols = MAX(aligns.count, headers.count);
                if (cols > 12) cols = 12;
                i += 2;

                NSMutableArray<NSArray<NSString *> *> *rows = [NSMutableArray new];
                [rows addObject:headers];
                while (i < count && rows.count < 160) {
                    NSString *rt = trimWS(lines[i]);
                    if (rt.length == 0 || [rt rangeOfString:@"|"].location == NSNotFound) break;
                    [rows addObject:splitTableRow(lines[i])];
                    i++;
                }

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
                            appendInline(cellAttr, cellText, cf, styles.textColor, isHead, NO, NO, isMDX, maxImgWidth / MAX(1.0, (CGFloat)cols), styles, pictures, 0);
                        }
                        [cellAttr appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: cf }]];
                        [cellAttr addAttribute:NSParagraphStyleAttributeName value:cps range:NSMakeRange(0, cellAttr.length)];
                        [out appendAttributedString:cellAttr];
                    }
                }
                // Small spacer after table.
                [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{
                    NSFontAttributeName: [NSFont systemFontOfSize:6.0],
                }]];
                firstBlock = NO;
                blocksEmitted++;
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
                         NO, NO, NO, isMDX, maxImgWidth - indent, styles, pictures, 0);
            [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
            NSParagraphStyle *ps = makeParaStyle(firstBlock ? 2.0 : 8.0, 12.0, 1.55, indent, indent, NSTextAlignmentLeft);
            NSRange full = NSMakeRange(0, block.length);
            [block addAttribute:NSParagraphStyleAttributeName value:ps range:full];
            [block addAttribute:SMQuoteDepthAttributeName value:@(qDepth) range:full];
            if (alertKind > 0) [block addAttribute:SMQuoteAlertAttributeName value:@(alertKind) range:full];
            [out appendAttributedString:block];
            firstBlock = NO;
            blocksEmitted++;
            continue;
        }

        // 6. Lists & Task Lists (-, *, +, or 1.)
        {
            NSUInteger spaces = 0;
            while (spaces < line.length) {
                unichar sc = [line characterAtIndex:spaces];
                if (sc == ' ') spaces++;
                else if (sc == '\t') spaces += 2;
                else break;
            }
            NSString *afterIndent = [line substringFromIndex:MIN(spaces, line.length)];
            BOOL isUnordered = NO;
            BOOL isOrdered = NO;
            NSString *marker = nil;
            NSString *itemBody = nil;

            if (afterIndent.length >= 2) {
                unichar m = [afterIndent characterAtIndex:0];
                unichar sp = [afterIndent characterAtIndex:1];
                if ((m == '-' || m == '*' || m == '+') && (sp == ' ' || sp == '\t')) {
                    isUnordered = YES;
                    marker = @"•";
                    itemBody = trimWS([afterIndent substringFromIndex:2]);
                } else if (isdigit((int)m)) {
                    NSUInteger d = 0;
                    while (d < afterIndent.length && d < 9 && isdigit((int)[afterIndent characterAtIndex:d])) d++;
                    if (d > 0 && d + 1 < afterIndent.length &&
                        ([afterIndent characterAtIndex:d] == '.' || [afterIndent characterAtIndex:d] == ')') &&
                        ([afterIndent characterAtIndex:d + 1] == ' ' || [afterIndent characterAtIndex:d + 1] == '\t')) {
                        isOrdered = YES;
                        marker = [afterIndent substringToIndex:d + 1];
                        itemBody = trimWS([afterIndent substringFromIndex:d + 2]);
                    }
                }
            }

            if (isUnordered || isOrdered) {
                NSUInteger nest = MIN(spaces / 2, 5);
                CGFloat left = 8.0 + (CGFloat)nest * 20.0;
                CGFloat bodyIndent = left + (isOrdered ? 26.0 : 20.0);

                BOOL hasTask = NO;
                BOOL taskDone = NO;
                if (isUnordered && itemBody.length >= 3) {
                    if ([itemBody hasPrefix:@"[ ]"]) {
                        hasTask = YES; taskDone = NO;
                        itemBody = trimWS([itemBody substringFromIndex:3]);
                    } else if ([itemBody hasPrefix:@"[x]"] || [itemBody hasPrefix:@"[X]"]) {
                        hasTask = YES; taskDone = YES;
                        itemBody = trimWS([itemBody substringFromIndex:3]);
                    }
                }

                // Collect soft-wrapped continuation lines for this list item.
                NSMutableString *fullItem = [itemBody mutableCopy];
                i++;
                while (i < count) {
                    NSString *nl = lines[i];
                    NSString *nt = trimWS(nl);
                    if (nt.length == 0) break;
                    // Stop if next line starts a new block/list/heading/quote/fence.
                    if ([nt hasPrefix:@"- "] || [nt hasPrefix:@"* "] || [nt hasPrefix:@"+ "] ||
                        [nt hasPrefix:@"#"] || [nt hasPrefix:@">"] || [nt hasPrefix:@"```"] || [nt hasPrefix:@"~~~"]) break;
                    BOOL nextOrdered = NO;
                    if (isdigit((int)[nt characterAtIndex:0])) {
                        NSUInteger d = 0;
                        while (d < nt.length && d < 9 && isdigit((int)[nt characterAtIndex:d])) d++;
                        if (d > 0 && d + 1 < nt.length && ([nt characterAtIndex:d] == '.' || [nt characterAtIndex:d] == ')') && [nt characterAtIndex:d + 1] == ' ') {
                            nextOrdered = YES;
                        }
                    }
                    if (nextOrdered) break;
                    if ([nl hasPrefix:@" "] || [nl hasPrefix:@"\t"]) {
                        [fullItem appendFormat:@" %@", nt];
                        i++;
                    } else {
                        break;
                    }
                }

                NSMutableAttributedString *block = [NSMutableAttributedString new];
                if (hasTask) {
                    NSTextAttachment *cb = [NSTextAttachment new];
                    cb.image = taskDone ? styles.checkboxOn : styles.checkboxOff;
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
                             NO, NO, taskDone, isMDX, maxImgWidth - bodyIndent, styles, pictures, 0);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
                NSParagraphStyle *ps = makeParaStyle(firstBlock ? 0.0 : 2.0, 5.0, 1.55, bodyIndent, left, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
                [out appendAttributedString:block];
                firstBlock = NO;
                blocksEmitted++;
                continue;
            }
        }

        // 7. MDX Component or Raw HTML block
        if ([trimmed hasPrefix:@"<"]) {
            // <script> / <style> block: omit completely (never execute, never display code).
            NSString *low = trimmed.lowercaseString;
            if ([low hasPrefix:@"<script"] || [low hasPrefix:@"<style"]) {
                NSString *closeTag = [low hasPrefix:@"<script"] ? @"</script>" : @"</style>";
                while (i < count) {
                    if ([lines[i] rangeOfString:closeTag options:NSCaseInsensitiveSearch].location != NSNotFound) {
                        i++;
                        break;
                    }
                    i++;
                }
                continue;
            }

            // MDX JSX component block starting with uppercase or known media tag.
            if (isMDX && trimmed.length >= 2 && (isupper((int)[trimmed characterAtIndex:1]) ||
                [low hasPrefix:@"<iframe"] || [low hasPrefix:@"<video"] || [low hasPrefix:@"<audio"])) {
                NSUInteger k = 1;
                while (k < trimmed.length && (isalnum((int)[trimmed characterAtIndex:k]) || [trimmed characterAtIndex:k] == '.' || [trimmed characterAtIndex:k] == '_')) k++;
                NSString *compName = [trimmed substringWithRange:NSMakeRange(1, k - 1)];

                // Single-line self-closing `<Weather city="Oslo" />`
                if ([trimmed hasSuffix:@"/>"]) {
                    NSString *label = mdxComponentLabel(compName);
                    NSString *titleAttr = extractAttrValue(trimmed, @"title");
                    if (titleAttr.length > 0) label = [NSString stringWithFormat:@"%@: %@", label, titleAttr];
                    NSParagraphStyle *ps = makeParaStyle(firstBlock ? 2.0 : 8.0, 10.0, 1.35, 12.0, 12.0, NSTextAlignmentLeft);
                    NSMutableAttributedString *pill = [[NSMutableAttributedString alloc] initWithString:[label stringByAppendingString:@"\n"] attributes:@{
                        NSFontAttributeName: styles.labelFont,
                        NSForegroundColorAttributeName: styles.mutedColor,
                        NSParagraphStyleAttributeName: ps,
                        SMCodeBlockAttributeName: @YES,
                    }];
                    [out appendAttributedString:pill];
                    firstBlock = NO;
                    blocksEmitted++;
                    i++;
                    continue;
                }

                // Container component: `<Callout type="tip">Bring water.</Callout>`
                NSString *closeTag = [NSString stringWithFormat:@"</%@>", compName];
                NSRange closeSame = [trimmed rangeOfString:closeTag];
                NSRange gt = [trimmed rangeOfString:@">"];
                if (gt.location != NSNotFound) {
                    NSString *openHead = [trimmed substringToIndex:gt.location];
                    NSString *typeAttr = extractAttrValue(openHead, @"type");
                    NSString *titleAttr = extractAttrValue(openHead, @"title");
                    NSString *innerText = nil;
                    if (closeSame.location != NSNotFound && closeSame.location > NSMaxRange(gt)) {
                        innerText = [trimmed substringWithRange:NSMakeRange(NSMaxRange(gt), closeSame.location - NSMaxRange(gt))];
                        i++;
                    } else {
                        NSMutableArray<NSString *> *parts = [NSMutableArray new];
                        NSString *afterGt = trimWS([trimmed substringFromIndex:NSMaxRange(gt)]);
                        if (afterGt.length > 0) [parts addObject:afterGt];
                        i++;
                        while (i < count) {
                            NSRange cRange = [lines[i] rangeOfString:closeTag];
                            if (cRange.location != NSNotFound) {
                                NSString *beforeClose = trimWS([lines[i] substringToIndex:cRange.location]);
                                if (beforeClose.length > 0) [parts addObject:beforeClose];
                                i++;
                                break;
                            }
                            [parts addObject:lines[i]];
                            i++;
                        }
                        innerText = [parts componentsJoinedByString:@"\n"];
                    }

                    NSMutableAttributedString *block = [NSMutableAttributedString new];
                    NSString *header = titleAttr ?: (typeAttr ? typeAttr.capitalizedString : (isMDXCalloutName(compName) ? compName : mdxComponentLabel(compName)));
                    [block appendAttributedString:[[NSAttributedString alloc] initWithString:[header stringByAppendingString:@"\n"] attributes:@{
                        NSFontAttributeName: styles.labelBoldFont,
                        NSForegroundColorAttributeName: styles.accentColor,
                    }]];
                    if (innerText.length > 0) {
                        appendInline(block, trimWS(innerText), styles.bodyFont, styles.textColor,
                                     NO, NO, NO, isMDX, maxImgWidth - 16.0, styles, pictures, 0);
                    }
                    [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
                    NSParagraphStyle *ps = makeParaStyle(firstBlock ? 2.0 : 8.0, 12.0, 1.55, 16.0, 16.0, NSTextAlignmentLeft);
                    NSRange full = NSMakeRange(0, block.length);
                    [block addAttribute:NSParagraphStyleAttributeName value:ps range:full];
                    [block addAttribute:SMQuoteDepthAttributeName value:@1 range:full];
                    [block addAttribute:SMQuoteAlertAttributeName value:@1 range:full];
                    [out appendAttributedString:block];
                    firstBlock = NO;
                    blocksEmitted++;
                    continue;
                }
            }

            // General raw HTML block (including 6,000 nested <div>s).
            if ([trimmed hasPrefix:@"<!"] || [trimmed hasPrefix:@"</"] ||
                (trimmed.length >= 2 && isalpha((int)[trimmed characterAtIndex:1]) &&
                 ![low hasPrefix:@"<http://"] && ![low hasPrefix:@"<https://"] && ![low hasPrefix:@"<mailto:"])) {
                NSString *visible = trimWS(stripHTMLIteratively(trimmed));
                i++;
                if (visible.length > 0) {
                    NSParagraphStyle *ps = makeParaStyle(firstBlock ? 0.0 : 4.0, 11.0, 1.62, 0, 0, NSTextAlignmentLeft);
                    [out appendAttributedString:[[NSAttributedString alloc] initWithString:[visible stringByAppendingString:@"\n"] attributes:@{
                        NSFontAttributeName: styles.bodyFont,
                        NSForegroundColorAttributeName: styles.textColor,
                        NSParagraphStyleAttributeName: ps,
                    }]];
                    firstBlock = NO;
                    blocksEmitted++;
                }
                continue;
            }
        }

        // 8. Setext Heading (paragraph line followed by === or ---)
        if (i + 1 < count) {
            int setextLevel = 0;
            if (isSetextUnderline(trimWS(lines[i + 1]), &setextLevel)) {
                NSFont *hf = [styles headingFontForLevel:(NSUInteger)setextLevel];
                CGFloat before = firstBlock ? 0.0 : MAX(14.0, hf.pointSize * 1.15);
                NSMutableAttributedString *block = [NSMutableAttributedString new];
                appendInline(block, trimmed, hf, styles.textColor, YES, NO, NO, isMDX, maxImgWidth, styles, pictures, 0);
                [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: hf }]];
                NSParagraphStyle *ps = makeParaStyle(before, 8.0, 1.18, 0, 0, NSTextAlignmentLeft);
                [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
                [out appendAttributedString:block];
                firstBlock = NO;
                blocksEmitted++;
                i += 2;
                continue;
            }
        }

        // 9. Regular Paragraph (collect until blank line or next block opener)
        NSMutableArray<NSString *> *paraLines = [NSMutableArray arrayWithObject:trimmed];
        i++;
        while (i < count) {
            NSString *nt = trimWS(lines[i]);
            if (nt.length == 0) break;
            if ([nt hasPrefix:@"#"] || [nt hasPrefix:@">"] || [nt hasPrefix:@"```"] || [nt hasPrefix:@"~~~"] ||
                [nt hasPrefix:@"- "] || [nt hasPrefix:@"* "] || [nt hasPrefix:@"+ "] || isHorizontalRule(nt)) break;
            if (i + 1 < count && [nt rangeOfString:@"|"].location != NSNotFound && parseTableDelimiter(lines[i + 1]) != nil) break;
            if (i + 1 < count) {
                int sl = 0;
                if (isSetextUnderline(trimWS(lines[i + 1]), &sl)) break;
            }
            if ([nt hasPrefix:@"<"] && nt.length >= 2 && (isupper((int)[nt characterAtIndex:1]) || [nt.lowercaseString hasPrefix:@"<script"])) break;
            [paraLines addObject:nt];
            i++;
        }

        NSString *para = [paraLines componentsJoinedByString:@" "];
        NSMutableAttributedString *block = [NSMutableAttributedString new];
        appendInline(block, para, styles.bodyFont, styles.textColor, NO, NO, NO, isMDX, maxImgWidth, styles, pictures, 0);
        if (block.length > 0) {
            [block appendAttributedString:[[NSAttributedString alloc] initWithString:@"\n" attributes:@{ NSFontAttributeName: styles.bodyFont }]];
            NSParagraphStyle *ps = makeParaStyle(0.0, 11.0, 1.62, 0, 0, NSTextAlignmentLeft);
            [block addAttribute:NSParagraphStyleAttributeName value:ps range:NSMakeRange(0, block.length)];
            [out appendAttributedString:block];
            firstBlock = NO;
            blocksEmitted++;
        }
    }

    if (appendTruncatedNotice) {
        NSParagraphStyle *ps = makeParaStyle(12.0, 8.0, 1.4, 0, 0, NSTextAlignmentLeft);
        [out appendAttributedString:[[NSAttributedString alloc] initWithString:@"… (truncated; open in SimpleMD for the full note)\n" attributes:@{
            NSFontAttributeName: styles.labelFont,
            NSForegroundColorAttributeName: styles.mutedColor,
            NSParagraphStyleAttributeName: ps,
        }]];
    }

    return out;
}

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
