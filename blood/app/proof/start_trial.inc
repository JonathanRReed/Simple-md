// Measurement copy only. This runs on the existing renderer preparation queue.
static void try_first_page(UiMetal *m) {
    if (!getenv("SMD_PREPARE_PAGE")) return;
    pw=1800; ph=1640;
    size_t stride=(4*pw+63)&~63ul;
    spare[0].surface=new_surface(stride);
    if (spare[0].surface) {
        spare[0].frame.w=pw;
        spare[0].frame.h=ph;
        if (!IOSurfaceLock(spare[0].surface,0,NULL)) {
            memset(IOSurfaceGetBaseAddress(spare[0].surface),0,stride*ph);
            IOSurfaceUnlock(spare[0].surface,0,NULL);
        }
    }
    CTFontRef font=CTFontCreateWithName(CFSTR("Charter"),19,NULL);
    if (!font) return;
    uint32_t index=font_id_for_ctfont(m,font);
    for (UniChar c=32;c<127;c++) {
        CGGlyph g;
        if (CTFontGetGlyphsForCharacters(font,&c,&g,1))
            for (int bin=0;bin<4;bin++) atlas_lookup_or_raster(m,font,index,g,bin,false);
    }
    CFRelease(font);
}
