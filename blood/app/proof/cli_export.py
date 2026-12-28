"""Subprocess checks for atomic CLI exports. No application or browser driver."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def export(*args, code=0):
    kw = dict(cwd=root, env=env, timeout=8, input=b"", capture_output=True)
    if sys.platform != "win32":
        kw["umask"] = 0o077
    p = subprocess.run([exe, "export", *args], **kw)
    assert p.returncode == code and not p.stdout, (args, p)
    assert bool(p.stderr) == bool(code), p.stderr
    assert not list(root.glob(".simplemd.*"))
    return p.stderr


with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"unused"), PWD="/")
    wine=sys.platform=="win32" or bool(os.getenv("SIMPLEMD_WINE_CLI"))
    name = "literal.md#part%3A3" if wine else "literal.md#part:3"
    source = root/name
    original = b"# Sea turtle\n\n<script>alert(42)</script>\n"
    source.write_bytes(original)
    for fmt, magic in [("html", b"<!doctype html>"), ("pdf", b"%PDF-"), ("png", b"\x89PNG\r\n")]:
        target = root/("new file."+fmt)
        export(name,"--format",fmt,"-o",target.name)
        assert target.read_bytes().startswith(magic)
        if wine:
            assert target.is_file() and not target.is_symlink() and target.stat().st_nlink==1
        else:
            assert target.stat().st_mode & 0o777 == 0o600
        if fmt == "html":
            assert b"Sea turtle" in target.read_bytes() and b"<script>" not in target.read_bytes()
        target.write_bytes(b"original")
        target.chmod(0o640)
        args = [name, "--format="+fmt, "--output="+target.name]
        if wine:
            identity=target.stat()
            for extra in ([],["--force"]):
                assert b"Choose a new name" in export(*args,*extra,code=1)
                assert target.read_bytes()==b"original" and os.path.samestat(target.stat(),identity) and target.stat().st_mode==identity.st_mode
            continue
        assert b"--force" in export(*args,code=1)
        assert target.read_bytes() == b"original"
        export(*args,"--force")
        assert target.read_bytes().startswith(magic) and target.stat().st_mode & 0o777 == 0o640
    os.link(source,root/"alias")
    (root/"link").symlink_to("new file.html")
    (root/"broken").symlink_to("missing")
    bad_dests = [name,"alias","link","broken",".","missing/out"]
    if hasattr(os, "mkfifo"):
        os.mkfifo(root/"fifo")
        bad_dests.insert(4, "fifo")
    for dest in bad_dests:
        export(name,"--format=html","--output",dest,"--force",code=1)
        assert source.read_bytes() == original
    assert (root/"link").is_symlink() and (root/"broken").is_symlink() and (not hasattr(os, "mkfifo") or (root/"fifo").is_fifo())
    output="ok.html" if wine else "ok"
    args = ["--format=html","--output",output]
    for bad in [["-"], [name,name], [name,"--format=html"], [name,"-o","x"],
                [name,"--force","--force"], [name,"--stdin-name=a"], [name,"--bad"]]:
        export(*args,*bad,code=2)
    for bad in [["--format"], ["--format=html","-o"], ["--format=zip","-o","x"]]:
        export(name,*bad,code=2)
    (root/"-").write_bytes(original)
    export(*args,"--","-")
    assert b"Sea turtle" in (root/output).read_bytes() and not (root/"unused").exists()
    print("HTML, PDF, PNG, literal input, invalid options and replacement checks passed")
