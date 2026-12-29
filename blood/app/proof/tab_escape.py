"""Use the detached native strip and the private sidebar. No NSWindow."""
from pathlib import Path
import os
import subprocess
from drive_cases import prove

assert os.getenv("MAC_SLOT_HELD")
subprocess.run(["xcrun","clang","-fobjc-arc","-std=c23","-Wall","-Wextra","-Werror","-framework","AppKit",
                Path(__file__).with_name("tab_input.m"),"-o","build/tab_input"],check=True)
subprocess.run(["build/tab_input"],check=True,timeout=8)
prove([("cancel",["First","Second","Third"],["open {1}","open {2}","menu 194",
    "grab-tab 2","over-tab 0 before","drag-edge before","key 27 0","release-tab 0 before",
    "choices cancel-0.md|cancel-1.md|cancel-2.md","grab-tab 2","over-tab 0 before","release-tab 0 before",
    "choices cancel-2.md|cancel-0.md|cancel-1.md"])])

# Closing a background tab must leave Last Tab pointing at the previous reader.
prove([("middle",["Pin","Skip","Back","Here"],["menu 39","open {1}","open {2}","open {3}",
    "menu 194","sidebar 180","to 50 96","middle-click","source-bytes Here",
    "choices middle-0.md|middle-1.md|middle-2.md|middle-3.md","selected-control middle-3.md",
    "to 50 128","middle-click","source-bytes Here","choices middle-0.md|middle-2.md|middle-3.md",
    "menu 188","source-bytes Back","menu 188","source-bytes Here"])])
