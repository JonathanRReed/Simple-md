"""Generated documents only. Run via mac-slot with a release executable."""
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
import tempfile
import zlib

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
if sys.platform == "win32":
    import ctypes
    import time

    class Counters(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("faults", ctypes.c_ulong),
                    ("peak", ctypes.c_size_t), ("rest", ctypes.c_size_t * 7)]
else:
    print("load", os.getloadavg(), flush=True)
with tempfile.TemporaryDirectory() as tmp, socket.socket() as listener:
    d = Path(tmp)
    listener.bind(("127.0.0.1",0))
    listener.listen()
    listener.setblocking(False)
    url = f"http://127.0.0.1:{listener.getsockname()[1]}/unexpected"
    script = f'<script>fetch("{url}")</script>'
    (d/"broken.png").write_bytes(b"broken")
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    (d/"huge.png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",60000,60000,8,6,0,0,0))+chunk(b"IEND",b""))
    (d/"art.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="90" height="60">{script}<image href="{url}"/></svg>')
    docs = {
        "depth": "> "*12000+"end",
        "table": "|A|B|C|\n|---|---|---|\n"+"|text|42|cell|\n"*50000,
        "line": "x"*5000000,
        "pictures": f"![broken](broken.png) ![huge](huge.png) ![remote]({url}) ![svg](art.svg)",
        "component": f'<Widget onClick={{() => fetch("{url}")}} />',
        "html": f'{script}\n\n<img src="{url}">\n\nSafe',
        "link": f"[unsafe](javascript:fetch('{url}'))",
    }
    for name,body in docs.items():
        src = d/(name+(".mdx" if name=="component" else ".md"))
        src.write_text(body)
        more = "at unsafe\nclick\n" if name == "link" else ""
        if name == "html": more = "menu 13\nmenu 10\n"
        (d/"steps").write_text(f"open {src}\n{more}say\nshot {d/name}.png\n")
        command = [exe,"--headless-drive",d/"steps"]
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(d/"home"))
        if sys.platform == "win32":
            start = time.monotonic()
            with subprocess.Popen(command,env=env,stderr=subprocess.PIPE,text=True) as run:
                try:
                    _, log = run.communicate(timeout=15)
                except subprocess.TimeoutExpired:
                    run.kill()
                    raise
                seconds = time.monotonic()-start
                counters = Counters()
                counters.size = ctypes.sizeof(counters)
                if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(run._handle)),
                                                               ctypes.byref(counters), counters.size):
                    raise ctypes.WinError()
                rss = counters.peak
                assert rss > 0
        else:
            timing = ["-f", "%M maximum resident set size\n%e real"] if sys.platform == "linux" else ["-l"]
            run = subprocess.run(["/usr/bin/time",*timing,*command],env=env,capture_output=True,text=True,timeout=15)
            log = run.stderr
            rss = int(re.search(r"(\d+)\s+maximum resident set size",log)[1])
            if sys.platform == "linux": rss *= 1024
            seconds = float(re.search(r"([0-9.]+) real",log)[1])
        (Path(__file__).resolve().parents[2]/"build"/f"{name}.log").write_text(log)
        if run.returncode or "ready true" not in log: raise RuntimeError(log[:800])
        if name == "link": assert "This kind of link isn't opened" in log, log[:500]
        if name == "html": assert re.search(r"copied \[\s*Safe\]", log), log[:500]
        print(name, seconds, rss,flush=True)
        assert rss < 1_500_000_000 and seconds < 15
        try:
            listener.accept()
        except BlockingIOError:
            continue
        raise RuntimeError("Unexpected connection on "+name)
