// Only the document app links paint. Its windows share one renderer on the main
// thread. Other ui clients link this fallback in its place and draw with Metal.
#include "damage.h"
__attribute__((weak)) void sm_paint(void *rows,size_t size,uint64_t stride,uint64_t width,uint64_t y,
    const PaintItem *items,size_t count,const void *bank,size_t len,uint64_t area) {
    (void)rows; (void)size; (void)stride; (void)width; (void)y;
    (void)items; (void)count; (void)bank; (void)len; (void)area;
    abort();
}

// The one place that decides. Metal until tabs and resizing pass with the CPU too.
bool ui_cpu_documents(void) {
    const char *choice=getenv("SIMPLEMD_BLOOD_DRAW");
    return choice && !strcmp(choice,"cpu");
}

enum { SYMBOLS=ATLAS_SIZE*ATLAS_SIZE + 4*COLOR_ATLAS_SIZE*COLOR_ATLAS_SIZE,
       LARGE=SYMBOLS+1024*1024, PHOTOS=LARGE+LARGE_GLYPH_BYTES };
static uint8_t *masks;
static struct { unsigned start,w,h; } photos[MAX_IMAGES];
static unsigned next_photo=PHOTOS, large_start[LARGE_GLYPH_CAP];
static uint64_t paint_generation=1;

static void release_photo(unsigned id) {
    if (!id || id>MAX_IMAGES || !photos[id-1].w) return;
    unsigned first=photos[id-1].start,n=photos[id-1].w*photos[id-1].h*4;
    memmove(masks+first,masks+first+n,next_photo-first-n);
    for (unsigned i=0;i<MAX_IMAGES;i++) if (photos[i].start>first) photos[i].start-=n;
    next_photo-=n;
    photos[id-1]=(typeof(photos[0])){0};
    uint8_t *less=realloc(masks,next_photo);
    if (less) masks=less;
    paint_generation++;
}

static unsigned upload_photo(unsigned id,const uint8_t *rgba,size_t len,unsigned w,unsigned h) {
    size_t n=(size_t)w*h*4;
    if (!rgba || !w || !h || w>16384 || h>16384 || len<n) return 0;
    if (!id) { for (id=1;id<=MAX_IMAGES && photos[id-1].w;id++) {} }
    if (id>MAX_IMAGES) return 0;
    unsigned old=photos[id-1].w*photos[id-1].h*4;
    if (next_photo-old+n>PHOTOS+128*1024*1024) return 0;
    uint8_t *more=realloc(masks,next_photo+n);
    if (!more) return 0;
    masks=more;
    unsigned start=next_photo;
    for (size_t i=0;i<n;i+=4) {
        uint8_t *d=masks+start+i;
        d[0]=rgba[i+2]; d[1]=rgba[i+1]; d[2]=rgba[i]; d[3]=rgba[i+3];
    }
    next_photo+=n;
    if (old) release_photo(id);
    photos[id-1]=(typeof(photos[0])){start-old,w,h};
    return id;
}

static bool symbol_mask(UiMetal *m,unsigned w,unsigned h,const uint8_t *src,uint16_t *x,uint16_t *y) {
    if (m->icon_shelf_x+w>1024) {
        m->icon_shelf_y+=m->icon_shelf_h;
        m->icon_shelf_x=m->icon_shelf_h=0;
    }
    if (m->icon_shelf_y+h>1024) { atomic_store(&m->icon_atlas_full,true); return false; }
    *x=m->icon_shelf_x; *y=m->icon_shelf_y;
    for (unsigned j=0;j<h;j++)
        for (unsigned i=0;i<w;i++) masks[SYMBOLS+(*y+j)*1024+*x+i]=src[4*(j*w+i)+3];
    m->icon_shelf_x+=w;
    m->icon_shelf_h=MAX(m->icon_shelf_h,h);
    return true;
}
