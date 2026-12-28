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
