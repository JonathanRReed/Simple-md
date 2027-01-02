// DirectWrite uses UTF-16 offsets. Page positions are UTF-8 byte offsets.
#include "common.h"
#include "frame.h"
#include <dwrite.h>
#include <wrl/client.h>
#include <cmath>
#include <memory>
#include <atomic>

struct Run {
    u32 to, font, rgba;
    float shift, track, lead, trail, box_w, box_up, box_down;
};
#include "../../pkg/mactext/edges.h"
// The page paints the picture itself. DirectWrite must still reserve
// its width and baseline, otherwise a tall picture starts above its band.
struct Inline final : IDWriteInlineObject {
    DWRITE_INLINE_OBJECT_METRICS metrics;
    std::atomic<ULONG> refs{1};
    bool lead, trail;
    explicit Inline(const Run &r) : metrics{r.box_w, r.box_up+r.box_down, r.box_up, FALSE},
                                    lead(r.lead > 0), trail(r.trail > 0) {}
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **out) override {
        *out = nullptr;
        if (id != IID_IUnknown && id != __uuidof(IDWriteInlineObject)) return E_NOINTERFACE;
        *out = this;
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG remaining = --refs;
        if (!remaining) delete this;
        return remaining;
    }
    HRESULT STDMETHODCALLTYPE GetMetrics(DWRITE_INLINE_OBJECT_METRICS *out) override {
        *out = metrics;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetOverhangMetrics(DWRITE_OVERHANG_METRICS *out) override {
        *out = {};
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetBreakConditions(DWRITE_BREAK_CONDITION *before,
                                                  DWRITE_BREAK_CONDITION *after) override {
        *before = trail ? DWRITE_BREAK_CONDITION_MAY_NOT_BREAK : DWRITE_BREAK_CONDITION_CAN_BREAK;
        *after = lead ? DWRITE_BREAK_CONDITION_MAY_NOT_BREAK : DWRITE_BREAK_CONDITION_CAN_BREAK;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Draw(void *, IDWriteTextRenderer *, float, float, BOOL, BOOL, IUnknown *) override {
        return S_OK;
    }
};
struct Line {
    u32 from, to, flags;
    float x, width, up, down;
};
struct Font {
    u32 id;
    float up, down, zero, x_height;
};
// DirectWrite joins neighbors with one font into one glyph run, and a run is
// painted in one color. Marking every other color keeps them apart.
struct Apart final : IUnknown {
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **out) override {
        *out = id == IID_IUnknown ? this : nullptr;
        return *out ? S_OK : E_NOINTERFACE;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return 2; }
    ULONG STDMETHODCALLTYPE Release() override { return 1; }
};
static Apart apart;
struct Face {
    wstring name;
    float size;
    DWRITE_FONT_WEIGHT weight;
    DWRITE_FONT_STYLE style;
    IDWriteTextFormat *format;
    Font metrics;
};
struct Glyph {
    u32 font, glyph, rgba;
    float x, y;
};
struct Formula {
    vector<Glyph> glyphs;
    float left = 0, right = 0, top = 0, bottom = 0;
};
struct Text {
    IDWriteTextLayout *layout = nullptr;
    vector<u32> bytes, ends, colors;
    vector<Line> lines;
    vector<float> bases, top, advances;
    vector<float> slices;
    std::unique_ptr<Formula> formula;
    Edges edges{};
    ~Text() {
        free(edges.at);
        if (layout)
            layout->Release();
    }
    u32 units(u32 at) const { return std::lower_bound(bytes.begin(), bytes.end(), at) - bytes.begin(); }
};
static IDWriteFactory *factory;
static IDWriteRenderingParams *params;
static IDWriteGdiInterop *interop;
static vector<Face> faces(1);
static std::map<u32, std::unique_ptr<Text>> texts;
static Text *lookup(u32 id) {
    auto it = texts.find(id);
    return it == texts.end() ? nullptr : it->second.get();
}
static u32 keep(std::unique_ptr<Text> t) {
    static u32 serial;
    do {
        serial++;
    } while (!serial || lookup(serial));
    texts.emplace(serial, std::move(t));
    return serial;
}

#include "math.inc"

extern "C" void smt_connect() {
    if (factory)
        return;
    CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
    if (FAILED(
            DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED, __uuidof(IDWriteFactory), (IUnknown **)&factory)))
        return;
    factory->CreateRenderingParams(&params);
    factory->GetGdiInterop(&interop);
}
static bool installed(const wstring &family) {
    static IDWriteFontCollection *fonts;
    if (!fonts && (!factory || FAILED(factory->GetSystemFontCollection(&fonts))))
        return false;
    UINT32 index;
    BOOL found;
    return SUCCEEDED(fonts->FindFamilyName(family.c_str(), &index, &found)) && found;
}
extern "C" u32 sm_has_family(const u8 *name, size_t n) {
    smt_connect();
    auto face = wide(name, n);
    if (face == L"system-ui" || face == L"ui-serif" || face == L"sans-serif" ||
        face == L"serif" || face == L"ui-monospace")
        return 1;
    const char *list = getenv("SIMPLEMD_BLOOD_TEST_FAMILIES");
    if (list && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && !face.empty())
        return (L"|" + wide(list, strlen(list)) + L"|").find(L"|" + face + L"|") != wstring::npos;
    return installed(face);
}

static wstring choose(std::initializer_list<const wchar_t *> names) {
    for (auto name : names)
        if (installed(name))
            return name;
    return L"Arial";
}
static wstring resolve(const wstring &name) {
    if (name == L"mono" || name == L"ui-monospace" || name == L"SF Mono" || name == L"Menlo" || name == L"Monaco") {
        static auto mono = choose({L"Cascadia Mono", L"Consolas", L"DejaVu Sans Mono", L"Courier New",
                                   L"Arial", L"Segoe UI", L"DejaVu Sans"});
        return mono;
    }
    if (name == L"serif" || name == L"ui-serif" || name == L"Charter" || name == L"New York" || name == L"Iowan Old Style") {
        static auto serif = choose({L"Sitka Text", L"Constantia", L"Georgia", L"DejaVu Serif", L"Times New Roman"});
        return serif;
    }
    if (name != L"sans" && name != L"sans-serif" && name != L"system-ui" && installed(name))
        return name;
    static auto sans = choose({L"Segoe UI Variable", L"Segoe UI", L"DejaVu Sans", L"Arial"});
    return sans;
}
extern "C" u32 smt_font(const u8 *name, u64 n, float size, u32 weight, u32 flags, Font *out) {
    smt_connect();
    if (!factory)
        return 0;
    if (n == 4 && !memcmp(name, "math", 4)) {
        *out = {MathSize::make(size, flags & 8), size * .8f, size * .2f, size * .6f, size * .5f};
        return out->id;
    }
    auto family = resolve(wide(name, n));
    auto style = flags & 1 ? DWRITE_FONT_STYLE_ITALIC : DWRITE_FONT_STYLE_NORMAL;
    auto bold = DWRITE_FONT_WEIGHT(weight);
    for (auto &f : faces)
        if (f.format && f.name == family && f.size == size && f.weight == bold && f.style == style) {
            *out = f.metrics;
            return out->id;
        }
    IDWriteTextFormat *format = nullptr;
    if (faces.size() >= 1024 ||
        FAILED(factory->CreateTextFormat(family.c_str(), nullptr, bold, style, DWRITE_FONT_STRETCH_NORMAL,
                                         size, L"en-US", &format)))
        return 0;
    *out = {u32(faces.size()), size * .8f, size * .2f, size * .6f, size * .5f};
    IDWriteTextLayout *sample;
    if (SUCCEEDED(factory->CreateTextLayout(L"0", 1, format, 1024, 1024, &sample))) {
        DWRITE_TEXT_METRICS m;
        DWRITE_LINE_METRICS line;
        UINT32 count;
        if (SUCCEEDED(sample->GetMetrics(&m)))
            out->zero = m.width;
        if (SUCCEEDED(sample->GetLineMetrics(&line, 1, &count))) {
            out->up = line.baseline;
            out->down = line.height - line.baseline;
        }
        sample->Release();
    }
    faces.push_back({family, size, bold, style, format, *out});
    return out->id;
}
extern "C" u32 smt_math(float size) {
    Font font;
    return smt_font((const u8 *)"math", 4, size, 400, 0, &font);
}
extern "C" u32 smt_glyphs(const Glyph *list, u64 count) {
    if (!count) return 0;
    auto t = std::make_unique<Text>();
    t->formula = std::make_unique<Formula>();
    auto &f = *t->formula;
    f.glyphs.reserve(count);
    // Limit the scratch copy to the formula, even in a clipped split pane.
    for (u64 i = 0; i < count; ++i) {
        const auto &g = list[i];
        float box[4];
        if (!smt_glyph_boxes(g.font, g.glyph, 1, box, 4)) continue;
        f.glyphs.push_back(g);
        MathSize font(g.font);
        f.left = std::min(f.left, g.x + font.size * (font.mirror ? -box[2] : box[0]));
        f.right = std::max(f.right, g.x + font.size * (font.mirror ? -box[0] : box[2]));
        f.top = std::min(f.top, -g.y - font.size * box[3]);
        f.bottom = std::max(f.bottom, -g.y - font.size * box[1]);
    }
    return f.glyphs.empty() ? 0 : keep(std::move(t));
}
extern "C" u64 smt_shape(const u8 *p, u64 n, const Run *runs, u64 count, float width, float tab, u32 how,
                         Line *out, u64 cap) {
    if (!n || !count || n > (1 << 26) || faces.size() < 2)
        return 0;
    Padded pad{};
    if (!add_edges(&pad, p, n, runs, count)) return 0;
    auto t = std::make_unique<Text>();
    t->edges = pad.edges;
    std::unique_ptr<Run, decltype(&free)> ownedRuns(pad.runs, free);
    std::unique_ptr<u8, decltype(&free)> ownedBytes(pad.bytes, free);
    if (pad.bytes) {
        p = pad.bytes; runs = pad.runs;
        n += pad.edges.count * 3; count += pad.edges.count;
    }
    auto s = wide(p, n);
    if (s.empty())
        return 0;
    for (u32 i = 0; i < n; i++)
        if ((p[i] & 192) != 128) {
            t->bytes.push_back(i);
            if (p[i] >= 240)
                t->bytes.push_back(i);
        }
    t->bytes.push_back(n);
    if (t->bytes.size() != s.size() + 1)
        return 0;
    auto &layout = t->layout;
    if (FAILED(factory->CreateTextLayout(s.data(), s.size(), faces[1].format, std::max(1.f, width), 1e8f,
                                         &layout)))
        return 0;
    if (how & 2)
        layout->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP);
    else
        layout->SetWordWrapping(DWRITE_WORD_WRAPPING_EMERGENCY_BREAK);
    if (tab > 0)
        layout->SetIncrementalTabStop(tab);
    u32 from = 0;
    bool marked = false;
    for (u32 k = 0; k < count; k++) {
        auto &r = runs[k];
        if (!r.font || r.font >= faces.size() || r.to > n)
            return 0;
        auto &f = faces[r.font];
        u32 end = t->units(r.to);
        if (end <= from)
            continue;
        DWRITE_TEXT_RANGE range{from, end - from};
        layout->SetFontFamilyName(f.name.c_str(), range);
        layout->SetFontSize(f.size, range);
        layout->SetFontWeight(f.weight, range);
        layout->SetFontStyle(f.style, range);
        if (r.box_w > 0) {
            auto box = new Inline(r);
            layout->SetInlineObject(box, range);
            box->Release();
        }
        if (!t->colors.empty() && t->colors.back() != r.rgba)
            marked = !marked;
        if (marked)
            layout->SetDrawingEffect(&apart, range);
        t->ends.push_back(end);
        t->colors.push_back(r.rgba);
        from = end;
    }
    UINT32 total = 0;
    DWRITE_TEXT_METRICS measure{};
    if (FAILED(layout->GetMetrics(&measure)))
        return 0;
    total = measure.lineCount;
    vector<DWRITE_LINE_METRICS> metrics(total);
    if (!total || FAILED(layout->GetLineMetrics(metrics.data(), total, &total)))
        return 0;
    // Wine 9 leaves the hit tests unimplemented. Cluster widths come
    // from the same DirectWrite layout as the glyphs, including ligatures.
    vector<DWRITE_CLUSTER_METRICS> clusters(s.size());
    UINT32 countClusters = 0;
    if (FAILED(layout->GetClusterMetrics(clusters.data(), clusters.size(), &countClusters)))
        return 0;
    float advance = 0;
    for (u32 i = 0; i < countClusters; i++) {
        auto &c = clusters[i];
        for (u32 j = 0; j < c.length; j++)
            t->advances.push_back(advance);
        advance += c.width;
    }
    t->advances.push_back(advance);
    if (t->advances.size() != s.size() + 1)
        return 0;
    // The emergency wrapper uses cluster starts as candidate breaks.
    // Merge each spacer with its neighbor there, leaving actual caret
    // advances untouched even if a single cell overflows the column.
    vector<float> breaks;
    if (pad.bytes && !(how & 2)) {
        breaks = t->advances;
        for (u32 k=0; k<count; ++k) {
            if (!runs[k].lead && !runs[k].trail) continue;
            u32 end=t->units(runs[k].to);
            if (runs[k].lead && end) breaks[end]=breaks[end-1];
            if (runs[k].trail && end>=2) breaks[end-1]=breaks[end-2];
        }
    }
    float y = 0;
    u32 pos = 0, run = 0;
    for (auto &m : metrics) {
        if (!m.length || pos + m.length > s.size())
            break;
        DWRITE_HIT_TEST_METRICS hit{};
        float left = 0, top;
        u32 end = pos + m.length - m.trailingWhitespaceLength;
        if (end > pos && FAILED(layout->HitTestTextPosition(end - 1, TRUE, &left, &top, &hit)))
            left = t->advances[end] - t->advances[pos];
        // Some DirectWrite hosts report one over-wide row for an
        // unbroken token. Break only between clusters, and use the same
        // origin in drawing, hit testing, selection and export.
        u32 next=pos+m.length;
        for (u32 start=pos;start<next;) {
            u32 stop=next;
            float origin=t->advances[start]-t->advances[pos];
            if (!(how&2) && width>0 && left-origin>width+0.5f && start<end) {
                const auto &a=breaks.empty() ? t->advances : breaks;
                auto it=std::upper_bound(a.begin()+start,a.begin()+end+1,a[start]+width);
                if (it!=a.begin()+end+1) {
                    auto first=std::lower_bound(a.begin()+start,it,*(it-1));
                    stop=(first==a.begin()+start ? it : first)-a.begin();
                }
            }
            float length=stop==next ? left-origin : t->advances[stop]-t->advances[start];
            Line line{t->bytes[start], t->bytes[stop], 0, 0, length, 0, 0};
            while (run < count && runs[run].to <= line.from) ++run;
            for (u32 k = run; k < count; ++k) {
                line.up = std::max(line.up, runs[k].box_up);
                line.down = std::max(line.down, runs[k].box_down);
                if (runs[k].to >= line.to) break;
            }
            line.from = source_offset(&t->edges, line.from);
            line.to = source_offset(&t->edges, line.to);
            if (t->lines.size() < cap) out[t->lines.size()] = line;
            t->lines.push_back(line);
            t->top.push_back(y);
            t->bases.push_back(y+m.baseline);
            t->slices.push_back(start==pos && stop==next ? -1.f : origin);
            start=stop;
        }
        y += m.height;
        pos += m.length;
    }
    auto rows = t->lines.size();
    return (u64(keep(std::move(t))) << 32) | rows;
}
extern "C" void smt_drop(u32 id) { texts.erase(id); }
extern "C" u64 smt_live() { return texts.size(); }
extern "C" u64 smt_lines(u32 id, Line *out, u64 cap) {
    auto t = lookup(id);
    if (!t)
        return 0;
    std::copy_n(t->lines.begin(), std::min<size_t>(cap, t->lines.size()), out);
    return t->lines.size();
}
extern "C" float smt_caret(u32 id, u32 i, u32 at) {
    auto t = lookup(id);
    if (!t || i >= t->lines.size())
        return 0;
    auto &line = t->lines[i];
    if (at >= line.to) {
        u32 start = t->units(layout_offset(&t->edges, line.from, 1));
        u32 end = t->units(layout_offset(&t->edges, line.to, 0));
        if (end <= start) return 0;
        DWRITE_HIT_TEST_METRICS hit{};
        float x = 0, y;
        if (t->slices[i] < 0 && SUCCEEDED(t->layout->HitTestTextPosition(end - 1, TRUE, &x, &y, &hit)) &&
            hit.length && std::isfinite(x))
            return x;
        return t->advances[end] - t->advances[start];
    }
    DWRITE_HIT_TEST_METRICS hit{};
    float x = 0, y;
    u32 offset = t->units(layout_offset(&t->edges, std::max(line.from, at), 0));
    if (t->slices[i]>=0 || FAILED(t->layout->HitTestTextPosition(offset, FALSE, &x, &y, &hit)) || !hit.length || !std::isfinite(x))
        return t->advances[offset] - t->advances[t->units(layout_offset(&t->edges, line.from, 1))];
    return x;
}
extern "C" u32 smt_at(u32 id, u32 i, float x) {
    auto t = lookup(id);
    if (!t || i >= t->lines.size())
        return 0;
    BOOL trailing = FALSE, inside = FALSE;
    DWRITE_HIT_TEST_METRICS hit{};
    if (t->slices[i]>=0 || FAILED(t->layout->HitTestPoint(x, t->top[i] + .5f, &trailing, &inside, &hit)) ||
        !hit.length || u64(hit.textPosition) + hit.length >= t->bytes.size()) {
        auto &line = t->lines[i];
        u32 first = t->units(layout_offset(&t->edges, line.from, 1)), end = t->units(layout_offset(&t->edges, line.to, 0));
        const auto &a = t->advances;
        float target = x + a[first];
        auto after = std::upper_bound(a.begin() + first, a.begin() + end, target);
        if (after == a.begin() + first)
            return line.from;
        u32 k = after - a.begin();
        if (target < (a[k - 1] + a[k]) * .5f) {
            k = std::lower_bound(a.begin() + first, after, a[k - 1]) - a.begin();
        }
        return source_offset(&t->edges, t->bytes[k]);
    }
    u32 pos = hit.textPosition + (trailing ? hit.length : 0);
    return pos < t->bytes.size() ? source_offset(&t->edges, t->bytes[pos]) : t->lines[i].to;
}
extern "C" u64 smt_spans(u32 id, u32 i, u32 from, u32 to, float *out, u64 cap) {
    auto t = lookup(id);
    if (!t || i >= t->lines.size() || cap < 2)
        return 0;
    from = std::max(from, t->lines[i].from);
    to = std::min(to, t->lines[i].to);
    if (to <= from)
        return 0;
    DWRITE_HIT_TEST_METRICS hits[32];
    UINT32 count = 0;
    u32 begin = t->units(layout_offset(&t->edges, from, 0)), end = t->units(layout_offset(&t->edges, to, 0));
    if (t->slices[i]>=0 || FAILED(t->layout->HitTestTextRange(begin, end - begin, 0, 0, hits, 32,
                                           &count)) || !count) {
        out[0] = smt_caret(id, i, from);
        out[1] = smt_caret(id, i, to);
        return 2;
    }
    u32 n = 0;
    for (u32 j = 0; j < count && n + 2 <= cap; j++) {
        out[n++] = hits[j].left;
        out[n++] = hits[j].left + hits[j].width;
    }
    return n;
}

// The page positions each prepared line separately. Only draw glyphs
// whose baseline belongs to that line, into the CPU bitmap.
extern void pdf_glyphs(const DWRITE_GLYPH_RUN &,float,float,float,u32,bool mirror=false);
struct Renderer final : IDWriteTextRenderer {
    IDWriteBitmapRenderTarget *bitmap = nullptr;
    Text *text = nullptr;
    bool paper=false, direct=false;
    float base = 0, scale = 1;
    // Where the target starts on the page, in pixels.
    LONG left = 0, up = 0;
    void formula(const vector<Glyph> &glyphs, float x, float y) {
        auto face = math_face().face.Get();
        if (!face) return;
        Microsoft::WRL::ComPtr<IDWriteBitmapRenderTarget> layer;
        SIZE capacity{};
        for (const auto &g : glyphs) {
            BYTE alpha = g.rgba & 255;
            if (!alpha) continue;
            MathSize font(g.font);
            UINT16 id = g.glyph;
            float advance = 0;
            DWRITE_GLYPH_OFFSET offset{};
            DWRITE_GLYPH_RUN run{face, font.size, 1, &id, &advance, &offset, FALSE, 0};
            float a = x + g.x, b = y - g.y;
            if (paper) pdf_glyphs(run, a, b, scale / 2, g.rgba, font.mirror);
            run.fontEmSize *= scale;
            float pen = a * scale - left, baseline = b * scale - up;
            auto target = bitmap;
            LONG l = 0, t = 0, w = 0, h = 0;
            if (alpha < 255) {
                // DirectWrite takes RGB. Draw over a copy of the pixels under
                // this glyph, then blend the result back at the requested alpha.
                float box[4];
                SIZE size{};
                if (!smt_glyph_boxes(g.font, g.glyph, 1, box, 4) || FAILED(bitmap->GetSize(&size))) continue;
                auto em = run.fontEmSize;
                l = std::max(0L, LONG(std::floor(pen + em * (font.mirror ? -box[2] : box[0]))) - 2);
                t = std::max(0L, LONG(std::floor(baseline - em * box[3])) - 2);
                w = std::min(size.cx, LONG(std::ceil(pen + em * (font.mirror ? -box[0] : box[2]))) + 2) - l;
                h = std::min(size.cy, LONG(std::ceil(baseline - em * box[1])) + 2) - t;
                if (w <= 0 || h <= 0) continue;
                if (!layer || capacity.cx < w || capacity.cy < h) {
                    if (FAILED(interop->CreateBitmapRenderTarget(nullptr, w, h, &layer))) continue;
                    layer->SetPixelsPerDip(1);
                    capacity = {w, h};
                }
                target = layer.Get();
                if (!BitBlt(target->GetMemoryDC(), 0, 0, w, h, bitmap->GetMemoryDC(), l, t, SRCCOPY)) continue;
                GdiFlush();
                pen -= l;
                baseline -= t;
            }
            // Reflect around this pen. Blood already reversed the positions.
            DWRITE_MATRIX flip{-1, 0, 0, 1, 2 * pen, 0};
            if (font.mirror) target->SetCurrentTransform(&flip);
            target->DrawGlyphRun(pen, baseline, DWRITE_MEASURING_MODE_NATURAL, &run, params,
                                 RGB(g.rgba >> 24, g.rgba >> 16, g.rgba >> 8), nullptr);
            if (font.mirror) target->SetCurrentTransform(nullptr);
            if (alpha < 255) {
                GdiAlphaBlend(bitmap->GetMemoryDC(), l, t, w, h, target->GetMemoryDC(), 0, 0, w, h,
                              {AC_SRC_OVER, 0, alpha, 0});
                GdiFlush();
            }
        }
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **out) override {
        *out = nullptr;
        if (id != IID_IUnknown && id != __uuidof(IDWriteTextRenderer) && id != __uuidof(IDWritePixelSnapping))
            return E_NOINTERFACE;
        *out = this;
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return 1; }
    ULONG STDMETHODCALLTYPE Release() override { return 1; }
    HRESULT STDMETHODCALLTYPE IsPixelSnappingDisabled(void *, BOOL *v) override {
        *v = TRUE;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetCurrentTransform(void *, DWRITE_MATRIX *m) override {
        *m = {1, 0, 0, 1, 0, 0};
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetPixelsPerDip(void *, float *v) override {
        *v = scale;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE DrawGlyphRun(void *, float x, float y, DWRITE_MEASURING_MODE mode,
                                           const DWRITE_GLYPH_RUN *run,
                                           const DWRITE_GLYPH_RUN_DESCRIPTION *desc, IUnknown *) override {
        if (std::abs(y - base) > .5f)
            return S_OK;
        size_t i = std::upper_bound(text->ends.begin(), text->ends.end(), desc ? desc->textPosition : 0) -
                   text->ends.begin();
        u32 c = i < text->colors.size() ? text->colors[i] : 255;
        if (!(c & 255))
            return S_OK;
        if (paper) pdf_glyphs(*run,x,y,scale/2,c);
        // Wine 9 scales the em size but leaves origins and advances
        // unscaled at 2x. Give the target physical pixels throughout.
        DWRITE_GLYPH_RUN physical = *run;
        physical.fontEmSize *= scale;
        vector<float> advances(run->glyphCount);
        vector<DWRITE_GLYPH_OFFSET> offsets(run->glyphCount);
        for (u32 k = 0; k < run->glyphCount; k++) {
            if (run->glyphAdvances)
                advances[k] = run->glyphAdvances[k] * scale;
            if (run->glyphOffsets)
                offsets[k] = {run->glyphOffsets[k].advanceOffset * scale,
                              run->glyphOffsets[k].ascenderOffset * scale};
        }
        if (run->glyphAdvances)
            physical.glyphAdvances = advances.data();
        physical.glyphOffsets = offsets.data();
        return bitmap->DrawGlyphRun(x * scale - left, y * scale - up, mode, &physical, params,
                                    RGB(c >> 24, c >> 16, c >> 8), nullptr);
    }
    HRESULT STDMETHODCALLTYPE DrawUnderline(void *, float, float, const DWRITE_UNDERLINE *,
                                            IUnknown *) override {
        return E_NOTIMPL;
    }
    HRESULT STDMETHODCALLTYPE DrawStrikethrough(void *, float, float, const DWRITE_STRIKETHROUGH *,
                                                IUnknown *) override {
        return E_NOTIMPL;
    }
    HRESULT STDMETHODCALLTYPE DrawInlineObject(void *, float, float, IDWriteInlineObject *, BOOL, BOOL,
                                               IUnknown *) override {
        return S_OK;
    }
};
// All drawing is serialized on the UI thread. Keep one spare surface;
// a nested print or headless render gets its own target while this is busy.
struct Spare {
    IDWriteBitmapRenderTarget *bitmap = nullptr;
    int w = 0, h = 0;
    ~Spare() { if (bitmap) bitmap->Release(); }
};
static Spare spare, scratch;
// The map is local to the UI thread. Each window releases its target on
// resize or close. A nested export still obtains a separate print surface.
static auto &targets() {
    static auto *table=new std::map<void *,IDWriteBitmapRenderTarget *>;
    return *table;
}
u8 *open_pixels(int w,int h) {
    IDWriteBitmapRenderTarget *target=nullptr;
    if (!interop || !params || h<2 || FAILED(interop->CreateBitmapRenderTarget(nullptr,w,h,&target))) return nullptr;
    HDC dc=target->GetMemoryDC();
    DIBSECTION dib{};
    if (GetObjectW(GetCurrentObject(dc,OBJ_BITMAP),sizeof dib,&dib)==sizeof dib &&
        dib.dsBm.bmBits && dib.dsBm.bmBitsPixel==32 && dib.dsBm.bmWidthBytes==4*w &&
        dib.dsBm.bmHeight==h && dib.dsBmih.biCompression==BI_RGB) {
        // GetObject can report a positive biHeight for a top-down DIB.
        // Check channel order and orientation before exposing the pointer.
        auto pixels=static_cast<u8 *>(dib.dsBm.bmBits);
        if (SetPixelV(dc,0,0,RGB(1,2,3)) && SetPixelV(dc,0,h-1,RGB(9,8,7)) && GdiFlush() &&
            pixels[0]==3 && pixels[1]==2 && pixels[2]==1 && pixels[4ULL*w*(h-1)]==7) {
            targets()[pixels]=target;
            return pixels;
        }
    }
    target->Release();
    return nullptr;
}
void close_pixels(u8 *pixels) {
    auto it=targets().find(pixels);
    if (it==targets().end()) return;
    it->second->Release();
    targets().erase(it);
}
extern "C" void *begin_text(int w, int h, float scale, void *pixels) {
    if (!interop || !params)
        return nullptr;
    auto r = new Renderer();
    r->scale = scale;
    if (auto it=targets().find(pixels);it!=targets().end()) {
        r->direct=true;
        r->bitmap=it->second;
        r->bitmap->SetPixelsPerDip(1);
        return r;
    }
    if (spare.bitmap && spare.w == w && spare.h == h) {
        r->bitmap = spare.bitmap;
        spare.bitmap = nullptr;
    } else if (FAILED(interop->CreateBitmapRenderTarget(nullptr, w, h, &r->bitmap))) {
        delete r;
        return nullptr;
    }
    r->bitmap->SetPixelsPerDip(1);
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), w, -h, 1, 32, BI_RGB};
    SetDIBitsToDevice(r->bitmap->GetMemoryDC(), 0, 0, w, h, 0, 0, 0, h, pixels, &info, DIB_RGB_COLORS);
    return r;
}
extern "C" void draw_text(void *context, u32 id, u32 line, float x, float y, float l, float top, float w,
                          float h) {
    auto r = static_cast<Renderer *>(context);
    auto t = lookup(id);
    if (!r || !t || (t->layout ? line >= t->bases.size() : line != 0))
        return;
    SIZE size{};
    r->bitmap->GetSize(&size);
    auto across = [&](float v) { return LONG(std::clamp(v * r->scale, 0.f, float(size.cx))); };
    auto down = [&](float v) { return LONG(std::clamp(v * r->scale, 0.f, float(size.cy))); };
    RECT box{across(l), down(top), across(l + w), down(top + h)};
    // Slanted and stacked glyphs may reach past the line's own box.
    // `row.up` and `row.down` only measure boxes in the line, not its letters.
    RECT ink;
    if (t->formula) {
        auto &f = *t->formula;
        ink = {across(x + f.left - 2), down(y + f.top - 2),
               across(x + f.right + 2), down(y + f.bottom + 2)};
    } else {
        const Line &row = t->lines[line];
        float reach = 2 * std::max({t->bases[line] - t->top[line], row.up, row.down});
        ink = {across(x + std::min(0.f, row.x) - reach), down(y - reach),
               across(x + std::max(0.f, row.x) + row.width + reach), down(y + reach)};
    }
    bool cut = ink.left < box.left || ink.top < box.top || ink.right > box.right || ink.bottom > box.bottom;
    if (t->layout && t->slices[line] >= 0) {
        box.left = std::max(box.left, across(x));
        box.right = std::min(box.right, across(x + t->lines[line].width));
        x -= t->slices[line];
        cut = true;
    }
    box = {std::max(box.left, ink.left), std::max(box.top, ink.top),
           std::min(box.right, ink.right), std::min(box.bottom, ink.bottom)};
    if (box.left >= box.right || box.top >= box.bottom)
        return;
    r->text = t;
    r->base = y;
    // The bitmap target does not promise to follow the clip of its DC. A line
    // that reaches past its clip is drawn beside the page and only the part
    // inside is copied back.
    int bw = box.right - box.left, bh = box.bottom - box.top;
    if (cut && (!scratch.bitmap || scratch.w < bw || scratch.h < bh)) {
        int nw = std::max(bw, scratch.w), nh = std::max(bh, scratch.h);
        IDWriteBitmapRenderTarget *larger = nullptr;
        if (FAILED(interop->CreateBitmapRenderTarget(nullptr, nw, nh, &larger)))
            return;
        larger->SetPixelsPerDip(1);
        if (scratch.bitmap) scratch.bitmap->Release();
        scratch.bitmap = larger;
        scratch.w = nw;
        scratch.h = nh;
    }
    auto page = r->bitmap;
    if (cut) {
        BitBlt(scratch.bitmap->GetMemoryDC(), 0, 0, bw, bh, page->GetMemoryDC(), box.left, box.top, SRCCOPY);
        GdiFlush();
        r->bitmap = scratch.bitmap;
        r->left = box.left;
        r->up = box.top;
    }
    if (t->layout) t->layout->Draw(nullptr, r, x, y - t->bases[line]);
    else r->formula(t->formula->glyphs, x, y);
    if (cut) {
        r->bitmap = page;
        r->left = r->up = 0;
        BitBlt(page->GetMemoryDC(), box.left, box.top, bw, bh, scratch.bitmap->GetMemoryDC(), 0, 0, SRCCOPY);
        GdiFlush();
    }
}
extern "C" void end_text(void *context, int w, int h, u8 *pixels) {
    auto r = static_cast<Renderer *>(context);
    if (!r)
        return;
    if (r->direct) {
        GdiFlush();
        make_opaque(pixels,size_t(w)*h);
        delete r;
        return;
    }
    HDC dc = r->bitmap->GetMemoryDC();
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), w, -h, 1, 32, BI_RGB};
    GetDIBits(dc, (HBITMAP)GetCurrentObject(dc, OBJ_BITMAP), 0, h, pixels, &info, DIB_RGB_COLORS);
    make_opaque(pixels,size_t(w)*h);
    if (spare.bitmap) spare.bitmap->Release();
    spare.bitmap = r->bitmap;
    spare.w = w;
    spare.h = h;
    delete r;
}

extern "C" u64 smt_word(const u8 *p, u64 n, u32 at) {
    if (at >= n)
        return 0;
    auto word = wide(p, n);
    vector<WORD> types(word.size());
    if (word.empty() || !GetStringTypeW(CT_CTYPE1, word.data(), word.size(), types.data()))
        return 0;
    auto member = [&](size_t i) { return (types[i] & (C1_ALPHA | C1_DIGIT)) || word[i] == '_'; };
    while (at && (p[at] & 192) == 128)
        at--;
    size_t a = wide(p, at).size(), b = a + 1;
    if (a >= word.size())
        return 0;
    if (member(a)) {
        while (a && member(a - 1))
            a--;
        while (b < word.size() && member(b))
            b++;
    } else if (IS_HIGH_SURROGATE(word[a]))
        b++;
    return (u64(utf8(word.data(), a).size()) << 32) | utf8(word.data(), b).size();
}

extern "C" HDC paper_dc(void *context, float scale) {
    auto renderer = static_cast<Renderer *>(context);
    renderer->scale = scale;
    renderer->paper=true;
    return renderer->bitmap->GetMemoryDC();
}

extern "C" float paper_offset(u32 id, u32 line, u32 byte) {
    auto text = lookup(id);
    if (!text || line >= text->lines.size()) return 0;
    const auto &row = text->lines[line];
    return smt_caret(id,line,row.from + std::min(byte, row.to-row.from));
}
