// CPU painter's BGRA bank. Offsets stay valid until the next upload or release.
typedef struct { unsigned offset, w, h; } Photo;
static Photo photos[4096];
static uint8_t *bank;
static size_t bank_len;
uint64_t blood_ui_image_release(uint64_t host, uint64_t id) {
    (void)host;
    if (!id || id >= 4096 || !photos[id].w) return 0;
    Photo p = photos[id];
    unsigned n = p.w * p.h * 4;
    bank_len -= n;
    memmove(bank + p.offset, bank + p.offset + n, bank_len - p.offset);
    for (unsigned j = 1; j < 4096; j++)
        if (photos[j].offset > p.offset) photos[j].offset -= n;
    photos[id] = (Photo){0};
    if (!bank_len) {
        free(bank);
        bank = NULL;
    }
    return 1;
}
uint64_t blood_ui_image(uint64_t host, uint64_t id, const uint8_t *rgba, uint64_t len, uint64_t w, uint64_t h) {
    if (!id)
        for (id = 1; id < 4096 && photos[id].w; id++) {}
    if (!w || !h || w > 16384 || h > 16384 || len < 4 * w * h || id >= 4096) return 0;
    size_t n = 4 * w * h;
    if (n + bank_len > 128 * 1024 * 1024) return 0;
    blood_ui_image_release(host, id);
    uint8_t *next = realloc(bank, bank_len + n);
    if (!next) return 0;
    bank = next;
    photos[id] = (Photo){bank_len, w, h};
    for (size_t k = 0; k < n; k += 4) {
        uint8_t *p = bank + bank_len + k;
        p[0] = rgba[k + 2];
        p[1] = rgba[k + 1];
        p[2] = rgba[k];
        p[3] = rgba[k + 3];
    }
    bank_len += n;
    return id;
}
