// cc app/proof/linux_find.c $(pkg-config --cflags --libs glib-2.0 icu-i18n) -o build/linux-find
// Exercise the Linux field handlers without a window or the system clipboard.
#include <glib.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "../linux/find.inc"

typedef struct {
    uint64_t host;
    GString *query, *replacement;
    struct FindJob *scan;
    GArray *hits;
    bool searching, ready, replace, all, exact, regex, words, available, scoped, settings;
    void *menu;
    int match, width, back, accent, bar, muted, ink;
    const char *issue;
} Controls;
static Controls window;
static Controls *controls(uint64_t host) { return host == 1 ? &window : NULL; }
static void sml_refresh(uint64_t host) {}
static uint64_t sm_key(void) { return 1; }
static void post(int kind, int tag, uint64_t host, const char *path) {}
typedef void cairo_t;
typedef cairo_t PanelDraw;
#define box(...) ((void)0)
#define caption(...) ((void)0)
#define panel_box(...) ((void)0)
#define panel_text(...) ((void)0)
#define panel_arrow(...) ((void)0)
#define tint(a, b, c) (a)
#define bar(c) 32
static char board[64];
static bool refuse;
static uint64_t blood_ui_clipboard_write(uint64_t host, const uint8_t *text, uint64_t n) {
    if (refuse || n >= sizeof board) return 0;
    memcpy(board, text, n);
    board[n] = 0;
    return 1;
}
static uint64_t blood_ui_clipboard_read(uint64_t host, uint8_t *out, uint64_t cap) {
    memcpy(out, board, strlen(board));
    return strlen(board);
}
#include "../linux/search.inc"

#include "long_find.h"

int main(void) {
    Controls *c = &window;
    c->host = 1;
    c->query = g_string_new("old");
    c->replacement = g_string_new("");
    c->hits = g_array_new(false, false, sizeof(uint64_t));
    long_find();
    find_options();
    sm_search(1, 1);
    search_key(c, 9, 0, NULL, 0);
    search_key(c, 0, 0, "prior", 5);
    c->regex = c->exact = true;
    c->issue = "Invalid pattern";
    c->match = 3;
    sm_search(1, 0);
    sm_search(1, 1);
    sm_find_seed(1, (const uint8_t *)"new", 3);
    uint8_t value[64];
    if (sm_replacement(1, 0, value, sizeof value) || c->regex || c->exact || c->issue || c->match) {
        fprintf(stderr, "Reopened Find with replacement '%s', regex %d, case %d, match %d\n",
                c->replacement->str, c->regex, c->exact, c->match);
        return 1;
    }
    if (!sm_field_action(1, 10) || strcmp(board, "new")) {
        fprintf(stderr, "Copy reported success with clipboard '%s'\n", board);
        return 1;
    }
    search_key(c, 9, 0, NULL, 0);
    sm_field_action(1, 12);
    if (strcmp(c->replacement->str, "new")) return 2;
    sm_field_action(1, 13);
    refuse = true;
    sm_field_action(1, 57);
    if (strcmp(c->replacement->str, "new")) return 3;
    refuse = false;
    if (!search_key(c, 'x', 1, NULL, 0) || c->replacement->len) return 4;
    sm_field_action(1, 12);
    sm_field_action(1, 13);
    search_key(c, 0, 0, "船", 3);
    if (strcmp(c->replacement->str, "船") || strcmp(c->query->str, "new")) return 5;
    search_key(c, 'x', 1, NULL, 0);
    if (strcmp(c->replacement->str, "船") || strcmp(board, "new")) {
        fprintf(stderr, "Cut without selecting left '%s' and copied '%s'\n", c->replacement->str, board);
        return 8;
    }
    search_key(c, 'a', 1, NULL, 0);
    sm_field_action(1, 57);
    if (c->replacement->len || strcmp(board, "船")) return 6;
    sm_search(1, 0);
    if (sm_field_action(1, 12)) return 7;
    g_string_free(c->query, true);
    g_string_free(c->replacement, true);
    g_array_unref(c->hits);
    puts("Linux Find passed");
}
