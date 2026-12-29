// clang -std=c17 -Wall -Werror pkg/paint/scroll.c -o build/scroll
#include <assert.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
#include "../ui/mac/damage.h"

int main(void) {
    PaintItem old[] = {
        {.kind=2,.x=40,.y=40.25,.w=820,.h=640,.right=900,.bottom=800,.sx=1.7,.sy=2,.radius=12},
        {.kind=1,.x=100,.y=700,.w=12,.h=12,.right=900,.bottom=800},
        {.kind=1,.x=113,.y=700,.w=12,.h=12,.right=900,.bottom=800}
    };
    PaintItem now[3];
    memcpy(now,old,sizeof(old));
    for (int i=0;i<3;i++) now[i].y-=80;
    Painted a={old,3,1,900,800},b={now,3,1,900,800};
    Damage d=changes(a,b);
    assert(d.dy==-80 && d.n==1 && d.rect[0].t>=700);
    // A changed tint, crop, fractional shift or new photo invalidates the old ink.
    for (int i=0;i<4;i++) {
        PaintItem image=now[0];
        if (i==0) now[0].a=0.7f;
        if (i==1) now[0].top=100;
        if (i==2) now[0].y+=0.25f;
        if (i==3) now[0].offset=100;
        d=changes(a,b);
        assert(d.n>0 && d.rect[0].t==0);
        now[0]=image;
    }
    // Search inserts boxes behind the text. Their y values can be below
    // the first glyph, but no unchanged line above them needs repainting.
    PaintItem page[] = {
        {.kind=0,.x=320,.y=254,.w=88,.h=50,.right=900,.bottom=800},
        {.kind=0,.x=400,.y=320,.w=88,.h=50,.right=900,.bottom=800},
        {.kind=1,.x=247,.y=162,.w=12,.h=12,.right=900,.bottom=800},
        {.kind=1,.x=301,.y=158,.w=12,.h=12,.right=900,.bottom=800},
        {.kind=1,.x=320,.y=268,.w=12,.h=12,.right=900,.bottom=800}
    };
    Painted plain={page+2,3,1,900,800},found={page,5,1,900,800};
    for (int add=0;add<2;add++) {
        d=add ? changes(plain,found) : changes(found,plain);
        assert(!d.dy && d.n==2);
        assert(d.rect[0].t>180 && d.rect[0].t<=254 && d.rect[0].b>=304);
        assert(d.rect[1].t<=320 && d.rect[1].b>=370);
    }
    return 0;
}
