// Independent control. No AppKit, layer, drawable, glyphs or app pipeline.
#import <Metal/Metal.h>
#import <mach/mach.h>
#include <unistd.h>

static void sample(const char *what, id<MTLDevice> device) {
    task_vm_info_data_t info = {0};
    mach_msg_type_number_t n = TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, (task_info_t)&info, &n)) abort();
    printf("%s %.3f %.3f %.3f\n",what,info.phys_footprint/1048576.,
        info.ledger_tag_graphics_footprint/1048576.,device.currentAllocatedSize/1048576.);
}

int main(void) {
    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        sample("device",device);
        id<MTLCommandQueue> q = [device newCommandQueue];
        sample("queue",device);
        for (int pass=0; pass<2; ++pass) {
            MTLTextureDescriptor *desc = [MTLTextureDescriptor
                texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm_sRGB
                width:pass ? 1800 : 1 height:pass ? 1640 : 1 mipmapped:NO];
            desc.storageMode = MTLStorageModePrivate;
            desc.usage = MTLTextureUsageRenderTarget;
            id<MTLTexture> target = [device newTextureWithDescriptor:desc];
            sample("texture",device);
            MTLRenderPassDescriptor *p = [MTLRenderPassDescriptor new];
            p.colorAttachments[0].texture = target;
            p.colorAttachments[0].loadAction = MTLLoadActionClear;
            p.colorAttachments[0].storeAction = MTLStoreActionStore;
            id<MTLCommandBuffer> b = [q commandBuffer];
            id<MTLRenderCommandEncoder> e = [b renderCommandEncoderWithDescriptor:p];
            [e endEncoding];
            sample("encoded",device);
            [b commit];
            [b waitUntilCompleted];
            if (b.status != MTLCommandBufferStatusCompleted) return 1;
            sample("finished",device);
            if (!pass) {
                id<MTLBuffer> src = [device newBufferWithLength:256 options:MTLResourceStorageModeShared];
                id<MTLCommandBuffer> upload = [q commandBuffer];
                id<MTLBlitCommandEncoder> copy = [upload blitCommandEncoder];
                [copy copyFromBuffer:src sourceOffset:0 sourceBytesPerRow:256 sourceBytesPerImage:256
                    sourceSize:MTLSizeMake(1,1,1) toTexture:target destinationSlice:0 destinationLevel:0
                    destinationOrigin:MTLOriginMake(0,0,0)];
                [copy endEncoding];
                [upload commit];
                [upload waitUntilCompleted];
                if (upload.status != MTLCommandBufferStatusCompleted) return 1;
                sample("upload",device);
            }
        }
        usleep(2200000);
        sample("idle",device);
    }
}
