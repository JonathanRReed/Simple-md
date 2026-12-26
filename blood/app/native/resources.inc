// Only the instrumented reader includes this file. Keep no Metal references.
static void sm_resources(UiMetal *m, id<MTLTexture> target, unsigned ri) {
    static unsigned frames;
    static IOSurfaceID surfaces[256];
    static unsigned count;
    IOSurfaceRef surface = target.iosurface;
    IOSurfaceID key = surface ? IOSurfaceGetID(surface) : 0;
    unsigned j = 0;
    while (j < count && surfaces[j] != key) ++j;
    if (j == count && count < 256) {
        surfaces[count++] = key;
        fprintf(stderr,"surface %u %lu %lu %zu %lu\n",key,target.width,target.height,
            surface ? IOSurfaceGetAllocSize(surface) : 0,target.allocatedSize);
    }
    if (++frames > 6 && frames % 20) return;
    InstanceSlot *s = &m->slots[ri];
    NSUInteger buffers = s->quads.buffer.allocatedSize + s->tris.buffer.allocatedSize
        + s->glyphs.buffer.allocatedSize + s->icons.buffer.allocatedSize + s->clips.buffer.allocatedSize
        + s->strokes.buffer.allocatedSize + s->images.buffer.allocatedSize;
    fprintf(stderr,"resources %u %u %lu %lu %lu %lu %lu %lu %lu\n",frames,count,
        m->device.currentAllocatedSize,m->atlas_tex.allocatedSize,m->color_atlas_tex.allocatedSize,
        m->icon_atlas_tex.allocatedSize,buffers,m->glyph_stage[ri].allocatedSize+m->icon_stage[ri].allocatedSize,
        m->layer.maximumDrawableCount);
}
