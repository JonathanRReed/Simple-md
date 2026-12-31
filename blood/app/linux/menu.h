// The window host asks only when an accessibility client reads the children.
#define SM_MENU_LIMIT 20
typedef struct {
    uint64_t id;
    char *name;
    unsigned flags;
} Tab;
typedef struct {
    const GArray *tabs;
    uint64_t selected, focused;
    const char *fields[2];
    bool replace, available, options[4];
    char result[64];
    const char *titles[SM_MENU_LIMIT + 1];
    int count, open, rows, focus;
} MenuInfo;
typedef struct {
    const char *label;
    char shortcut[40];
    bool enabled, checkable, checked;
} MenuEntry;
extern void sml_menu_info(uint64_t host, MenuInfo *info) __attribute__((weak));
extern void sml_menu_entry(uint64_t host, int row, MenuEntry *entry) __attribute__((weak));
extern int sml_menu_press(uint64_t host, int menu, int row) __attribute__((weak));
extern void sml_menu_changed(uint64_t host) __attribute__((weak));
extern int sml_tab_press(uint64_t host, uint64_t id) __attribute__((weak));
extern int sml_find_press(uint64_t host, int index) __attribute__((weak));
