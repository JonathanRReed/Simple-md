#include <unicode/uregex.h>
static char *find_text;
uint32_t sm_find_write(const uint8_t *data, size_t n) {
    if (!n || n > 3 * 65536) return 0;
    glong units;
    g_autofree gunichar2 *test = g_utf8_to_utf16((char *)data, n, NULL, &units, NULL);
    if (!test || units > 65536) return 0;
    g_free(find_text);
    find_text = g_strndup((char *)data, n);
    return 1;
}
uint64_t sm_find_read(uint8_t *out, size_t cap) {
    if (!find_text || strlen(find_text) > cap) return 0;
    size_t n = strlen(find_text);
    memcpy(out, find_text, n);
    return n;
}
// ICU's UTF-8 UText keeps the byte indices used by Read. The same
// deadline covers every paragraph in one search. It counts the work of this
// thread: a machine that stalls does not make a pattern slow.
static URegularExpression *pattern;
static gint64 deadline;
static gint64 worked_us(void) {
    struct timespec t;
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
    return (gint64)t.tv_sec * 1000000 + t.tv_nsec / 1000;
}
uint64_t sm_search_work_ns(void) { return worked_us()*1000; }
uint32_t sm_pattern(const uint8_t *q, size_t n, uint32_t exact, uint64_t remaining_ns) {
    if (pattern) uregex_close(pattern);
    pattern = NULL;
    deadline = worked_us() + remaining_ns / 1000;
    if (!n || n > 2048) return 0;
    g_autofree gunichar2 *query = g_utf8_to_utf16((char *)q, n, NULL, NULL, NULL);
    if (!query) return 0;
    UErrorCode err = U_ZERO_ERROR;
    pattern = uregex_open(query, -1, exact ? 0 : UREGEX_CASE_INSENSITIVE, NULL, &err);
    return U_SUCCESS(err);
}
uint32_t sm_pattern_ranges(const uint8_t *s, size_t n, uint32_t *out, size_t cap) {
    if (!pattern) return UINT32_MAX - 2;
    UErrorCode err = U_ZERO_ERROR;
    UText *t = utext_openUTF8(NULL, (char *)s, n, &err);
    uregex_setUText(pattern, t, &err);
    uregex_setTimeLimit(pattern, MAX(1, (deadline - worked_us()) / 1000), &err);
    unsigned count = 0;
    while (uregex_findNext(pattern, &err)) {
        if (worked_us() >= deadline) {
            count = UINT32_MAX - 1;
            break;
        }
        int a = uregex_start(pattern, 0, &err), b = uregex_end(pattern, 0, &err);
        if (a == b) continue;
        if (count + 2 > cap) {
            count = UINT32_MAX;
            break;
        }
        out[count++] = a;
        out[count++] = b;
    }
    UErrorCode reset = U_ZERO_ERROR;
    static const UChar empty[] = {0};
    uregex_setText(pattern, empty, 0, &reset);
    utext_close(t);
    return err == U_REGEX_TIME_OUT ? UINT32_MAX - 1 : U_FAILURE(err) ? UINT32_MAX - 2 : count;
}
