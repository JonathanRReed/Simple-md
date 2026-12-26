// Compare ordered device-pixel commands against the copy on one backing buffer.
// A bad scroll guess only costs work. Every retained command still has to match.
typedef struct {
    uint32_t kind, offset, pitch, polarity;
    float x,y,w,h,left,top,right,bottom,b,g,r,a,radius,cx,cy,ex,ey,sx,sy,tr,br,bl,edge,eb,eg,er,ea;
} PaintItem;
_Static_assert(sizeof(PaintItem)==124,"paint.Item");

typedef struct { int l,t,r,b; } PaintRect;
typedef struct { PaintRect rect[64]; int n,dy,w,h; } Damage;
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

// Keep disjoint rectangles. In particular, joining a vertical scrollbar with a
// horizontal strip by their bounding box would repaint the whole page.
static void dirty(Damage *d,PaintRect a) {
    a=intersection(a,(PaintRect){0,0,d->w,d->h});
    if (empty_rect(a)) return;
    for (int i=0;i<d->n;i++) {
        PaintRect b=d->rect[i];
        if (a.l>=b.l && a.t>=b.t && a.r<=b.r && a.b<=b.b) return;
        if (a.l>b.r || b.l>a.r || a.t>b.b || b.t>a.b) continue;
        PaintRect both={MIN(a.l,b.l),MIN(a.t,b.t),MAX(a.r,b.r),MAX(a.b,b.b)};
        if ((int64_t)(both.r-both.l)*(both.b-both.t) >
            2*((int64_t)(a.r-a.l)*(a.b-a.t)+(int64_t)(b.r-b.l)*(b.b-b.t))) {
            PaintRect c=intersection(a,b);
            if (empty_rect(c)) continue;
            dirty(d,(PaintRect){a.l,a.t,a.r,c.t});
            dirty(d,(PaintRect){a.l,c.b,a.r,a.b});
            dirty(d,(PaintRect){a.l,c.t,c.l,c.b});
            dirty(d,(PaintRect){c.r,c.t,a.r,c.b});
            return;
        }
        d->rect[i]=d->rect[--d->n];
        a=both;
        i=-1;
    }
    if (d->n==64) { d->n=0; a=(PaintRect){0,0,d->w,d->h}; }
    d->rect[d->n++]=a;
}

// Vote by glyph and column. Repeat paragraphs can give more than one answer.
static int motion(Painted a,Painted b) {
    int votes[32]={0},dy[32]={0},n=0,best=0;
    for (unsigned j=0;j<b.count;j+=1+b.count/32) {
        const PaintItem *q=b.items+j;
        if (q->kind!=1) continue;
        int nearest=b.h;
        for (unsigned i=0;i<a.count;i++) {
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
    // Solid backgrounds stay the same within their common coverage.
    if (!a.kind && !a.radius && !a.tr && !a.br && !a.bl && !a.edge &&
        !memcmp(&a,&b,sizeof(a)) && a.top<=0 && a.y<=0 &&
        a.bottom>=overlap.b+MAX(0,-dy) && a.y+a.h>=overlap.b+MAX(0,-dy)) return true;
    // Only translate integral bitmap origins. Float subtraction at an edge
    // need not round identically in the old and new coordinate systems.
    if (a.kind!=1 || a.y+dy!=b.y || a.y!=truncf(a.y) || fabsf(a.y)>65536) return false;
    PaintRect r=intersection(shifted(&a,dy),overlap);
    PaintRect s=intersection(extent(&b),overlap);
    if (memcmp(&r,&s,sizeof(r))) return false;
    if (a.top+dy!=b.top && (a.top>a.y || b.top>b.y)) return false;
    if (a.bottom+dy!=b.bottom && (a.bottom<a.y+a.h || b.bottom<b.y+b.h)) return false;
    a.y=b.y; a.top=b.top; a.bottom=b.bottom;
    return !memcmp(&a,&b,sizeof(a));
}

static Damage changes(Painted a,Painted b) {
    Damage d={.w=b.w,.h=b.h};
    if (a.generation!=b.generation || a.w!=b.w || a.h!=b.h) {
        dirty(&d,(PaintRect){0,0,b.w,b.h});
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
        if (!take_old && !take_new) {
            take_old=i+1<a.count && matches(a.items[i+1],b.items[j],dy,overlap);
            take_new=!take_old && j+1<b.count && matches(a.items[i],b.items[j+1],dy,overlap);
            if (!take_old && !take_new) take_old=take_new=true;
        }
        if (take_old) { dirty(&d,intersection(old,overlap)); i++; }
        if (take_new) { dirty(&d,intersection(next,overlap)); j++; }
    }
    return d;
}
