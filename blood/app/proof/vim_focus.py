"""After disabling Vim, the next key must type, even after a tab switch."""
from drive_cases import prove, source

for mode in [51, 59, 84]:
    prove([(f"mode{mode}", ["abc", "peer"], [f"menu {mode}", "writing-select 0 0", "type x", source("xabc"), "menu 54",
        "writing-select 0 0", "menu 167", "vim-mode NORMAL", "type x", source("bc"),
        "key 13 0", "key 9 0", "key 127 0", source("bc"),
        "type i", "vim-mode INSERT", "type a", "key 27 0", "vim-mode NORMAL", source("abc"),
        "type v", "vim-mode VISUAL", "key 27 0", "vim-mode NORMAL", "menu 167",
        "open {1}", "menu 188", "reader-idle", "writing-select 0 0", "type x", source("xabc"),
        "menu 54", source("abc")])])
