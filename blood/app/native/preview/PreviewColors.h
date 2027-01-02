// Single color table for Finder previews, matching blood/pkg/page/palettes.blood
// and themes-source/COLORS.md (Editorial Light and Editorial Dark).
#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#include <stdint.h>

typedef struct {
    uint32_t frame;
    uint32_t page;
    uint32_t text;
    uint32_t muted;
    uint32_t codeBack;
    uint32_t tableHead;
    uint32_t border;
    uint32_t link;
    uint32_t accent;
    uint32_t select;
    uint32_t codeKeyword;
    uint32_t codeString;
    uint32_t codeNumber;
    uint32_t codeFunc;
    uint32_t codeType;
    uint32_t codeComment;
    uint32_t added;
    uint32_t removed;
    int editorialLinks;
} SMPreviewPalette;

static const SMPreviewPalette SMPreviewEditorialLight = {
    .frame       = 0xe5e2dc,
    .page        = 0xf9f6f0,
    .text        = 0x1d1b18,
    .muted       = 0x57524a,
    .codeBack    = 0xf2ede4,
    .tableHead   = 0xebe5da,
    .border      = 0xd8d0c3,
    .link        = 0x26557d,
    .accent      = 0x26557d,
    .select      = 0xe2e6ec,
    .codeKeyword = 0x992638,
    .codeString  = 0x265d3b,
    .codeNumber  = 0x225a8c,
    .codeFunc    = 0x66439e,
    .codeType    = 0x874717,
    .codeComment = 0x5e5a50,
    .added       = 0x366544,
    .removed     = 0x9b3a3a,
    .editorialLinks = 1,
};

static const SMPreviewPalette SMPreviewEditorialDark = {
    .frame       = 0x11100e,
    .page        = 0x181614,
    .text        = 0xede7dc,
    .muted       = 0xb5ac9c,
    .codeBack    = 0x201d1a,
    .tableHead   = 0x272420,
    .border      = 0x4a443c,
    .link        = 0x82b4da,
    .accent      = 0x82b4da,
    .select      = 0x30363d,
    .codeKeyword = 0xf2968b,
    .codeString  = 0xa9cc8e,
    .codeNumber  = 0x8ec0ea,
    .codeFunc    = 0xcfaef0,
    .codeType    = 0xe5be82,
    .codeComment = 0xa8a095,
    .added       = 0x92c89c,
    .removed     = 0xe48b84,
    .editorialLinks = 1,
};

static inline SMPreviewPalette SMPreviewPaletteForDark(BOOL dark) {
    return dark ? SMPreviewEditorialDark : SMPreviewEditorialLight;
}

static inline NSColor *SMColorFromRGB(uint32_t hex) {
    return [NSColor colorWithSRGBRed:(CGFloat)((hex >> 16) & 255) / 255.0
                               green:(CGFloat)((hex >> 8) & 255) / 255.0
                                blue:(CGFloat)(hex & 255) / 255.0
                               alpha:1.0];
}

static inline CGColorRef SMCGColorCreateRGB(uint32_t hex) {
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGFloat comps[4] = {
        (CGFloat)((hex >> 16) & 255) / 255.0,
        (CGFloat)((hex >> 8) & 255) / 255.0,
        (CGFloat)(hex & 255) / 255.0,
        1.0
    };
    CGColorRef c = CGColorCreate(cs, comps);
    CGColorSpaceRelease(cs);
    return c;
}
