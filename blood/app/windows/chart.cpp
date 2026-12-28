#include "common.h"
#include <objidl.h>
#include <gdiplus.h>
#include <cmath>

namespace {
using namespace Gdiplus;
struct Ink {
    u32 kind, rgba;
    float x,y,w,h,a,b,line,dash;
    u32 start,count;
};
struct Startup {
    ULONG_PTR token = 0;
    Startup() {
        GdiplusStartupInput config;
        config.SuppressExternalCodecs = TRUE;
        GdiplusStartup(&token,&config,nullptr);
    }
    ~Startup() { if (token) GdiplusShutdown(token); }
};
bool ready() { static Startup start; return start.token != 0; }
}
extern "C" void sm_advances(const u8 *bytes,size_t n,float *out,size_t cap) {
    if (!ready()) return;
    Bitmap target(1,1);
    Graphics g(&target);
    Font font(FontFamily::GenericSerif(),100.f,FontStyleRegular,UnitPixel);
    auto text = wide(bytes,n);
    for (size_t i=0; i<text.size() && cap; --cap) {
        int units = IS_HIGH_SURROGATE(text[i]) ? 2 : 1;
        RectF box;
        g.MeasureString(text.data()+i,units,&font,PointF(0,0),StringFormat::GenericTypographic(),&box);
        *out++ = box.Width / 100.f;
        i += units;
    }
}
extern "C" u32 sm_chart(const Ink *ops,size_t n,const u8 *labels,size_t length,u32 w,u32 h,float z,u8 *out,size_t cap) {
    if (!w || !h || w>4096 || h>4096 || cap<4ULL*w*h || !ready()) return 0;
    Bitmap target(w,h,w*4,PixelFormat32bppPARGB,out);
    Graphics g(&target);
    if (g.GetLastStatus()!=Ok) return 0;
    g.Clear(Color(0,0,0,0));
    g.ScaleTransform(z,z);
    g.SetSmoothingMode(SmoothingModeAntiAlias);
    g.SetTextRenderingHint(TextRenderingHintAntiAlias);
    for (size_t i=0; i<n; ++i) {
        auto &v = ops[i];
        Color color((v.rgba>>8)|(v.rgba<<24));
        SolidBrush fill(color);
        if (!v.kind) {
            float d = std::min(2*v.a,std::min(v.w,v.h));
            if (d<=0) g.FillRectangle(&fill,v.x,v.y,v.w,v.h);
            else {
                GraphicsPath path;
                path.AddArc(v.x,v.y,d,d,180.f,90.f);
                path.AddArc(v.x+v.w-d,v.y,d,d,270.f,90.f);
                path.AddArc(v.x+v.w-d,v.y+v.h-d,d,d,0.f,90.f);
                path.AddArc(v.x,v.y+v.h-d,d,d,90.f,90.f);
                path.CloseFigure();
                g.FillPath(&fill,&path);
            }
        } else if (v.kind==1) {
            PointF triangle[] = {{v.x,v.y},{v.w,v.h},{v.a,v.b}};
            g.FillPolygon(&fill,triangle,3);
        } else if (v.kind<5) {
            Pen pen(color,v.line);
            if (v.dash>0) pen.SetDashStyle(DashStyleDash);
            if (v.kind==2) g.DrawLine(&pen,v.x,v.y,v.w,v.h);
            if (v.kind==3) g.DrawBezier(&pen,v.x,v.y,(v.x+2*v.a)/3,(v.y+2*v.b)/3,
                                        (v.w+2*v.a)/3,(v.h+2*v.b)/3,v.w,v.h);
            if (v.kind==4) g.DrawArc(&pen,v.x-v.w,v.y-v.w,2*v.w,2*v.w,v.a*57.29578f,(v.b-v.a)*57.29578f);
        } else if (u64(v.start)+v.count<=length) {
            auto text = wide(labels+v.start,v.count);
            auto state = g.Save();
            g.TranslateTransform(v.x+v.w/2,v.y+v.h/2);
            if (v.kind==6) g.RotateTransform(-90.f);
            Font font(FontFamily::GenericSerif(),v.a,(v.line>=600?FontStyleBold:0)|(v.dash?FontStyleItalic:0),UnitPixel);
            auto fmt = StringFormat::GenericTypographic();
            RectF box;
            g.MeasureString(text.data(),text.size(),&font,PointF(0,0),fmt,&box);
            g.DrawString(text.data(),text.size(),&font,PointF((v.w-box.Width)*v.b-v.w/2,-box.Height/2),fmt,&fill);
            g.Restore(state);
        }
    }
    g.Flush(FlushIntentionSync);
    for (size_t i=0; i<4ULL*w*h; i+=4) std::swap(out[i],out[i+2]);
    return 1;
}
