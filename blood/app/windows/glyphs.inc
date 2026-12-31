// Save only the outlines used on the page. The PDF keeps the original
// Unicode in marked text, even for ligatures or a fallback face.
#include <d2d1.h>
#include <dwrite.h>
#include <wrl/client.h>
#include <tuple>
namespace {
using Microsoft::WRL::ComPtr;
string num(double v, int precision=3) {
    char s[64];
    snprintf(s,sizeof s,"%.*f",precision,v);
    string result=s;
    while (result.back()=='0') result.pop_back();
    if (result.back()=='.') result.pop_back();
    return result;
}
string rgb(u32 c) {
    return num((c>>24)/255.)+" "+num(((c>>16)&255)/255.)+" "+num(((c>>8)&255)/255.);
}
struct Outline final: IDWriteGeometrySink {
    string code;
    bool odd=false;
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id,void **p) override {
        *p=nullptr;
        if (id!=IID_IUnknown && id!=__uuidof(IDWriteGeometrySink)) return E_NOINTERFACE;
        *p=this;
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return 1; }
    ULONG STDMETHODCALLTYPE Release() override { return 1; }
    void STDMETHODCALLTYPE SetFillMode(D2D1_FILL_MODE mode) override { odd=mode==D2D1_FILL_MODE_ALTERNATE; }
    void STDMETHODCALLTYPE SetSegmentFlags(D2D1_PATH_SEGMENT) override {}
    void point(D2D1_POINT_2F p) { if (code.size()<262144) code+=num(p.x)+" "+num(-p.y)+" "; }
    void STDMETHODCALLTYPE BeginFigure(D2D1_POINT_2F p,D2D1_FIGURE_BEGIN) override { point(p); code+="m\n"; }
    void STDMETHODCALLTYPE AddLines(const D2D1_POINT_2F *p,UINT n) override {
        for (UINT i=0;i<n;++i) { point(p[i]); code+="l\n"; }
    }
    void STDMETHODCALLTYPE AddBeziers(const D2D1_BEZIER_SEGMENT *p,UINT n) override {
        for (UINT i=0;i<n;++i) {
            point(p[i].point1); point(p[i].point2); point(p[i].point3); code+="c\n";
        }
    }
    void STDMETHODCALLTYPE EndFigure(D2D1_FIGURE_END end) override {
        if (end==D2D1_FIGURE_END_CLOSED) code+="h\n";
    }
    HRESULT STDMETHODCALLTYPE Close() override { return S_OK; }
};
struct Glyph {
    ComPtr<IDWriteFontFace> face;
    string path;
    int advance;
};
struct Letter { float left,base,size; u32 ink; size_t index; bool mirror; };
struct Alphabet {
    std::map<std::pair<IDWriteFontFace *,UINT16>,size_t> ids;
    vector<Glyph> glyphs;
    vector<Letter> letters;
    size_t used=0;
    bool add(const DWRITE_GLYPH_RUN &run,float x,float y,float scale,u32 ink,bool mirror) {
        for (UINT i=0;i<run.glyphCount;++i) {
            auto key=std::make_pair(run.fontFace,run.glyphIndices[i]);
            auto added=ids.emplace(key,glyphs.size());
            if (added.second) {
                Outline o;
                if (glyphs.size()>=16384 || FAILED(run.fontFace->GetGlyphRunOutline(1000,&key.second,
                    nullptr,nullptr,1,FALSE,FALSE,&o)) || o.code.size()>=262144) return false;
                DWRITE_FONT_METRICS metrics;
                DWRITE_GLYPH_METRICS g;
                run.fontFace->GetMetrics(&metrics);
                if (!metrics.designUnitsPerEm || FAILED(run.fontFace->GetDesignGlyphMetrics(&key.second,1,&g))) return false;
                if (!o.code.empty()) o.code+=o.odd?"f*\n":"f\n";
                used+=o.code.size();
                if (used>32u<<20) return false;
                glyphs.push_back({run.fontFace,std::move(o.code),int(g.advanceWidth*1000./metrics.designUnitsPerEm)});
            }
            float sign=run.bidiLevel%2?-1.f:1.f;
            float dx=run.glyphOffsets?run.glyphOffsets[i].advanceOffset:0;
            float dy=run.glyphOffsets?run.glyphOffsets[i].ascenderOffset:0;
            float step=run.glyphAdvances?run.glyphAdvances[i]:0;
            if (sign<0) dx+=step;
            if (letters.size()>=262144) return false;
            letters.push_back({(x+sign*dx)*scale,(y-dy)*scale,run.fontEmSize*scale,ink,added.first->second,mirror});
            x+=sign*step;
        }
        return true;
    }
};
}
