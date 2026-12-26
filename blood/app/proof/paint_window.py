"""One inactive launch. Run only through tools/proofs from paint.windows."""
from pathlib import Path
import os
import subprocess
import sys
import ctypes
import threading

exe = Path(sys.argv[1])
assert os.environ["MAC_SLOT_HELD"]
log = Path(os.environ["SMD_REPORT"])
# Match blood_ui_now_ns even on Python versions with a process-relative clock.
lib=ctypes.CDLL(None)
lib.mach_absolute_time.restype=ctypes.c_uint64
scale=(ctypes.c_uint32*2)()
assert lib.mach_timebase_info(scale)==0
scroll=(exe.parent/"steps").read_text().startswith("scroll ")
if scroll:
    ws=subprocess.check_output(["pgrep","-x","WindowServer"],text=True).split()[0]
    energy=ctypes.CDLL(str(exe.parent/"energy.dylib"))
    energy.gpu_mj.restype=ctypes.c_double
    energy.gpu_mj()
with log.open("w") as stream:
    print("spawn",lib.mach_absolute_time()*scale[0]//scale[1],file=stream,flush=True)
    with subprocess.Popen([exe,"--window-drive",exe.parent/"steps"],stderr=subprocess.PIPE,text=True) as result:
        timeout=threading.Timer(35 if (exe.parent/"steps").read_text().count("\n")>=99 else 12,result.kill)
        timeout.start()
        for line in result.stderr:
            stream.write(line)
            if scroll and line.startswith(("mark 27 ","mark 8 ","mark 11 ","mark 12 ")):
                print("chip",line.split()[1],energy.gpu_mj(),file=stream)
                value=subprocess.check_output(["ps","-p",ws,"-o","time="],text=True).strip()
                minutes,seconds=value.split(":")
                print("ws",line.split()[1],(int(minutes)*60+float(seconds))*1000,file=stream)
        result.wait()
        timeout.cancel()
if result.returncode:
    print(log.read_text()[-1500:])
    sys.exit(1)
