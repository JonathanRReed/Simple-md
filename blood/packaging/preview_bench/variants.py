"""Definitions and source generators for the Quick Look preview benchmark.

Covers:
- .txt (macOS built-in plain text preview)
- 0.5.0 (.md handled by SimpleMD 0.5.0's public release HTML preview)
- 7 tiny Objective-C extensions (every preview API macOS offers)
- 7 matching Swift extensions (to measure language startup cost directly)
"""

from dataclasses import dataclass
import plistlib
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Variant:
    key: str
    lang: str          # "system", "old", "objc", "swift"
    api: str           # "txt", "html-0.5.0", "text", "rtf", "pdf-data", "pdf-doc", "draw-bitmap", "draw-vector", "view"
    ext: str           # filename extension without dot
    uti: str           # UTI identifier
    exec_name: Optional[str]   # .appex executable name for pgrep/pkill
    bundle_id: Optional[str]   # .appex bundle ID
    principal: Optional[str]   # NSExtensionPrincipalClass
    data_based: bool = True
    capture_ms: int = 2800


def _make_variant(lang: str, api: str, ext: str, suffix: str) -> Variant:
    key = f"{lang}-{api}"
    prefix = "BenchObjc" if lang == "objc" else "BenchSwift"
    exec_name = f"{prefix}{suffix}"
    return Variant(
        key=key,
        lang=lang,
        api=api,
        ext=ext,
        uti=f"com.jonathanrreed.qlbench.{key}",
        exec_name=exec_name,
        bundle_id=f"com.jonathanrreed.qlbench.{key}",
        principal=exec_name,
        data_based=(api != "view"),
        capture_ms=2800,
    )


SYSTEM_AND_OLD: List[Variant] = [
    Variant(
        key="txt",
        lang="system",
        api="txt",
        ext="txt",
        uti="public.plain-text",
        exec_name=None,
        bundle_id=None,
        principal=None,
        data_based=True,
        capture_ms=2600,
    ),
    Variant(
        key="old-0.5.0",
        lang="old",
        api="html-0.5.0",
        ext="md",
        uti="net.daringfireball.markdown",
        exec_name="SimpleMDQLPreview",
        bundle_id="com.jonathanreed.simplemd.preview",
        principal=None,
        data_based=True,
        capture_ms=4800,
    ),
]

API_SPECS = [
    ("text", "txt", "Text"),
    ("rtf", "rtf", "RTF"),
    ("pdf-data", "pdf", "PDFData"),
    ("pdf-doc", "pdoc", "PDFDoc"),
    ("draw-bitmap", "dbmp", "DrawBitmap"),
    ("draw-vector", "dvec", "DrawVector"),
    ("view", "view", "View"),
]

OBJC_VARIANTS: List[Variant] = [
    _make_variant("objc", api, f"qlbo{short}", suffix) for api, short, suffix in API_SPECS
]
SWIFT_VARIANTS: List[Variant] = [
    _make_variant("swift", api, f"qlbs{short}", suffix) for api, short, suffix in API_SPECS
]

ALL_VARIANTS: List[Variant] = SYSTEM_AND_OLD + OBJC_VARIANTS + SWIFT_VARIANTS
BY_KEY: Dict[str, Variant] = {v.key: v for v in ALL_VARIANTS}


def make_note_1582(label: str) -> str:
    """Realistic Markdown note padded to exactly 1,582 UTF-8 bytes."""
    body = f"""# Harbor Beacon Notes

The lantern burns beside the stone pier. Tide tables and daily harbour watches are logged below ({label}).

## Evening Watch

- Check the north mooring lines before dusk
- Confirm the radio channel stays clear on sixteen
- Record wind gusts and visibility across the outer channel

| Station | High Tide | Low Tide | Depth |
| --- | ---: | ---: | ---: |
| North Pier | 06:18 | 12:41 | 4.8 m |
| Birch Cove | 06:34 | 12:55 | 3.6 m |
| Outer Point | 06:49 | 13:12 | 7.2 m |

```python
def watch_window(tide_minutes, margin=15):
    return tide_minutes - margin, tide_minutes + margin
```

> Keep a dry spare lamp in the boathouse locker whenever fog rolls in from the eastern shoals.

The harbour launch returns from the island jetty every forty minutes until ten in the evening. Crew members note any drifting timber, channel marker drift, or battery replacement in the station ledger before signing off for the night watch.

Morning inspections cover the bell mechanism, brass reflector alignment, fuel reserve gauge, and the timber walkway planks along the breakwater. Any loose bolt or frayed hawser is marked with yellow cord and replaced before the weekend crossing begins.

Extra station notes for the logbook: barometric pressure remained steady through the afternoon with light swells from the southwest and clear sightlines past the breakwater headland toward the distant bell buoy.
"""
    raw = body.encode("utf-8")
    target = 1582
    if len(raw) > target:
        raw = raw[: target - 1] + b"\n"
    elif len(raw) < target:
        pad = "Clear skies over the stone pier and harbour basin. "
        while len(raw) < target:
            need = target - len(raw)
            if need <= 1:
                raw += b"\n"
            else:
                chunk = pad[: need - 1].encode("utf-8")
                raw += chunk + (b"\n" if len(raw) + len(chunk) < target else b"")
    text = raw.decode("utf-8")
    assert len(text.encode("utf-8")) == target, len(text.encode("utf-8"))
    return text


def make_placeholder_1582(variant_key: str, slot: str) -> str:
    """1,582-byte disk placeholder WITHOUT the marker words so fallback is impossible to confuse."""
    head = f"PLACEHOLDER_DISK_FILE variant={variant_key} slot={slot}\n"
    filler = "0123456789 abcdefghij klmnopqrst uvwxyz benchmark payload line.\n"
    buf = head
    while len(buf.encode("utf-8")) < 1582:
        buf += filler
    raw = buf.encode("utf-8")[:1581] + b"\n"
    text = raw.decode("utf-8")
    assert "Harbor" not in text and "Beacon" not in text and "stone pier" not in text
    assert len(text.encode("utf-8")) == 1582
    return text


def fixed_plain_text(variant_key: str) -> str:
    return (
        "Harbor Beacon Notes\n\n"
        "The lantern burns beside the stone pier.\n"
        f"Variant: {variant_key}\n\n"
        "Evening Watch\n"
        "- Check the north mooring lines before dusk\n"
        "- Confirm the radio channel stays clear on sixteen\n"
        "- Record wind gusts and visibility across the outer channel\n\n"
        "Station      High Tide   Low Tide   Depth\n"
        "North Pier   06:18       12:41      4.8 m\n"
        "Birch Cove   06:34       12:55      3.6 m\n"
        "Outer Point  06:49       13:12      7.2 m\n\n"
        "def watch_window(tide_minutes, margin=15):\n"
        "    return tide_minutes - margin, tide_minutes + margin\n\n"
        "Keep a dry spare lamp in the boathouse locker whenever fog rolls in from the eastern shoals.\n"
        "Morning inspections cover the bell mechanism, brass reflector alignment, and the timber walkway.\n"
    )


def fixed_rtf(variant_key: str) -> str:
    v = variant_key.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    return (
        "{\\rtf1\\ansi\\deff0"
        "{\\fonttbl{\\f0\\fswiss Helvetica Neue;}{\\f1\\fmodern Menlo;}}"
        "{\\colortbl;\\red29\\green27\\blue24;\\red90\\green84\\blue74;}"
        "\\viewkind4\\uc1\\pard\\cf1\\f0\\fs44\\b Harbor Beacon Notes\\b0\\par"
        "\\pard\\sa160\\fs28 The lantern burns beside the stone pier.\\par"
        f"\\pard\\sa200\\cf2\\fs24 Variant: {v}\\cf1\\par"
        "\\pard\\sa120\\fs32\\b Evening Watch\\b0\\par"
        "\\pard\\li360\\sa80\\fs26 \\bullet  Check the north mooring lines before dusk\\par"
        "\\bullet  Confirm the radio channel stays clear on sixteen\\par"
        "\\bullet  Record wind gusts and visibility across the outer channel\\par"
        "\\pard\\sa160\\f1\\fs22 def watch_window(tide_minutes, margin=15):\\line"
        "    return tide_minutes - margin, tide_minutes + margin\\par"
        "\\pard\\f0\\fs26\\i Keep a dry spare lamp in the boathouse locker whenever fog rolls in.\\i0\\par"
        "}"
    )


def _c_string(text: str) -> str:
    escaped = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


def _swift_string(text: str) -> str:
    escaped = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


OBJC_COMMON_DRAW = r"""
#import <CoreGraphics/CoreGraphics.h>
#import <CoreText/CoreText.h>

static void benchDrawNote(CGContextRef ctx, CGSize size, NSString *variant) {
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGFloat bg[4] = {0.976, 0.965, 0.941, 1.0};
    CGFloat ink[4] = {0.114, 0.106, 0.094, 1.0};
    CGFloat muted[4] = {0.38, 0.35, 0.31, 1.0};
    CGFloat codeBg[4] = {0.949, 0.929, 0.894, 1.0};
    CGColorRef bgColor = CGColorCreate(cs, bg);
    CGColorRef inkColor = CGColorCreate(cs, ink);
    CGColorRef mutedColor = CGColorCreate(cs, muted);
    CGColorRef codeBgColor = CGColorCreate(cs, codeBg);

    CGContextSetFillColorWithColor(ctx, bgColor);
    CGContextFillRect(ctx, CGRectMake(0, 0, size.width, size.height));
    CGContextSetTextMatrix(ctx, CGAffineTransformIdentity);

    CTFontRef h1Font = CTFontCreateWithName(CFSTR("HelveticaNeue-Bold"), 26.0, NULL);
    CTFontRef h2Font = CTFontCreateWithName(CFSTR("HelveticaNeue-Bold"), 18.0, NULL);
    CTFontRef bodyFont = CTFontCreateWithName(CFSTR("HelveticaNeue"), 15.0, NULL);
    CTFontRef monoFont = CTFontCreateWithName(CFSTR("Menlo-Regular"), 13.0, NULL);

    NSMutableAttributedString *doc = [NSMutableAttributedString new];
    void (^append)(NSString *, CTFontRef, CGColorRef) = ^(NSString *s, CTFontRef f, CGColorRef c) {
        NSDictionary *attrs = @{
            (id)kCTFontAttributeName: (__bridge id)f,
            (id)kCTForegroundColorAttributeName: (__bridge id)c,
        };
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:s attributes:attrs]];
    };

    append(@"Harbor Beacon Notes\n\n", h1Font, inkColor);
    append(@"The lantern burns beside the stone pier.\n", bodyFont, inkColor);
    append([NSString stringWithFormat:@"Variant: %@\n\n", variant], bodyFont, mutedColor);
    append(@"Evening Watch\n", h2Font, inkColor);
    append(@"• Check the north mooring lines before dusk\n"
            "• Confirm the radio channel stays clear on sixteen\n"
            "• Record wind gusts and visibility across the outer channel\n\n", bodyFont, inkColor);
    append(@"Station      High Tide   Low Tide   Depth\n"
            "North Pier   06:18       12:41      4.8 m\n"
            "Birch Cove   06:34       12:55      3.6 m\n\n", monoFont, inkColor);
    append(@"def watch_window(tide_minutes, margin=15):\n"
            "    return tide_minutes - margin, tide_minutes + margin\n\n", monoFont, inkColor);
    append(@"Keep a dry spare lamp in the boathouse locker whenever fog rolls in from the eastern shoals.", bodyFont, inkColor);

    CGContextSetFillColorWithColor(ctx, codeBgColor);
    CGContextFillRect(ctx, CGRectMake(36, 170, size.width - 72, 110));

    CTFramesetterRef setter = CTFramesetterCreateWithAttributedString((__bridge CFAttributedStringRef)doc);
    CGRect box = CGRectMake(40, 40, size.width - 80, size.height - 80);
    CGPathRef path = CGPathCreateWithRect(box, NULL);
    CTFrameRef frame = CTFramesetterCreateFrame(setter, CFRangeMake(0, 0), path, NULL);
    CTFrameDraw(frame, ctx);

    CFRelease(frame);
    CFRelease(path);
    CFRelease(setter);
    CFRelease(h1Font);
    CFRelease(h2Font);
    CFRelease(bodyFont);
    CFRelease(monoFont);
    CGColorRelease(bgColor);
    CGColorRelease(inkColor);
    CGColorRelease(mutedColor);
    CGColorRelease(codeBgColor);
    CGColorSpaceRelease(cs);
}
"""

OBJC_MAKE_PDF = r"""
static NSData *benchMakePDFData(CGSize size, NSString *variant) {
    CFMutableDataRef data = CFDataCreateMutable(kCFAllocatorDefault, 0);
    CGDataConsumerRef consumer = CGDataConsumerCreateWithCFData(data);
    CGRect media = CGRectMake(0, 0, size.width, size.height);
    CGContextRef pdf = CGPDFContextCreate(consumer, &media, NULL);
    CGPDFContextBeginPage(pdf, NULL);
    benchDrawNote(pdf, size, variant);
    CGPDFContextEndPage(pdf);
    CGPDFContextClose(pdf);
    CGContextRelease(pdf);
    CGDataConsumerRelease(consumer);
    return CFBridgingRelease(data);
}
"""


def objc_source(v: Variant) -> str:
    cls = v.principal
    assert cls is not None
    header = f"""#import <Foundation/Foundation.h>
#import <QuickLookUI/QuickLookUI.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <os/log.h>
#include <time.h>
#include <unistd.h>
"""
    if v.api == "pdf-doc":
        header += "#import <PDFKit/PDFKit.h>\n"
    if v.api == "view":
        header += "#import <AppKit/AppKit.h>\n"

    common_log = f"""
static double benchNowMs(void) {{
    return (double)clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1e6;
}}
static os_log_t benchLogger(void) {{
    static os_log_t log;
    static dispatch_once_t once;
    dispatch_once(&once, ^{{ log = os_log_create("com.jonathanrreed.qlbench", { _c_string(v.key) }); }});
    return log;
}}
static double gCtorMs = 0;
__attribute__((constructor)) static void benchCtor(void) {{
    gCtorMs = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_ctor pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), { _c_string(v.key) }, gCtorMs);
}}
"""

    if v.api in ("pdf-data", "pdf-doc", "draw-bitmap", "draw-vector", "view"):
        common_log += OBJC_COMMON_DRAW
    if v.api in ("pdf-data", "pdf-doc"):
        common_log += OBJC_MAKE_PDF

    if v.api == "text":
        body = f"""
@interface {cls} : QLPreviewProvider <QLPreviewingController>
@end
@implementation {cls}
- (instancetype)init {{
    if ((self = [super init])) {{
        double t = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_init pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f since_ctor_ms=%.3f",
                         getpid(), {_c_string(v.key)}, t, t - gCtorMs);
    }}
    return self;
}}
- (void)providePreviewForFileRequest:(QLFilePreviewRequest *)request
                   completionHandler:(void (^)(QLPreviewReply * _Nullable, NSError * _Nullable))handler {{
    double tReq = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_req pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), {_c_string(v.key)}, tReq);
    QLPreviewReply *reply = [[QLPreviewReply alloc] initWithDataOfContentType:UTTypeUTF8PlainText
                                                                  contentSize:CGSizeMake(660, 720)
                                                            dataCreationBlock:^NSData *(QLPreviewReply *r, NSError **err) {{
        double t0 = benchNowMs();
        r.stringEncoding = NSUTF8StringEncoding;
        NSData *data = [@{_c_string(fixed_plain_text(v.key))} dataUsingEncoding:NSUTF8StringEncoding];
        double t1 = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_block_done pid=%{{public}}d variant=%{{public}}s start_ms=%.3f uptime_ms=%.3f draw_ms=%.3f bytes=%{{public}}lu",
                         getpid(), {_c_string(v.key)}, t0, t1, t1 - t0, (unsigned long)data.length);
        return data;
    }}];
    handler(reply, nil);
}}
@end
"""
    elif v.api == "rtf":
        body = f"""
@interface {cls} : QLPreviewProvider <QLPreviewingController>
@end
@implementation {cls}
- (instancetype)init {{
    if ((self = [super init])) {{
        double t = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_init pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f since_ctor_ms=%.3f",
                         getpid(), {_c_string(v.key)}, t, t - gCtorMs);
    }}
    return self;
}}
- (void)providePreviewForFileRequest:(QLFilePreviewRequest *)request
                   completionHandler:(void (^)(QLPreviewReply * _Nullable, NSError * _Nullable))handler {{
    double tReq = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_req pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), {_c_string(v.key)}, tReq);
    QLPreviewReply *reply = [[QLPreviewReply alloc] initWithDataOfContentType:UTTypeRTF
                                                                  contentSize:CGSizeMake(660, 720)
                                                            dataCreationBlock:^NSData *(QLPreviewReply *r, NSError **err) {{
        double t0 = benchNowMs();
        NSData *data = [@{_c_string(fixed_rtf(v.key))} dataUsingEncoding:NSUTF8StringEncoding];
        double t1 = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_block_done pid=%{{public}}d variant=%{{public}}s start_ms=%.3f uptime_ms=%.3f draw_ms=%.3f bytes=%{{public}}lu",
                         getpid(), {_c_string(v.key)}, t0, t1, t1 - t0, (unsigned long)data.length);
        return data;
    }}];
    handler(reply, nil);
}}
@end
"""
    elif v.api == "pdf-data":
        body = f"""
@interface {cls} : QLPreviewProvider <QLPreviewingController>
@end
@implementation {cls}
- (instancetype)init {{
    if ((self = [super init])) {{
        double t = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_init pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f since_ctor_ms=%.3f",
                         getpid(), {_c_string(v.key)}, t, t - gCtorMs);
    }}
    return self;
}}
- (void)providePreviewForFileRequest:(QLFilePreviewRequest *)request
                   completionHandler:(void (^)(QLPreviewReply * _Nullable, NSError * _Nullable))handler {{
    double tReq = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_req pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), {_c_string(v.key)}, tReq);
    QLPreviewReply *reply = [[QLPreviewReply alloc] initWithDataOfContentType:UTTypePDF
                                                                  contentSize:CGSizeMake(660, 720)
                                                            dataCreationBlock:^NSData *(QLPreviewReply *r, NSError **err) {{
        double t0 = benchNowMs();
        NSData *data = benchMakePDFData(CGSizeMake(660, 720), @{_c_string(v.key)});
        double t1 = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_block_done pid=%{{public}}d variant=%{{public}}s start_ms=%.3f uptime_ms=%.3f draw_ms=%.3f bytes=%{{public}}lu",
                         getpid(), {_c_string(v.key)}, t0, t1, t1 - t0, (unsigned long)data.length);
        return data;
    }}];
    handler(reply, nil);
}}
@end
"""
    elif v.api == "pdf-doc":
        body = f"""
@interface {cls} : QLPreviewProvider <QLPreviewingController>
@end
@implementation {cls}
- (instancetype)init {{
    if ((self = [super init])) {{
        double t = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_init pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f since_ctor_ms=%.3f",
                         getpid(), {_c_string(v.key)}, t, t - gCtorMs);
    }}
    return self;
}}
- (void)providePreviewForFileRequest:(QLFilePreviewRequest *)request
                   completionHandler:(void (^)(QLPreviewReply * _Nullable, NSError * _Nullable))handler {{
    double tReq = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_req pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), {_c_string(v.key)}, tReq);
    QLPreviewReply *reply = [[QLPreviewReply alloc] initForPDFWithPageSize:CGSizeMake(660, 720)
                                                     documentCreationBlock:^PDFDocument *(QLPreviewReply *r, NSError **err) {{
        double t0 = benchNowMs();
        NSData *data = benchMakePDFData(CGSizeMake(660, 720), @{_c_string(v.key)});
        PDFDocument *doc = [[PDFDocument alloc] initWithData:data];
        double t1 = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_block_done pid=%{{public}}d variant=%{{public}}s start_ms=%.3f uptime_ms=%.3f draw_ms=%.3f bytes=%{{public}}lu",
                         getpid(), {_c_string(v.key)}, t0, t1, t1 - t0, (unsigned long)data.length);
        return doc;
    }}];
    handler(reply, nil);
}}
@end
"""
    elif v.api in ("draw-bitmap", "draw-vector"):
        is_bmp = "YES" if v.api == "draw-bitmap" else "NO"
        body = f"""
@interface {cls} : QLPreviewProvider <QLPreviewingController>
@end
@implementation {cls}
- (instancetype)init {{
    if ((self = [super init])) {{
        double t = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_init pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f since_ctor_ms=%.3f",
                         getpid(), {_c_string(v.key)}, t, t - gCtorMs);
    }}
    return self;
}}
- (void)providePreviewForFileRequest:(QLFilePreviewRequest *)request
                   completionHandler:(void (^)(QLPreviewReply * _Nullable, NSError * _Nullable))handler {{
    double tReq = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_req pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), {_c_string(v.key)}, tReq);
    QLPreviewReply *reply = [[QLPreviewReply alloc] initWithContextSize:CGSizeMake(660, 720)
                                                               isBitmap:{is_bmp}
                                                           drawingBlock:^BOOL(CGContextRef ctx, QLPreviewReply *r, NSError **err) {{
        double t0 = benchNowMs();
        benchDrawNote(ctx, CGSizeMake(660, 720), @{_c_string(v.key)});
        double t1 = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_block_done pid=%{{public}}d variant=%{{public}}s start_ms=%.3f uptime_ms=%.3f draw_ms=%.3f bytes=0",
                         getpid(), {_c_string(v.key)}, t0, t1, t1 - t0);
        return YES;
    }}];
    handler(reply, nil);
}}
@end
"""
    elif v.api == "view":
        body = f"""
@interface BenchNoteCanvas : NSView
@property (nonatomic) BOOL ready;
@property (nonatomic) BOOL loggedDraw;
@end
@implementation BenchNoteCanvas
- (BOOL)isOpaque {{ return YES; }}
- (void)drawRect:(NSRect)dirtyRect {{
    CGContextRef ctx = NSGraphicsContext.currentContext.CGContext;
    if (!ctx) return;
    if (!self.ready) {{
        CGContextSetRGBFillColor(ctx, 0.976, 0.965, 0.941, 1.0);
        CGContextFillRect(ctx, self.bounds);
        return;
    }}
    double t0 = benchNowMs();
    benchDrawNote(ctx, self.bounds.size, @{_c_string(v.key)});
    double t1 = benchNowMs();
    if (!self.loggedDraw) {{
        self.loggedDraw = YES;
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_block_done pid=%{{public}}d variant=%{{public}}s start_ms=%.3f uptime_ms=%.3f draw_ms=%.3f bytes=0",
                         getpid(), {_c_string(v.key)}, t0, t1, t1 - t0);
    }}
}}
@end

@interface {cls} : NSViewController <QLPreviewingController>
@property (nonatomic, strong) BenchNoteCanvas *canvas;
@end
@implementation {cls}
- (instancetype)initWithNibName:(NSNibName)nibNameOrNil bundle:(NSBundle *)nibBundleOrNil {{
    if ((self = [super initWithNibName:nil bundle:nil])) {{
        double t = benchNowMs();
        os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                         "bench_init pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f since_ctor_ms=%.3f",
                         getpid(), {_c_string(v.key)}, t, t - gCtorMs);
    }}
    return self;
}}
- (void)loadView {{
    self.canvas = [[BenchNoteCanvas alloc] initWithFrame:NSMakeRect(0, 0, 660, 720)];
    self.canvas.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    self.view = self.canvas;
    self.preferredContentSize = NSMakeSize(660, 720);
}}
- (void)preparePreviewOfFileAtURL:(NSURL *)url completionHandler:(void (^)(NSError * _Nullable))handler {{
    double tReq = benchNowMs();
    os_log_with_type(benchLogger(), OS_LOG_TYPE_DEFAULT,
                     "bench_req pid=%{{public}}d variant=%{{public}}s uptime_ms=%.3f",
                     getpid(), {_c_string(v.key)}, tReq);
    self.canvas.ready = YES;
    self.canvas.loggedDraw = NO;
    self.canvas.needsDisplay = YES;
    handler(nil);
}}
@end
"""
    else:
        raise ValueError(v.api)

    return header + common_log + body


SWIFT_COMMON_DRAW = r"""
import CoreGraphics
import CoreText

private func benchDrawNote(_ ctx: CGContext, size: CGSize, variant: String) {
    let cs = CGColorSpace(name: CGColorSpace.sRGB)!
    let bgColor = CGColor(colorSpace: cs, components: [0.976, 0.965, 0.941, 1.0])!
    let inkColor = CGColor(colorSpace: cs, components: [0.114, 0.106, 0.094, 1.0])!
    let mutedColor = CGColor(colorSpace: cs, components: [0.38, 0.35, 0.31, 1.0])!
    let codeBgColor = CGColor(colorSpace: cs, components: [0.949, 0.929, 0.894, 1.0])!

    ctx.setFillColor(bgColor)
    ctx.fill(CGRect(origin: .zero, size: size))
    ctx.textMatrix = .identity

    let h1Font = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 26.0, nil)
    let h2Font = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 18.0, nil)
    let bodyFont = CTFontCreateWithName("HelveticaNeue" as CFString, 15.0, nil)
    let monoFont = CTFontCreateWithName("Menlo-Regular" as CFString, 13.0, nil)

    let doc = NSMutableAttributedString()
    func append(_ s: String, _ f: CTFont, _ c: CGColor) {
        let attrs: [NSAttributedString.Key: Any] = [
            NSAttributedString.Key(kCTFontAttributeName as String): f,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): c,
        ]
        doc.append(NSAttributedString(string: s, attributes: attrs))
    }

    append("Harbor Beacon Notes\n\n", h1Font, inkColor)
    append("The lantern burns beside the stone pier.\n", bodyFont, inkColor)
    append("Variant: \(variant)\n\n", bodyFont, mutedColor)
    append("Evening Watch\n", h2Font, inkColor)
    append("• Check the north mooring lines before dusk\n• Confirm the radio channel stays clear on sixteen\n• Record wind gusts and visibility across the outer channel\n\n", bodyFont, inkColor)
    append("Station      High Tide   Low Tide   Depth\nNorth Pier   06:18       12:41      4.8 m\nBirch Cove   06:34       12:55      3.6 m\n\n", monoFont, inkColor)
    append("def watch_window(tide_minutes, margin=15):\n    return tide_minutes - margin, tide_minutes + margin\n\n", monoFont, inkColor)
    append("Keep a dry spare lamp in the boathouse locker whenever fog rolls in from the eastern shoals.", bodyFont, inkColor)

    ctx.setFillColor(codeBgColor)
    ctx.fill(CGRect(x: 36, y: 170, width: size.width - 72, height: 110))

    let setter = CTFramesetterCreateWithAttributedString(doc)
    let box = CGRect(x: 40, y: 40, width: size.width - 80, height: size.height - 80)
    let path = CGPath(rect: box, transform: nil)
    let frame = CTFramesetterCreateFrame(setter, CFRange(location: 0, length: 0), path, nil)
    CTFrameDraw(frame, ctx)
}

private func benchMakePDFData(size: CGSize, variant: String) -> Data {
    let data = NSMutableData()
    var media = CGRect(origin: .zero, size: size)
    let consumer = CGDataConsumer(data: data)!
    let pdf = CGContext(consumer: consumer, mediaBox: &media, nil)!
    pdf.beginPDFPage(nil)
    benchDrawNote(pdf, size: size, variant: variant)
    pdf.endPDFPage()
    pdf.closePDF()
    return data as Data
}
"""


def swift_source(v: Variant) -> str:
    cls = v.principal
    assert cls is not None
    imports = [
        "import Darwin",
        "import Foundation",
        "import QuickLookUI",
        "import UniformTypeIdentifiers",
        "import os",
    ]
    if v.api == "pdf-doc":
        imports.append("import PDFKit")
    if v.api == "view":
        imports.append("import AppKit")

    header = "\n".join(imports) + "\n"
    if v.api in ("pdf-data", "pdf-doc", "draw-bitmap", "draw-vector", "view"):
        header += SWIFT_COMMON_DRAW + "\n"

    common = f"""
private let benchVariant = {_swift_string(v.key)}
private let benchLog = Logger(subsystem: "com.jonathanrreed.qlbench", category: {_swift_string(v.key)})
private func benchNowMs() -> Double {{
    Double(clock_gettime_nsec_np(CLOCK_UPTIME_RAW)) / 1e6
}}
private let benchFirstTouchMs: Double = {{
    let t = benchNowMs()
    benchLog.notice("bench_ctor pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public)")
    return t
}}()
"""

    if v.api == "text":
        body = f"""
@objc({cls})
final class {cls}: QLPreviewProvider, QLPreviewingController {{
    override init() {{
        super.init()
        let first = benchFirstTouchMs
        let t = benchNowMs()
        benchLog.notice("bench_init pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public) since_ctor_ms=\\(t - first, format: .fixed(precision: 3), privacy: .public)")
    }}
    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {{
        let tReq = benchNowMs()
        benchLog.notice("bench_req pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(tReq, format: .fixed(precision: 3), privacy: .public)")
        let reply = QLPreviewReply(dataOfContentType: .utf8PlainText,
                                   contentSize: CGSize(width: 660, height: 720)) {{ r in
            let t0 = benchNowMs()
            r.stringEncoding = .utf8
            let data = Data({_swift_string(fixed_plain_text(v.key))}.utf8)
            let t1 = benchNowMs()
            benchLog.notice("bench_block_done pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) start_ms=\\(t0, format: .fixed(precision: 3), privacy: .public) uptime_ms=\\(t1, format: .fixed(precision: 3), privacy: .public) draw_ms=\\(t1 - t0, format: .fixed(precision: 3), privacy: .public) bytes=\\(data.count, privacy: .public)")
            return data
        }}
        handler(reply, nil)
    }}
}}
"""
    elif v.api == "rtf":
        body = f"""
@objc({cls})
final class {cls}: QLPreviewProvider, QLPreviewingController {{
    override init() {{
        super.init()
        let first = benchFirstTouchMs
        let t = benchNowMs()
        benchLog.notice("bench_init pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public) since_ctor_ms=\\(t - first, format: .fixed(precision: 3), privacy: .public)")
    }}
    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {{
        let tReq = benchNowMs()
        benchLog.notice("bench_req pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(tReq, format: .fixed(precision: 3), privacy: .public)")
        let reply = QLPreviewReply(dataOfContentType: .rtf,
                                   contentSize: CGSize(width: 660, height: 720)) {{ _ in
            let t0 = benchNowMs()
            let data = Data({_swift_string(fixed_rtf(v.key))}.utf8)
            let t1 = benchNowMs()
            benchLog.notice("bench_block_done pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) start_ms=\\(t0, format: .fixed(precision: 3), privacy: .public) uptime_ms=\\(t1, format: .fixed(precision: 3), privacy: .public) draw_ms=\\(t1 - t0, format: .fixed(precision: 3), privacy: .public) bytes=\\(data.count, privacy: .public)")
            return data
        }}
        handler(reply, nil)
    }}
}}
"""
    elif v.api == "pdf-data":
        body = f"""
@objc({cls})
final class {cls}: QLPreviewProvider, QLPreviewingController {{
    override init() {{
        super.init()
        let first = benchFirstTouchMs
        let t = benchNowMs()
        benchLog.notice("bench_init pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public) since_ctor_ms=\\(t - first, format: .fixed(precision: 3), privacy: .public)")
    }}
    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {{
        let tReq = benchNowMs()
        benchLog.notice("bench_req pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(tReq, format: .fixed(precision: 3), privacy: .public)")
        let reply = QLPreviewReply(dataOfContentType: .pdf,
                                   contentSize: CGSize(width: 660, height: 720)) {{ _ in
            let t0 = benchNowMs()
            let data = benchMakePDFData(size: CGSize(width: 660, height: 720), variant: benchVariant)
            let t1 = benchNowMs()
            benchLog.notice("bench_block_done pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) start_ms=\\(t0, format: .fixed(precision: 3), privacy: .public) uptime_ms=\\(t1, format: .fixed(precision: 3), privacy: .public) draw_ms=\\(t1 - t0, format: .fixed(precision: 3), privacy: .public) bytes=\\(data.count, privacy: .public)")
            return data
        }}
        handler(reply, nil)
    }}
}}
"""
    elif v.api == "pdf-doc":
        body = f"""
@objc({cls})
final class {cls}: QLPreviewProvider, QLPreviewingController {{
    override init() {{
        super.init()
        let first = benchFirstTouchMs
        let t = benchNowMs()
        benchLog.notice("bench_init pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public) since_ctor_ms=\\(t - first, format: .fixed(precision: 3), privacy: .public)")
    }}
    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {{
        let tReq = benchNowMs()
        benchLog.notice("bench_req pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(tReq, format: .fixed(precision: 3), privacy: .public)")
        let reply = QLPreviewReply(forPDFWithPageSize: CGSize(width: 660, height: 720)) {{ _ in
            let t0 = benchNowMs()
            let data = benchMakePDFData(size: CGSize(width: 660, height: 720), variant: benchVariant)
            let doc = PDFDocument(data: data) ?? PDFDocument()
            let t1 = benchNowMs()
            benchLog.notice("bench_block_done pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) start_ms=\\(t0, format: .fixed(precision: 3), privacy: .public) uptime_ms=\\(t1, format: .fixed(precision: 3), privacy: .public) draw_ms=\\(t1 - t0, format: .fixed(precision: 3), privacy: .public) bytes=\\(data.count, privacy: .public)")
            return doc
        }}
        handler(reply, nil)
    }}
}}
"""
    elif v.api in ("draw-bitmap", "draw-vector"):
        is_bmp = "true" if v.api == "draw-bitmap" else "false"
        body = f"""
@objc({cls})
final class {cls}: QLPreviewProvider, QLPreviewingController {{
    override init() {{
        super.init()
        let first = benchFirstTouchMs
        let t = benchNowMs()
        benchLog.notice("bench_init pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public) since_ctor_ms=\\(t - first, format: .fixed(precision: 3), privacy: .public)")
    }}
    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {{
        let tReq = benchNowMs()
        benchLog.notice("bench_req pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(tReq, format: .fixed(precision: 3), privacy: .public)")
        let reply = QLPreviewReply(contextSize: CGSize(width: 660, height: 720), isBitmap: {is_bmp}) {{ ctx, _ in
            let t0 = benchNowMs()
            benchDrawNote(ctx, size: CGSize(width: 660, height: 720), variant: benchVariant)
            let t1 = benchNowMs()
            benchLog.notice("bench_block_done pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) start_ms=\\(t0, format: .fixed(precision: 3), privacy: .public) uptime_ms=\\(t1, format: .fixed(precision: 3), privacy: .public) draw_ms=\\(t1 - t0, format: .fixed(precision: 3), privacy: .public) bytes=0")
        }}
        handler(reply, nil)
    }}
}}
"""
    elif v.api == "view":
        body = f"""
private final class BenchNoteCanvas: NSView {{
    var ready = false
    var loggedDraw = false
    override var isOpaque: Bool {{ true }}
    override func draw(_ dirtyRect: NSRect) {{
        guard let ctx = NSGraphicsContext.current?.cgContext else {{ return }}
        if !ready {{
            ctx.setFillColor(red: 0.976, green: 0.965, blue: 0.941, alpha: 1.0)
            ctx.fill(bounds)
            return
        }}
        let t0 = benchNowMs()
        benchDrawNote(ctx, size: bounds.size, variant: benchVariant)
        let t1 = benchNowMs()
        if !loggedDraw {{
            loggedDraw = true
            benchLog.notice("bench_block_done pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) start_ms=\\(t0, format: .fixed(precision: 3), privacy: .public) uptime_ms=\\(t1, format: .fixed(precision: 3), privacy: .public) draw_ms=\\(t1 - t0, format: .fixed(precision: 3), privacy: .public) bytes=0")
        }}
    }}
}}

@objc({cls})
final class {cls}: NSViewController, QLPreviewingController {{
    private let canvas = BenchNoteCanvas(frame: NSRect(x: 0, y: 0, width: 660, height: 720))
    override init(nibName nibNameOrNil: NSNib.Name?, bundle nibBundleOrNil: Bundle?) {{
        super.init(nibName: nil, bundle: nil)
        let first = benchFirstTouchMs
        let t = benchNowMs()
        benchLog.notice("bench_init pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(t, format: .fixed(precision: 3), privacy: .public) since_ctor_ms=\\(t - first, format: .fixed(precision: 3), privacy: .public)")
    }}
    required init?(coder: NSCoder) {{
        super.init(coder: coder)
    }}
    override func loadView() {{
        canvas.autoresizingMask = [.width, .height]
        view = canvas
        preferredContentSize = NSSize(width: 660, height: 720)
    }}
    func preparePreviewOfFile(at url: URL, completionHandler handler: @escaping (Error?) -> Void) {{
        let tReq = benchNowMs()
        benchLog.notice("bench_req pid=\\(getpid(), privacy: .public) variant=\\(benchVariant, privacy: .public) uptime_ms=\\(tReq, format: .fixed(precision: 3), privacy: .public)")
        canvas.ready = true
        canvas.loggedDraw = false
        canvas.needsDisplay = true
        handler(nil)
    }}
}}
"""
    else:
        raise ValueError(v.api)

    return header + common + body


def objc_frameworks(v: Variant) -> List[str]:
    fws = ["Foundation", "QuickLookUI", "UniformTypeIdentifiers"]
    if v.api in ("pdf-data", "pdf-doc", "draw-bitmap", "draw-vector", "view"):
        fws += ["CoreGraphics", "CoreText"]
    if v.api == "pdf-doc":
        fws.append("PDFKit")
    if v.api == "view":
        fws.append("AppKit")
    return fws


def extension_info_plist(v: Variant) -> bytes:
    assert v.bundle_id and v.exec_name and v.principal
    attrs = {
        "QLSupportedContentTypes": [v.uti],
        "QLSupportsSearchableItems": False,
    }
    if v.data_based:
        attrs["QLIsDataBasedPreview"] = True
    plist = {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleDisplayName": v.exec_name,
        "CFBundleExecutable": v.exec_name,
        "CFBundleIdentifier": v.bundle_id,
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": v.exec_name,
        "CFBundlePackageType": "XPC!",
        "CFBundleShortVersionString": "1.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "13.0",
        "NSExtension": {
            "NSExtensionPointIdentifier": "com.apple.quicklook.preview",
            "NSExtensionPrincipalClass": v.principal,
            "NSExtensionAttributes": attrs,
        },
    }
    return plistlib.dumps(plist)


def host_info_plist(variants: List[Variant]) -> bytes:
    exported = []
    doc_types = []
    for v in variants:
        exported.append({
            "UTTypeIdentifier": v.uti,
            "UTTypeDescription": f"Preview Benchmark {v.key}",
            "UTTypeConformsTo": ["public.data"],
            "UTTypeTagSpecification": {
                "public.filename-extension": [v.ext],
            },
        })
        doc_types.append({
            "CFBundleTypeName": f"Preview Benchmark {v.key}",
            "CFBundleTypeRole": "Viewer",
            "LSHandlerRank": "Owner",
            "LSItemContentTypes": [v.uti],
        })
    plist = {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleDisplayName": "PreviewBench",
        "CFBundleExecutable": "PreviewBench",
        "CFBundleIdentifier": "com.jonathanrreed.qlbench",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": "PreviewBench",
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "1.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "13.0",
        "UTExportedTypeDeclarations": exported,
        "CFBundleDocumentTypes": doc_types,
    }
    return plistlib.dumps(plist)


ENTITLEMENTS_PLIST = plistlib.dumps({"com.apple.security.app-sandbox": True})
