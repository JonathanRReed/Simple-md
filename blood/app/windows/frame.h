#pragma once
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
