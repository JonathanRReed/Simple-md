#pragma once
#include <emmintrin.h>

// GDI can leave the alpha byte clear. Mark four BGRA pixels opaque at
// a time with the x64 baseline instruction set, including unaligned rows.
inline void make_opaque(u8 *pixels,size_t count) {
    const __m128i alpha=_mm_set1_epi32(0xff000000);
    size_t i=0;
    for (;i+4<=count;i+=4) {
        auto p=reinterpret_cast<__m128i *>(pixels+4*i);
        _mm_storeu_si128(p,_mm_or_si128(_mm_loadu_si128(p),alpha));
    }
    for (;i<count;i++) pixels[4*i+3]=255;
}

// A DirectWrite target may expose its top-down DIB to the CPU painter.
// Keep the old copy path when a driver supplies a different layout.
extern u8 *open_pixels(int,int);
extern void close_pixels(u8 *);
struct FramePixels {
    int width=0, height=0;
    vector<u8> fallback;
    u8 *shared=nullptr;
    FramePixels()=default;
    FramePixels(const FramePixels &)=delete;
    ~FramePixels() { if (shared) close_pixels(shared); }
    void resize(int w,int h) {
        if (w==width && h==height) return;
        if (shared) close_pixels(shared);
        width=w; height=h;
        shared=open_pixels(w,h);
        if (!shared) fallback.resize(size());
        else vector<u8>().swap(fallback);
    }
    u8 *data() { return shared?shared:fallback.data(); }
    u8 operator[](size_t index) { return data()[index]; }
    size_t size() const { return 4ULL*width*height; }
    bool empty() const { return !size(); }
};
