// Find and Replace edit at the end and select the whole field on Tab.
// AT-SPI counts Unicode characters, including one for a non-BMP character.
typedef ItemAccessible FieldAccessible;
typedef ItemAccessibleClass FieldAccessibleClass;
static const char *field_value(AtkText *a) {
    const char *s = g_object_get_data(G_OBJECT(a), "value");
    return s ? s : "";
}
static int field_length(AtkText *a) { return g_utf8_strlen(field_value(a), -1); }
static char *field_text(AtkText *a, int start, int end) {
    int n = field_length(a);
    start = CLAMP(start, 0, n);
    return g_utf8_substring(field_value(a), start, end < 0 ? n : CLAMP(end, start, n));
}
static void field_iface(AtkTextIface *i) {
    i->get_text = field_text;
    i->get_character_count = field_length;
    i->get_caret_offset = field_length;
    i->get_character_at_offset = char_at;
    i->get_string_at_offset = string_at;
}
G_DEFINE_TYPE_WITH_CODE(FieldAccessible, field_accessible, item_accessible_get_type(),
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_TEXT, field_iface))
static void field_accessible_class_init(FieldAccessibleClass *klass) {}
static void field_accessible_init(FieldAccessible *field) {}
static void field_update(AtkObject *obj, const char *value) {
    AtkText *text = ATK_TEXT(obj);
    const char *old = field_value(text);
    if (!strcmp(old, value)) return;
    int common = 0, before = field_length(text);
    const char *p = value;
    while (*old && g_utf8_get_char(old) == g_utf8_get_char(p)) {
        common++;
        old = g_utf8_next_char(old);
        p = g_utf8_next_char(p);
    }
    if (before > common) g_signal_emit_by_name(obj, "text-changed::delete", common, before-common);
    g_object_set_data_full(G_OBJECT(obj), "value", g_strdup(value), g_free);
    int after = field_length(text);
    if (after > common) g_signal_emit_by_name(obj, "text-changed::insert", common, after-common);
    g_signal_emit_by_name(obj, "text-caret-moved", after);
}
