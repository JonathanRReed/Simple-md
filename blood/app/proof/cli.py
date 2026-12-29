"""Run the real parser and startup against generated files in an isolated profile."""
import os
import plistlib
from pathlib import Path
import subprocess
import sys
import tempfile
from fixtures import unreadable

exe = Path(sys.argv[1]).resolve()


def check(*args, code=0, data=b"", drive="", error="", cwd=None):
    prefix = []
    if drive:
        (root/"steps").write_text(drive)
        prefix = ["--headless-drive", str(root/"steps")]
    p = subprocess.run([exe, *prefix, *args], cwd=cwd or root, env=env,
                       input=data, capture_output=True, timeout=8)
    assert p.returncode == code, (repr(args)[:120], p.returncode, p.stderr[:600])
    if code:
        assert not p.stdout and p.stderr and error.encode() in p.stderr, p
    elif not drive:
        assert p.stdout and not p.stderr, p
    return (p.stdout + p.stderr).decode()


with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp).resolve()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(root), PWD="/")
    for a in [(), ("-h",), ("--help",), ("export", "-h"), ("export", "--help")]:
        assert check(*a).startswith("Usage: simplemd-blood")
    release = plistlib.loads((Path(__file__).resolve().parents[1]/"Info.plist").read_bytes())
    for flag in ["--version", "-V"]:
        assert check(flag) == f"simplemd-blood {release['CFBundleShortVersionString']}\n"
    win = sys.platform == "win32"
    bad_args = [["--unknown"], ["--stdin-name"], ["--stdin-name=a", "--stdin-name=b", "-"],
                ["--format", "html"], ["--stdin-name=x", "a"], ["-", "-"], ["a", "-"],
                ["#x"], ["a#"], ["a#x\n"], ["a#"+"é"*2049],
                ["a:0"], ["a:4294967296"], ["a:0:1"], ["a:1:0"], ["a:1:4294967296"],
                ["-" ,"--stdin-name="], ["-", "--stdin-name=a/b"],
                ["-", "--stdin-name=a\\b"], ["-", "--stdin-name=a\r"], ["-", "--stdin-name="+"é"*128]]
    if not win:
        bad_args.extend([[b"\xff"], ["a"*32769]])
    for a in bad_args:
        check(*a, code=2)
    # CreateProcessW counts the executable and quotes too. Use a relative
    # argument so the expanded path reaches both sides of the app limit.
    cwd = root
    limit = "/x"+"🙂"*16383
    if win:
        cwd = root/("sub"*24)
        cwd.mkdir()
        units = 32768 - len((cwd.as_posix()+"/").encode("utf-16-le"))//2
        limit = "x"*(units%2) + "🙂"*(units//2)
        check("a"*(units+1),code=2,error="32768",cwd=cwd)
    check(limit,code=1,cwd=cwd)
    check(limit+"x",code=2,error="32768",cwd=cwd)
    if not win:
        vanished = root/"vanished"
        vanished.mkdir()
        p = subprocess.run(["/bin/sh", "-c", 'cd "$1" && rmdir "$1" && exec "$2" missing', "sh", vanished, exe],
                           env=env, capture_output=True)
        assert p.returncode == 1 and b"working directory" in p.stderr, p
    check("-", code=1, data=b"\xff", error="UTF-8")
    check("-", code=1, data=b"x"*10485761, error="10 MiB")
    (root/"binary").write_bytes(b"a\0b")
    errors = [("binary","Binary"), (".","Directory"), ("missing/file","not found"), ("none#heading","Unknown heading")]
    (root/"locked").touch()
    with unreadable(root/"locked"):
        check("locked", code=1, error="Permission")
    for name, reason in errors:
        check(name, code=1, error=reason)
    # Missing file with existing parent binds a draft without creating it (CLI-17).
    check("none", drive="say")
    assert not (root/"none").exists()
    for old_draft in (root/".drafts").glob("draft-*.smd") if (root/".drafts").exists() else []:
        old_draft.unlink()
    print("Help, version, argument limits and diagnostics passed", flush=True)
    colon_name = "a%2" if win else "a:2"
    for name in ["first.md", "last.md", "-", "--flag", "a#b", colon_name, "COMMIT_EDITMSG", "a.xyz"]:
        (root/name).write_bytes(("# One\n\né🙂\n\n" + "body\n\n"*100 + "# One\n\n" + "end\n\n"*50).encode("utf-8"))
    for name in ["-", "--flag", "COMMIT_EDITMSG", "a.xyz", "a#b", colon_name]:
        log = check("--", name, drive="say\nmode-place"+("\nlayout-options 1 0" if name=="COMMIT_EDITMSG" else ""))
        assert f"file {name} ready true" in log and "mode-place" in log, log
    for name in ["first.md:3", "first.md:3:9", f"{colon_name}:3"]:
        log = check("--", name, drive="say\nmode-place\nlayout-options 1 0")
        assert " 2 0 7" in log or " 2 7 7" in log, log
    check("COMMIT_EDITMSG", drive="layout-options 1 0")
    check("first.md", "last.md", "a.xyz", drive="menu 194\nchoices first.md|last.md|a.xyz")
    assert "mode-place" in check("first.md:4294967295",drive="mode-place")
    for name in ["first.md#one-1","a#b#one-1"]:
        log = check("--", name, drive="in-read\nsay")
        assert "ready true" in log and "offset 0.0 " not in log, log
    check("first.md#bad",code=1,error="Unknown heading")
    log = check("first.md","binary","last.md","missing/file",drive="say",code=1,error="Binary")
    assert "windows 2 file last.md ready true" in log and "missing/file:" not in log, log
    log = check("--", "first.md","-",drive="say")
    assert "windows 2 file - ready true" in log, log
    for bad in ["-\nname", "é"*128]:
        check("-", "--stdin-name="+bad, code=2)
    for args, name in [(["--stdin-name", "é"*127+"x"], "é"*127+"x"), ([], "stdin.md"), (["--stdin-name", "doc.mdx"], "doc.mdx"),
                       (["--stdin-name=doc.mdx"], "doc.mdx")]:
        for old_draft in (root/".drafts").glob("draft-*.smd") if (root/".drafts").exists() else []:
            old_draft.unlink()
        log = check("-",*args, data=b"# Test\n\n<X />", drive="in-read\nreview 0\nmenu 51\nsay")
        assert f"stdin [{name}] mdx {str(name.endswith('.mdx')).lower()} editor " in log and "editor 0" not in log and "locked true" not in log and "ready true" in log, log
        assert list((root/".drafts").glob("draft-*.smd")), "nonempty stdin must checkpoint recovery draft"
    for old_draft in (root/".drafts").glob("draft-*.smd") if (root/".drafts").exists() else []:
        old_draft.unlink()
    print("CLI startup, locations, batches and editable stdin passed")
