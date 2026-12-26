// The judge: renders documents with GitHub's cmark-gfm (-DGFM) or with cmark, and makes random ones.
//   judge serve                      stdin: u32 length + document, repeated; stdout: the same with HTML
//   judge gen SEED COUNT [FILE...]   stdout: u32 length + document, u32 length + HTML, repeated
//   judge time FILE RUNS             parse time of one file, p50 / p95 / max in microseconds
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#ifdef GFM
#include "cmark-gfm.h"
#include "cmark-gfm-core-extensions.h"
#else
#include "cmark.h"
#endif

static cmark_node *parse(const char *d, size_t n, void **keep) {
  int opt = CMARK_OPT_UNSAFE;
#ifdef GFM
  opt |= CMARK_OPT_FOOTNOTES;
  static cmark_syntax_extension *ext[5];
  if (!ext[0]) {
    cmark_gfm_core_extensions_ensure_registered();
    const char *names[5] = {"table", "strikethrough", "autolink", "tagfilter", "tasklist"};
    for (int i = 0; i < 5; i++) ext[i] = cmark_find_syntax_extension(names[i]);
  }
  cmark_parser *p = cmark_parser_new(opt);
  for (int i = 0; i < 5; i++) cmark_parser_attach_syntax_extension(p, ext[i]);
#else
  cmark_parser *p = cmark_parser_new(opt);
#endif
  cmark_parser_feed(p, d, n);
  *keep = p;
  return cmark_parser_finish(p);
}

static char *html(const char *d, size_t n) {
  void *p;
  cmark_node *doc = parse(d, n, &p);
#ifdef GFM
  char *h = cmark_render_html(doc, CMARK_OPT_UNSAFE | CMARK_OPT_FOOTNOTES, cmark_parser_get_syntax_extensions(p));
#else
  char *h = cmark_render_html(doc, CMARK_OPT_UNSAFE);
#endif
  cmark_node_free(doc);
  cmark_parser_free(p);
  return h;
}

static void put(const char *d, uint32_t n) { fwrite(&n, 4, 1, stdout); fwrite(d, 1, n, stdout); }

static uint64_t seed;
static uint32_t rnd(uint32_t n) {
  seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
  return (uint32_t)((seed * 0x2545F4914F6CDD1Dull) >> 32) % n;
}

// Pieces that mean something to a Markdown parser, so that random documents hit the rules.
static const char *bits[] = {
  "a", "b", "\v", "\f", " \v", "\f\n", "foo", "bar", "x y", "1", " ", " ", "  ", "    ", "\t", "\n", "\n", "\n", "\n\n", "\n\n", "*", "*", "**", "***", "_", "__",
  "`", "``", "```", "~~~", "~", "~~", "```\n", "~~~\n", "\n```\n", "[", "]", "[", "]", "![", "(", ")", "](", "](/u)", "](/u \"t\")", "][", "[]", "[a]", "[foo]", "[foo]: /url\n",
  "\n[a]: /x \"t\"\n", "[b]:\n/y\n'z'\n", "[a][foo]", "<", ">", "<a>", "</a>", "<b c='d'>", "<!-- ", "-->", "<?", "?>", "<![CDATA[", "]]>", "<!X ", "<div>", "</div>\n",
  "<div>\n", "<pre>", "</pre>", "<script>", "</script>", "<http://a.b>", "<a@b.c>", "&amp;", "&", "&#35;", "&copy;", "&#0;", "&nbsp;", ";", "\\", "\\*", "\\\n", "  \n", "!", "\"", "'",
  "# ", "## ", " #", "#", "###### ", "\n# ", "\n===\n", "\n---\n", "\n-\n", "=", "-", "---", "***", "- ", "* ", "+ ", "1. ", "2) ", "10. ", "\n- ", "\n* ", "\n+ ", "\n1. ", "\n2. ", "\n1) ",
  "\n  - ", "\n   ", "\n    ", "\n\t", "\n- - ", "\n-\n", "> ", ">", "\n> ", "\n>", "\n> > ", "\n> - ", "\n- > ", "\n>     ", "é", "日本", "“", "\u00a0", "€", "🦦",
#ifdef GFM
  "|", "|", " | ", "\\|", "\n|", "|\n", "-|-", "\n-|-\n", "\n| - | - |\n", "|:-:|", ":-", "-:", "\n| a | b |\n|---|:-:|\n| c | d |\n", "\na|b\n-|-\nc|d\n", "\n|a|\n|-|\n", "`|`",
  "- [ ] ", "- [x] ", "\n- [ ] ", "[x] ", "www.a.b", "www.", "http://a.b", "https://", "ftp://x.y/z", "://", ":", "a@b.c", "@", "mailto:a@b.c", "xmpp:a@b.c/d", ".", "_a.b", "?q=(x)", "&lt;", ".b_c.",
  "[^1]", "[^1]: ", "\n[^1]: ", "\n\n[^a]: note\n", "[^a]", "[^", "^", "<title>", "<xmp>", "</iframe>",
#endif
};

static char *corpus[256]; static size_t corpus_len[256]; static int corpora;

static size_t make(char *out, size_t cap) {
  size_t n = 0;
  uint32_t mode = rnd(10);
  if (corpora && mode < 4) { // a mutated piece of a real document
    int k = rnd(corpora);
    size_t len = 1 + rnd(400), from = corpus_len[k] > len ? rnd((uint32_t)(corpus_len[k] - len)) : 0;
    if (from + len > corpus_len[k]) len = corpus_len[k] - from;
    memcpy(out, corpus[k] + from, len); n = len;
    for (int i = rnd(6); i > 0; i--) {
      const char *b = bits[rnd(sizeof bits / sizeof *bits)];
      size_t m = strlen(b), at = rnd((uint32_t)n + 1), cut = rnd(3) ? 0 : rnd(8);
      if (at + cut > n) cut = n - at;
      if (n + m - cut >= cap) break;
      memmove(out + at + m, out + at + cut, n - at - cut); memcpy(out + at, b, m); n = n + m - cut;
    }
    return n;
  }
  for (uint32_t i = 1 + rnd(mode < 8 ? 12 : 60); i > 0; i--) {
    const char *b = bits[rnd(sizeof bits / sizeof *bits)];
    size_t m = strlen(b);
    if (n + m >= cap) break;
    memcpy(out + n, b, m); n += m;
  }
  return n;
}

static char *slurp(const char *path, size_t *n) {
  FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(2); }
  fseek(f, 0, SEEK_END); *n = ftell(f); rewind(f);
  char *d = malloc(*n + 1); if (fread(d, 1, *n, f) != *n) exit(2); fclose(f); return d;
}

static int cmp(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }

static int is_utf8(const unsigned char *d, size_t n) {
  for (size_t i = 0; i < n;) {
    size_t m = d[i] < 0x80 ? 1 : d[i] < 0xC2 ? 0 : d[i] < 0xE0 ? 2 : d[i] < 0xF0 ? 3 : d[i] < 0xF5 ? 4 : 0;
    if (!m || i + m > n) return 0;
    for (size_t k = 1; k < m; k++) if ((d[i + k] & 0xC0) != 0x80) return 0;
    i += m;
  }
  return 1;
}

int main(int argc, char **argv) {
  if (argc > 1 && !strcmp(argv[1], "serve")) {
    uint32_t n;
    while (fread(&n, 4, 1, stdin) == 1) {
      char *d = malloc(n + 1); if (fread(d, 1, n, stdin) != n) return 2;
      char *h = html(d, n); put(h, strlen(h)); fflush(stdout); free(h); free(d);
    }
    return 0;
  }
  if (argc > 3 && !strcmp(argv[1], "gen")) {
    seed = strtoull(argv[2], 0, 10) * 0x9E3779B97F4A7C15ull + 1;
    for (int i = 4; i < argc && corpora < 256; i++, corpora++) corpus[corpora] = slurp(argv[i], &corpus_len[corpora]);
    static char d[8192];
    for (long i = atol(argv[3]); i > 0; i--) { size_t n; do n = make(d, sizeof d); while (!is_utf8((unsigned char *)d, n)); char *h = html(d, n); put(d, n); put(h, strlen(h)); free(h); }
    return 0;
  }
  if (argc > 3 && !strcmp(argv[1], "time")) {
    size_t n; char *d = slurp(argv[2], &n); int runs = atoi(argv[3]); double *t = malloc(runs * sizeof *t);
    for (int i = 0; i < runs; i++) {
      struct timespec a, b; void *p;
      clock_gettime(CLOCK_MONOTONIC, &a); cmark_node *doc = parse(d, n, &p); clock_gettime(CLOCK_MONOTONIC, &b);
      cmark_node_free(doc); cmark_parser_free(p); t[i] = (b.tv_sec - a.tv_sec) * 1e6 + (b.tv_nsec - a.tv_nsec) / 1e3;
    }
    qsort(t, runs, sizeof *t, cmp);
    printf("%s | %.0f / %.0f / %.0f us\n", argv[2], t[runs / 2], t[(runs * 95 + 99) / 100 - 1], t[runs - 1]);
    return 0;
  }
  return 2;
}
