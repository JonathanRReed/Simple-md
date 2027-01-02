#import "ThumbnailCard.h"
#import <AppKit/AppKit.h>
#import <QuickLookThumbnailing/QuickLookThumbnailing.h>

@interface ThumbnailProvider : QLThumbnailProvider
@end

@implementation ThumbnailProvider

- (void)provideThumbnailForFileRequest:(QLFileThumbnailRequest *)request
                     completionHandler:(void (^)(QLThumbnailReply * _Nullable, NSError * _Nullable))handler {
    NSError *err = nil;
    SMThumbnailCard *card = [SMThumbnailCard cardForFileURL:request.fileURL bytesRead:NULL error:&err];
    if (!card) {
        handler(nil, err);
        return;
    }
    CGSize size = request.maximumSize;
    CGFloat scale = request.scale;
    NSAppearanceName best = [NSAppearance.currentDrawingAppearance bestMatchFromAppearancesWithNames:@[
        NSAppearanceNameAqua,
        NSAppearanceNameDarkAqua,
    ]];
    BOOL dark = [best isEqualToString:NSAppearanceNameDarkAqua];
    QLThumbnailReply *reply = [QLThumbnailReply replyWithContextSize:size drawingBlock:^BOOL(CGContextRef context) {
        CGContextSaveGState(context);
        CGContextScaleCTM(context, scale, scale);
        [card drawInContext:context size:size dark:dark];
        CGContextRestoreGState(context);
        return YES;
    }];
    reply.extensionBadge = card.badge;
    handler(reply, nil);
}

@end
