#pragma once
// Build the reader transcript in tree order. An editor has its own UTF-16 mirror.
typedef void (*AppendWords)(void *, const char *, size_t);
static int spoken_labels(const A11yNode *nodes, uint64_t count, const uint8_t *bytes,
                         uint64_t n, void *out, AppendWords append) {
    int first = 1;
    for (uint64_t i=0; i<count; ++i) {
        const A11yNode *node = &nodes[i];
        if ((uint64_t)node->label_at + node->label_len > n) return 0;
        if (!node->label_len) continue;
        if (!first) append(out,"\n",1);
        append(out,(const char *)bytes + node->label_at,node->label_len);
        first = 0;
    }
    return 1;
}
