// Reuse the detached production toolbar (including its real menu targets).
// AppKit never makes a window. Only the document pixels come from Blood.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#include "../native/window_frame.h"
#define main checkToolbar
#include "night_toolbar.m"
#undef main

@interface FramePage : NSImageView
@end
@implementation FramePage
- (void)drawRect:(NSRect)rect {
    // Layer clipping belongs to the compositor in a window.
    CGFloat r=self.layer.cornerRadius;
    [[NSBezierPath bezierPathWithRoundedRect:self.bounds xRadius:r yRadius:r] addClip];
    [super drawRect:rect];
}
@end

static NSColor *rgb(const char *hex) {
    unsigned c=strtoul(hex,NULL,16);
    return [NSColor colorWithSRGBRed:(c>>16)/255. green:((c>>8)&255)/255. blue:(c&255)/255. alpha:1];
}

int main(int argc,const char **argv) {
    @autoreleasepool {
        assert(argc==9);
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        NSImage *image=[[NSImage alloc] initWithContentsOfFile:@(argv[1])];
        NSColor *back=rgb(argv[3]), *ink=rgb(argv[4]), *accent=rgb(argv[5]);
        BOOL dark=atoi(argv[6]);
        NSInteger mode=atoi(argv[7]);
        CGFloat width=image.representations.firstObject.pixelsWide/2+16, height=760, top=48;
        assert(width>=420);
        NSView *root=[[NSView alloc] initWithFrame:NSMakeRect(0,0,width,height)];
        FramePage *page=[[FramePage alloc] initWithFrame:root.bounds];
        page.wantsLayer=YES;
        page.autoresizingMask=NSViewWidthSizable|NSViewHeightSizable;
        [root addSubview:page];
        layoutDocument(page,top);
        assert(NSEqualRects(page.frame,NSMakeRect(8,8,width-16,height-top-8)));
        assert(page.layer.masksToBounds && page.layer.cornerRadius==13);
        [root setFrameSize:NSMakeSize(width+21,height+29)];
        assert(NSEqualRects(page.frame,documentRect(root.bounds,top,NO)));
        [root setFrameSize:NSMakeSize(width,height)];
        layoutDocument(page,0);
        assert(NSEqualRects(page.frame,root.bounds) && !page.layer.masksToBounds);
        layoutDocument(page,top);
        assert(image.representations.firstObject.pixelsHigh==NSHeight(page.frame)*2);
        image.size=page.frame.size;
        page.image=image;

        NSView *strip=[[NSView alloc] initWithFrame:NSMakeRect(0,height-top,width,top)];
        [root addSubview:strip];
        for (int i=0;i<3;i++) {
            NSButton *button=[NSWindow standardWindowButton:i forStyleMask:NSWindowStyleMaskTitled |
                NSWindowStyleMaskClosable|NSWindowStyleMaskMiniaturizable|NSWindowStyleMaskResizable];
            [button setFrameOrigin:NSMakePoint(13+i*20,round((top-NSHeight(button.frame))/2))];
            [strip addSubview:button];
        }
        SmToolbar *bar=[[SmToolbar alloc] initWithFrame:NSZeroRect];
        [strip addSubview:bar];
        [bar applyInk:ink accent:accent];
        bar.inset=82;
        bar.folder.hidden=NO;
        NSColor *paper=rgb(dark?"322f2c":"f9f6f0");
        ((SmModeCell *)bar.modes.cell).paper=paper;
        if (getenv("FRAME_SIDEBAR")) { bar.folder.contentTintColor=accent; bar.folder.paper=paper; }
        bar.modes.selectedSegment=mode;
        [bar showName:@(argv[8])];
        [bar place:width];
        assert(!root.window && !bar.window && !NSApp.windows.count);
        CGFloat leftBound=NSMaxX(bar.folder.frame)+24, rightBound=NSMinX(bar.frame)-24;
        assert(NSMinX(bar.filename.frame)>=leftBound && NSMaxX(bar.filename.frame)<=rightBound);
        assert(fabs(NSMidX(bar.filename.frame)-width/2)<=0.5 || fabs(NSMidX(bar.filename.frame)-(leftBound+rightBound)/2)<=0.5);
        root.appearance=[NSAppearance appearanceNamed:dark?NSAppearanceNameDarkAqua:NSAppearanceNameAqua];
        NSBitmapImageRep *rep=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:width*2
            pixelsHigh:height*2 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO
            colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
        rep=[rep bitmapImageRepByRetaggingWithColorSpace:NSColorSpace.sRGBColorSpace];
        rep.size=root.bounds.size;
        [root.appearance performAsCurrentDrawingAppearance:^{
            [NSGraphicsContext saveGraphicsState];
            NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:rep];
            [back setFill];
            NSBezierPath *border=[NSBezierPath bezierPathWithRoundedRect:root.bounds xRadius:15 yRadius:15];
            [border fill];
            [border addClip];
            [root layoutSubtreeIfNeeded];
            [root displayRectIgnoringOpacity:root.bounds inContext:NSGraphicsContext.currentContext];
            [NSGraphicsContext restoreGraphicsState];
        }];
        assert(!NSApp.windows.count);
        assert([[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:@(argv[2]) atomically:YES]);
    }
}
