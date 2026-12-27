"""Cross the encoded output limit with one deterministic, poorly compressible image."""
import os
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile
import zlib

assert os.environ["MAC_SLOT_HELD"]

def chunk(tag, data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    image=root/"dots.png"
    size=1024
    rng=random.Random(19)
    pixels=b"".join(b"\0"+rng.randbytes(3*size) for _ in range(size))
    image.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+
                      chunk(b"IDAT",zlib.compress(pixels))+chunk(b"IEND",b""))
    note=root/"test.md"
    out=root/"file.html"
    def render(n):
        note.write_text("![Noise](dots.png)\n\n"*n)
        return subprocess.run([sys.argv[1],"export",note,"--format","html","-o",out],
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp),capture_output=True,timeout=30)
    assert render(1).returncode==0
    data=out.read_bytes()
    length=len(re.search(b'base64,([^"]+)',data).group(1))
    out.unlink()
    n=(128*1024*1024)//length
    assert 10<n<60
    assert render(n).returncode==0 and out.stat().st_size<128*1024*1024
    out.unlink()
    assert render(n+1).returncode==1 and not out.exists()
    print(n,"accepted,",n+1,"rejected,",length,"bytes each")
