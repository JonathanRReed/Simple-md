// Compare ordered device-pixel commands against the copy on one backing buffer.
// A bad scroll guess only costs work. Every retained command still has to match.
typedef struct {
    uint32_t kind, offset, pitch, polarity;
    float x,y,w,h,left,top,right,bottom,b,g,r,a,radius,cx,cy,ex,ey,sx,sy,tr,br,bl,edge,eb,eg,er,ea;
} PaintItem;
_Static_assert(sizeof(PaintItem)==124,"paint.Item");

typedef struct { int l,t,r,b; } PaintRect;
typedef struct { PaintRect rect[64]; int n,dy,w,h; uint64_t tiles[64]; } Damage;
typedef struct {
    PaintItem *items;
    unsigned count;
    uint64_t generation;
    int w,h;
} Painted;

static PaintRect intersection(PaintRect a,PaintRect b) {
    return (PaintRect){MAX(a.l,b.l),MAX(a.t,b.t),MIN(a.r,b.r),MIN(a.b,b.b)};
}

static bool empty_rect(PaintRect a) { return a.l>=a.r || a.t>=a.b; }

static PaintRect extent(const PaintItem *q) {
    float pad=q->kind==3 ? q->radius+1 : 1;
    float l=q->x,t=q->y,r=l+q->w,b=t+q->h;
    if (q->kind==3) {
        r=MAX(l,MAX(q->cx,q->ex)); b=MAX(t,MAX(q->cy,q->ey));
        l=MIN(l,MIN(q->cx,q->ex)); t=MIN(t,MIN(q->cy,q->ey));
    }
    return (PaintRect){floorf(MAX(q->left,l-pad)),floorf(MAX(q->top,t-pad)),
        ceilf(MIN(q->right,r+pad)),ceilf(MIN(q->bottom,b+pad))};
}

// Mark cells, then coalesce identical spans on adjacent rows. The strip and
// scrollbar form an L, whose bounding box alone would cover the entire page.
static void dirty(Damage *d,PaintRect a) {
    a=intersection(a,(PaintRect){0,0,d->w,d->h});
    if (empty_rect(a)) return;
    int x=(d->w+63)/64,y=(d->h+63)/64;
    uint64_t mask=(UINT64_MAX<<(a.l/x)) & (UINT64_MAX>>(63-(a.r-1)/x));
    for (int j=a.t/y;j<=(a.b-1)/y;j++) d->tiles[j]|=mask;
}

static void rectangles(Damage *d) {
    int x=(d->w+63)/64,y=(d->h+63)/64;
    for (int j=0;j<64;j++) {
        uint64_t bits=d->tiles[j];
        while (bits) {
            int l=__builtin_ctzll(bits);
            uint64_t rest=~bits & (UINT64_MAX<<l);
            int r=rest ? __builtin_ctzll(rest) : 64;
            bits=r<64 ? bits & (UINT64_MAX<<r) : 0;
            PaintRect a={l*x,j*y,MIN(r*x,d->w),MIN((j+1)*y,d->h)};
            int i=d->n;
            while (i>0) {
                PaintRect b=d->rect[i-1];
                if (b.b==a.t && b.l==a.l && b.r==a.r) break;
                i--;
            }
            if (i) d->rect[i-1].b=a.b;
            else if (d->n<64) d->rect[d->n++]=a;
            else {
                d->n=1;
                d->rect[0]=(PaintRect){0,0,d->w,d->h};
                return;
            }
        }
    }
}

// Vote by glyph and column. Repeat paragraphs can give more than one answer.
static int motion(Painted a,Painted b) {
    int votes[32]={0},dy[32]={0},n=0,best=0;
    for (unsigned j=0;j<b.count;j+=1+b.count/32) {
        const PaintItem *q=b.items+j;
        if (q->kind!=1) continue;
        int nearest=b.h;
        // A stationary glyph is already the closest possible match. Try
        // the same index from either end across an insertion or deletion.
        unsigned tail=a.count-(b.count-j);
        if ((j<a.count && !memcmp(a.items+j,q,sizeof(*q))) ||
            (tail<a.count && tail!=j && !memcmp(a.items+tail,q,sizeof(*q)))) nearest=0;
        for (unsigned i=0;nearest && i<a.count;i++) {
            const PaintItem *p=a.items+i;
            if (p->kind!=1 || p->offset!=q->offset || p->x!=q->x) continue;
            float v=q->y-p->y;
            if (fabsf(v)<abs(nearest) && truncf(v)==v) nearest=v;
        }
        if (nearest==b.h) continue;
        int k=0;
        while (k<n && dy[k]!=nearest) k++;
        if (k==n) dy[n++]=nearest;
        if (++votes[k]>votes[best]) best=k;
    }
    return votes[best]>=2 ? dy[best] : 0;
}

static PaintRect shifted(const PaintItem *p,int dy) {
    PaintRect a=extent(p);
    a.t+=dy; a.b+=dy;
    return a;
}

static bool matches(PaintItem a,PaintItem b,int dy,PaintRect overlap) {
    if (!dy) return !memcmp(&a,&b,sizeof(a));
    if (a.kind!=b.kind || a.x!=b.x || a.w!=b.w) return false;
    // Compare the rows that each command actually touches. A fixed background
    // and a scrolled rectangle can both cover the entire overlap.
    bool sharp=!a.kind && !a.radius && !a.tr && !a.br && !a.bl && !a.edge;
    // Photo sampling and rounded corners use the pixel center relative
    // to the image. An exact integer translation preserves both distances.
    // Curves have separate control points and still need a fresh draw.
    if (a.kind>2 || (!sharp && (double)a.y+dy!=(double)b.y)) return false;
    if (a.kind==1 && (a.y!=truncf(a.y) || fabsf(a.y)>65536)) return false;
    float pad=!a.kind && (a.radius || a.tr || a.br || a.bl) ? .5f : 0;
    int at=ceilf(MAX(a.top,a.y-pad)-.5f)+dy,bt=ceilf(MAX(b.top,b.y-pad)-.5f);
    int ab=ceilf(MIN(a.bottom,a.y+a.h+pad)-.5f)+dy,bb=ceilf(MIN(b.bottom,b.y+b.h+pad)-.5f);
    if (MAX(overlap.t,at)!=MAX(overlap.t,bt) || MIN(overlap.b,ab)!=MIN(overlap.b,bb)) return false;
    a.y=b.y; a.top=b.top; a.bottom=b.bottom;
    return !memcmp(&a,&b,sizeof(a));
}

static Damage changes(Painted a,Painted b) {
    Damage d={.w=b.w,.h=b.h};
    if (a.generation!=b.generation || a.w!=b.w || a.h!=b.h) {
        d.n=1; d.rect[0]=(PaintRect){0,0,b.w,b.h};
        return d;
    }
    int dy=d.dy=motion(a,b);
    PaintRect overlap={0,MAX(0,dy),b.w,b.h+MIN(0,dy)};
    if (dy) dirty(&d,(PaintRect){0,dy>0?0:b.h+dy,b.w,dy>0?dy:b.h});
    unsigned i=0,j=0;
    while (i<a.count || j<b.count) {
        if (i<a.count && j<b.count && matches(a.items[i],b.items[j],dy,overlap)) {
            i++; j++; continue;
        }
        PaintRect old=i<a.count ? shifted(a.items+i,dy) : (PaintRect){0};
        PaintRect next=j<b.count ? extent(b.items+j) : (PaintRect){0};
        if (i<a.count && empty_rect(intersection(old,overlap))) { i++; continue; }
        if (j<b.count && empty_rect(intersection(next,overlap))) { j++; continue; }
        // Keep order across an insertion, deletion, or a line leaving the clip.
        bool take_old=j==b.count || (i<a.count && old.t<next.t);
        bool take_new=i==a.count || (j<b.count && next.t<old.t);
        // Each layer puts its boxes before its glyphs. Inserting several
        // highlights below the first line must not consume that line's
        // glyphs. Mark each unmatched box, then compare the ink as usual.
        if (i<a.count && j<b.count && ((a.items[i].kind==0) != (b.items[j].kind==0))) {
            take_old=!a.items[i].kind;
            take_new=!b.items[j].kind;
        } else if (!take_old && !take_new) {
            take_old=i+1<a.count && matches(a.items[i+1],b.items[j],dy,overlap);
            take_new=!take_old && j+1<b.count && matches(a.items[i],b.items[j+1],dy,overlap);
            if (!take_old && !take_new) take_old=take_new=true;
        }
        if (take_old) { dirty(&d,intersection(old,overlap)); i++; }
        if (take_new) { dirty(&d,intersection(next,overlap)); j++; }
    }
    rectangles(&d);
    return d;
}
