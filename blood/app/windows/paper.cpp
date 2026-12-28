// Blood paginates. Render each sheet once with the same DirectWrite layouts
// as the reader. PDF and the system print dialog consume the same RGB sheets.
#include "common.h"
#include <commdlg.h>
#include <cmath>
#include <cstdio>
#include <cstring>
using std::to_string;
extern "C" void smt_connect();
extern "C" float paper_offset(u32,u32,u32);
extern "C" void *begin_text(int,int,float,void *);
extern "C" void end_text(void *,int,int,u8 *);
extern "C" void draw_text(void *,u32,u32,float,float,float,float,float,float);
extern "C" HDC paper_dc(void *,float);
extern "C" u32 smt_picture_pixels(const u8 *,u64,u32,u32,u8 *,u64);
extern bool export_image(const u8 *,size_t,vector<u8> &);
extern bool decode_sheet(const vector<u8> &,u32,u32,vector<u8> &);
extern vector<u8> encode_png(u8 *,UINT,UINT,bool);

namespace {
#include "../shared/paper.h"
constexpr float margin = PAPER_MARGIN;
constexpr size_t limit = 128ULL << 20;
struct Sheet { vector<u8> png; string words; };
struct Job {
    float width, height, scale, origin;
    int w, h;
    size_t used = 0;
    bool failed = false;
    void *context = nullptr;
    HDC dc = nullptr;
    vector<u8> pixels;
    vector<Sheet> sheets;
    string title, actual, pdf;
    int x(float point) const { return std::lround((margin + scale * point)*2); }
    int y(float point) const { return std::lround((origin + scale * point)*2); }
    void finish() {
        if (!context) return;
        end_text(context,w,h,pixels.data());
        context = nullptr;
        dc = nullptr;
        for (int i = 0; i < w*h; ++i)
            memmove(pixels.data()+3*i,pixels.data()+4*i,3);
        auto &sheet = sheets.back();
        sheet.png = encode_png(pixels.data(),w,h,true);
        used += sheet.png.size() + sheet.words.size();
        if (sheet.png.empty() || used > limit) failed = true;
    }
} job;
string unicode(const wstring &text) {
    static const char hex[] = "0123456789ABCDEF";
    string result = "<FEFF";
    for (auto ch : text) {
        for (int bit = 12; bit >= 0; bit -= 4) result += hex[(ch >> bit) & 15];
    }
    return result + ">";
}
// An RGB PNG's IDAT chunks already form one Flate stream with PNG prediction.
string compressed(const vector<u8> &png) {
    if (png.size() < 33 || png[24] != 8 || png[25] != 2 || png[28]) return {};
    string result;
    for (size_t i = 8; i + 12 <= png.size();) {
        size_t len = 0;
        for (int j = 0; j < 4; ++j) len = len*256 + png[i+j];
        if (i + len + 12 > png.size()) return {};
        if (!memcmp(png.data()+i+4,"IDAT",4)) result.append((const char *)png.data()+i+8,len);
        i += len+12;
    }
    return result;
}
string stream(const string &attrs, const string &bytes) {
    return "<< " + attrs + " /Length " + to_string(bytes.size()) + " >>\nstream\n" + bytes + "\nendstream";
}
bool assemble() {
    auto &pdf = job.pdf;
    pdf = "%PDF-1.7\n%\xE2\xE3\xCF\xD3\n";
    vector<size_t> offsets;
    auto add = [&](const string &body) {
        offsets.push_back(pdf.size());
        pdf += to_string(offsets.size()) + " 0 obj\n" + body + "\nendobj\n";
    };
    add("<< /Type /Catalog /Pages 2 0 R >>");
    string kids;
    for (size_t i=0; i<job.sheets.size(); ++i) kids += to_string(5+3*i)+" 0 R ";
    add("<< /Type /Pages /Count "+to_string(job.sheets.size())+" /Kids ["+kids+"] >>");
    add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
    add("<< /Title "+job.title+" /Creator (SimpleMD Blood) >>");
    string w = to_string(job.width), h = to_string(job.height);
    for (auto &sheet : job.sheets) {
        auto data = compressed(sheet.png);
        if (data.empty()) return false;
        auto id = offsets.size()+1;
        add("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 "+w+" "+h+"] /Contents "+to_string(id+1)+
            " 0 R /Resources << /Font << /F 3 0 R >> /XObject << /PageImage "+to_string(id+2)+" 0 R >> >> >>");
        string number = to_string((id-5)/3+1);
        add(stream("", "q "+w+" 0 0 "+h+" 0 0 cm /PageImage Do Q\nBT /F 9 Tf "+to_string(job.width/2)+
                   " 20 Td ("+number+") Tj ET\n"+sheet.words));
        // Treat pure white as unprinted paper. Resampling a solid white
        // page otherwise turns the margins gray on some PDF readers.
        add(stream("/Type /XObject /Subtype /Image /Mask [255 255 255 255 255 255] /Width "+to_string(job.w)+" /Height "+to_string(job.h)+
                   " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
                   "/DecodeParms << /Predictor 15 /Colors 3 /BitsPerComponent 8 /Columns "+to_string(job.w)+" >>",data));
        if (pdf.size() > limit) return false;
    }
    auto start = pdf.size();
    string count = to_string(offsets.size()+1);
    pdf += "xref\n0 "+count+"\n0000000000 65535 f \n";
    for (auto pos : offsets) {
        char row[40];
        snprintf(row,sizeof row,"%010llu 00000 n \n", (unsigned long long)pos);
        pdf += row;
    }
    pdf += "trailer\n<< /Root 1 0 R /Info 4 0 R /Size "+count+" >>\nstartxref\n"+to_string(start)+"\n%%EOF\n";
    return true;
}
COLORREF color(u32 rgba) { return RGB(rgba>>24,rgba>>16,rgba>>8); }
BITMAPINFO bitmap(int w,int h) {
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER),w,-h,1,32,BI_RGB};
    return info;
}
}
extern "C" {
u32 sm_begin_pdf(float width,float height,const u8 *title,size_t n) {
    if (job.context || !paper_size(width,height)) return 0;
    smt_connect();
    job = Job{};
    job.width = width;
    job.height = height;
    job.w = std::ceil(2*width);
    job.h = std::ceil(2*height);
    job.title = unicode(wide(title,n));
    return 1;
}
void sm_sheet() {
    job.finish();
    if (job.failed || job.sheets.size() >= 512) { job.failed = true; return; }
    job.sheets.emplace_back();
    job.pixels.assign(4ULL*job.w*job.h,255);
    job.context = begin_text(job.w,job.h,2,job.pixels.data());
    if (!job.context) job.failed = true;
}
void sm_band(float y,float top,float scale) {
    job.scale = scale;
    job.origin = band_origin(y,top,scale);
    if (job.context) job.dc = paper_dc(job.context,2*scale);
}
void sm_rect(float x,float y,float w,float h,u32 fill,u32 edge,float line,float radius) {
    if (!job.dc) return;
    auto brush = CreateSolidBrush(color(fill));
    auto pen = CreatePen(PS_SOLID,std::max(1,int(line*job.scale*2)),color(edge));
    auto oldBrush = SelectObject(job.dc,(fill&255) ? brush : GetStockObject(HOLLOW_BRUSH));
    auto oldPen = SelectObject(job.dc,line>0 && (edge&255) ? pen : GetStockObject(NULL_PEN));
    int r = int(4*radius*job.scale);
    RoundRect(job.dc,job.x(x),job.y(y),job.x(x+w),job.y(y+h),r,r);
    SelectObject(job.dc,oldBrush);
    SelectObject(job.dc,oldPen);
    DeleteObject(brush);
    DeleteObject(pen);
}
void sm_tick(float x,float y,float size) {
    if (!job.dc) return;
    auto pen = CreatePen(PS_SOLID,int(size*.28f*job.scale),RGB(255,255,255));
    auto old = SelectObject(job.dc,pen);
    MoveToEx(job.dc,job.x(x+.18f*size),job.y(y+.5f*size),nullptr);
    LineTo(job.dc,job.x(x+.43f*size),job.y(y+.75f*size));
    LineTo(job.dc,job.x(x+.83f*size),job.y(y+.24f*size));
    SelectObject(job.dc,old);
    DeleteObject(pen);
}
void sm_actual(const u8 *s,size_t n) {
    while (n && (s[n-1] == '\n' || s[n-1] == '\r')) --n;
    job.actual.assign((const char *)s,n);
}
void sm_end_actual() { job.actual.clear(); }
void sm_line(u32 text,u32 line,float x,float base,u32 decoration) {
    if (!job.dc || job.scale <= 0) return;
    float a = margin + x*job.scale, b = job.origin + base*job.scale;
    draw_text(job.context,text,line,a/job.scale,b/job.scale,0,0,job.width/job.scale,job.height/job.scale);
    if (!decoration && !job.actual.empty()) {
        // A text extractor needs a separate box for each word. Keep
        // positions tied to the same shaped line as the visible sheet.
        auto &words = job.sheets.back().words;
        const auto &raw = job.actual;
        size_t i = 0;
        while ((i = raw.find_first_not_of(" \t\r\n",i)) != string::npos) {
            size_t end = std::min(raw.size(),raw.find_first_of(" \t\r\n",i));
            float start = paper_offset(text,line,i), stop = paper_offset(text,line,end);
            float left = a + job.scale * std::min(start,stop);
            float width = std::max(1.f, std::abs(stop-start)*job.scale);
            auto word = unicode(wide(raw.data()+i,end-i));
            words += "/Span << /ActualText "+word+" >> BDC BT /F 10 Tf 3 Tr "+
                to_string(width*20)+" Tz "+to_string(left)+" "+to_string(job.height-b)+" Td (x) Tj ET EMC\n";
            if (words.size() > limit - job.used) { job.failed = true; break; }
            i = end;
        }
    }
}
void sm_heading(const u8 *,size_t,const u8 *,size_t,float) {}
void sm_pdf_link(const u8 *,size_t,float,float,float,float) {}
void sm_pdf_chart(const u8 *rgba,size_t n,u32 pw,u32 ph,float x,float y,float w,float h) {
    if (!job.dc || !pw || !ph || pw>16384 || ph>16384 || 4ULL*pw*ph>n || n>128ULL<<20) return;
    auto info = bitmap(pw,ph);
    vector<u8> bgr(4ULL*pw*ph);
    for (size_t i=0; i<bgr.size(); i+=4)
        for (int j=0; j<3; ++j) bgr[i+j] = std::min(255,255-rgba[i+3]+rgba[i+2-j]);
    StretchDIBits(job.dc,job.x(x),job.y(y),job.x(x+w)-job.x(x),job.y(y+h)-job.y(y),
                  0,0,pw,ph,bgr.data(),&info,DIB_RGB_COLORS,SRCCOPY);
}
void sm_pdf_picture(const u8 *path,size_t n,float x,float y,float w,float h) {
    if (!job.dc || !(w>0 && h>0)) return;
    UINT pw = std::clamp(job.x(x+w)-job.x(x),1,4096), ph = std::clamp(job.y(y+h)-job.y(y),1,4096);
    vector<u8> bytes;
    if (!export_image(path,n,bytes)) return;
    vector<u8> pixels(4ULL*pw*ph);
    if (smt_picture_pixels(path,n,pw,ph,pixels.data(),pixels.size()))
        sm_pdf_chart(pixels.data(),pixels.size(),pw,ph,x,y,w,h);
}
u64 sm_finish_pdf() {
    job.finish();
    if (job.failed || job.sheets.empty() || !assemble()) { job = Job{}; return 0; }
    return job.pdf.size();
}
void sm_pdf_bytes(u8 *out,size_t n) {
    copy_bytes(job.pdf,out,n);
    job.pdf.clear();
}
u32 sm_print(const u8 *,size_t n) {
    if (!n || job.sheets.empty() || getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) return 3;
    PRINTDLGW dlg{sizeof(PRINTDLGW)};
    dlg.hwndOwner = GetActiveWindow();
    dlg.Flags = PD_RETURNDC | PD_NOPAGENUMS | PD_NOSELECTION;
    if (!PrintDlgW(&dlg)) return CommDlgExtendedError() ? 3 : 0;
    if (dlg.hDevMode) GlobalFree(dlg.hDevMode);
    if (dlg.hDevNames) GlobalFree(dlg.hDevNames);
    DOCINFOW doc{sizeof(DOCINFOW),L"SimpleMD Blood"};
    HDC dc = dlg.hDC;
    int w = GetDeviceCaps(dc,HORZRES), h = GetDeviceCaps(dc,VERTRES);
    double scale = std::min(double(w)/job.w,double(h)/job.h);
    int pw = job.w*scale, ph = job.h*scale;
    bool ok = StartDocW(dc,&doc)>0;
    for (auto &sheet : job.sheets) {
        vector<u8> pixels;
        if (!ok || !decode_sheet(sheet.png,job.w,job.h,pixels) || StartPage(dc)<=0) { ok = false; break; }
        auto info = bitmap(job.w,job.h);
        ok = StretchDIBits(dc,(w-pw)/2,(h-ph)/2,pw,ph,0,0,job.w,job.h,pixels.data(),&info,
                           DIB_RGB_COLORS,SRCCOPY)>0 && EndPage(dc)>0;
    }
    if (ok) ok = EndDoc(dc)>0;
    else AbortDoc(dc);
    DeleteDC(dc);
    job = Job{};
    return ok ? 1 : 3;
}
}
