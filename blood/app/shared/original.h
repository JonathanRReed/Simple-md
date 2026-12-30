#pragma once
#include <stdint.h>
#include <string.h>

// Only after the normal decoder accepts these same bytes. Unknown chunks,
// metadata and trailing bytes all take the existing pixels-only path.
static uint32_t image_be32(const uint8_t *p) {
    return (uint32_t)p[0]<<24 | (uint32_t)p[1]<<16 | (uint32_t)p[2]<<8 | p[3];
}
static uint32_t image_le32(const uint8_t *p) {
    return (uint32_t)p[3]<<24 | (uint32_t)p[2]<<16 | (uint32_t)p[1]<<8 | p[0];
}
static const char *original_image(const uint8_t *p,size_t n) {
    if (n<14) return NULL;
    if (!memcmp(p,"\211PNG\r\n\032\n",8)) {
        for (size_t i=8;n-i>=12;) {
            const uint8_t *tag=p+i+4;
            size_t len=image_be32(p+i);
            if (len>n-i-12) return NULL;
            i+=len+12;
            if (!memcmp(tag,"IEND",4)) return i==n && !len ? "png" : NULL;
            if (memcmp(tag,"IHDR",4) && memcmp(tag,"IDAT",4) && memcmp(tag,"PLTE",4) &&
                memcmp(tag,"tRNS",4) && memcmp(tag,"gAMA",4) && memcmp(tag,"sRGB",4) &&
                memcmp(tag,"cHRM",4) && memcmp(tag,"pHYs",4) && memcmp(tag,"acTL",4) &&
                memcmp(tag,"fcTL",4) && memcmp(tag,"fdAT",4)) return NULL;
        }
    } else if (p[0]==255 && p[1]==216) {
        // Allow the bare JFIF header. Reject all other APP markers and
        // comments, including ones between progressive scans.
        for (size_t i=2;i+1<n;i++) {
            if (p[i]!=255) continue;
            uint8_t marker=p[i+1];
            if (marker==217) return i+2==n ? "jpeg" : NULL;
            if (marker==224) {
                if (n-i<18 || memcmp(p+i+2,"\0\020JFIF\0",7) || p[i+16] || p[i+17]) return NULL;
                i+=17;
            } else if ((marker>=225 && marker<=239) || marker==254) return NULL;
        }
    } else if (!memcmp(p,"GIF87a",6) || !memcmp(p,"GIF89a",6)) {
        size_t i=13;
        if (p[10]&128) i+=6u<<(p[10]&7);
        while (i<n) {
            uint8_t tag=p[i++];
            if (tag==59) return i==n ? "gif" : NULL;
            if (tag==44 && n-i>=10) {
                uint8_t flags=p[i+8];
                i+=10;
                if (flags&128) i+=6u<<(flags&7);
            } else if (tag==33 && i<n) {
                uint8_t type=p[i++];
                if (type==255) {
                    if (n-i<17 || memcmp(p+i,"\013NETSCAPE2.0\003\001",14) || p[i+16]) return NULL;
                } else if (type!=249 || n-i<6 || p[i]!=4 || p[i+5]) return NULL;
            } else return NULL;
            while (i<n && p[i]) i+=1+p[i];
            if (i>=n) return NULL;
            i++;
        }
    } else if (!memcmp(p,"RIFF",4) && !memcmp(p+8,"WEBP",4) && image_le32(p+4)==n-8) {
        size_t i=12;
        while (n-i>=8) {
            const uint8_t *tag=p+i;
            size_t len=image_le32(tag+4);
            if (len+(len&1)>n-i-8) return NULL;
            if (memcmp(tag,"VP8 ",4) && memcmp(tag,"VP8L",4) && memcmp(tag,"ALPH",4) &&
                memcmp(tag,"ANIM",4) && memcmp(tag,"ANMF",4) && memcmp(tag,"VP8X",4)) return NULL;
            i+=8+len+(len&1);
        }
        return i==n ? "webp" : NULL;
    } else if (!memcmp(p+4,"ftypavif",8) || !memcmp(p+4,"ftypavis",8)) {
        // HEIF item information identifies EXIF and XMP before their
        // payload, even for split extents. Reject opaque extension boxes.
        for (size_t i=0;i+4<=n;i++) {
            if (!memcmp(p+i,"Exif",4) || !memcmp(p+i,"EXIF",4) || !memcmp(p+i,"mime",4) ||
                !memcmp(p+i,"uuid",4) || !memcmp(p+i,"xml ",4) || !memcmp(p+i,"XMP",3) ||
                !memcmp(p+i,"GPS",3) || !memcmp(p+i,"loci",4) || !memcmp(p+i,"udta",4)) return NULL;
        }
        size_t i=0;
        while (n-i>=8) {
            size_t len=image_be32(p+i);
            if (len<8 || len>n-i) return NULL;
            i+=len;
        }
        if (i==n) return "avif";
    }
    return NULL;
}
