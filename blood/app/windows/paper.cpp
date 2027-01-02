// Blood paginates. Render each sheet once with the same DirectWrite layouts
// as the reader. The print dialog gets RGB, the PDF gets text and paths.
#include "common.h"
#include <commdlg.h>
#include <cmath>
#include <cstdio>
#include <cstring>
using std::to_string;
extern "C" void smt_connect();
extern "C" float paper_offset(u32,u32,u32);
extern "C" u32 sm_output_proof();
extern "C" bool late_print();
extern "C" void *begin_text(int,int,float,void *);
extern "C" void end_text(void *,int,int,u8 *);
extern "C" void draw_text(void *,u32,u32,float,float,float,float,float,float);
extern "C" HDC paper_dc(void *,float);
extern "C" u32 smt_picture_pixels(const u8 *,u64,u32,u32,u8 *,u64);
extern bool export_image(const u8 *,size_t,vector<u8> &);
extern bool decode_sheet(const vector<u8> &,u32,u32,vector<u8> &);
extern vector<u8> encode_png(u8 *,UINT,UINT,bool);

#include "glyphs.inc"
namespace {
#include "../shared/paper.h"
constexpr float margin = PAPER_MARGIN;
constexpr size_t limit = 128ULL << 20;
struct PictureObject { int w,h; string data; };
struct Link { string name,rect; };
struct Bookmark { string title; size_t page; float top; };
struct Sheet {
    vector<u8> png;
    string words;
    vector<Link> links;
    vector<PictureObject> images;
    bool alpha[256]{};
    string opacity(u32 color) {
        unsigned a=color&255;
        if (a==255) return {};
        alpha[a]=true;
        return "/A"+to_string(a)+" gs ";
    }
};
struct Job {
    float width, height, scale, origin;
    int w, h;
    size_t used = 0;
    bool failed = false;
    void *context = nullptr;
    HDC dc = nullptr;
    vector<u8> pixels;
    vector<Sheet> sheets;
    vector<Bookmark> bookmarks;
    string title, actual, pdf, proof;
    Alphabet alphabet;
    std::map<string,std::pair<size_t,float>> anchors;
    float left(float x) const { return margin+x*scale; }
    float up(float y) const { return height-origin-y*scale; }
    void write(const string &s) {
        if (failed || sheets.empty()) return;
        if (sheets.back().words.size()+s.size()>limit-used) failed=true;
        else sheets.back().words+=s;
    }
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
    // Append the outline after images so page, font and image IDs stay stable.
    auto &marks = job.bookmarks;
    auto &glyphs=job.alphabet.glyphs;
    size_t first=5+2*job.sheets.size(), groups=(glyphs.size()+253)/254;
    size_t space=first+groups+glyphs.size(),image=space+1;
    size_t outline = image;
    for (auto &sheet : job.sheets) outline += sheet.images.size();
    string tree = marks.empty() ? "" : " /Outlines "+to_string(outline)+" 0 R";
    add("<< /Type /Catalog /Pages 2 0 R"+tree+" >>");
    string kids;
    for (size_t i=0; i<job.sheets.size(); ++i) kids += to_string(5+2*i)+" 0 R ";
    add("<< /Type /Pages /Count "+to_string(job.sheets.size())+" /Kids ["+kids+"] >>");
    add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
    add("<< /Title "+job.title+" /Creator (SimpleMD Blood) >>");
    string fonts="/F 3 0 R ";
    for (size_t i=0;i<groups;++i) fonts+="/G"+to_string(i)+" "+to_string(first+i)+" 0 R ";
    for (size_t i=0;i<job.sheets.size();++i) {
        auto &sheet=job.sheets[i];
        string refs,links,states;
        for (unsigned a=1;a<255;++a) if (sheet.alpha[a])
            states+="/A"+to_string(a)+" << /ca "+num(a/255.)+" >> ";
        if (!states.empty()) states="/ExtGState << "+states+">> ";
        for (size_t k=0;k<sheet.images.size();++k) refs+="/I"+to_string(k)+" "+to_string(image++)+" 0 R ";
        for (auto &link:sheet.links) {
            string action;
            if (link.name[0]=='#') {
                auto it=job.anchors.find(link.name.substr(1));
                if (it==job.anchors.end()) continue;
                action="/Dest ["+to_string(5+2*it->second.first)+" 0 R /XYZ 0 "+num(it->second.second)+" 0]";
            } else {
                // The Blood link filter accepts HTTP(S) and mailto only.
                string hex="<";
                for (unsigned char c:link.name) { char pair[3]; snprintf(pair,3,"%02X",c); hex+=pair; }
                action="/A << /S /URI /URI "+hex+"> >>";
            }
            links+="<< /Type /Annot /Subtype /Link /Border [0 0 0] /Rect ["+link.rect+"] "+action+" >> ";
        }
        add("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 "+num(job.width)+" "+num(job.height)+"] /Contents "+
            to_string(6+2*i)+" 0 R /Annots ["+links+"] /Resources << "+states+"/Font << "+fonts+" >> /XObject << "+refs+" >> >> >>");
        add(stream("", "BT /F 9 Tf "+num(job.width/2)+" 20 Td ("+to_string(i+1)+") Tj ET\n"+sheet.words));
        if (pdf.size()>limit) return false;
    }
    for (size_t i=0;i<groups;++i) {
        // Reserve a normal space first. Readers that estimate the font size
        // from the first width otherwise use whichever glyph starts the page.
        string names="/space ",widths="400 ",refs="/space "+to_string(space)+" 0 R ";
        size_t count=std::min<size_t>(254,glyphs.size()-254*i);
        for (size_t k=0;k<count;++k) {
            size_t index=i*254+k;
            string name="/c"+to_string(k);
            names+=name+" ";
            refs+=name+" "+to_string(first+groups+index)+" 0 R ";
            widths+=to_string(glyphs[index].advance)+" ";
        }
        add("<< /Type /Font /Subtype /Type3 /FontBBox [-1000 -400 2000 1200] /FontMatrix [.001 0 0 .001 0 0] "
            "/CharProcs << "+refs+">> /Encoding << /Type /Encoding /Differences [1 "+names+"] >> "
            "/FirstChar 1 /LastChar "+to_string(count+1)+" /Widths ["+widths+"] /Resources << >> >>");
    }
    for (auto &glyph:glyphs)
        add(stream("",to_string(glyph.advance)+" 0 d0\n"+glyph.path));
    add(stream("","400 0 d0\n"));
    for (auto &sheet:job.sheets) for (auto &pic:sheet.images) {
        add(stream("/Type /XObject /Subtype /Image /Width "+to_string(pic.w)+" /Height "+to_string(pic.h)+
                   " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
                   "/DecodeParms << /Predictor 15 /Colors 3 /BitsPerComponent 8 /Columns "+to_string(pic.w)+" >>",pic.data));
        if (pdf.size()>limit) return false;
    }
    if (pdf.size()>limit) return false;
    if (!marks.empty()) {
        if (outline != offsets.size()+1) return false;
        add("<< /Type /Outlines /First "+to_string(outline+1)+" 0 R /Last "+to_string(outline+marks.size())+
            " 0 R /Count "+to_string(marks.size())+" >>");
        for (size_t i=0; i<marks.size(); ++i) {
            auto &mark = marks[i];
            string links = "/Parent "+to_string(outline)+" 0 R";
            if (i) links += " /Prev "+to_string(outline+i)+" 0 R";
            if (i+1<marks.size()) links += " /Next "+to_string(outline+i+2)+" 0 R";
            add("<< /Title "+mark.title+" "+links+" /Dest ["+to_string(5+2*mark.page)+" 0 R /XYZ 0 "+num(mark.top)+" 0] >>");
            if (pdf.size()>limit) return false;
        }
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
void pdf_glyphs(const DWRITE_GLYPH_RUN &run,float x,float y,float scale,u32 ink,bool mirror) {
    if (!job.failed && !job.alphabet.add(run,x,y,scale,ink,mirror)) job.failed=true;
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
    string rect=num(job.left(x))+" "+num(job.up(y+h))+" "+num(w*job.scale)+" "+num(h*job.scale)+" re ";
    BYTE alpha=fill&255;
    if (alpha && alpha<255 && !line && !radius) {
        // Fraction bars and other formula rules use the same ink as the letters.
        job.write("q "+job.sheets.back().opacity(fill)+rgb(fill)+" rg "+rect+"f Q\n");
        int left=job.x(x),top=job.y(y),width=job.x(x+w)-left,height=job.y(y+h)-top;
        if (width<=0 || height<=0) return;
        auto source=CreateCompatibleDC(job.dc);
        auto pixel=CreateCompatibleBitmap(job.dc,1,1);
        auto old=SelectObject(source,pixel);
        if (!old || !SetPixelV(source,0,0,color(fill)) ||
            !GdiAlphaBlend(job.dc,left,top,width,height,source,0,0,1,1,{AC_SRC_OVER,0,alpha,0})) job.failed=true;
        if (old) SelectObject(source,old);
        DeleteObject(pixel);
        DeleteDC(source);
        return;
    }
    if (alpha) job.write(rgb(fill)+" rg "+rect+"f\n");
    if (line>0 && (edge&255)) job.write(rgb(edge)+" RG "+num(line*job.scale)+" w "+rect+"S\n");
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
    auto point=[&](float a,float b) {return num(job.left(x+a*size))+" "+num(job.up(y+b*size));};
    job.write("1 1 1 RG "+num(size*.14*job.scale)+" w "+point(.18,.5)+" m "+point(.43,.75)+" l "+point(.83,.24)+" l S\n");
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
    if (sm_output_proof() && job.proof.size()+n<1048576) job.proof+=job.actual+"\n";
}
void sm_end_actual() { job.actual.clear(); }
void sm_line(u32 text,u32 line,float x,float base,u32 decoration) {
    if (!job.dc || job.scale <= 0) return;
    float a = margin + x*job.scale, b = job.origin + base*job.scale;
    auto &letters=job.alphabet.letters;
    letters.clear();
    draw_text(job.context,text,line,a/job.scale,b/job.scale,0,0,job.width/job.scale,job.height/job.scale);
    if (job.failed || letters.empty()) return;
    auto draw=[&](const Letter &ch,bool outline) {
        size_t index=ch.index;
        const auto &glyph=job.alphabet.glyphs[index];
        if (outline && glyph.path.empty()) return;
        string where=num(ch.left)+" "+num(job.height-ch.base);
        string ink=rgb(ch.ink)+" rg ";
        if (outline || ch.mirror) {
            // The outline uses a 1000-unit em. Keep sub-point sizes after page fitting.
            auto scale=num(ch.size/1000.,7);
            job.write("q "+job.sheets.back().opacity(ch.ink)+ink+(ch.mirror?"-":"")+scale+" 0 0 "+scale+" "+where+" cm "+glyph.path+"Q\n");
        } else {
            char hex[3];
            snprintf(hex,3,"%02X",unsigned(index%254+2));
            job.write(ink+"BT /G"+to_string(index/254)+" "+num(ch.size)+" Tf "+where+" Td <"+hex+"> Tj ET\n");
        }
    };
    if (decoration || job.actual.empty()) {
        for (auto &ch:letters) draw(ch,true);
        return;
    }
    // Preserve each word's own box. A range of whitespace gets its own
    // marked run too, so the reader need not guess whether a gap is a space.
    const string &raw=job.actual;
    std::stable_sort(letters.begin(),letters.end(),[](auto &l,auto &r){return l.left<r.left;});
    vector<bool> drawn(letters.size());
    size_t i=0;
    while (i<raw.size()) {
        bool space=strchr(" \t\r\n",raw[i]);
        size_t end=space?raw.find_first_not_of(" \t\r\n",i):raw.find_first_of(" \t\r\n",i);
        end=std::min(end,raw.size());
        float x1=a+job.scale*paper_offset(text,line,i),x2=a+job.scale*paper_offset(text,line,end);
        if (x1>x2) std::swap(x1,x2);
        auto first=std::lower_bound(letters.begin(),letters.end(),x1-.1f,[](auto &v,float x){return v.left<x;});
        job.write("/Span << /ActualText "+unicode(wide(raw.data()+i,end-i))+" >> BDC\n");
        for (;first!=letters.end() && first->left<x2-.1f;++first) {
            draw(*first,false);
            drawn[first-letters.begin()]=true;
        }
        job.write("EMC\n");
        i=end;
    }
    // A picture in the line takes room in the layout and none in the words, so the
    // last places can lie before the last letters. Their words are already marked.
    // Letters past the line's width belong to another slice of a very long word.
    float right=a+job.scale*paper_offset(text,line,UINT32_MAX)-.1f;
    for (size_t j=0;j<letters.size();++j)
        if (!drawn[j] && letters[j].left>=a-.1f && letters[j].left<right) draw(letters[j],true);
}
void sm_heading(const u8 *text,size_t len,const u8 *name,size_t n,float y) {
    if (job.sheets.empty() || job.failed) return;
    auto page = job.sheets.size()-1;
    if (n) job.anchors.emplace(string((const char *)name,n),std::make_pair(page,job.up(y)));
    if (!len) return;
    auto title = unicode(wide(text,len));
    job.used += title.size();
    if (job.used > limit) { job.failed = true; return; }
    job.bookmarks.push_back({std::move(title),page,job.up(y)});
}
void sm_pdf_link(const u8 *name,size_t n,float x,float y,float w,float h) {
    if (!n || n>8192 || !(w>0 && h>0) || job.sheets.empty()) return;
    auto &links=job.sheets.back().links;
    if (links.size()>=4096 || job.used+n>limit) {job.failed=true;return;}
    links.push_back({string((const char *)name,n),num(job.left(x))+" "+num(job.up(y+h))+" "+num(job.left(x+w))+" "+num(job.up(y))});
    job.used+=n;
}
void sm_pdf_chart(const u8 *rgba,size_t n,u32 pw,u32 ph,float x,float y,float w,float h) {
    if (!job.dc || !pw || !ph || pw>16384 || ph>16384 || 4ULL*pw*ph>n || n>128ULL<<20) return;
    auto info = bitmap(pw,ph);
    vector<u8> bgr(4ULL*pw*ph);
    for (size_t i=0; i<bgr.size(); i+=4)
        for (int j=0; j<3; ++j) bgr[i+j] = std::min(255,255-rgba[i+3]+rgba[i+2-j]);
    auto &images=job.sheets.back().images;
    vector<u8> packed(3ULL*pw*ph);
    for (size_t k=0;k<size_t(pw)*ph;++k) memcpy(packed.data()+k*3,bgr.data()+k*4,3);
    auto compressed_image=compressed(encode_png(packed.data(),pw,ph,true));
    if (compressed_image.empty() || (job.used+=compressed_image.size())>limit) {job.failed=true; return;}
    job.write("q "+num(job.scale*w)+" 0 0 "+num(job.scale*h)+" "+num(job.left(x))+" "+num(job.up(y+h))+
              " cm /I"+to_string(images.size())+" Do Q\n");
    images.push_back({int(pw),int(ph),std::move(compressed_image)});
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
    if (!n || job.sheets.empty()) return 3;
    if (late_print()) return 2;
    if (sm_output_proof()) {
        for (auto &sheet:job.sheets) {
            vector<u8> pixels;
            if (!decode_sheet(sheet.png,job.w,job.h,pixels)) return 3;
        }
        fprintf(stderr,"print: %s\n",job.proof.c_str());
        job=Job{};
        return 1;
    }
    if (getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) return 3;
    PRINTDLGW dlg{sizeof(PRINTDLGW)};
    dlg.hwndOwner = GetActiveWindow();
    dlg.Flags = PD_RETURNDC | PD_NOSELECTION | PD_USEDEVMODECOPIESANDCOLLATE;
    dlg.nMinPage=dlg.nFromPage=1;
    dlg.nMaxPage=dlg.nToPage=WORD(job.sheets.size());
    dlg.nCopies=1;
    BOOL chosen=PrintDlgW(&dlg);
    DWORD error=chosen?0:CommDlgExtendedError();
    if (dlg.hDevMode) GlobalFree(dlg.hDevMode);
    if (dlg.hDevNames) GlobalFree(dlg.hDevNames);
    if (!chosen || !dlg.hDC) { job=Job{}; return error || chosen ? 3 : 0; }
    unsigned first=(dlg.Flags&PD_PAGENUMS)?dlg.nFromPage:1;
    unsigned last=(dlg.Flags&PD_PAGENUMS)?dlg.nToPage:job.sheets.size();
    if (!first || last<first || last>job.sheets.size()) { DeleteDC(dlg.hDC); job=Job{}; return 3; }
    DOCINFOW doc{sizeof(DOCINFOW),L"SimpleMD Blood"};
    HDC dc = dlg.hDC;
    int w = GetDeviceCaps(dc,HORZRES), h = GetDeviceCaps(dc,VERTRES);
    double scale = std::min(double(w)/job.w,double(h)/job.h);
    int pw = job.w*scale, ph = job.h*scale;
    bool ok = StartDocW(dc,&doc)>0;
    for (unsigned i=first;i<=last;++i) {
        auto &sheet=job.sheets[i-1];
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
