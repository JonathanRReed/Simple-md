#import <Foundation/Foundation.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "editor_buffer.inc"

typedef struct {
    unichar *data;
    size_t len, cap;
} Model;

static void model_init(Model *m, const unichar *src, size_t n) {
    m->cap = n < 256 ? 256 : n * 2;
    m->data = malloc(m->cap * sizeof(unichar));
    if (!m->data) abort();
    if (n) memcpy(m->data, src, n * sizeof(unichar));
    m->len = n;
}

static void model_replace(Model *m, size_t loc, size_t rlen, const unichar *ins, size_t ilen) {
    size_t newlen = m->len - rlen + ilen;
    if (newlen > m->cap) {
        size_t ncap = m->cap ? m->cap * 2 : 256;
        while (ncap < newlen) ncap *= 2;
        m->data = realloc(m->data, ncap * sizeof(unichar));
        if (!m->data) abort();
        m->cap = ncap;
    }
    if (ilen != rlen)
        memmove(m->data + loc + ilen, m->data + loc + rlen, (m->len - loc - rlen) * sizeof(unichar));
    if (ilen) memcpy(m->data + loc, ins, ilen * sizeof(unichar));
    m->len = newlen;
}

static uint64_t rng_state = 0x9e3779b97f4a7c15ULL;
static uint64_t next_u64(void) {
    uint64_t x = rng_state;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    return rng_state = x;
}

static int strict_utf8_valid(const uint8_t *p, size_t n) {
    size_t i = 0;
    while (i < n) {
        uint8_t b0 = p[i];
        if (b0 < 0x80) { i++; continue; }
        if (b0 >= 0xC2 && b0 <= 0xDF) {
            if (i + 1 >= n || (p[i + 1] & 0xC0) != 0x80) return 0;
            i += 2;
        } else if (b0 >= 0xE0 && b0 <= 0xEF) {
            if (i + 2 >= n || (p[i + 1] & 0xC0) != 0x80 || (p[i + 2] & 0xC0) != 0x80) return 0;
            uint32_t cp = ((uint32_t)(b0 & 0x0F) << 12) | ((uint32_t)(p[i + 1] & 0x3F) << 6) | (p[i + 2] & 0x3F);
            if (cp < 0x800 || (cp >= 0xD800 && cp <= 0xDFFF)) return 0;
            i += 3;
        } else if (b0 >= 0xF0 && b0 <= 0xF4) {
            if (i + 3 >= n || (p[i + 1] & 0xC0) != 0x80 || (p[i + 2] & 0xC0) != 0x80 || (p[i + 3] & 0xC0) != 0x80) return 0;
            uint32_t cp = ((uint32_t)(b0 & 0x07) << 18) | ((uint32_t)(p[i + 1] & 0x3F) << 12) |
                          ((uint32_t)(p[i + 2] & 0x3F) << 6) | (p[i + 3] & 0x3F);
            if (cp < 0x10000 || cp > 0x10FFFF) return 0;
            i += 4;
        } else return 0;
    }
    return 1;
}

static int verify_full(UiEditorBuffer *buf, const Model *m, unichar **scratch, size_t *cap) {
    if (buf.length != m->len) return 0;
    if (!m->len) return 1;
    if (m->len > *cap) {
        *cap = m->len + 1024;
        *scratch = realloc(*scratch, *cap * sizeof(unichar));
        if (!*scratch) abort();
    }
    [buf getCharacters:*scratch range:NSMakeRange(0, m->len)];
    return memcmp(*scratch, m->data, m->len * sizeof(unichar)) == 0;
}

static int verify_spots(UiEditorBuffer *buf, const Model *m, size_t pos, size_t ilen) {
    if (buf.length != m->len) return 0;
    if (!m->len) return 1;
    size_t pts[7], n = 0;
    pts[n++] = 0;
    pts[n++] = m->len - 1;
    pts[n++] = m->len / 2;
    if (pos < m->len) pts[n++] = pos;
    if (pos > 0 && pos - 1 < m->len) pts[n++] = pos - 1;
    if (pos + ilen < m->len) pts[n++] = pos + ilen;
    if (pos + ilen > 0 && pos + ilen - 1 < m->len) pts[n++] = pos + ilen - 1;
    for (size_t k = 0; k < n; k++)
        if ([buf characterAtIndex:pts[k]] != m->data[pts[k]]) return 0;
    size_t a = pos > 8 ? pos - 8 : 0;
    size_t b = pos + ilen + 8;
    if (b > m->len) b = m->len;
    if (b > a && b - a <= 128) {
        unichar tmp[128];
        [buf getCharacters:tmp range:NSMakeRange(a, b - a)];
        if (memcmp(tmp, m->data + a, (b - a) * sizeof(unichar)) != 0) return 0;
    }
    return 1;
}

int main(void) {
    @autoreleasepool {
        // Original 100k grapheme-aligned random edit check.
        UiEditorBuffer *buffer = [[UiEditorBuffer alloc] initWithCapacity:0];
        NSMutableString *model = [NSMutableString string];
        NSArray *values = @[@"a", @"", @"猫", @"🐈", @"\r\n", @"e\u0301", @"🍏🥝"];
        uint32_t seed = 72;
        for (NSUInteger i = 0; i < 100000; i++) @autoreleasepool {
            seed = seed * 1664525u + 1013904223u;
            NSUInteger pos = seed % (model.length + 1);
            if (pos < model.length) pos = [model rangeOfComposedCharacterSequenceAtIndex:pos].location;
            NSUInteger len = pos < model.length && i % 2 ? [model rangeOfComposedCharacterSequenceAtIndex:pos].length : 0;
            NSRange r = NSMakeRange(pos, len);
            NSString *s = i % 2033 ? values[seed % values.count] : [@"a" stringByPaddingToLength:9357 withString:@"b" startingAtIndex:0];
            [model replaceCharactersInRange:r withString:s];
            [buffer replaceCharactersInRange:r withString:s];
            if (model.length != buffer.length || ![[buffer copy] isEqualToString:model]) return 1;
            if (![[buffer substringWithRange:NSMakeRange(pos, s.length)] isEqual:s]) return 2;
            if (model.length > 10000) {
                [model deleteCharactersInRange:NSMakeRange(0, model.length)];
                [buffer deleteCharactersInRange:NSMakeRange(0, buffer.length)];
            }
        }
        // Direct UTF-8 init: NULL handling, empty, ASCII, multi-byte, surrogate pairs, invalid sequences, and editing at 0.
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:NULL length:1]) return 10;
        UiEditorBuffer *emptyNull = [[UiEditorBuffer alloc] initWithUTF8Bytes:NULL length:0];
        if (!emptyNull || emptyNull.length != 0) return 11;
        for (NSString *sample in @[@"", @"The cabin stands beside the lake.\n", @"café 猫 🐈 👩🏽‍💻 e\u0301 🍏🥝"]) {
            NSData *utf8 = [sample dataUsingEncoding:NSUTF8StringEncoding];
            UiEditorBuffer *direct = [[UiEditorBuffer alloc] initWithUTF8Bytes:utf8.bytes length:utf8.length];
            if (!direct || direct.length != sample.length || ![[direct copy] isEqualToString:sample]) return 3;
            [direct replaceCharactersInRange:NSMakeRange(0, 0) withString:@"a"];
            if (![[direct copy] isEqualToString:[@"a" stringByAppendingString:sample]]) return 4;
        }
        const uint8_t bad1[] = {0xFF};
        const uint8_t bad2[] = {0xC0, 0xAF};
        const uint8_t bad3[] = {0xED, 0xA0, 0x80};
        const uint8_t bad4[] = {0xF4, 0x90, 0x80, 0x80};
        const uint8_t bad5[] = {0xE2, 0x82};
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad1 length:sizeof(bad1)]) return 5;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad2 length:sizeof(bad2)]) return 6;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad3 length:sizeof(bad3)]) return 7;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad4 length:sizeof(bad4)]) return 8;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad5 length:sizeof(bad5)]) return 9;

        // Boundary UTF-8 codepoints at every alignment offset 0..15 and 20k random byte buffers.
        uint32_t cps[] = {0x0000, 0x0001, 0x007F, 0x0080, 0x00E9, 0x07FF, 0x0800, 0xD7FF, 0xE000, 0xFFFD, 0xFFFF, 0x10000, 0x1F408, 0x10FFFF};
        for (size_t off = 0; off < 16; off++) {
            for (size_t c = 0; c < sizeof(cps) / sizeof(cps[0]); c++) {
                uint8_t bytes[32];
                memset(bytes, 'x', off);
                size_t len = off;
                uint32_t cp = cps[c];
                if (cp < 0x80) bytes[len++] = (uint8_t)cp;
                else if (cp < 0x800) { bytes[len++] = (uint8_t)(0xC0 | (cp >> 6)); bytes[len++] = (uint8_t)(0x80 | (cp & 0x3F)); }
                else if (cp < 0x10000) { bytes[len++] = (uint8_t)(0xE0 | (cp >> 12)); bytes[len++] = (uint8_t)(0x80 | ((cp >> 6) & 0x3F)); bytes[len++] = (uint8_t)(0x80 | (cp & 0x3F)); }
                else { bytes[len++] = (uint8_t)(0xF0 | (cp >> 18)); bytes[len++] = (uint8_t)(0x80 | ((cp >> 12) & 0x3F)); bytes[len++] = (uint8_t)(0x80 | ((cp >> 6) & 0x3F)); bytes[len++] = (uint8_t)(0x80 | (cp & 0x3F)); }
                bytes[len++] = '!';
                NSString *ref = [[NSString alloc] initWithBytes:bytes length:len encoding:NSUTF8StringEncoding];
                UiEditorBuffer *buf = [[UiEditorBuffer alloc] initWithUTF8Bytes:bytes length:len];
                if (!ref || !buf || buf.length != ref.length || ![[buf copy] isEqualToString:ref]) return 12;
            }
        }
        for (int t = 0; t < 20000; t++) @autoreleasepool {
            uint8_t raw[64];
            size_t len = next_u64() % 65;
            static const uint8_t pool[] = {'a', 'z', '\n', 0x00, 0x7F, 0x80, 0x8F, 0x90, 0x9F, 0xA0, 0xBF, 0xC0, 0xC1, 0xC2, 0xDF, 0xE0, 0xE2, 0xED, 0xEF, 0xF0, 0xF4, 0xF5, 0xFF};
            for (size_t i = 0; i < len; i++) {
                uint64_t r = next_u64();
                raw[i] = t % 3 ? pool[r % sizeof(pool)] : (uint8_t)(r & 0xFF);
            }
            int valid = strict_utf8_valid(raw, len);
            UiEditorBuffer *buf = [[UiEditorBuffer alloc] initWithUTF8Bytes:raw length:len];
            if ((valid != 0) != (buf != nil)) return 13;
            if (valid) {
                NSString *ref = [[NSString alloc] initWithBytes:raw length:len encoding:NSUTF8StringEncoding];
                if (!ref || buf.length != ref.length || ![[buf copy] isEqualToString:ref]) return 14;
            }
        }

        // Notes over 4 MB (5 MB mixed UTF-8 and 4 MB ASCII) with edits at start, end, and around the gap.
        const char *chunk = "The quick café fox 猫 🐈 👩🏽‍💻 e\xcc\x81 jumps over 🍏🥝 lazy dogs.\n";
        size_t clen = strlen(chunk), target = 5 * 1024 * 1024 + 12345, bn = 0;
        uint8_t *big = malloc(target + clen);
        if (!big) return 15;
        while (bn < target) { memcpy(big + bn, chunk, clen); bn += clen; }
        UiEditorBuffer *bbuf = [[UiEditorBuffer alloc] initWithUTF8Bytes:big length:bn];
        NSString *bref = [[NSString alloc] initWithBytes:big length:bn encoding:NSUTF8StringEncoding];
        free(big);
        if (!bbuf || !bref || bbuf.length != bref.length) return 16;
        unichar *bunits = malloc(bref.length * sizeof(unichar));
        [bref getCharacters:bunits range:NSMakeRange(0, bref.length)];
        Model bm;
        model_init(&bm, bunits, bref.length);
        free(bunits);
        size_t scap = bm.len + 1024;
        unichar *scratch = malloc(scap * sizeof(unichar));
        if (!verify_full(bbuf, &bm, &scratch, &scap)) return 17;
        NSString *bedits[] = {@"X", @"café 🐈", @"", @"👩🏽‍💻", [@"Z" stringByPaddingToLength:300000 withString:@"é" startingAtIndex:0]};
        size_t bpos[] = {0, 0, 1, 5, bm.len, bm.len / 2, bm.len / 2 - 3, 0, bm.len};
        for (size_t i = 0; i < sizeof(bpos) / sizeof(bpos[0]); i++) {
            size_t pos = bpos[i] > bm.len ? bm.len : bpos[i];
            size_t rlen = (i % 3 == 0 && pos + 7 <= bm.len) ? 7 : (i % 3 == 1 && pos < bm.len) ? 1 : 0;
            NSString *s = bedits[i % (sizeof(bedits) / sizeof(bedits[0]))];
            unichar *ins = malloc((s.length + 1) * sizeof(unichar));
            [s getCharacters:ins range:NSMakeRange(0, s.length)];
            [bbuf replaceCharactersInRange:NSMakeRange(pos, rlen) withString:s];
            model_replace(&bm, pos, rlen, ins, s.length);
            free(ins);
            if (!verify_spots(bbuf, &bm, pos, s.length)) return 18;
        }
        if (!verify_full(bbuf, &bm, &scratch, &scap)) return 19;
        free(bm.data);

        // 1,000,000 random edits from gap=0 including surrogate halves, self-replace, substring-replace, and reallocs.
        const char *init_utf8 = "Start café 猫 🐈 👩🏽‍💻 e\xcc\x81 🍏🥝\r\nEnd";
        UiEditorBuffer *rbuf = [[UiEditorBuffer alloc] initWithUTF8Bytes:(const uint8_t *)init_utf8 length:strlen(init_utf8)];
        NSString *rstr = [[NSString alloc] initWithBytes:init_utf8 length:strlen(init_utf8) encoding:NSUTF8StringEncoding];
        if (!rbuf || !rstr) return 20;
        unichar runits[256];
        [rstr getCharacters:runits range:NSMakeRange(0, rstr.length)];
        Model rm;
        model_init(&rm, runits, rstr.length);
        unichar hi = 0xD83D, lo = 0xDE00;
        NSString *bigIns = [@"a" stringByPaddingToLength:9001 withString:@"é" startingAtIndex:0];
        NSArray<NSString *> *vals = @[@"", @"a", @"xy", @"é", @"e\u0301", @"猫", @"🐈", @"👩🏽‍💻", @"\r\n", @"🍏🥝",
                                      [NSString stringWithCharacters:&hi length:1], [NSString stringWithCharacters:&lo length:1], @"café\n", @"0123456789"];
        unichar *vunits[16];
        size_t vlens[16];
        for (size_t i = 0; i < vals.count; i++) {
            vlens[i] = vals[i].length;
            vunits[i] = malloc((vlens[i] + 1) * sizeof(unichar));
            [vals[i] getCharacters:vunits[i] range:NSMakeRange(0, vlens[i])];
        }
        unichar *bigUnits = malloc(bigIns.length * sizeof(unichar));
        [bigIns getCharacters:bigUnits range:NSMakeRange(0, bigIns.length)];
        size_t last_pos = 0;
        for (size_t step = 0; step < 1000000; step++) {
            uint64_t r = next_u64();
            size_t pos;
            unsigned mode = (unsigned)(r & 7);
            if (!rm.len || mode == 0) pos = 0;
            else if (mode == 1) pos = rm.len;
            else if (mode == 2) {
                size_t d = (size_t)((r >> 8) % 9);
                pos = last_pos + d >= 4 ? last_pos + d - 4 : 0;
                if (pos > rm.len) pos = rm.len;
            } else pos = (size_t)((r >> 8) % (rm.len + 1));
            size_t maxr = rm.len - pos, rlen = 0;
            unsigned dm = (unsigned)((r >> 24) & 7);
            if (maxr) {
                if (dm == 1) rlen = 1;
                else if (dm == 2) rlen = maxr < 16 ? maxr : (size_t)((r >> 32) % 16) + 1;
                else if (dm == 3) rlen = maxr;
                else if (dm > 3) rlen = (size_t)((r >> 32) % (maxr < 64 ? maxr + 1 : 64));
            }
            if (step % 50000 == 12345 && rm.len < 2000) @autoreleasepool {
                unichar *copy = malloc((rm.len + 1) * sizeof(unichar));
                memcpy(copy, rm.data, rm.len * sizeof(unichar));
                size_t cl = rm.len;
                [rbuf replaceCharactersInRange:NSMakeRange(pos, rlen) withString:rbuf];
                model_replace(&rm, pos, rlen, copy, cl);
                free(copy);
            } else if (step % 50000 == 23456 && rm.len >= 4) @autoreleasepool {
                size_t s0 = (size_t)((r >> 40) % rm.len);
                size_t sl = (size_t)((r >> 48) % (rm.len - s0)) + 1;
                if (sl > 64) sl = 64;
                NSString *sub = [rbuf substringWithRange:NSMakeRange(s0, sl)];
                unichar copy[64];
                memcpy(copy, rm.data + s0, sl * sizeof(unichar));
                [rbuf replaceCharactersInRange:NSMakeRange(pos, rlen) withString:sub];
                model_replace(&rm, pos, rlen, copy, sl);
            } else if (step % 50000 == 34567) {
                [rbuf replaceCharactersInRange:NSMakeRange(pos, rlen) withString:bigIns];
                model_replace(&rm, pos, rlen, bigUnits, bigIns.length);
            } else {
                size_t vi = (size_t)((r >> 40) % vals.count);
                [rbuf replaceCharactersInRange:NSMakeRange(pos, rlen) withString:vals[vi]];
                model_replace(&rm, pos, rlen, vunits[vi], vlens[vi]);
            }
            last_pos = pos;
            if (!verify_spots(rbuf, &rm, pos, 1)) return 21;
            if ((step & 4095) == 4095 && !verify_full(rbuf, &rm, &scratch, &scap)) return 22;
            if (rm.len > 12000) {
                [rbuf replaceCharactersInRange:NSMakeRange(100, rbuf.length - 100) withString:@""];
                model_replace(&rm, 100, rm.len - 100, NULL, 0);
            }
        }
        if (!verify_full(rbuf, &rm, &scratch, &scap)) return 23;
        for (size_t i = 0; i < vals.count; i++) free(vunits[i]);
        free(bigUnits);
        free(rm.data);
        free(scratch);
    }
    return 0;
}
