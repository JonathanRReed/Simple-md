// Read-only test. Never send a menu action.
static void walk(NSMenu *m, const uint8_t *palette, size_t n) {
    for (NSMenuItem *item in m.itemArray) {
        if (item.submenu) { walk(item.submenu,palette,n); continue; }
        if (item.separatorItem || item.hidden) continue;
        NSInteger t = item.tag;
        const char *route = item.keyEquivalent.length ? "shortcut" :
            item.target == target && t > 0 && (size_t)t < n && palette[t] ? "palette" :
            item.representedObject && m == recent ? "recent" :
            item.action && item.title.length ? "menu" : "missing";
        fprintf(stderr,"binding %ld %s %s %lu\n",(long)t,item.action ? sel_getName(item.action) : "-",
            item.keyEquivalent.length ? item.keyEquivalent.UTF8String : "-",(unsigned long)item.keyEquivalentModifierMask);
        fprintf(stderr,"command %s %ld %s\n",route,(long)t,item.title.UTF8String);
    }
}

void sm_walk(const uint8_t *palette, size_t n) { walk(NSApp.mainMenu,palette,n); }
