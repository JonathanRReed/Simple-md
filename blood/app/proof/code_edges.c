// Compile as C on Linux or C++ with MinGW for the DirectWrite check.
#ifdef _WIN32
#include "../windows/text.cpp"
void pdf_glyphs(const DWRITE_GLYPH_RUN &, float, float, float, u32, bool) {}
#else
#include "../../pkg/mactext/linux/shape.c"
#endif
#include <stdio.h>
#include <assert.h>
#include <math.h>

static void check(const char *s, unsigned split, unsigned end, float width) {
    Font font;
    assert(smt_font((const uint8_t *)"mono", 4, 18, 400, 4, &font));
    Line lines[32]={0};
    unsigned n = strlen(s);
    // Split the chip into a linked run and a second color without adding
    // padding at the style change. Leave room before and after the chip.
    Run r[4]={0};
    for (int i=0;i<4;i++) {
        r[i].font=font.id;
        r[i].rgba=i==1 ? 0x0033bbff : 0x202020ff;
    }
    r[0].to=1;
    r[1].to=split;
    r[1].lead=7;
    r[2].to=end;
    r[2].trail=9;
    r[3].to=n;
    uint64_t shaped=smt_shape((const uint8_t*)s,n,r,4,width,0,0,lines,32);
    unsigned id=shaped>>32, count=(unsigned)shaped;
    assert(id && count && count<=32 && lines[count-1].to==n);
    if (width<200) assert(count>1);
    for (unsigned i=0;i<count;i++) {
        Line l=lines[i];
        assert(l.from<l.to && (!i || l.from==lines[i-1].to));
        assert(l.width<=width+0.1);
        for (unsigned j=l.from;j<l.to;j++) {
            if (s[j]==' ') continue;
            float x=smt_caret(id,i,j), next=smt_caret(id,i,j+1);
            // When the chip wraps before its first letter, its lead
            // belongs to the next line, not the preceding character.
            if (j==1 && j==l.from) assert(fabsf(x-7)<.12);
            float want=font.zero+(j==0 && l.to>1?7:0)+(j+1==end?9:0);
            if (fabsf(next-x-want)>.12) {
                fprintf(stderr,"row %u byte %u advance %.2f expected %.2f\n",i,j,next-x,want);
                abort();
            }
            assert(smt_at(id,i,x+.1f)==j);
            assert(smt_at(id,i,x+font.zero*.7f)==j+1 || j==0 || j+1==end);
            float spans[8];
            if (j>0 && j<end) {
                assert(smt_spans(id,i,j,j+1,spans,8)==2);
                assert(fabsf(spans[0]-x)<.12 && fabsf(spans[1]-next)<.12);
            }
        }
    }
    smt_drop(id);
}
int main(void) {
    check("AstorybookZ",5,10,500);
    check("Ate stZ",3,6,500);
    check("Atest another thirdZ",4,19,122);
    check("AabcdefghijklmnopZ",8,17,110);
    // Offsets here count original UTF-8 bytes, including a combining
    // sequence, a supplementary character and an adjacent one-letter chip.
    const char *utf="e\xcc\x81\xf0\x9f\x8c\x99Z";
    Font font;
    assert(smt_font((const uint8_t *)"mono",4,18,400,4,&font));
    Line l[4]={0};
    Run r[2]={0};
    r[0].to=7; r[1].to=8;
    for (int i=0;i<2;i++) {
        r[i].font=font.id; r[i].rgba=255; r[i].lead=6; r[i].trail=6;
    }
    uint64_t key=smt_shape((const uint8_t*)utf,8,r,2,600,0,0,l,4);
    unsigned id=key>>32;
    assert(id && (unsigned)key==1 && l[0].from==0 && l[0].to==8);
    assert(fabsf(smt_caret(id,0,0)-6)<.12);
    assert(smt_at(id,0,0)==0 && smt_at(id,0,l[0].width)==8);
    assert(smt_at(id,0,smt_caret(id,0,7)+.1f)==7);
    smt_drop(id);
    // A column narrower than one glyph must not turn its insets into
    // source-less rows of their own.
    r[0].to=1;
    for (unsigned width=1;width<=30;width++) {
        key=smt_shape((const uint8_t*)"A",1,r,1,(float)width,0,0,l,4);
        assert((unsigned)key==1 && l[0].from==0 && l[0].to==1);
        smt_drop(key>>32);
    }
    puts("Outer advances, caret, hit, link spans and wrapped chips passed");
}
