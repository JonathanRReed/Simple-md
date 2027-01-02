// GitHub-only Step 2 comparison extensions:
//   EMPTY_MODE=0 -> EmptyView.appex (minimal NSViewController <QLPreviewingController>,
//                   no Blood, no Markdown, shows only the top-line heading)
//   EMPTY_MODE=1 -> EmptyRTF.appex (data-based QLPreviewProvider returning UTTypeRTF,
//                   NO HTML, NO web view; renders a styled Editorial RTF sample for
//                   showcase-*.qlrtf so Finder's RTF look can be compared in Light & Dark)
#import <Cocoa/Cocoa.h>
#import <QuickLookUI/QuickLookUI.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef EMPTY_MODE
#define EMPTY_MODE 0
#endif

static NSString *readFirstHeading(NSURL *url) {
    int fd = open(url.fileSystemRepresentation, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW | O_NOCTTY);
    if (fd < 0) return @"EMPTY";
    uint8_t buf[512];
    ssize_t n = read(fd, buf, sizeof(buf));
    close(fd);
    if (n <= 0) return @"EMPTY";
    NSString *s = [[NSString alloc] initWithBytes:buf length:(NSUInteger)n encoding:NSUTF8StringEncoding] ?: @"EMPTY";
    for (NSString *raw in [s componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet]) {
        NSString *line = [raw stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (!line.length) continue;
        while ([line hasPrefix:@"#"]) line = [[line substringFromIndex:1] stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (line.length) return line.length > 64 ? [line substringToIndex:64] : line;
    }
    return @"EMPTY";
}

#if EMPTY_MODE == 0

@interface EmptyViewController : NSViewController <QLPreviewingController>
@property (nonatomic, strong) NSTextView *textView;
@end

@implementation EmptyViewController

- (void)loadView {
    NSView *root = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, 620, 420)];
    root.wantsLayer = YES;
    root.layer.backgroundColor = NSColor.whiteColor.CGColor;
    NSTextView *tv = [[NSTextView alloc] initWithFrame:NSMakeRect(32, 24, 556, 372)];
    tv.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    tv.editable = NO;
    tv.selectable = YES;
    tv.backgroundColor = NSColor.whiteColor;
    [root addSubview:tv];
    self.textView = tv;
    self.view = root;
    self.preferredContentSize = NSMakeSize(620, 420);
}

- (void)preparePreviewOfFileAtURL:(NSURL *)url completionHandler:(void (^)(NSError * _Nullable))handler {
    NSString *heading = readFirstHeading(url);
    NSAttributedString *attr = [[NSAttributedString alloc] initWithString:heading attributes:@{
        NSFontAttributeName: [NSFont boldSystemFontOfSize:28.0],
        NSForegroundColorAttributeName: NSColor.blackColor,
    }];
    dispatch_async(dispatch_get_main_queue(), ^{
        (void)self.view;
        [self.textView.textStorage setAttributedString:attr];
        [self.textView scrollRangeToVisible:NSMakeRange(0, 0)];
        handler(nil);
    });
}

@end

#else

static NSColor *rgbColor(uint32_t hex) {
    return [NSColor colorWithSRGBRed:((hex >> 16) & 255) / 255.0
                               green:((hex >> 8) & 255) / 255.0
                                blue:(hex & 255) / 255.0
                               alpha:1.0];
}

static NSData *buildStyledRTF(NSString *heading, BOOL showcase) {
    NSFont *h1 = [NSFont fontWithName:@"Charter-Bold" size:32.0] ?: [NSFont boldSystemFontOfSize:32.0];
    NSFont *body = [NSFont fontWithName:@"Charter-Roman" size:19.0] ?: [NSFont systemFontOfSize:19.0];
    NSFont *bold = [NSFont fontWithName:@"Charter-Bold" size:19.0] ?: [NSFont boldSystemFontOfSize:19.0];
    NSFont *mono = [NSFont fontWithName:@"Menlo-Regular" size:14.0] ?: [NSFont monospacedSystemFontOfSize:14.0 weight:NSFontWeightRegular];
    NSColor *ink = rgbColor(0x1d1b18);
    NSColor *muted = rgbColor(0x57524a);
    NSColor *page = rgbColor(0xf9f6f0);
    NSColor *codeBg = rgbColor(0xf2ede4);
    NSColor *border = rgbColor(0xd8d0c3);
    NSColor *headBg = rgbColor(0xebe5da);

    NSMutableAttributedString *doc = [NSMutableAttributedString new];
    NSMutableParagraphStyle *hps = [NSMutableParagraphStyle new];
    hps.paragraphSpacing = 12.0;
    [doc appendAttributedString:[[NSAttributedString alloc] initWithString:[heading stringByAppendingString:@"\n"] attributes:@{
        NSFontAttributeName: h1,
        NSForegroundColorAttributeName: ink,
        NSParagraphStyleAttributeName: hps,
    }]];

    if (showcase) {
        NSMutableParagraphStyle *pps = [NSMutableParagraphStyle new];
        pps.paragraphSpacing = 12.0;
        pps.lineHeightMultiple = 1.5;
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@"The boat leaves " attributes:@{NSFontAttributeName: body, NSForegroundColorAttributeName: ink, NSParagraphStyleAttributeName: pps}]];
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@"North Pier" attributes:@{NSFontAttributeName: bold, NSForegroundColorAttributeName: ink, NSParagraphStyleAttributeName: pps}]];
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@" with " attributes:@{NSFontAttributeName: body, NSForegroundColorAttributeName: ink, NSParagraphStyleAttributeName: pps}]];
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@"blood/" attributes:@{NSFontAttributeName: mono, NSForegroundColorAttributeName: ink, NSBackgroundColorAttributeName: codeBg, NSParagraphStyleAttributeName: pps}]];
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@" at eight.\n" attributes:@{NSFontAttributeName: body, NSForegroundColorAttributeName: ink, NSParagraphStyleAttributeName: pps}]];

        NSTextTable *tbl = [NSTextTable new];
        tbl.numberOfColumns = 3;
        tbl.collapsesBorders = YES;
        [tbl setContentWidth:100.0 type:NSTextBlockPercentageValueType];
        NSArray<NSArray<NSString *> *> *rows = @[
            @[@"Stop", @"Leaves", @"Returns"],
            @[@"North Pier", @"18:30", @"20:10"],
            @[@"Birch Island", @"18:55", @"19:45"],
        ];
        for (NSInteger r = 0; r < (NSInteger)rows.count; r++) {
            for (NSInteger c = 0; c < 3; c++) {
                NSTextTableBlock *tb = [[NSTextTableBlock alloc] initWithTable:tbl startingRow:r rowSpan:1 startingColumn:c columnSpan:1];
                [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMinX];
                [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMaxX];
                [tb setWidth:0.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMinY];
                [tb setWidth:(r == 0 ? 1.25 : 0.75) type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockBorder edge:NSRectEdgeMaxY];
                [tb setBorderColor:border forEdge:NSRectEdgeMaxY];
                [tb setWidth:8.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMinX];
                [tb setWidth:8.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMaxX];
                [tb setWidth:6.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMinY];
                [tb setWidth:6.0 type:NSTextBlockAbsoluteValueType forLayer:NSTextBlockPadding edge:NSRectEdgeMaxY];
                tb.backgroundColor = (r == 0) ? headBg : page;
                NSMutableParagraphStyle *cps = [NSMutableParagraphStyle new];
                cps.textBlocks = @[tb];
                cps.alignment = (c == 0) ? NSTextAlignmentLeft : NSTextAlignmentRight;
                [doc appendAttributedString:[[NSAttributedString alloc] initWithString:[rows[(NSUInteger)r][(NSUInteger)c] stringByAppendingString:@"\n"] attributes:@{
                    NSFontAttributeName: (r == 0) ? bold : body,
                    NSForegroundColorAttributeName: ink,
                    NSParagraphStyleAttributeName: cps,
                }]];
            }
        }
        NSMutableParagraphStyle *qps = [NSMutableParagraphStyle new];
        qps.headIndent = 18.0;
        qps.firstLineHeadIndent = 18.0;
        qps.paragraphSpacingBefore = 12.0;
        qps.paragraphSpacing = 12.0;
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@"Keep a dry spare lamp in the boathouse locker whenever fog rolls in.\n" attributes:@{
            NSFontAttributeName: body,
            NSForegroundColorAttributeName: muted,
            NSParagraphStyleAttributeName: qps,
        }]];
        NSMutableParagraphStyle *codePs = [NSMutableParagraphStyle new];
        codePs.headIndent = 12.0;
        codePs.firstLineHeadIndent = 12.0;
        [doc appendAttributedString:[[NSAttributedString alloc] initWithString:@"def tickets(people):\n    return people * 2\n" attributes:@{
            NSFontAttributeName: mono,
            NSForegroundColorAttributeName: ink,
            NSBackgroundColorAttributeName: codeBg,
            NSParagraphStyleAttributeName: codePs,
        }]];
    }

    NSDictionary *docAttrs = @{
        NSDocumentTypeDocumentAttribute: NSRTFTextDocumentType,
        NSBackgroundColorDocumentAttribute: page,
    };
    return [doc RTFFromRange:NSMakeRange(0, doc.length) documentAttributes:docAttrs] ?: [NSData data];
}

@interface EmptyRTFProvider : QLPreviewProvider <QLPreviewingController>
@end

@implementation EmptyRTFProvider

- (void)providePreviewForFileRequest:(QLFilePreviewRequest *)request
                   completionHandler:(void (^)(QLPreviewReply * _Nullable, NSError * _Nullable))handler {
    NSURL *url = request.fileURL;
    NSString *heading = readFirstHeading(url);
    BOOL showcase = [url.lastPathComponent.lowercaseString hasPrefix:@"showcase"];
    NSData *rtf = buildStyledRTF(heading, showcase);
    QLPreviewReply *reply = [[QLPreviewReply alloc] initWithDataOfContentType:UTTypeRTF
                                                                  contentSize:CGSizeMake(720.0, 820.0)
                                                            dataCreationBlock:^NSData * _Nullable(QLPreviewReply * _Nonnull r, NSError * _Nullable * _Nullable error) {
        (void)r; (void)error;
        return rtf;
    }];
    handler(reply, nil);
}

@end

#endif
