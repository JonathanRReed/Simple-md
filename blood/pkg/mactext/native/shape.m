// CoreText for the page: fonts, line breaks, places in a line, and glyphs ready to draw.
// Main thread only. A block of text stays here under a number until the page drops it.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#include <stdint.h>

typedef struct { uint32_t to, font, rgba; float shift, track, lead, trail, box_w, box_up, box_down; } Run;
typedef struct { uint32_t from, to, flags; float x, width, up, down; } Line;
typedef struct { uint32_t id; float up, down, zero, x_height; } Font;
typedef struct { uint32_t font, glyph, rgba; float x, y; } Glyph;
// The same layout as UiGlyphRun in pkg/ui/mac/ui_abi.h.
typedef struct { CTFontRef font; const CGGlyph *glyphs; const CGPoint *at; uint32_t count, is_color; float ink[4]; } GlyphRun;

enum { BALANCE = 1, KEEP_LINES = 2 };
enum { ITALIC = 1, TABULAR = 2, PLAIN_CODE = 4 };
enum { RTL = 1 };

typedef struct { CTLineRef line; uint32_t from, to; float x; GlyphRun *runs; uint32_t count; bool ready; } Kept;
typedef struct { uint32_t len, line_count, run_count; uint32_t *units; Kept *lines; Run *runs; } Text;

static CTFontRef fonts[1024];
static Font infos[1024];
static uint32_t font_count = 1;
static NSMutableDictionary<NSString *, NSNumber *> *font_ids;
static Text **texts;
static uint32_t text_cap, text_next = 1;
static uint32_t *text_free;
static uint32_t free_count;

static NSString *string_of(const uint8_t *s, uint64_t n) {
    return [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding] ?: @"";
}

static NSFont *base_font(NSString *family, CGFloat size, uint32_t weight, uint32_t flags) {
    static const NSFontWeight *weights[] = {&NSFontWeightRegular, &NSFontWeightMedium, &NSFontWeightSemibold, &NSFontWeightBold};
    NSFontWeight w = *weights[weight < 450 ? 0 : weight < 550 ? 1 : weight < 650 ? 2 : 3];
    NSFont *f = nil;
    if ([family isEqualToString:@"ui-monospace"]) family=@"mono";
    if ([family isEqualToString:@"system-ui"] || [family isEqualToString:@"sans-serif"]) family=@"sans";
    if ([family isEqualToString:@"ui-serif"] || [family isEqualToString:@"serif"] || [family isEqualToString:@"New York"]) {
        NSFontDescriptor *serif=[[NSFont systemFontOfSize:size weight:w].fontDescriptor fontDescriptorWithDesign:NSFontDescriptorSystemDesignSerif];
        f=[NSFont fontWithDescriptor:serif size:size] ?: [NSFont fontWithName:@"Georgia" size:size];
    } else if ([family isEqualToString:@"mono"]) f = [NSFont monospacedSystemFontOfSize:size weight:w];
    else if ([family isEqualToString:@"sans"]) f = [NSFont systemFontOfSize:size weight:w];
    else if ([family isEqualToString:@"math"]) f = [NSFont fontWithName:@"STIXTwoMath-Regular" size:size] ?: [NSFont systemFontOfSize:size];
    else {
        NSFontDescriptor *d = [NSFontDescriptor fontDescriptorWithFontAttributes:@{
            NSFontFamilyAttribute: family, NSFontTraitsAttribute: @{NSFontWeightTrait: @(weight >= 550 ? NSFontWeightBold : NSFontWeightRegular)}}];
        f = [NSFont fontWithDescriptor:d size:size];
        if (!f && (flags & PLAIN_CODE)) f=[NSFont monospacedSystemFontOfSize:size weight:w];
        if (!f) f=[NSFont systemFontOfSize:size weight:w];
    }
    if (flags & ITALIC) {
        NSFontDescriptor *d = [f.fontDescriptor fontDescriptorWithSymbolicTraits:f.fontDescriptor.symbolicTraits | NSFontDescriptorTraitItalic];
        NSFont *slanted = [NSFont fontWithDescriptor:d size:size];
        if (slanted) f = slanted;
        if (!(f.fontDescriptor.symbolicTraits & NSFontDescriptorTraitItalic)) {
            // No italic of its own, as browsers do: lean the upright one.
            NSAffineTransform *lean = [NSAffineTransform transform];
            lean.transformStruct = (NSAffineTransformStruct){size, 0, size * 0.2, size, 0, 0};
            f = [NSFont fontWithDescriptor:f.fontDescriptor textTransform:lean] ?: f;
        }
    }
    if (flags & (TABULAR | PLAIN_CODE)) {
        NSMutableArray *set = [NSMutableArray array];
        if (flags & TABULAR) {
            [set addObject:@{NSFontFeatureTypeIdentifierKey: @(kNumberSpacingType), NSFontFeatureSelectorIdentifierKey: @(kMonospacedNumbersSelector)}];
            [set addObject:@{NSFontFeatureTypeIdentifierKey: @(kNumberCaseType), NSFontFeatureSelectorIdentifierKey: @(kUpperCaseNumbersSelector)}];
        }
        if (flags & PLAIN_CODE) {
            [set addObject:@{NSFontFeatureTypeIdentifierKey: @(kLigaturesType), NSFontFeatureSelectorIdentifierKey: @(kCommonLigaturesOffSelector)}];
            [set addObject:@{NSFontFeatureTypeIdentifierKey: @(kContextualAlternatesType), NSFontFeatureSelectorIdentifierKey: @(kContextualAlternatesOffSelector)}];
        }
        NSFontDescriptor *d = [f.fontDescriptor fontDescriptorByAddingAttributes:@{NSFontFeatureSettingsAttribute: set}];
        f = [NSFont fontWithDescriptor:d size:size] ?: f;
    }
    return f;
}

uint32_t smt_font(const uint8_t *name, uint64_t len, float size, uint32_t weight, uint32_t flags, Font *out) {
    @autoreleasepool {
        if (!font_ids) font_ids = [NSMutableDictionary dictionary];
        NSString *family = string_of(name, len);
        NSString *key = [NSString stringWithFormat:@"%@|%.3f|%u|%u", family, size, weight, flags];
        uint32_t id = font_ids[key].unsignedIntValue;
        if (!id) {
            if (font_count == 1024) id = 1;  // Hundreds of zoom steps in one run: keep reading, in one size.
            else {
                id = font_count++;
                CTFontRef f = (CTFontRef)CFBridgingRetain(base_font(family, size, weight, flags));
                // Only the math typesetter requests a reflected face.
                if ((flags & 8) && [family isEqualToString:@"math"]) {
                    CGAffineTransform flip = CGAffineTransformMakeScale(-1, 1);
                    CTFontRef reflected = CTFontCreateCopyWithAttributes(f, size, &flip, NULL);
                    if (reflected) { CFRelease(f); f = reflected; }
                }
                fonts[id] = f;
                UniChar zero = '0';
                CGGlyph g = 0;
                CGSize advance = {0, 0};
                if (CTFontGetGlyphsForCharacters(f, &zero, &g, 1)) CTFontGetAdvancesForGlyphs(f, kCTFontOrientationHorizontal, &g, &advance, 1);
                infos[id] = (Font){id, (float)CTFontGetAscent(f), (float)CTFontGetDescent(f), (float)advance.width, (float)CTFontGetXHeight(f)};
                font_ids[key] = @(id);
            }
        }
        *out = infos[id];
        return id;
    }
}

static CGFloat box_up(void *p) { return ((Run *)p)->box_up; }
static CGFloat box_down(void *p) { return ((Run *)p)->box_down; }
static CGFloat box_width(void *p) { return ((Run *)p)->box_w; }
static void box_free(void *p) { free(p); }

static void set(CFMutableAttributedStringRef s, CFRange r, CFStringRef key, CGFloat value) {
    CFNumberRef n = CFNumberCreate(NULL, kCFNumberCGFloatType, &value);
    CFAttributedStringSetAttribute(s, r, key, n);
    CFRelease(n);
}

static CFStringRef run_key = CFSTR("smt-run");

static uint32_t *map_units(const uint8_t *s, uint32_t len) {
    uint32_t i = 0;
    while (i < len && s[i] < 128) i++;
    if (i == len) return NULL;
    uint32_t *units = malloc((len + 1) * sizeof *units), n = 0;
    for (i = 0; i < len; i++) {
        units[i] = n;
        // The unit of a character counts at its last byte, so its inner bytes map to its start.
        uint32_t k = i;
        while (k + 1 < len && (s[k + 1] & 0xC0) == 0x80) units[++k] = n;
        n += s[i] >= 0xF0 ? 2 : 1;
        i = k;
    }
    units[len] = n;
    return units;
}

static uint32_t unit_at(const Text *t, uint32_t byte) {
    if (byte > t->len) byte = t->len;
    return t->units ? t->units[byte] : byte;
}

static uint32_t byte_at(const Text *t, uint32_t unit) {
    if (!t->units) return unit < t->len ? unit : t->len;
    uint32_t lo = 0, hi = t->len;
    while (lo < hi) {
        uint32_t mid = (lo + hi) / 2;
        if (t->units[mid] < unit) lo = mid + 1; else hi = mid;
    }
    return lo;
}

static uint32_t keep(Text *t) {
    uint32_t id;
    if (free_count) id = text_free[--free_count];
    else {
        if (text_next >= text_cap) {
            text_cap = text_cap ? text_cap * 2 : 1024;
            texts = realloc(texts, text_cap * sizeof *texts);
            text_free = realloc(text_free, text_cap * sizeof *text_free);
        }
        id = text_next++;
    }
    texts[id] = t;
    return id;
}

static Text *text_of(uint32_t id) { return id && id < text_next ? texts[id] : NULL; }

void smt_drop(uint32_t id) {
    Text *t = text_of(id);
    if (!t) return;
    for (uint32_t i = 0; i < t->line_count; i++) {
        if (t->lines[i].line) CFRelease(t->lines[i].line);
        free(t->lines[i].runs);
    }
    free(t->lines);
    free(t->runs);
    free(t->units);
    free(t);
    texts[id] = NULL;
    text_free[free_count++] = id;
}

uint64_t smt_live(void) { return text_next - 1 - free_count; }

static uint32_t run_at(const Text *t, uint32_t byte) {
    uint32_t lo = 0, hi = t->run_count - 1;
    while (lo < hi) {
        uint32_t mid = (lo + hi) / 2;
        if (t->runs[mid].to <= byte) lo = mid + 1; else hi = mid;
    }
    return lo;
}

// What a run at the start of a line has before it: elsewhere the character before it is kerned.
static float lead_at(const Text *t, uint32_t byte) {
    if (byte >= t->len) return 0;
    uint32_t r = run_at(t, byte);
    return (r ? t->runs[r - 1].to : 0) == byte ? t->runs[r].lead : 0;
}

static CTTypesetterRef typesetter(Text *t, const uint8_t *s, float tab) {
    CFStringRef str = CFStringCreateWithBytes(NULL, s, t->len, kCFStringEncodingUTF8, false);
    if (!str) return NULL;
    CFMutableAttributedStringRef a = CFAttributedStringCreateMutable(NULL, 0);
    CFAttributedStringReplaceString(a, CFRangeMake(0, 0), str);
    CFIndex units = CFStringGetLength(str);
    CFRelease(str);
    CFAttributedStringBeginEditing(a);
    CTWritingDirection natural = kCTWritingDirectionNatural;
    CGFloat every = tab;
    CFArrayRef none = CFArrayCreate(NULL, NULL, 0, &kCFTypeArrayCallBacks);
    CTParagraphStyleSetting settings[] = {
        {kCTParagraphStyleSpecifierBaseWritingDirection, sizeof natural, &natural},
        {kCTParagraphStyleSpecifierTabStops, sizeof none, &none},
        {kCTParagraphStyleSpecifierDefaultTabInterval, sizeof every, &every}};
    CTParagraphStyleRef style = CTParagraphStyleCreate(settings, tab > 0 ? 3 : 1);
    CFAttributedStringSetAttribute(a, CFRangeMake(0, units), kCTParagraphStyleAttributeName, style);
    CFRelease(style);
    CFRelease(none);
    uint32_t from = 0;
    for (uint32_t i = 0; i < t->run_count; i++) {
        Run *r = &t->runs[i];
        uint32_t u0 = unit_at(t, from), u1 = unit_at(t, r->to);
        CFRange range = CFRangeMake(u0, u1 - u0);
        if (u1 > u0) {
            CTFontRef f = fonts[r->font < font_count && r->font ? r->font : 1];
            if (f) CFAttributedStringSetAttribute(a, range, kCTFontAttributeName, f);
            CFNumberRef n = CFNumberCreate(NULL, kCFNumberSInt32Type, &i);
            CFAttributedStringSetAttribute(a, range, run_key, n);
            CFRelease(n);
            if (r->track != 0) {
                set(a, range, kCTTrackingAttributeName, r->track);
                set(a, range, kCTLigatureAttributeName, 0);
            }
            if (r->box_w > 0) {
                Run *copy = malloc(sizeof *copy);
                *copy = *r;
                CTRunDelegateCallbacks calls = {kCTRunDelegateCurrentVersion, box_free, box_up, box_down, box_width};
                CTRunDelegateRef d = CTRunDelegateCreate(&calls, copy);
                CFAttributedStringSetAttribute(a, range, kCTRunDelegateAttributeName, d);
                CFRelease(d);
            }
            // Room around code: before it on the character in front, after it on its own last one.
            CFStringRef all = CFAttributedStringGetString(a);
            if (r->lead > 0 && u0 > 0) {
                CFRange c = CFStringGetRangeOfComposedCharactersAtIndex(all, u0 - 1);
                CGFloat had = i && t->runs[i - 1].trail > 0 ? t->runs[i - 1].trail : 0;
                set(a, c, kCTKernAttributeName, had + r->lead);
            }
            if (r->trail > 0) set(a, CFStringGetRangeOfComposedCharactersAtIndex(all, u1 - 1), kCTKernAttributeName, r->trail);
        }
        from = r->to;
    }
    CFAttributedStringEndEditing(a);
    CTTypesetterRef ts = CTTypesetterCreateWithAttributedString(a);
    CFRelease(a);
    return ts;
}

static uint32_t next_break(CTTypesetterRef ts, const Text *t, uint32_t unit, uint32_t units, float width, bool keep_lines) {
    CFIndex n = CTTypesetterSuggestLineBreak(ts, unit, keep_lines ? 1e7 : fmaxf(width - lead_at(t, byte_at(t, unit)), 1));
    if (n < 1) n = 1;
    return unit + n > units ? units : unit + (uint32_t)n;
}

static uint32_t count_lines(CTTypesetterRef ts, const Text *t, uint32_t units, float width, uint32_t stop) {
    uint32_t n = 0;
    for (uint32_t u = 0; u < units && n <= stop; n++) u = next_break(ts, t, u, units, width, false);
    return n;
}

// The narrowest width that needs no more lines, so the lines of a heading are alike.
static float balanced(CTTypesetterRef ts, const Text *t, uint32_t units, float width) {
    uint32_t want = count_lines(ts, t, units, width, 6);
    if (want < 2 || want > 6) return width;
    float lo = 0, hi = width;
    while (hi - lo > 0.5f) {
        float mid = (lo + hi) / 2;
        if (count_lines(ts, t, units, mid, want) > want) lo = mid; else hi = mid;
    }
    return hi;
}

static void describe(const Text *t, const Kept *k, Line *out) {
    CGFloat up = 0, down = 0, lead = 0;
    double width = k->line ? CTLineGetTypographicBounds(k->line, &up, &down, &lead) - CTLineGetTrailingWhitespaceWidth(k->line) : 0;
    *out = (Line){.from = k->from, .to = k->to, .x = k->x, .width = (float)width + k->x};
    if (k->from < k->to) for (uint32_t r = run_at(t, k->from); r < t->run_count && (r ? t->runs[r - 1].to : 0) < k->to; r++) {
        const Run *b = &t->runs[r];
        if (b->box_w > 0) { out->up = fmaxf(out->up, b->box_up); out->down = fmaxf(out->down, b->box_down); }
    }
    if (!k->line) return;
    CFArrayRef runs = CTLineGetGlyphRuns(k->line);
    CFIndex n = CFArrayGetCount(runs);
    if (n && (CTRunGetStatus(CFArrayGetValueAtIndex(runs, n - 1)) & kCTRunStatusRightToLeft) && (CTRunGetStatus(CFArrayGetValueAtIndex(runs, 0)) & kCTRunStatusRightToLeft)) out->flags |= RTL;
}

uint64_t smt_shape(const uint8_t *s, uint64_t len, const Run *runs, uint64_t run_count, float width, float tab, uint32_t how, Line *out, uint64_t cap) {
    if (!len || !run_count || len > 1u << 26) return 0;
    Text *t = calloc(1, sizeof *t);
    t->len = (uint32_t)len;
    t->run_count = (uint32_t)run_count;
    t->runs = malloc(run_count * sizeof *runs);
    memcpy(t->runs, runs, run_count * sizeof *runs);
    t->units = map_units(s, t->len);
    CTTypesetterRef ts = typesetter(t, s, tab);
    uint32_t units = unit_at(t, t->len), size = 0;
    if (ts) {
        if (how & BALANCE) width = balanced(ts, t, units, width);
        for (uint32_t u = 0; u < units;) {
            uint32_t end = next_break(ts, t, u, units, width, how & KEEP_LINES);
            if (t->line_count == size) t->lines = realloc(t->lines, (size = size ? size * 2 : 4) * sizeof *t->lines);
            uint32_t from = byte_at(t, u);
            t->lines[t->line_count++] = (Kept){.line = CTTypesetterCreateLine(ts, CFRangeMake(u, end - u)), .from = from, .to = byte_at(t, end), .x = lead_at(t, from)};
            u = end;
        }
        CFRelease(ts);
    }
    for (uint32_t i = 0; i < t->line_count && i < cap; i++) describe(t, &t->lines[i], &out[i]);
    uint64_t lines = t->line_count;
    return (uint64_t)keep(t) << 32 | lines;
}

uint64_t smt_lines(uint32_t id, Line *out, uint64_t cap) {
    Text *t = text_of(id);
    if (!t) return 0;
    for (uint32_t i = 0; i < t->line_count && i < cap; i++) describe(t, &t->lines[i], &out[i]);
    return t->line_count;
}

static Kept *line_of(uint32_t id, uint32_t line, Text **t) {
    *t = text_of(id);
    return *t && line < (*t)->line_count ? &(*t)->lines[line] : NULL;
}

float smt_caret(uint32_t id, uint32_t line, uint32_t byte) {
    Text *t;
    Kept *k = line_of(id, line, &t);
    if (!k || !k->line) return 0;
    if (byte < k->from) byte = k->from;
    if (byte > k->to) byte = k->to;
    return k->x + (float)CTLineGetOffsetForStringIndex(k->line, unit_at(t, byte), NULL);
}

uint32_t smt_at(uint32_t id, uint32_t line, float x) {
    Text *t;
    Kept *k = line_of(id, line, &t);
    if (!k || !k->line) return 0;
    CFIndex u = CTLineGetStringIndexForPosition(k->line, CGPointMake(x - k->x, 0));
    if (u == kCFNotFound) return k->from;
    uint32_t at = byte_at(t, (uint32_t)u);
    return at < k->from ? k->from : at > k->to ? k->to : at;
}

// Where bytes from..to of a line are: pairs of left and right, more than one in mixed directions.
uint64_t smt_spans(uint32_t id, uint32_t line, uint32_t from, uint32_t to, float *out, uint64_t cap) {
    Text *t;
    Kept *k = line_of(id, line, &t);
    if (!k || !k->line || from >= to) return 0;
    CFIndex a = unit_at(t, from), b = unit_at(t, to);
    CFArrayRef runs = CTLineGetGlyphRuns(k->line);
    uint64_t n = 0;
    for (CFIndex i = 0; i < CFArrayGetCount(runs); i++) {
        CTRunRef run = CFArrayGetValueAtIndex(runs, i);
        CFRange r = CTRunGetStringRange(run);
        CFIndex lo = MAX(a, r.location), hi = MIN(b, r.location + r.length);
        if (lo >= hi) continue;
        CGFloat x0, x1;
        if (CTRunGetStatus(run) & kCTRunStatusRightToLeft) {
            CGFloat second;
            CGPoint first = {0, 0};
            CTRunGetPositions(run, CFRangeMake(0, 1), &first);
            double w = CTRunGetTypographicBounds(run, CFRangeMake(0, 0), NULL, NULL, NULL);
            x0 = hi == r.location + r.length ? first.x : CTLineGetOffsetForStringIndex(k->line, hi, &second);
            x1 = lo == r.location ? first.x + w : CTLineGetOffsetForStringIndex(k->line, lo, &second);
        } else {
            CGPoint first = {0, 0};
            CTRunGetPositions(run, CFRangeMake(0, 1), &first);
            x0 = lo == r.location ? first.x : CTLineGetOffsetForStringIndex(k->line, lo, NULL);
            x1 = hi == r.location + r.length ? first.x + CTRunGetTypographicBounds(run, CFRangeMake(0, 0), NULL, NULL, NULL) : CTLineGetOffsetForStringIndex(k->line, hi, NULL);
        }
        if (x1 < x0) { CGFloat swap = x0; x0 = x1; x1 = swap; }
        x0 += k->x;
        x1 += k->x;
        if (n && fabs(out[n * 2 - 1] - x0) < 0.1) out[n * 2 - 1] = (float)x1;
        else if (n * 2 + 1 < cap) { out[n * 2] = (float)x0; out[n * 2 + 1] = (float)x1; n++; }
    }
    return n * 2;
}

static int by_left(const void *a, const void *b) { float d = ((const float *)a)[0] - ((const float *)b)[0]; return d < 0 ? -1 : d > 0; }

typedef struct { float y0, y1, lo, hi; CGPoint last, start; } Crossing;

static void cross(Crossing *c, CGPoint p) {
    // A flat piece of the outline is enough: glyphs are small.
    for (int i = 0; i <= 4; i++) {
        CGFloat y = c->last.y + (p.y - c->last.y) * i / 4, x = c->last.x + (p.x - c->last.x) * i / 4;
        if (y >= c->y0 && y <= c->y1) { c->lo = fminf(c->lo, x); c->hi = fmaxf(c->hi, x); }
    }
    c->last = p;
}

static void walk_path(void *info, const CGPathElement *e) {
    Crossing *c = info;
    CGPoint a = c->last;
    switch (e->type) {
        case kCGPathElementMoveToPoint: c->last = c->start = e->points[0]; break;
        case kCGPathElementAddLineToPoint: cross(c, e->points[0]); break;
        case kCGPathElementAddQuadCurveToPoint:
            for (int i = 1; i <= 6; i++) {
                CGFloat t = i / 6.0, u = 1 - t;
                cross(c, CGPointMake(u * u * a.x + 2 * u * t * e->points[0].x + t * t * e->points[1].x, u * u * a.y + 2 * u * t * e->points[0].y + t * t * e->points[1].y));
            }
            break;
        case kCGPathElementAddCurveToPoint:
            for (int i = 1; i <= 6; i++) {
                CGFloat t = i / 6.0, u = 1 - t;
                cross(c, CGPointMake(u * u * u * a.x + 3 * u * u * t * e->points[0].x + 3 * u * t * t * e->points[1].x + t * t * t * e->points[2].x,
                                     u * u * u * a.y + 3 * u * u * t * e->points[0].y + 3 * u * t * t * e->points[1].y + t * t * t * e->points[2].y));
            }
            break;
        case kCGPathElementCloseSubpath: cross(c, c->start); break;
    }
}

// Where letters cross a band below the baseline, so an underline can leave them room.
uint64_t smt_crossings(uint32_t id, uint32_t line, uint32_t from, uint32_t to, float top, float bottom, float *out, uint64_t cap) {
    Text *t;
    Kept *k = line_of(id, line, &t);
    if (!k || !k->line) return 0;
    CFIndex a = unit_at(t, from), b = unit_at(t, to);
    CFArrayRef runs = CTLineGetGlyphRuns(k->line);
    uint64_t n = 0;
    for (CFIndex i = 0; i < CFArrayGetCount(runs); i++) {
        CTRunRef run = CFArrayGetValueAtIndex(runs, i);
        CFDictionaryRef attributes = CTRunGetAttributes(run);
        CTFontRef font = CFDictionaryGetValue(attributes, kCTFontAttributeName);
        if (!font || CFDictionaryGetValue(attributes, kCTRunDelegateAttributeName) || CTFontGetSymbolicTraits(font) & kCTFontColorGlyphsTrait) continue;
        CFRange r = CTRunGetStringRange(run);
        if (r.location >= b || r.location + r.length <= a) continue;
        CFIndex count = CTRunGetGlyphCount(run);
        for (CFIndex g = 0; g < count && n + 1 < cap; g++) {
            CGGlyph glyph;
            CGPoint at;
            CFIndex index;
            CTRunGetGlyphs(run, CFRangeMake(g, 1), &glyph);
            CTRunGetPositions(run, CFRangeMake(g, 1), &at);
            CTRunGetStringIndices(run, CFRangeMake(g, 1), &index);
            if (index < a || index >= b) continue;
            CGRect box;
            CTFontGetBoundingRectsForGlyphs(font, kCTFontOrientationHorizontal, &glyph, &box, 1);
            if (box.origin.y > -top) continue;
            CGPathRef path = CTFontCreatePathForGlyph(font, glyph, NULL);
            if (!path) continue;
            Crossing c = {.y0 = -bottom, .y1 = -top, .lo = 1e9f, .hi = -1e9f};
            CGPathApply(path, &c, walk_path);
            CGPathRelease(path);
            if (c.lo <= c.hi) { out[n++] = k->x + (float)at.x + c.lo; out[n++] = k->x + (float)at.x + c.hi; }
        }
    }
    qsort(out, n / 2, 2 * sizeof *out, by_left);
    return n;
}

static float linear(uint32_t v) {
    float c = (float)(v & 255) / 255.0f;
    return c <= 0.04045f ? c / 12.92f : powf((c + 0.055f) / 1.055f, 2.4f);
}

static void set_ink(GlyphRun *r, uint32_t rgba) {
    float a = (float)(rgba & 255) / 255.0f;
    r->ink[0] = linear(rgba >> 24) * a;
    r->ink[1] = linear(rgba >> 16) * a;
    r->ink[2] = linear(rgba >> 8) * a;
    r->ink[3] = a;
}

static void prepare(const Text *t, Kept *k) {
    k->ready = true;
    CFArrayRef runs = CTLineGetGlyphRuns(k->line);
    CFIndex n = CFArrayGetCount(runs), glyphs = 0;
    for (CFIndex i = 0; i < n; i++) glyphs += CTRunGetGlyphCount(CFArrayGetValueAtIndex(runs, i));
    if (!glyphs) return;
    // One piece of memory: the runs, then the places, then the glyphs.
    k->runs = malloc((size_t)n * sizeof(GlyphRun) + (size_t)glyphs * (sizeof(CGPoint) + sizeof(CGGlyph)));
    CGPoint *at = (CGPoint *)(k->runs + n);
    CGGlyph *g = (CGGlyph *)(at + glyphs);
    for (CFIndex i = 0; i < n; i++) {
        CTRunRef run = CFArrayGetValueAtIndex(runs, i);
        CFDictionaryRef attributes = CTRunGetAttributes(run);
        CFIndex count = CTRunGetGlyphCount(run);
        CTFontRef font = CFDictionaryGetValue(attributes, kCTFontAttributeName);
        if (!count || !font || CFDictionaryGetValue(attributes, kCTRunDelegateAttributeName)) continue;
        uint32_t index = 0;
        CFNumberRef number = CFDictionaryGetValue(attributes, run_key);
        if (number) CFNumberGetValue(number, kCFNumberSInt32Type, &index);
        const Run *r = &t->runs[index < t->run_count ? index : 0];
        CTRunGetPositions(run, CFRangeMake(0, 0), at);
        CTRunGetGlyphs(run, CFRangeMake(0, 0), g);
        for (CFIndex j = 0; j < count; j++) { at[j].x += k->x; at[j].y += r->shift; }
        GlyphRun *to = &k->runs[k->count++];
        *to = (GlyphRun){.font = font, .glyphs = g, .at = at, .count = (uint32_t)count, .is_color = (CTFontGetSymbolicTraits(font) & kCTFontColorGlyphsTrait) != 0};
        set_ink(to, r->rgba);
        at += count;
        g += count;
    }
}

// What the Metal renderer asks for each line of the page.
uint32_t smt_prepared(uint32_t id, uint32_t line, const GlyphRun **out) {
    Text *t;
    Kept *k = line_of(id, line, &t);
    if (!k) return 0;
    if (!k->ready) prepare(t, k);
    *out = k->runs;
    return k->count;
}

// Glyphs with places of their own, for math. They are one line.
uint32_t smt_glyphs(const Glyph *list, uint64_t count) {
    if (!count) return 0;
    Text *t = calloc(1, sizeof *t);
    t->line_count = 1;
    t->lines = calloc(1, sizeof *t->lines);
    Kept *k = t->lines;
    k->ready = true;
    k->runs = malloc(count * (sizeof(GlyphRun) + sizeof(CGPoint) + sizeof(CGGlyph)));
    CGPoint *at = (CGPoint *)(k->runs + count);
    CGGlyph *g = (CGGlyph *)(at + count);
    for (uint64_t i = 0; i < count; i++) {
        at[i] = CGPointMake(list[i].x, list[i].y);
        g[i] = (CGGlyph)list[i].glyph;
        if (i && list[i].font == list[i - 1].font && list[i].rgba == list[i - 1].rgba) { k->runs[k->count - 1].count++; continue; }
        GlyphRun *r = &k->runs[k->count++];
        *r = (GlyphRun){.font = fonts[list[i].font < font_count && list[i].font ? list[i].font : 1], .glyphs = &g[i], .at = &at[i], .count = 1};
        set_ink(r, list[i].rgba);
    }
    return keep(t);
}

static NSString *const math_name = @"STIXTwoMath-Regular";

// The system's math font in a size. 0 when this Mac has none.
uint32_t smt_math(float size) {
    @autoreleasepool {
        if (![NSFont fontWithName:math_name size:size]) return 0;
        Font f;
        return smt_font((const uint8_t *)"math", 4, size, 400, 0, &f);
    }
}

// The file of a font. Says how large it is and fills in what there is room for.
uint64_t smt_font_file(uint32_t font, uint8_t *out, uint64_t cap) {
    if (!font || font >= font_count) return 0;
    @autoreleasepool {
        NSURL *url = CFBridgingRelease(CTFontCopyAttribute(fonts[font], kCTFontURLAttribute));
        NSData *d = url ? [NSData dataWithContentsOfURL:url options:NSDataReadingMappedIfSafe error:nil] : nil;
        if (cap >= d.length) memcpy(out, d.bytes, d.length);
        return d.length;
    }
}

// Left, bottom, right, top of `count` glyphs, for a size of 1.
uint64_t smt_glyph_boxes(uint32_t font, uint32_t from, uint32_t count, float *out, uint64_t cap) {
    if (!font || font >= font_count || cap < (uint64_t)count * 4 || count > 65535) return 0;
    CGGlyph *g = malloc(count * sizeof *g);
    CGRect *r = malloc(count * sizeof *r);
    for (uint32_t i = 0; i < count; i++) g[i] = (CGGlyph)(from + i);
    CTFontGetBoundingRectsForGlyphs(fonts[font], kCTFontOrientationHorizontal, g, r, count);
    CGFloat size = CTFontGetSize(fonts[font]);
    for (uint32_t i = 0; i < count; i++) {
        out[i * 4] = (float)(CGRectGetMinX(r[i]) / size);
        out[i * 4 + 1] = (float)(CGRectGetMinY(r[i]) / size);
        out[i * 4 + 2] = (float)(CGRectGetMaxX(r[i]) / size);
        out[i * 4 + 3] = (float)(CGRectGetMaxY(r[i]) / size);
    }
    free(g);
    free(r);
    return count;
}

// The word around a byte, as the system sees words, also in Chinese and Japanese.
uint64_t smt_word(const uint8_t *s, uint64_t len, uint32_t at) {
    CFStringRef str = CFStringCreateWithBytes(NULL, s, (CFIndex)len, kCFStringEncodingUTF8, false);
    if (!str || !len) { if (str) CFRelease(str); return (uint64_t)at << 32 | at; }
    Text t = {.len = (uint32_t)len, .units = map_units(s, (uint32_t)len)};
    CFIndex units = CFStringGetLength(str), u = unit_at(&t, at);
    if (u >= units) u = units - 1;
    CFLocaleRef locale = CFLocaleCopyCurrent();
    CFStringTokenizerRef k = CFStringTokenizerCreate(NULL, str, CFRangeMake(0, units), kCFStringTokenizerUnitWordBoundary, locale);
    CFRange r = CFRangeMake(u, 1);
    if (CFStringTokenizerGoToTokenAtIndex(k, u) != kCFStringTokenizerTokenNone) r = CFStringTokenizerGetCurrentTokenRange(k);
    uint64_t from = byte_at(&t, (uint32_t)r.location), to = byte_at(&t, (uint32_t)(r.location + r.length));
    CFRelease(k);
    CFRelease(locale);
    CFRelease(str);
    free(t.units);
    return from << 32 | to;
}

// Lets the renderer of pkg/ui ask for lines.
extern void ui_metal_set_prepared(uint32_t (*fn)(uint32_t, uint32_t, const GlyphRun **));
void smt_connect(void) { ui_metal_set_prepared(smt_prepared); }
