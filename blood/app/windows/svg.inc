// A small drawing grammar. No XML engine, CSS, external names or references.
// Only a bounded sequence of rectangles, straight lines and quadratic strokes.
#include <string_view>
struct Drawing {
    using View=std::string_view;
    View src;
    vector<Ink> ops;
    float width=0,height=0;
    void space() {
        auto n=src.find_first_not_of(" \t\r\n");
        src.remove_prefix(std::min(n,src.size()));
    }
    bool take(View s) {
        if (src.substr(0,s.size())!=s) return false;
        src.remove_prefix(s.size());
        return true;
    }
    bool number(float &v) {
        space();
        if (take(",")) space();
        auto end=src.find_first_not_of("0123456789.-+");
        size_t n=std::min(end,src.size());
        if (!n || n>20) return false;
        string token(src.substr(0,n));
        char *tail;
        v=strtof(token.c_str(),&tail);
        src.remove_prefix(n);
        return !*tail && std::isfinite(v) && std::abs(v)<=16384;
    }
    bool color(u32 &value) {
        if (take("none")) { value=0; return true; }
        if (!take("#") || src.size()!=6 || src.find_first_not_of("0123456789abcdefABCDEF")!=View::npos) return false;
        value=(strtoul(string(src).c_str(),nullptr,16)<<8)|255;
        src={};
        return true;
    }
    bool path(Ink ink) {
        float x=0,y=0;
        bool moved=false,curve=false;
        for (;;) {
            space();
            if (src.empty()) return moved;
            if (ops.size()>=2048) return false;
            char op=src.front();
            src.remove_prefix(1);
            if (op=='M') {
                if (!number(x) || !number(y)) return false;
                moved=true;
                curve=false;
                continue;
            }
            if (!moved) return false;
            ink.x=x; ink.y=y;
            if (op=='Q') {
                if (!number(ink.a) || !number(ink.b)) return false;
            } else if (op=='T' && curve) {
                ink.a=2*x-ink.a;
                ink.b=2*y-ink.b;
                if (std::abs(ink.a)>16384 || std::abs(ink.b)>16384) return false;
            } else if (op!='L') return false;
            if (!number(x) || !number(y)) return false;
            curve=op!='L';
            ink.kind=curve?3:2;
            ink.w=x; ink.h=y;
            ops.push_back(ink);
        }
    }
    bool element(int kind) {
        Ink ink{};
        ink.line=1;
        u32 fill=255,stroke=0;
        View d,view;
        for (int i=0;;i++) {
            space();
            if (take(kind ? "/>" : ">")) break;
            size_t eq=src.find('=');
            if (i>=16 || eq==0 || eq>12 || eq+2>=src.size()) return false;
            auto key=src.substr(0,eq);
            char quote=src[eq+1];
            if (quote!='"' && quote!='\'') return false;
            src.remove_prefix(eq+2);
            size_t end=src.find(quote);
            if (end==View::npos) return false;
            auto rest=src.substr(end+1);
            src=src.substr(0,end);
            bool ok=false;
            if (!kind && key=="xmlns") ok=take("http://www.w3.org/2000/svg");
            else if (!kind && key=="viewBox") { view=src; src={}; ok=true; }
            else if (kind!=2 && key=="width") ok=number(ink.w);
            else if (kind!=2 && key=="height") ok=number(ink.h);
            else if (kind==1 && key=="x") ok=number(ink.x);
            else if (kind==1 && key=="y") ok=number(ink.y);
            else if (kind && key=="fill") ok=color(fill);
            else if (kind==2 && key=="stroke") ok=color(stroke);
            else if (kind==2 && key=="stroke-width") ok=number(ink.line);
            else if (kind==2 && key=="d") { d=src; src={}; ok=true; }
            if (!ok || !src.empty()) return false;
            src=rest;
        }
        if (kind==2) {
            if (fill || !stroke || ink.line<=0 || ink.line>256 || d.empty()) return false;
            ink.rgba=stroke;
            auto rest=src;
            src=d;
            bool ok=path(ink);
            src=rest;
            return ok;
        }
        if (ink.w<=0 || ink.h<=0) return false;
        if (kind==1) {
            ink.rgba=fill;
            ops.push_back(ink);
            return true;
        }
        width=ink.w; height=ink.h;
        if (!view.empty()) {
            auto rest=src;
            src=view;
            float x,y,w,h;
            if (!number(x)||!number(y)||!number(w)||!number(h)||!src.empty()||x||y||w!=width||h!=height) return false;
            src=rest;
        }
        return width*height<=32000000 && width==floorf(width) && height==floorf(height);
    }
    bool parse(const vector<u8> &data) {
        if (data.size()>262144) return false;
        src=View((const char *)data.data(),data.size());
        space();
        if (!take("<svg") || !element(0)) return false;
        for (;;) {
            space();
            if (take("</svg>")) break;
            if (ops.size()>=2048 || !element_or_fail()) return false;
        }
        space();
        return !ops.empty() && src.empty();
    }
    bool element_or_fail() {
        if (take("<rect")) return element(1);
        if (take("<path")) return element(2);
        return false;
    }
};
