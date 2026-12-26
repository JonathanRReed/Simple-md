"""One inactive launch. Run only through tools/proofs from paint.windows."""
from pathlib import Path
import os
import subprocess
import sys
import ctypes

exe = Path(sys.argv[1])
assert os.environ["MAC_SLOT_HELD"]
log = Path(os.environ["SMD_REPORT"])
# Match blood_ui_now_ns even on Python versions with a process-relative clock.
lib=ctypes.CDLL(None)
lib.mach_absolute_time.restype=ctypes.c_uint64
scale=(ctypes.c_uint32*2)()
assert lib.mach_timebase_info(scale)==0
with log.open("w") as stream:
    print("spawn",lib.mach_absolute_time()*scale[0]//scale[1],file=stream,flush=True)
    result = subprocess.run([exe,"--window-drive",exe.parent/"steps"],stderr=stream,timeout=12)
if result.returncode:
    print(log.read_text()[-1500:])
    sys.exit(1)
