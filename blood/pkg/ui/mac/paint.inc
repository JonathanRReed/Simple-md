// Each visible window owns its surfaces. A hidden window lends its last
// image to the next one, which compares commands before using any pixels.
typedef struct { IOSurfaceRef surface; Painted frame; int start; } PageBuffer;
static void discard_buffer(PageBuffer *b) {
    if (b->surface) CFRelease(b->surface);
    free(b->frame.items);
    *b=(PageBuffer){0};
}

static char buffer_key;
static PageBuffer spare[2];
static dispatch_source_t expire_spares;

static void drop_spares(void) {
    for (int i=0;i<2;i++) discard_buffer(spare+i);
    if (expire_spares) dispatch_source_cancel(expire_spares);
    expire_spares=nil;
}

@interface UiPageBuffers : NSObject {
@public
    PageBuffer slots[3];
    PageBuffer *shown;
    CALayer *upper,*lower;
}
@end
@implementation UiPageBuffers
- (void)dealloc {
    for (int i=0;i<3;i++) discard_buffer(slots+i);
}
@end

void ui_cpu_suspend(void *layer) {
    CALayer *page=(__bridge CALayer *)layer;
    UiPageBuffers *pool=objc_getAssociatedObject(page,&buffer_key);
    if (!pool || !pool->shown) return;
    [CATransaction begin];
    [CATransaction setDisableActions:YES];
    pool->upper.contents=pool->lower.contents=page.contents=nil;
    [CATransaction commit];
    // Both tabs may suspend before either one resumes. Bound the cache
    // independently of tab count and avoid pinning giant display buffers.
    if (IOSurfaceGetAllocSize(pool->shown->surface)<=12*1024*1024) {
        if (!expire_spares) {
            expire_spares=dispatch_source_create(DISPATCH_SOURCE_TYPE_TIMER,0,0,dispatch_get_main_queue());
            dispatch_source_set_event_handler(expire_spares,^{ drop_spares(); });
            dispatch_activate(expire_spares);
        }
        dispatch_source_set_timer(expire_spares,dispatch_time(DISPATCH_TIME_NOW,NSEC_PER_SEC),
                                  DISPATCH_TIME_FOREVER,NSEC_PER_MSEC*50);
        discard_buffer(spare+1);
        spare[1]=spare[0];
        spare[0]=*pool->shown;
        *pool->shown=(PageBuffer){0};
    }
    pool->shown=NULL;
    for (int i=0;i<3;i++) discard_buffer(pool->slots+i);
}

static ClipRect bounds[MAX_CLIPS];
static InstanceBuffer letters;
static PaintItem *list;
static unsigned count,capacity;
static int pw,ph;
static Painted offscreen;
static uint8_t *pixels;
static int offscreen_start;

// Keep the same row order as a window while scrolling. Only the reader
// of a finished picture needs row zero at the beginning of its copy.
static void read_page(uint8_t *dst,size_t size) {
    size_t skip=(size_t)offscreen_start*offscreen.w*4;
    memcpy(dst,pixels+skip,size-skip);
    if (skip) memcpy(dst+size-skip,pixels,skip);
}

static void close_paint(void) {
    drop_spares();
    free(masks); masks=NULL; next_photo=PHOTOS;
    memset(photos,0,sizeof(photos));
    free(list); list=NULL; capacity=0;
    free(letters.items); letters=(InstanceBuffer){0};
    free(offscreen.items); offscreen=(Painted){0};
    free(pixels); pixels=NULL;
    plain=nil;
}

static IOSurfaceRef page_storage(size_t stride) {
    return IOSurfaceCreate((__bridge CFDictionaryRef)@{
        (id)kIOSurfaceWidth:@(pw),(id)kIOSurfaceHeight:@(ph),(id)kIOSurfaceBytesPerRow:@(stride),
        (id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfacePixelFormat:@((uint32_t)'BGRA')});
}

static IOSurfaceRef new_surface(size_t stride) {
    // Pictures and paint both end in sRGB. Give the compositor the same
    // source profile as the Metal layer when moving to a wide-gamut screen.
    static id profile;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        CGColorSpaceRef space=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        if (space) {
            profile=CFBridgingRelease(CGColorSpaceCopyPropertyList(space));
            CGColorSpaceRelease(space);
        }
    });
    if (!profile) return NULL;
    IOSurfaceRef surface=page_storage(stride);
    if (surface) IOSurfaceSetValue(surface,kIOSurfaceColorSpace,(__bridge CFTypeRef)profile);
    return surface;
}

static PageBuffer *acquire_buffer(UiPageBuffers *pool,size_t stride) {
    PageBuffer *retire=NULL;
    for (int i=0;i<3;i++) {
        PageBuffer *b=pool->slots+i;
        if (b==pool->shown) continue;
        if (b->surface && (b->frame.w!=pw || b->frame.h!=ph)) {
            CFRelease(b->surface); b->surface=NULL;
            b->frame.w=0;
        }
        if (!b->surface) b->surface=new_surface(stride);
        if (!b->surface) continue;
        if (IOSurfaceIsInUse(b->surface)) { retire=b; continue; }
        if (!IOSurfaceLock(b->surface,0,NULL)) return b;
    }
    // Core Animation can retain several frames across a display stall.
    // Give up our reference, never write through the compositor's reference.
    // A fresh surface has no history, so it gets a full frame.
    if (!retire) return NULL;
    CFRelease(retire->surface);
    retire->surface=new_surface(stride);
    retire->frame.w=0;
    if (!retire->surface || IOSurfaceLock(retire->surface,0,NULL)) return NULL;
    return retire;
}

static bool same_frame(Painted a,Painted b) {
    return a.w==b.w && a.h==b.h && a.generation==b.generation && a.count==b.count &&
        (!a.count || !memcmp(a.items,b.items,a.count*sizeof(PaintItem)));
}

// The first opaque page quad already replaces every visible byte.
static bool fills_page(Painted frame) {
    if (!frame.count) return false;
    PaintItem q=frame.items[0];
    return !q.kind && !q.edge && !q.radius && !q.tr && !q.bl && !q.br && q.a==1 &&
        q.left<=0 && q.top<=0 && q.right>=frame.w && q.bottom>=frame.h &&
        q.x<=0 && q.y<=0 && q.x+q.w>=frame.w && q.y+q.h>=frame.h;
}

static void repaint(uint8_t *dst,size_t stride,Painted *old,Painted next,int *start) {
    size_t size=next.h*stride;
    Damage d=changes(*old,next);
    size_t area=0;
    for (int k=0;k<d.n;k++) {
        PaintRect r=d.rect[k];
        area+=(size_t)(r.r-r.l)*(r.b-r.t);
    }
    if (area*2>(size_t)next.w*next.h) {
        d=(Damage){.n=1,.rect={{0,0,next.w,next.h}}};
        area=(size_t)next.w*next.h;
    }
    // Without a row origin, the caller needs a contiguous frame.
    int origin=0;
    if (start) {
        if (area!=(size_t)next.w*next.h) origin=(*start-d.dy+next.h)%next.h;
        *start=origin;
    } else if (d.dy) memmove(dst+MAX(0,d.dy)*stride,dst+MAX(0,-d.dy)*stride,(next.h-abs(d.dy))*stride);
    if (start && area==(size_t)next.w*next.h && fills_page(next)) {
        sm_paint(dst,size,stride,next.w,0,next.items,next.count,masks,next_photo,area);
        goto complete;
    }
    // Clip the list once. Split the draw only where the rows wrap.
    unsigned n=0;
    PaintItem *work=NULL;
    size_t cap=0;
    // An opaque background also covers every clipped span on a partial draw.
    if (!fills_page(next)) for (int k=0;k<d.n;k++) {
        PaintRect r=d.rect[k];
        for (int y=r.t;y<r.b;y++) memset(dst+((y+origin)%next.h)*stride+r.l*4,0,(r.r-r.l)*4);
    }
    for (unsigned i=0;i<next.count;i++) {
        PaintRect box=extent(next.items+i);
        for (int k=0;k<d.n;k++) {
            PaintRect r=d.rect[k];
            // rectangles() emits top to bottom. Merging only extends the bottom.
            if (r.t>=box.b) break;
            if (r.b<=box.t || empty_rect(intersection(box,r))) continue;
            PaintItem q=next.items[i];
            q.left=MAX(q.left,r.l); q.right=MIN(q.right,r.r);
            q.top=MAX(q.top,r.t); q.bottom=MIN(q.bottom,r.b);
            if (n==cap) {
                cap=cap ? cap*2 : 128;
                PaintItem *more=realloc(work,cap*sizeof(*work));
                if (!more) {
                    // The original list needs no scratch space for a full redraw.
                    free(work);
                    work=NULL;
                    origin=0;
                    if (start) *start=0;
                    area=(size_t)next.w*next.h;
                    memset(dst,0,next.h*stride);
                    sm_paint(dst,next.h*stride,stride,next.w,0,next.items,next.count,masks,next_photo,area);
                    goto complete;
                }
                work=more;
            }
            work[n++]=q;
        }
    }
    if (n) {
        size_t split=next.h-origin;
        sm_paint(dst+origin*stride,split*stride,stride,next.w,0,work,n,masks,next_photo,area);
        if (origin) sm_paint(dst,origin*stride,stride,next.w,split,work,n,masks,next_photo,area);
    }
    free(work);
complete:
    if (getenv("SMD_CHECK_PAINT")) {
        uint8_t *ref=calloc(1,size);
        if (!ref) {
            fprintf(stderr,"paint check skipped: no comparison buffer\n");
            goto remember;
        }
        sm_paint(ref,size,stride,next.w,0,next.items,next.count,masks,next_photo,area);
        for (int y=0;y<next.h;y++) if (memcmp(ref+y*stride,dst+((y+origin)%next.h)*stride,next.w*4)) {
            fprintf(stderr,"paint mismatch row %d dy %d area %zu\n",y,d.dy,area);
            for (int x=0;x<next.w;x++) if(memcmp(ref+y*stride+x*4,dst+((y+origin)%next.h)*stride+x*4,4)) {
                fprintf(stderr,"x %d ref %x dst %x\n",x,*(unsigned*)(ref+y*stride+x*4),*(unsigned*)(dst+((y+origin)%next.h)*stride+x*4)); break;
            }
            abort();
        }
        free(ref);
    }
remember:
    PaintItem *saved=realloc(old->items,next.count*sizeof(*saved));
    if (next.count && !saved) {
        free(old->items);
        // Keep the extent for readback. A zero generation forces a full draw.
        *old=(Painted){.w=next.w,.h=next.h};
        return;
    }
    if (next.count) memcpy(saved,next.items,next.count*sizeof(*saved));
    *old=next;
    old->items=saved;
}

static bool present_page(bool capture,float scale) {
    Painted next={list,count,paint_generation,pw,ph};
    if (!plain || capture) {
        if (!same_frame(offscreen,next)) {
            uint8_t *more=realloc(pixels,(size_t)pw*ph*4);
            if (!more) return false;
            pixels=more;
            repaint(pixels,pw*4,&offscreen,next,&offscreen_start);
        }
        return true;
    }
    UiPageBuffers *pool=objc_getAssociatedObject(plain,&buffer_key);
    if (!pool) {
        pool=[UiPageBuffers new];
        if (!pool) return false;
        objc_setAssociatedObject(plain,&buffer_key,pool,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
    bool wrap=true;
    if (pool->shown && same_frame(pool->shown->frame,next) &&
        (wrap ? pool->upper.contents : plain.contents)==(__bridge id)pool->shown->surface && plain.contentsScale==scale) return true;
    size_t stride=(4*pw+63)&~63ul;
    PageBuffer *b=NULL;
    if (!pool->shown) {
        // An exact match needs no writes, even while CA reads it. Otherwise
        // prefer the oldest available buffer. acquire_buffer checks the lock.
        PageBuffer *reuse=NULL;
        for (int i=0;i<2;i++) {
            if (!spare[i].surface) continue;
            if (same_frame(spare[i].frame,next)) {
                reuse=spare+i;
                b=pool->slots;
                break;
            }
            if (!IOSurfaceIsInUse(spare[i].surface)) reuse=spare+i;
        }
        if (reuse) {
            discard_buffer(pool->slots);
            pool->slots[0]=*reuse;
            *reuse=(PageBuffer){0};
        }
    }
    if (!b) {
        b=acquire_buffer(pool,stride);
        if (!b) return false;
        repaint(IOSurfaceGetBaseAddress(b->surface),stride,&b->frame,next,wrap?&b->start:NULL);
        IOSurfaceUnlock(b->surface,0,NULL);
    }
    pool->shown=b;
    [CATransaction begin];
    [CATransaction setDisableActions:YES];
    plain.contentsScale=scale;
    if (wrap) {
        if (!pool->upper) {
            plain.masksToBounds=YES;
            pool->upper=[CALayer layer]; pool->lower=[CALayer layer];
            [plain addSublayer:pool->upper]; [plain addSublayer:pool->lower];
        }
        // Both layers refer to the same surface. Crop at the parent bounds.
        CGFloat w=pw/scale,h=ph/scale,offset=b->start/scale;
        bool flipped=plain.geometryFlipped;
        pool->upper.frame=CGRectMake(0,flipped ? -offset : offset,w,h);
        pool->lower.frame=CGRectMake(0,flipped ? h-offset : offset-h,w,h);
        pool->upper.contentsScale=pool->lower.contentsScale=scale;
        pool->upper.contents=(__bridge id)b->surface;
        pool->lower.contents=offset ? (__bridge id)b->surface : nil;
    } else plain.contents=(__bridge id)b->surface;
    [CATransaction commit];
    [CATransaction flush];
    return true;
}

static PaintItem *append_item(unsigned kind, blood_f32x4 box, blood_f32x4 clip, blood_f16x4 ink, float z) {
    if (count==capacity) {
        unsigned cap=capacity ? 2*capacity : 1024;
        if (cap<=capacity) return NULL;
        PaintItem *more=realloc(list,cap*sizeof(*list));
        if (!more) return NULL;
        capacity=cap;
        list=more;
    }
    PaintItem *q = list+count++;
    *q = (PaintItem){.kind=kind,.x=box[0]*z,.y=box[1]*z,.w=box[2]*z,.h=box[3]*z,
        .left=clip[0]*z,.top=clip[1]*z,.right=(clip[0]+clip[2])*z,.bottom=(clip[1]+clip[3])*z,
        .r=ink[0],.g=ink[1],.b=ink[2],.a=ink[3],.sx=1,.sy=1};
    if (!clip[2] && !clip[3]) { q->right=pw; q->bottom=ph; }
    return q;
}

static bool add_letter(GlyphInst g, unsigned texture, float z, unsigned cn) {
    bool color=texture&GLYPH_COLOR_BIT;
    unsigned slot = g.clip_ix&65535;
    blood_f32x4 clip = slot<cn ? bounds[slot].rect*z : (blood_f32x4){0};
    PaintItem *q = append_item(color?2:1,(blood_f32x4){g.pos[0],g.pos[1],g.size[0],g.size[1]},clip,g.color,1);
    if (!q) return false;
    unsigned side = color ? COLOR_ATLAS_MAX_SIZE : ATLAS_MAX_SIZE;
    q->pitch = color ? 4*side : side;
    q->offset = (color ? ATLAS_MAX_SIZE*ATLAS_MAX_SIZE : 0) + (unsigned)(g.uv_pos[1]*side)*q->pitch
        + (unsigned)(g.uv_pos[0]*side)*(color ? 4 : 1);
    q->polarity = g.clip_ix>>30;
    unsigned index=texture & ~GLYPH_COLOR_BIT;
    if (index && index<=LARGE_GLYPH_CAP) {
        q->pitch=q->w*(color?4:1);
        q->offset=large_start[index-1];
    } else if (index==GLYPH_FALLBACK) {
        q->kind=0; q->edge=1; q->ea=q->a; q->a=0;
        q->eb=q->b; q->eg=q->g; q->er=q->r;
        q->b=q->g=q->r=0;
    }
    return true;
}

static uint64_t draw_page(UiMetal *m, bool capture, const QuadInst *quads, unsigned qn,
    const TextRun *runs, unsigned rn, const uint8_t *text, uint64_t len,
    const IconRun *icons, unsigned ni, const ImageInst *images, unsigned np,
    const StrokeInst *lines, unsigned sn, const ClipRect *clips, unsigned cn) {
    uint64_t start=now_ns(m);
    float z=m->scale;
    pw=roundf(m->width_pt*z); ph=roundf(m->height_pt*z);
    if (pw<=0 || ph<=0 || pw>16384 || ph>16384 || cn>MAX_CLIPS) return 0;
    if (++m->glyph_frame_seq == 0) m->glyph_frame_seq = 1;
    if (atomic_exchange(&m->atlas_reset_bits,0) || m->atlas_overflowed) {
        m->atlas_overflowed=false;
        memset(m->glyph_map,0,sizeof(m->glyph_map));
        atlas_packer_reset(&m->glyph_pack,1);
        atlas_packer_reset(&m->color_pack,1);
        m->glyph_map_has_entries=false;
        m->large_glyph_count=m->large_glyph_bytes=0;
        clear_font_ids(m);
        txb_frame_cache_clear(m);
        atomic_store(&m->icon_atlas_full,true);
        paint_generation++;
    }
    if (atomic_exchange(&m->icon_atlas_full,false)) {
        reset_icon_atlas_idle(m);
        paint_generation++;
    }
    if (cn) memcpy(bounds,clips,cn*sizeof(*clips));
    if (!letters.items) {
        letters.capacity=32768;
        letters.items=calloc(letters.capacity,sizeof(GlyphInst)+sizeof(uint16_t));
    }
    if (!letters.items) return 0;
    count=0;
    unsigned used=cn;
    m->clip_dedup_gen++;
    for (unsigned over=0;over<2;over++) {
        for (unsigned i=0;i<qn;i++) {
            QuadInst q=quads[i];
            if (!!(q.flags&4)!=over) continue;
            PaintItem *it=append_item(0,q.rect,q.clip,q.fill,z);
            if (!it) return 0;
            it->radius=q.radii[0]*z; it->tr=q.radii[1]*z;
            it->br=q.radii[2]*z; it->bl=q.radii[3]*z;
            it->edge=q.border[0]*z;
            it->eb=q.second_ink[2]; it->eg=q.second_ink[1];
            it->er=q.second_ink[0]; it->ea=q.second_ink[3];
        }
        for (unsigned i=0;i<sn;i++) {
            StrokeInst s=lines[i];
            if (!!(s.meta[2]&4)!=over) continue;
            blood_f32x4 clip=s.meta[0]<cn ? bounds[s.meta[0]].rect : (blood_f32x4){0};
            PaintItem *it=append_item(3,s.ctrl,clip,s.ink,z);
            if (!it) return 0;
            it->cx=it->w; it->cy=it->h; it->ex=s.end_w[0]*z; it->ey=s.end_w[1]*z;
            it->radius=s.end_w[2]*z;
        }
        for (unsigned i=0;i<np;i++) {
            ImageInst im=images[i];
            if (!!(im.flags&4)!=over || !im.image || im.image>MAX_IMAGES) continue;
            typeof(photos[0]) imdata=photos[im.image-1];
            if (!imdata.w) continue;
            PaintItem *it=append_item(2,im.rect,im.clip,im.tint,z);
            if (!it) return 0;
            it->pitch=4*imdata.w; it->offset=imdata.start;
            it->sx=imdata.w/it->w; it->sy=imdata.h/it->h;
            it->cx=imdata.w; it->cy=imdata.h;
            if ((im.flags&32) && (im.flags>>16)<cn) {
                ClipRect cr=bounds[im.flags>>16];
                it->radius=cr.radii[0]*z; it->tr=cr.radii[1]*z;
                it->br=cr.radii[2]*z; it->bl=cr.radii[3]*z;
                it->left=cr.rect[0]*z; it->top=cr.rect[1]*z;
                it->right=it->left+cr.rect[2]*z; it->bottom=it->top+cr.rect[3]*z;
            }
        }
        unsigned n=0, side=1024;
        while (ni>letters.capacity) if (!grow_glyphs(m,&letters)) return 0;
        m->icon_atlas_size=side;
        shape_icons_to_insts(m,icons,ni,text,len,over,-1,letters.items,&n,bounds,&used,cn,&side);
        for (unsigned i=0;i<n;i++) {
            GlyphInst g=((GlyphInst *)letters.items)[i];
            if (!add_letter(g,false,z,used)) return 0;
            PaintItem *q=list+count-1;
            q->pitch=side; q->offset=SYMBOLS+(unsigned)(g.uv_pos[1]*side)*side+(unsigned)(g.uv_pos[0]*side);
            q->sx=g.uv_size[0]*side/q->w; q->sy=g.uv_size[1]*side/q->h;
            if (q->sx!=1 || q->sy!=1) { q->cx=g.uv_size[0]*side; q->cy=g.uv_size[1]*side; }
            q->polarity=4;
        }
        n=0;
        if (!shape_runs_to_glyphs(m,runs,rn,text,len,over,-1,&letters,&n,bounds,&used,cn)) return 0;
        for (unsigned i=0;i<n;i++)
            if (!add_letter(((GlyphInst *)letters.items)[i],glyph_textures(&letters)[i],z,used)) return 0;
    }
    if (!present_page(capture,z)) return 0;
    return (now_ns(m)-start)/1000+1;
}
