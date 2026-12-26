// Isolate driver allocations without a Blood runtime, window or text.
#import <Metal/Metal.h>
#import <mach/mach.h>

static void mark(const char *stage) {
    task_vm_info_data_t m = {};
    mach_msg_type_number_t n = TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, (task_info_t)&m, &n)) exit(3);
    printf("cost %s %llu %llu\n", stage, m.phys_footprint, m.resident_size);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        mark("start");
        id<MTLDevice> dev = MTLCreateSystemDefaultDevice();
        mark("device");
        id<MTLCommandQueue> q = argc == 1 ? [dev newCommandQueue] :
            [dev newCommandQueueWithMaxCommandBufferCount:atoi(argv[1])];
        mark("queue");
        MTLTextureDescriptor *td = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:
            MTLPixelFormatBGRA8Unorm_sRGB width:1520 height:2000 mipmapped:NO];
        td.usage = MTLTextureUsageRenderTarget;
        td.storageMode = MTLStorageModePrivate;
        MTLRenderPassDescriptor *p = [MTLRenderPassDescriptor renderPassDescriptor];
        p.colorAttachments[0].texture = [dev newTextureWithDescriptor:td];
        p.colorAttachments[0].loadAction = MTLLoadActionClear;
        p.colorAttachments[0].storeAction = MTLStoreActionStore;
        mark("texture");
        id<MTLCommandBuffer> cb = [q commandBuffer];
        if (argc > 2) {
            id<MTLBuffer> pixels = [dev newBufferWithLength:1520*2000*4 options:MTLResourceStorageModeShared];
            id<MTLBlitCommandEncoder> blit = [cb blitCommandEncoder];
            [blit copyFromBuffer:pixels sourceOffset:0 sourceBytesPerRow:6080 sourceBytesPerImage:12160000
                sourceSize:MTLSizeMake(1520,2000,1) toTexture:p.colorAttachments[0].texture
                destinationSlice:0 destinationLevel:0 destinationOrigin:MTLOriginMake(0,0,0)];
            [blit endEncoding];
        } else {
            [[cb renderCommandEncoderWithDescriptor:p] endEncoding];
        }
        mark("encoded");
        [cb commit];
        [cb waitUntilCompleted];
        mark("completed");
        return cb.status != MTLCommandBufferStatusCompleted;
    }
}
