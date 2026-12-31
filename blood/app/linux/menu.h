// The window host asks only when an accessibility client reads the children.
#define SM_MENU_LIMIT 20
typedef struct {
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
