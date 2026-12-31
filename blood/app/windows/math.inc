// Blood reads six tables from a single SFNT. Ask DirectWrite for the selected
// face's tables, since Cambria Math shares a collection with other faces.
struct MathFace {
    Microsoft::WRL::ComPtr<IDWriteFontFace> face;
    wstring name;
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
                SUCCEEDED(font->CreateFontFace(&face)) && tables()) {
                name = family;
                return;
            }
        }
        face.Reset();
        data.clear();
    }
};

static const MathFace &math_face() {
    static MathFace math;
    return math;
}

extern "C" u64 smt_font_file(u32 font, u8 *out, u64 cap) {
    if (!font || font >= faces.size() || faces[font].name != math_face().name) return 0;
    const auto &data = math_face().data;
    if (cap >= data.size()) memcpy(out, data.data(), data.size());
    return data.size();
}

extern "C" u64 smt_glyph_boxes(u32 font, u32 from, u32 count, float *out, u64 cap) {
    if (!font || font >= faces.size() || faces[font].name != math_face().name || cap < 4ULL * count) return 0;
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
