// Single-window experiment only. Included by the instrumented renderer.
// Reuse the existing CoreText run shaper and glyph cache without a Metal device.
#import <IOSurface/IOSurface.h>
typedef struct {
    uint32_t kind, offset, pitch, polarity;
    float x,y,w,h,left,top,right,bottom,b,g,r,a,radius,cx,cy,ex,ey,sx,sy,tr,br,bl,edge,eb,eg,er,ea;
} PaintItem;
_Static_assert(sizeof(PaintItem)==124,"paint.Item");
extern void sm_paint(void *,size_t,uint64_t,uint64_t,uint64_t,const PaintItem *,size_t,const void *,size_t);
enum { SYMBOLS=ATLAS_SIZE*ATLAS_SIZE + 4*COLOR_ATLAS_SIZE*COLOR_ATLAS_SIZE, PHOTOS=SYMBOLS+1024*1024 };
static uint8_t masks[PHOTOS+32*1024*1024];
static struct { unsigned start,w,h; } photos[MAX_IMAGES];
static unsigned next_photo=PHOTOS;

static unsigned upload_photo(unsigned id,const uint8_t *rgba,size_t len,unsigned w,unsigned h) {
    size_t n=(size_t)w*h*4;
    if (!rgba || !w || !h || w>16384 || h>16384 || len<n || n>sizeof(masks)-next_photo) return 0;
    if (!id) { for (id=1;id<=MAX_IMAGES && photos[id-1].w;id++) {} }
    if (id>MAX_IMAGES) return 0;
    photos[id-1]=(typeof(photos[0])){next_photo,w,h};
    for (size_t i=0;i<n;i+=4) {
        uint8_t *d=masks+next_photo+i;
        d[0]=rgba[i+2]; d[1]=rgba[i+1]; d[2]=rgba[i]; d[3]=rgba[i+3];
    }
    next_photo+=n;
    return id;
}

static bool symbol_mask(unsigned w,unsigned h,const uint8_t *src,uint16_t *x,uint16_t *y) {
    static unsigned col,row,height;
    if (col+w>1024) { row+=height; col=height=0; }
    if (row+h>1024) return false;
    *x=col; *y=row;
    for (unsigned j=0;j<h;j++)
        for (unsigned i=0;i<w;i++) masks[SYMBOLS+(row+j)*1024+col+i]=src[4*(j*w+i)+3];
    col+=w;
    height=MAX(height,h);
    return true;
}
static uint8_t *pixels;
static size_t stride, pw, ph;
static IOSurfaceRef buffers[3];
static CALayer *plain;
static ClipRect bounds[MAX_CLIPS];
static InstanceBuffer letters;
static PaintItem *list;
static unsigned count, capacity;

static void mask_rows(bool color, unsigned x, unsigned y, const uint8_t *src,
                      size_t pitch, size_t n, size_t rows) {
    size_t step = color ? COLOR_ATLAS_SIZE*4 : ATLAS_SIZE;
    size_t start = color ? ATLAS_SIZE*ATLAS_SIZE+4*x : x;
    for (unsigned i=0;i<rows;i++) memcpy(masks+start+(y+i)*step,src+i*pitch,n);
}

static PaintItem *append_item(unsigned kind, blood_f32x4 box, blood_f32x4 clip, blood_f16x4 ink, float z) {
    if (count==capacity) {
        capacity = capacity ? 2*capacity : 1024;
        list = realloc(list,capacity*sizeof(*list));
        if (!list) abort();
    }
    PaintItem *q = list+count++;
    *q = (PaintItem){.kind=kind,.x=box[0]*z,.y=box[1]*z,.w=box[2]*z,.h=box[3]*z,
        .left=clip[0]*z,.top=clip[1]*z,.right=(clip[0]+clip[2])*z,.bottom=(clip[1]+clip[3])*z,
        .r=ink[0],.g=ink[1],.b=ink[2],.a=ink[3],.sx=1,.sy=1};
    if (!clip[2] && !clip[3]) { q->right=pw; q->bottom=ph; }
    return q;
}

static void add_letter(GlyphInst g, bool color, float z, unsigned cn) {
    unsigned slot = g.clip_ix&65535;
    blood_f32x4 clip = slot<cn ? bounds[slot].rect*z : (blood_f32x4){0};
    PaintItem *q = append_item(color?2:1,(blood_f32x4){g.pos[0],g.pos[1],g.size[0],g.size[1]},clip,g.color,1);
    unsigned side = color ? COLOR_ATLAS_SIZE : ATLAS_SIZE;
    q->pitch = color ? 4*side : side;
    q->offset = (color ? ATLAS_SIZE*ATLAS_SIZE : 0) + (unsigned)(g.uv_pos[1]*side)*q->pitch
        + (unsigned)(g.uv_pos[0]*side)*(color ? 4 : 1);
    q->polarity = g.clip_ix>>30;
}

static IOSurfaceRef acquire_buffer(size_t w, size_t h) {
    if (pw!=w || ph!=h) {
        for (int i=0;i<3;i++) {
            if (buffers[i]) CFRelease(buffers[i]);
            buffers[i]=NULL;
        }
        pw=w; ph=h; stride=(4*w+63)&~63ul;
    }
    for (int i=0;i<3;i++) {
        if (!buffers[i]) buffers[i]=IOSurfaceCreate((__bridge CFDictionaryRef)@{
            (id)kIOSurfaceWidth:@(w),(id)kIOSurfaceHeight:@(h),(id)kIOSurfaceBytesPerRow:@(stride),
            (id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfacePixelFormat:@('BGRA')});
        IOSurfaceRef b = buffers[i];
        if (!b || plain.contents==(__bridge id)b || IOSurfaceIsInUse(b)) continue;
        if (IOSurfaceLock(b,0,NULL)==0) return b;
    }
    return NULL;
}

static void rows(size_t y, size_t n) {
    sm_paint(pixels+y*stride,n*stride,stride,pw,y,list,count,masks,sizeof(masks));
}

static void timed_rows(UiMetal *m) {
    // Input and output are raw CPU frames in the private proof directory.
    size_t size=stride*ph;
    rows(0,ph);
    uint8_t *expected=malloc(size);
    memcpy(expected,pixels,size);
    const char *before=getenv("SMD_BEFORE");
    uint8_t *old=malloc(size);
    if (before) {
        FILE *f=fopen(before,"rb");
        if (!f || fread(old,1,size,f)!=size) abort();
        fclose(f);
    }
    size_t first=0,end=ph;
    bool scroll=getenv("SMD_SCROLL")!=NULL;
    if (scroll) { end=ph-64; first=end-84; }
    else if (before) {
        while (first<end && !memcmp(old+first*stride,expected+first*stride,stride)) first++;
        while (end>first && !memcmp(old+(end-1)*stride,expected+(end-1)*stride,stride)) end--;
        if (end==first) abort();
    }
    // The scrollbar moves independently. Restrict the second pass to its gutter.
    PaintItem *gutter=malloc(count*sizeof(*gutter));
    unsigned n=0;
    for (unsigned i=0;i<count;i++) {
        PaintItem q=list[i];
        if (q.x+q.w<=pw-24) continue;
        q.left=MAX(q.left,(float)pw-24);
        gutter[n++]=q;
    }
    for (unsigned i=0;i<21;i++) {
        if (before) memcpy(pixels,old,size);
        uint64_t a=now_ns(m);
        if (scroll) memmove(pixels,pixels+84*stride,stride*first);
        rows(first,end-first);
        if (scroll) sm_paint(pixels,first*stride,stride,pw,0,gutter,n,masks,sizeof(masks));
        uint64_t b=now_ns(m);
        fprintf(stderr,"paint %llu %zu %zu\n",b-a,first,end);
        if (memcmp(pixels,expected,size)) {
            for (size_t y=0;y<ph;y++) if (memcmp(pixels+y*stride,expected+y*stride,stride))
                fprintf(stderr,"mismatch %zu\n",y);
            abort();
        }
    }
    free(gutter); free(old); free(expected);
}

static uint64_t draw_page(UiMetal *m, const QuadInst *quads, unsigned qn,
    const TextRun *runs, unsigned rn, const uint8_t *text, uint64_t len,
    const IconRun *icons, unsigned ni, const ImageInst *images, unsigned np,
    const StrokeInst *lines, unsigned sn, const ClipRect *clips, unsigned cn) {
    uint64_t start=now_ns(m);
    float z=m->scale;
    size_t w=roundf(m->width_pt*z),h=roundf(m->height_pt*z);
    IOSurfaceRef surface=NULL;
    if (plain) {
        surface=acquire_buffer(w,h);
        if (!surface) { fprintf(stderr,"dropped\n"); return 0; }
        pixels=IOSurfaceGetBaseAddress(surface);
    } else {
        pw=w; ph=h; stride=w*4;
        pixels=realloc(pixels,h*stride);
    }
    if (!pixels || cn>MAX_CLIPS) abort();
    if (cn) memcpy(bounds,clips,cn*sizeof(*clips));
    if (!letters.items) {
        letters.capacity=32768;
        letters.items=calloc(letters.capacity,sizeof(GlyphInst)+sizeof(uint16_t));
    }
    count=0;
    unsigned used=cn;
    m->clip_dedup_gen++;
    for (unsigned over=0;over<2;over++) {
        for (unsigned i=0;i<qn;i++) {
            QuadInst q=quads[i];
            if (!!(q.flags&4)!=over) continue;
            PaintItem *it=append_item(0,q.rect,q.clip,q.fill,z);
            it->radius=q.radii[0]*z; it->tr=q.radii[1]*z;
            it->br=q.radii[2]*z; it->bl=q.radii[3]*z;
            it->edge=q.border[0]*z;
            it->eb=q.second_ink[2]; it->eg=q.second_ink[1];
            it->er=q.second_ink[0]; it->ea=q.second_ink[3];
        }
        for (unsigned i=0;i<sn;i++) {
            StrokeInst s=lines[i];
            if (!!(s.meta[1]&4)!=over) continue;
            blood_f32x4 clip=s.meta[0]<cn ? bounds[s.meta[0]].rect : (blood_f32x4){0};
            PaintItem *it=append_item(3,s.ctrl,clip,s.ink,z);
            it->cx=it->w; it->cy=it->h; it->ex=s.end_w[0]*z; it->ey=s.end_w[1]*z;
            it->radius=s.end_w[2]*z;
        }
        for (unsigned i=0;i<np;i++) {
            ImageInst im=images[i];
            if (!!(im.flags&4)!=over || !im.image || im.image>MAX_IMAGES) continue;
            typeof(photos[0]) imdata=photos[im.image-1];
            if (!imdata.w) continue;
            PaintItem *it=append_item(2,im.rect,im.clip,im.tint,z);
            it->pitch=4*imdata.w; it->offset=imdata.start;
            it->sx=imdata.w/it->w; it->sy=imdata.h/it->h;
            it->radius=5*z;
        }
        unsigned n=0, side=1024;
        if (ni>letters.capacity) abort();
        m->icon_atlas_size=side;
        shape_icons_to_insts(m,icons,ni,text,len,over,-1,letters.items,&n,bounds,&used,cn,&side);
        for (unsigned i=0;i<n;i++) {
            GlyphInst g=((GlyphInst *)letters.items)[i];
            add_letter(g,false,z,used);
            PaintItem *q=list+count-1;
            q->pitch=side; q->offset=SYMBOLS+(unsigned)(g.uv_pos[1]*side)*side+(unsigned)(g.uv_pos[0]*side);
            q->sx=g.uv_size[0]*side/q->w; q->sy=g.uv_size[1]*side/q->h;
            q->polarity=4;
        }
        n=0;
        if (!shape_runs_to_glyphs(m,runs,rn,text,len,over,-1,&letters,&n,bounds,&used,cn)) abort();
        for (unsigned i=0;i<n;i++)
            add_letter(((GlyphInst *)letters.items)[i],glyph_textures(&letters)[i]&GLYPH_COLOR_BIT,z,used);
    }
    if (getenv("SMD_ROWS") && ph>84) timed_rows(m);
    rows(0,ph);
    if (getenv("SMD_SAVE")) {
        FILE *f=fopen(getenv("SMD_SAVE"),"wb");
        if (!f || fwrite(pixels,stride,ph,f)!=ph) abort();
        fclose(f);
    }
    if (surface) {
        IOSurfaceUnlock(surface,0,NULL);
        [CATransaction begin];
        [CATransaction setDisableActions:YES];
        plain.contentsScale=z;
        plain.contents=(__bridge id)surface;
        [CATransaction commit];
        [CATransaction flush];
    }
    return (now_ns(m)-start)/1000+1;
}
