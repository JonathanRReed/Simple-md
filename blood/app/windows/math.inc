// Blood reads six tables from a single SFNT. Ask DirectWrite for the selected
// face's tables, since Cambria Math shares a collection with other faces.
struct MathFace {
    Microsoft::WRL::ComPtr<IDWriteFontFace> face;
    vector<u8> data;

    bool tables() {
        constexpr const char *tags[] = {"MATH", "cmap", "head", "hhea", "hmtx", "maxp"};
        data.assign(12 + 16 * std::size(tags), 0);
        data[1] = 1;
        data[5] = std::size(tags);
        size_t record = 12;
        for (auto tag : tags) {
            UINT32 key, length;
            memcpy(&key, tag, 4);
            const void *bytes;
            void *context;
            BOOL exists;
            if (FAILED(face->TryGetFontTable(key, &bytes, &length, &context, &exists)) || !exists)
                return false;
            bool valid = length && data.size() + length <= 16u << 20;
            if (valid) {
                UINT32 entry[] = {key, 0, _byteswap_ulong(data.size()), _byteswap_ulong(length)};
                memcpy(data.data() + record, entry, sizeof entry);
                record += sizeof entry;
                size_t offset = data.size();
                data.resize(offset + ((length + 3) & ~3u));
                memcpy(data.data() + offset, bytes, length);
            }
            face->ReleaseFontTable(context);
            if (!valid) return false;
        }
        return true;
    }

    MathFace() {
        using Microsoft::WRL::ComPtr;
        ComPtr<IDWriteFontCollection> fonts;
        if (FAILED(factory->GetSystemFontCollection(&fonts))) return;
        for (auto family : {L"Cambria Math", L"STIX Two Math", L"DejaVu Math TeX Gyre"}) {
            UINT32 index;
            BOOL found;
            ComPtr<IDWriteFontFamily> group;
            ComPtr<IDWriteFont> font;
            if (SUCCEEDED(fonts->FindFamilyName(family, &index, &found)) && found &&
                SUCCEEDED(fonts->GetFontFamily(index, &group)) &&
                SUCCEEDED(group->GetFirstMatchingFont(DWRITE_FONT_WEIGHT_NORMAL, DWRITE_FONT_STRETCH_NORMAL,
                                                       DWRITE_FONT_STYLE_NORMAL, &font)) &&
                SUCCEEDED(font->CreateFontFace(&face)) && tables()) return;
        }
        face.Reset();
        data.clear();
    }
};

static const MathFace &math_face() {
    static MathFace math;
    return math;
}

// All formula sizes use one face and never need a DirectWrite layout.
// Keep the size in the handle so nested scripts cannot exhaust the text
// format cache. The high bits distinguish math and reflection, leaving
// 16 fractional bits for sizes up to math.tex.MAX_FONT_SIZE.
struct MathSize {
    static constexpr u32 tag = 0x80000000, flip = 0x40000000;
    static constexpr u32 unit = 65536, limit = 256;
    float size;
    bool mirror;
    explicit MathSize(u32 id) : size((id & ~(tag | flip)) / float(unit)), mirror(id & flip) {}
    static u32 make(float size, bool mirror) {
        if (!(size > 0 && size <= limit) || !math_face().face) return 0;
        return tag | (mirror ? flip : 0) | std::max(1L, std::lround(size * unit));
    }
    static bool valid(u32 id) {
        auto em = id & ~(tag | flip);
        return (id & tag) && em && em <= limit * unit && factory && math_face().face;
    }
};

extern "C" u64 smt_font_file(u32 font, u8 *out, u64 cap) {
    if (!MathSize::valid(font)) return 0;
    const auto &data = math_face().data;
    if (cap >= data.size()) memcpy(out, data.data(), data.size());
    return data.size();
}

extern "C" u64 smt_glyph_boxes(u32 font, u32 from, u32 count, float *out, u64 cap) {
    if (!MathSize::valid(font) || cap < 4ULL * count) return 0;
    auto face = math_face().face.Get();
    if (!face || u64(from) + count > face->GetGlyphCount()) return 0;
    DWRITE_FONT_METRICS metrics;
    face->GetMetrics(&metrics);
    float em = metrics.designUnitsPerEm;
    if (!em) return 0;
    for (u32 i = 0; i < count; ++i, out += 4) {
        UINT16 id = from + i;
        DWRITE_GLYPH_METRICS g;
        if (FAILED(face->GetDesignGlyphMetrics(&id, 1, &g))) return 0;
        out[0] = g.leftSideBearing / em;
        out[1] = (g.verticalOriginY - int(g.advanceHeight) + g.bottomSideBearing) / em;
        out[2] = (int(g.advanceWidth) - g.rightSideBearing) / em;
        out[3] = (g.verticalOriginY - g.topSideBearing) / em;
    }
    return count;
}
