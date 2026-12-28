#include <enchant-2/enchant.h>
#include "optional.h"
#define SPELLER_API(F) F(enchant_broker_init) F(enchant_broker_request_dict) F(enchant_dict_add) F(enchant_dict_check) F(enchant_dict_free_string_list) F(enchant_dict_suggest)
SERVICE(speller,"libenchant-2.so.2",SPELLER_API)

#include <pango/pangocairo.h>

// Enchant's word offsets are bytes. The editor expects UTF-16 ranges.
static EnchantDict *dictionary(void) {
    if (!load_speller()) return NULL;
    static EnchantBroker *broker;
    static EnchantDict *dict;
    if (!broker) {
        broker = speller.enchant_broker_init();
        if (!broker)
            return NULL;
        const char *const *languages = g_get_language_names();
        for (; *languages && !dict; languages++)
            dict = speller.enchant_broker_request_dict(broker, *languages);
        if (!dict)
            dict = speller.enchant_broker_request_dict(broker, "en_US");
    }
    return dict;
}
uint64_t sm_spelling(const uint8_t *raw, size_t n, uint64_t *ranges, size_t cap) {
    EnchantDict *dict = dictionary();
    const char *s = (const char *)raw;
    if (!dict || !n || !g_utf8_validate(s, n, NULL))
        return 0;
    size_t count = g_utf8_strlen(s, n);
    g_autofree PangoLogAttr *attrs = g_new0(PangoLogAttr, count + 1);
    pango_get_log_attrs(s, n, -1, pango_language_get_default(), attrs, count + 1);
    const char *word = NULL;
    size_t begin = 0, used = 0, at = 0;
    for (size_t i = 0; i <= count && used + 2 <= cap; i++) {
        if (attrs[i].is_word_end && word) {
            if (s - word <= 256 && speller.enchant_dict_check(dict, word, s - word) > 0) {
                ranges[used++] = begin;
                ranges[used++] = at;
            }
            word = NULL;
        }
        if (attrs[i].is_word_start) {
            word = s;
            begin = at;
        }
        if (i == count)
            break;
        at += g_utf8_get_char(s) > 0xffff ? 2 : 1;
        s = g_utf8_next_char(s);
    }
    return used / 2;
}
uint64_t sm_guesses(const uint8_t *raw, size_t n, uint8_t *out, size_t cap) {
    EnchantDict *dict = dictionary();
    if (!dict || !n || n > 256)
        return 0;
    size_t count = 0, used = 0;
    char **list = speller.enchant_dict_suggest(dict, (char *)raw, n, &count);
    for (size_t i = 0; i < count; i++) {
        size_t len = strlen(list[i]);
        if (used + len + !!i > cap)
            break;
        if (i)
            out[used++] = '\n';
        memcpy(out + used, list[i], len);
        used += len;
    }
    if (list)
        speller.enchant_dict_free_string_list(dict, list);
    return used;
}
static char *learned;
void sm_learn(const uint8_t *raw, size_t n) {
    if (offscreen) {
        g_free(learned);
        learned = g_strndup((char *)raw, n);
    } else if (dictionary())
        speller.enchant_dict_add(dictionary(), (char *)raw, n);
}
uint32_t sm_learned(const uint8_t *raw, size_t n) {
    return offscreen && learned && n == strlen(learned) && !memcmp(learned, raw, n);
}
uint32_t sm_has_family(const uint8_t *raw, size_t n) {
    if (!n)
        return 0;
    g_autofree char *family = g_strndup((char *)raw, n);
    const char *roles[] = {"system-ui", "ui-serif", "sans-serif", "serif", "ui-monospace", NULL};
    if (g_strv_contains(roles, family))
        return 1;
    const char *inventory = offscreen ? getenv("SIMPLEMD_BLOOD_TEST_FAMILIES") : NULL;
    if (inventory) {
        g_auto(GStrv) names = g_strsplit(inventory, "|", -1);
        return g_strv_contains((const char *const *)names, family);
    }
    return pango_font_map_get_family(pango_cairo_font_map_get_default(), family) != NULL;
}
