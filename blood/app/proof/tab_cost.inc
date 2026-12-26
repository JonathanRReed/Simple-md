// Test only. Reading drawableSize does not create a new drawable.
#import <QuartzCore/CAMetalLayer.h>
#import <Metal/Metal.h>

static void tab_cost(void) {
    @autoreleasepool {
        NSUInteger windows = 0, layers = 0, tiny = 0, pixels = 0, allocated = 0;
        for (NSWindow *w in NSApp.windows) {
            if (!host_of(w)) continue;
            windows++;
            for (NSView *v in w.contentView.subviews) {
                if (![v.layer isKindOfClass:CAMetalLayer.class]) continue;
                CAMetalLayer *layer = (CAMetalLayer *)v.layer;
                CGSize size = layer.drawableSize;
                layers++;
                if (size.width <= 1 && size.height <= 1) tiny++;
                pixels += (NSUInteger)(size.width * size.height);
                allocated = MAX(allocated,layer.device.currentAllocatedSize);
            }
        }
        fprintf(stderr,"owners windows %lu layers %lu tiny %lu pixels %lu device %lu\n",
            windows,layers,tiny,pixels,allocated);
    }
}
