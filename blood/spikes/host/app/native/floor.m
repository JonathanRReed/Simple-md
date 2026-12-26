// AppKit window, CoreText line and a Metal clear plus a small blit.
#import "probe.h"
#import <CoreText/CoreText.h>

static CAMetalLayer *layer;
static id<MTLTexture> offscreen;
static id<MTLCommandQueue> queue;
static id<MTLBuffer> pixels;
static CTFontRef font;

static void draw(bool odd) {
    CGColorSpaceRef rgb = CGColorSpaceCreateDeviceRGB();
    CGContextRef ctx = CGBitmapContextCreate(pixels.contents,256,64,8,1024,rgb,
        kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little);
    CGColorSpaceRelease(rgb);
    CGContextSetRGBFillColor(ctx,1,1,1,1);
    CGContextFillRect(ctx, CGRectMake(0,0,256,64));
    NSAttributedString *text = [[NSAttributedString alloc] initWithString:odd ? @"Frame B" : @"Frame A"
        attributes:@{NSFontAttributeName:(__bridge NSFont *)font}];
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)text);
    CGContextSetTextPosition(ctx,0,16);
    CTLineDraw(line,ctx);
    CFRelease(line);
    CGContextRelease(ctx);

    id<CAMetalDrawable> d = [layer nextDrawable];
    id<MTLTexture> target = d ? d.texture : offscreen;
    MTLRenderPassDescriptor *pass = [MTLRenderPassDescriptor renderPassDescriptor];
    pass.colorAttachments[0].texture = target;
    pass.colorAttachments[0].loadAction = MTLLoadActionClear;
    pass.colorAttachments[0].clearColor = MTLClearColorMake(1,1,1,1);
    pass.colorAttachments[0].storeAction = MTLStoreActionStore;
    id<MTLCommandBuffer> cb = [queue commandBuffer];
    [[cb renderCommandEncoderWithDescriptor:pass] endEncoding];
    id<MTLBlitCommandEncoder> blit = [cb blitCommandEncoder];
    [blit copyFromBuffer:pixels sourceOffset:0 sourceBytesPerRow:1024 sourceBytesPerImage:65536
        sourceSize:MTLSizeMake(256,64,1) toTexture:target destinationSlice:0 destinationLevel:0
        destinationOrigin:MTLOriginMake(96,96,0)];
    [blit endEncoding];
    probe_resources(queue.device,target.allocatedSize,0,pixels.allocatedSize,0);
    if (d) { probe_frame(d,odd?'B':'A'); [cb presentDrawable:d]; }
    [cb commit];
    if (!d) [cb waitUntilCompleted];
}

int main(void) {
    @autoreleasepool {
        bool live = probe_mode() != 0;
        NSWindow *win = nil;
        if (live) {
            probe_begin(0);
            [NSApplication sharedApplication];
            [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
            [NSApp finishLaunching];
            probe_end(0);
            probe_begin(1);
            win = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,760,1000)
                styleMask:NSWindowStyleMaskTitled|NSWindowStyleMaskFullSizeContentView|NSWindowStyleMaskResizable
                backing:NSBackingStoreBuffered defer:NO];
            [win center];
            layer = [CAMetalLayer layer];
            win.contentView.layer = layer;
            win.contentView.wantsLayer = YES;
            layer.contentsScale = win.backingScaleFactor;
            layer.drawableSize = CGSizeMake(1520,2000);
            layer.pixelFormat = MTLPixelFormatBGRA8Unorm_sRGB;
            layer.framebufferOnly = NO;
            layer.maximumDrawableCount = getenv("DOUBLE") ? 2 : 3;
            probe_end(1);
        }
        probe_begin(2);
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        queue = [device newCommandQueue];
        probe_end(2);
        if (live) layer.device = device;
        else {
            MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:
                MTLPixelFormatBGRA8Unorm_sRGB width:1520 height:2000 mipmapped:NO];
            desc.usage = MTLTextureUsageRenderTarget;
            offscreen = [device newTextureWithDescriptor:desc];
        }
        pixels = [device newBufferWithLength:65536 options:MTLResourceStorageModeShared];
        probe_begin(4);
        font = CTFontCreateUIFontForLanguage(kCTFontUIFontSystem,38,NULL);
        probe_end(4);
        bool odd = false;
        draw(odd);
        if (live) {
            probe_begin(5);
            [win makeKeyAndOrderFront:nil];
            [NSApp activateIgnoringOtherApps:YES];
            probe_end(5);
        }
        probe_turn();
        while (live) @autoreleasepool {
            NSEvent *e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:NSDate.distantFuture
                inMode:NSDefaultRunLoopMode dequeue:YES];
            if (e.type == NSEventTypeKeyDown && e.keyCode == 115) { odd = !odd; draw(odd); }
            else [NSApp sendEvent:e];
            [NSApp updateWindows];
            probe_turn();
        }
    }
}
