#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>

void probe_begin(int phase);
void probe_end(int phase);
int probe_mode(void);
void probe_turn(void);
void probe_frame(id<CAMetalDrawable> drawable, int letter);
void probe_resources(id<MTLDevice> dev, size_t target, size_t atlas, size_t buffers, size_t host);
