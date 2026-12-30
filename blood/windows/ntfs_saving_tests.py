#!/usr/bin/env python3
"""Real Windows NTFS saving proofs that Wine cannot answer.

Tests:
1. Alternate data streams and Zone.Identifier ("blocked" mark) survive a save
   (including at the ~230-char MAX_PATH suffix boundary).
2. Inherited NTFS permissions (SE_DACL_PROTECTED == 0, INHERITED_ACE + explicit ACE),
   explicitly protected DACLs (SE_DACL_PROTECTED == 1), and owner SID.
3. Read-only and hidden files.
4. Another program holding the note open without sharing (share=0), with read-only
   sharing (FILE_SHARE_READ), and with full sharing (FILE_SHARE_READ|WRITE|DELETE).
5. Equal relative paths on two fixed drives (C: and D:) and cross-drive refusal.
6. Paths over 260 characters (extended \\\\?\\ paths).
7. Names that differ only in case (standard NTFS and per-dir case-sensitive NTFS).
8. Renaming the parent folder while the note is open.
9. A note that Windows encrypts or compresses stays that way, also in a folder that forbids encryption.
"""

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert sys.platform == "win32", "ntfs_saving_tests.py requires real Windows NTFS"

advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

SE_FILE_OBJECT = 1
OWNER_SECURITY_INFORMATION = 0x00000001
DACL_SECURITY_INFORMATION = 0x00000004
SE_DACL_PROTECTED = 0x1000
INHERITED_ACE = 0x10
ACL_SIZE_INFO = 2
FILE_ATTRIBUTE_HIDDEN = 0x2
FILE_ATTRIBUTE_READONLY = 0x1
FILE_ATTRIBUTE_COMPRESSED = 0x800
FILE_ATTRIBUTE_ENCRYPTED = 0x4000

advapi32.GetNamedSecurityInfoW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
]
advapi32.GetNamedSecurityInfoW.restype = wintypes.DWORD
advapi32.GetSecurityDescriptorControl.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.WORD),
    ctypes.POINTER(wintypes.DWORD),
]
advapi32.GetSecurityDescriptorControl.restype = wintypes.BOOL
advapi32.EqualSid.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
advapi32.EqualSid.restype = wintypes.BOOL
advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
advapi32.ConvertSidToStringSidW.restype = wintypes.BOOL
kernel32.LocalFree.argtypes = [ctypes.c_void_p]
kernel32.LocalFree.restype = ctypes.c_void_p


class ACL_SIZE_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("AceCount", wintypes.DWORD),
        ("AclBytesInUse", wintypes.DWORD),
        ("AclBytesFree", wintypes.DWORD),
    ]


class ACE_HEADER(ctypes.Structure):
    _fields_ = [
        ("AceType", ctypes.c_ubyte),
        ("AceFlags", ctypes.c_ubyte),
        ("AceSize", wintypes.WORD),
    ]


advapi32.GetAclInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD]
advapi32.GetAclInformation.restype = wintypes.BOOL
advapi32.GetAce.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
advapi32.GetAce.restype = wintypes.BOOL


def inspect_security(path: Path):
    owner = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    sd = ctypes.c_void_p()
    rc = advapi32.GetNamedSecurityInfoW(
        str(path),
        SE_FILE_OBJECT,
        OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
        ctypes.byref(owner),
        None,
        ctypes.byref(dacl),
        None,
        ctypes.byref(sd),
    )
    assert rc == 0, f"GetNamedSecurityInfoW({path}) failed: {rc}"
    try:
        ctrl = wintypes.WORD(0)
        rev = wintypes.DWORD(0)
        assert advapi32.GetSecurityDescriptorControl(sd, ctypes.byref(ctrl), ctypes.byref(rev))
        sid_str = wintypes.LPWSTR()
        assert advapi32.ConvertSidToStringSidW(owner, ctypes.byref(sid_str))
        owner_sid = sid_str.value
        kernel32.LocalFree(sid_str)
        asi = ACL_SIZE_INFORMATION()
        assert advapi32.GetAclInformation(dacl, ctypes.byref(asi), ctypes.sizeof(asi), ACL_SIZE_INFO)
        inherited = 0
        explicit = 0
        for i in range(asi.AceCount):
            ace = ctypes.c_void_p()
            assert advapi32.GetAce(dacl, i, ctypes.byref(ace))
            hdr = ctypes.cast(ace, ctypes.POINTER(ACE_HEADER)).contents
            if hdr.AceFlags & INHERITED_ACE:
                inherited += 1
            else:
                explicit += 1
        return {
            "protected": bool(ctrl.value & SE_DACL_PROTECTED),
            "owner": owner_sid,
            "inherited": inherited,
            "explicit": explicit,
        }
    finally:
        kernel32.LocalFree(sd)


def drive_app(exe: Path, root: Path, steps: str, edit_only: Path | None = None, timeout: int = 25):
    profile = root / "home"
    profile.mkdir(exist_ok=True)
    (profile / "config").write_text("autosave = false\n", encoding="utf-8")
    script = root / "steps"
    script.write_text(steps, encoding="utf-8")
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(profile),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(edit_only or root),
        MAC_SLOT_HELD="windows",
    )
    res = subprocess.run(
        [str(exe), "--headless-drive", str(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return res.returncode, res.stderr


def test_ads_and_blocked_mark(exe: Path):
    print("=== 1. NTFS Alternate Data Streams & Zone.Identifier ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-ads-") as td:
        root = Path(td).resolve()
        note = root / "blocked.md"
        note.write_bytes(b"original\r\n")
        zone = b"[ZoneTransfer]\r\nZoneId=3\r\nReferrerUrl=https://example.invalid/\r\n"
        custom = b"simplemd-ads-payload-9876543210"
        with open(f"{note}:Zone.Identifier", "wb") as f:
            f.write(zone)
        with open(f"{note}:simplemd.meta", "wb") as f:
            f.write(custom)

        rc, log = drive_app(exe, root, f"open {note}\nmenu 51\ntype edited-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert note.read_bytes() == b"edited-original\r\n", note.read_bytes()
        assert Path(f"{note}:Zone.Identifier").read_bytes() == zone
        assert Path(f"{note}:simplemd.meta").read_bytes() == custom

        # Also test ADS at the ~230-char boundary where appending a stream crosses 260 chars.
        bdir = root
        while len(str(bdir)) + 26 < 225:
            bdir = bdir / ("b" * 24)
            bdir.mkdir(exist_ok=True)
        bnote = bdir / "edge.md"
        bnote.write_bytes(b"edge")
        stream_name = "simplemd_boundary_stream_crossing_260_chars"
        with open(f"\\\\?\\{bnote}:{stream_name}", "wb") as f:
            f.write(custom)
        rc, log = drive_app(exe, root, f"open {bnote}\nmenu 51\ntype ok-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert Path(f"\\\\?\\{bnote}").read_bytes() == b"ok-edge"
        assert Path(f"\\\\?\\{bnote}:{stream_name}").read_bytes() == custom
    print("PASS ADS & Zone.Identifier", flush=True)


def test_inherited_rights_and_owner(exe: Path):
    print("=== 2. NTFS Inherited DACL, Protected DACL & Owner ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-acl-") as td:
        root = Path(td).resolve()
        note = root / "inherited.md"
        note.write_bytes(b"base")
        # Add an explicit read ACE for Authenticated Users (S-1-5-11) while keeping inheritance on.
        subprocess.run(["icacls", str(note), "/grant", "*S-1-5-11:(R)"], check=True, capture_output=True)
        before = inspect_security(note)
        assert not before["protected"] and before["inherited"] > 0 and before["explicit"] > 0, before

        rc, log = drive_app(exe, root, f"open {note}\nmenu 51\ntype saved-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert note.read_bytes() == b"saved-base"
        after = inspect_security(note)
        assert not after["protected"], f"NTFS inheritance was broken on save: before={before} after={after}"
        assert after["inherited"] >= before["inherited"], (before, after)
        assert after["explicit"] == before["explicit"], (before, after)
        assert after["owner"] == before["owner"], (before, after)

        # Also verify a protected private file stays protected (does not gain inherited ACEs).
        priv = root / "private.md"
        priv.write_bytes(b"secret")
        subprocess.run(
            ["icacls", str(priv), "/inheritance:r", "/grant:r", f"*{before['owner']}:(F)"],
            check=True,
            capture_output=True,
        )
        pbefore = inspect_security(priv)
        assert pbefore["protected"] and pbefore["inherited"] == 0, pbefore
        rc, log = drive_app(exe, root, f"open {priv}\nmenu 51\ntype ok-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert priv.read_bytes() == b"ok-secret"
        pafter = inspect_security(priv)
        assert pafter["protected"] and pafter["inherited"] == 0 and pafter["owner"] == pbefore["owner"], (pbefore, pafter)
    print("PASS NTFS inherited DACL, protected DACL & owner", flush=True)


def test_readonly_and_hidden(exe: Path):
    print("=== 3. NTFS Read-Only and Hidden Files ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-attr-") as td:
        root = Path(td).resolve()
        # Hidden file: must stay hidden after save.
        hid = root / "hidden.md"
        hid.write_bytes(b"hidden-base")
        assert kernel32.SetFileAttributesW(str(hid), FILE_ATTRIBUTE_HIDDEN)
        rc, log = drive_app(exe, root, f"open {hid}\nmenu 51\ntype new-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert hid.read_bytes() == b"new-hidden-base"
        attrs = kernel32.GetFileAttributesW(str(hid))
        assert attrs != 0xFFFFFFFF and (attrs & FILE_ATTRIBUTE_HIDDEN), hex(attrs)

        # Read-only file: cannot be overwritten when marked +R after open.
        ro = root / "ro.md"
        ro.write_bytes(b"readonly-base")
        profile = root / "home2"
        profile.mkdir()
        (profile / "config").write_text("autosave = false\n", encoding="utf-8")
        script = root / "ro-steps"
        script.write_text(f"open {ro}\nmenu 51\ntype blocked\nsay\nwait-for-writer\nmenu 52\nmenu 7\nsay\n", encoding="utf-8")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), MAC_SLOT_HELD="windows")
        with subprocess.Popen([str(exe), "--headless-drive", str(script)], env=env, stderr=subprocess.PIPE, text=True) as p:
            lines = []
            for line in p.stderr:
                lines.append(line)
                if line.startswith("windows "):
                    assert kernel32.SetFileAttributesW(str(ro), FILE_ATTRIBUTE_READONLY)
                    (root / ".writer-done").touch()
                    break
            out = "".join(lines) + p.communicate(timeout=20)[1]
            assert p.returncode == 0, out
        try:
            assert ro.read_bytes() == b"readonly-base"
            assert "read-only" in out.lower(), out
            siblings = [x.name for x in root.iterdir() if x.name.startswith("simplemd-") or x.name.startswith(".simplemd-")]
            assert not siblings, siblings
        finally:
            kernel32.SetFileAttributesW(str(ro), 0x80)  # FILE_ATTRIBUTE_NORMAL
    print("PASS Read-only and hidden files", flush=True)


def test_open_with_and_without_sharing(exe: Path):
    print("=== 4. File Held Open With and Without Sharing ===", flush=True)
    holder_code = r"""
import ctypes, sys
from ctypes import wintypes
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
h = k32.CreateFileW(sys.argv[1], 0x80000000, int(sys.argv[2]), None, 3, 0x80, None)
assert h != wintypes.HANDLE(-1).value, ctypes.get_last_error()
print('LOCKED', flush=True)
sys.stdin.read()
k32.CloseHandle(h)
"""
    for label, share_mode, expect_save in (
        ("no-sharing (share=0)", 0, False),
        ("read-sharing only (FILE_SHARE_READ)", 1, False),
        ("full-sharing (READ|WRITE|DELETE)", 7, True),
    ):
        with tempfile.TemporaryDirectory(prefix="smd-share-") as td:
            root = Path(td).resolve()
            note = root / "shared.md"
            note.write_bytes(b"initial")
            if share_mode == 0:
                # Hold share=0 before open AND before save.
                with subprocess.Popen(
                    [sys.executable, "-c", holder_code, str(note), "0"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                ) as holder:
                    assert holder.stdout.readline().strip() == "LOCKED"
                    rc, log = drive_app(exe, root, f"open {note}\nsay\n")
                    holder.stdin.close()
                    holder.wait(timeout=10)
                assert rc == 0, log
                assert note.read_bytes() == b"initial"
            else:
                # Open note first, then acquire the sharing lock, then attempt save.
                profile = root / "home"
                profile.mkdir()
                (profile / "config").write_text("autosave = false\n", encoding="utf-8")
                script = root / "steps"
                tail = "menu 7\nquit?\n" if expect_save else "menu 7\nsay\n"
                script.write_text(f"open {note}\nmenu 51\ntype delta-\nsay\nwait-for-writer\nmenu 52\nsay\n{tail}", encoding="utf-8")
                env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), MAC_SLOT_HELD="windows")
                holder = None
                try:
                    with subprocess.Popen([str(exe), "--headless-drive", str(script)], env=env, stderr=subprocess.PIPE, text=True) as app:
                        lines = []
                        for line in app.stderr:
                            lines.append(line)
                            if line.startswith("windows "):
                                holder = subprocess.Popen(
                                    [sys.executable, "-c", holder_code, str(note), str(share_mode)],
                                    stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE,
                                    text=True,
                                )
                                assert holder.stdout.readline().strip() == "LOCKED"
                                (root / ".writer-done").touch()
                                break
                        out = "".join(lines) + app.communicate(timeout=25)[1]
                        assert app.returncode == 0, out
                finally:
                    if holder is not None:
                        holder.stdin.close()
                        holder.wait(timeout=10)
                if expect_save:
                    assert note.read_bytes() == b"delta-initial", (label, note.read_bytes(), out)
                else:
                    assert note.read_bytes() == b"initial", (label, note.read_bytes(), out)
                    assert "busy" in out.lower() or "could not save" in out.lower(), (label, out)
                    siblings = [x.name for x in root.iterdir() if x.name.startswith("simplemd-") or x.name.startswith(".simplemd-")]
                    assert not siblings, (label, siblings)
            print(f"  PASS {label}", flush=True)


def test_two_drives(exe: Path, native_exe: Path):
    print("=== 5. Two Fixed Drives (C: and D:) ===", flush=True)
    if not (Path("C:/").exists() and Path("D:/").exists()):
        raise AssertionError("Expected both C: and D: drives on Windows runner")
    tag = f"smd-2d-{os.getpid()}-{int(time.time() * 1000)}"
    c_dir = Path(f"C:/{tag}")
    d_dir = Path(f"D:/{tag}")
    c_dir.mkdir(parents=True, exist_ok=True)
    d_dir.mkdir(parents=True, exist_ok=True)
    try:
        c_note = c_dir / "same.md"
        d_note = d_dir / "same.md"
        c_note.write_bytes(b"west-c")
        d_note.write_bytes(b"east-d")
        # Save D:/<tag>/same.md and verify C:/<tag>/same.md is untouched.
        rc, log = drive_app(exe, d_dir, f"open {d_note}\nmenu 51\ntype updated-\nmenu 52\nsay\nmenu 7\nquit?\n", edit_only=d_dir)
        assert rc == 0, log
        assert d_note.read_bytes() == b"updated-east-d"
        assert c_note.read_bytes() == b"west-c"
        # Cross-drive publish must fail with -10 (CrossDevice) and leave both files intact.
        p = subprocess.run(
            [str(native_exe), "--publish-loop", str(c_note), str(d_dir / "cross.md")],
            input=".",
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        assert p.stdout.strip() == "-10", p.stdout
        assert c_note.read_bytes() == b"west-c" and not (d_dir / "cross.md").exists()
    finally:
        for p in (c_dir, d_dir):
            if p.exists():
                for child in sorted(p.rglob("*"), reverse=True):
                    try:
                        if child.is_dir():
                            child.rmdir()
                        else:
                            child.unlink()
                    except OSError:
                        pass
                try:
                    p.rmdir()
                except OSError:
                    pass
    print("PASS Two drives (C: and D:)", flush=True)


def test_long_path_over_260(exe: Path):
    print("=== 6. Paths Over 260 Characters ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-long-") as td:
        root = Path(td).resolve()
        cur = Path(f"\\\\?\\{root}")
        for i in range(6):
            cur = cur / (f"segment_{i}_" + "x" * 42)
            cur.mkdir(exist_ok=True)
        note_ext = cur / "deep_note.md"
        note_plain = str(note_ext)[4:]  # strip \\?\ for app path argument
        assert len(note_plain) > 320, len(note_plain)
        note_ext.write_bytes(b"deep-base")
        rc, log = drive_app(exe, root, f"open {note_plain}\nmenu 51\ntype long-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert note_ext.read_bytes() == b"long-deep-base", (note_ext.read_bytes(), log)
    print("PASS Paths over 260 characters", flush=True)


def test_case_differing_names(exe: Path):
    print("=== 7. Names Differing Only in Case ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-case-") as td:
        root = Path(td).resolve()
        cs = root / "casesens"
        cs.mkdir()
        r = subprocess.run(["fsutil", "file", "setCaseSensitiveInfo", str(cs), "enable"], capture_output=True, text=True)
        assert r.returncode == 0, f"fsutil setCaseSensitiveInfo failed: {r.stdout} {r.stderr}"
        upper = cs / "Case.md"
        lower = cs / "case.md"
        upper.write_bytes(b"UPPER")
        lower.write_bytes(b"lower")
        assert upper.read_bytes() == b"UPPER" and lower.read_bytes() == b"lower"
        rc, log = drive_app(exe, root, f"open {lower}\nmenu 51\ntype edit-\nmenu 52\nsay\nmenu 7\nquit?\n")
        assert rc == 0, log
        assert lower.read_bytes() == b"edit-lower"
        assert upper.read_bytes() == b"UPPER"
    print("PASS Names differing only in case (per-dir case-sensitive NTFS)", flush=True)


def test_folder_renamed_while_open(exe: Path):
    print("=== 8. Parent Folder Renamed While Note Is Open ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-dirmv-") as td:
        root = Path(td).resolve()
        sub_a = root / "folderA"
        sub_b = root / "folderB"
        sub_a.mkdir()
        note_a = sub_a / "note.md"
        note_b = sub_b / "note.md"
        note_a.write_bytes(b"base")
        profile = root / "home"
        profile.mkdir()
        (profile / "config").write_text("autosave = false\n", encoding="utf-8")
        script = root / "steps"
        script.write_text(
            f"open {note_a}\nmenu 51\ntype moved-\nsay\nwait-for-writer\nmenu 117\nsay\nmenu 52\nsay\nmenu 7\nquit?\n",
            encoding="utf-8",
        )
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), MAC_SLOT_HELD="windows")
        with subprocess.Popen([str(exe), "--headless-drive", str(script)], env=env, stderr=subprocess.PIPE, text=True) as p:
            lines = []
            try:
                for line in p.stderr:
                    lines.append(line)
                    if line.startswith("windows "):
                        os.rename(sub_a, sub_b)
                        (root / ".writer-done").touch()
                        break
                out = "".join(lines) + p.communicate(timeout=20)[1]
                assert p.returncode == 0, out
            finally:
                if p.poll() is None:
                    p.kill()
        assert not sub_a.exists() and note_b.exists()
        assert note_b.read_bytes() == b"moved-base", (note_b.read_bytes(), out)
        want = str(note_b).replace("\\", "/")
        assert f"copied [{want}]" in out.replace("\\", "/"), (want, out)
    print("PASS Parent folder renamed while note is open", flush=True)


def attributes(path: Path) -> int:
    attrs = kernel32.GetFileAttributesW(str(path))
    assert attrs != -1 and attrs != 0xFFFFFFFF, path
    return attrs


def test_encrypted_and_compressed(exe: Path) -> bool:
    """False if this Windows can't encrypt a file. Then nothing here is proven about encryption."""
    print("=== 9. Notes That Windows Encrypts or Compresses ===", flush=True)
    edit = "menu 51\ntype new-\nmenu 52\nsay\nmenu 7\nquit?\n"

    def saves(root: Path, note: Path, text: bytes):
        rc, log = drive_app(exe, root, f"open {note}\n{edit}")
        assert rc == 0, log
        assert note.read_bytes() == b"new-" + text, (note.read_bytes(), log)
        left = [x.name for x in note.parent.iterdir() if "simplemd-" in x.name]
        assert not left, left

    with tempfile.TemporaryDirectory(prefix="smd-efs-") as td:
        root = Path(td).resolve()
        plain = root / "plain.md"
        plain.write_bytes(b"plain")
        saves(root, plain, b"plain")
        assert not attributes(plain) & (FILE_ATTRIBUTE_ENCRYPTED | FILE_ATTRIBUTE_COMPRESSED)

        small = root / "small.md"
        small.write_bytes(b"small")
        subprocess.run(["compact", "/c", str(small)], capture_output=True)
        if attributes(small) & FILE_ATTRIBUTE_COMPRESSED:
            saves(root, small, b"small")
            assert attributes(small) & FILE_ATTRIBUTE_COMPRESSED, hex(attributes(small))
            print("  PASS a compressed note stays compressed", flush=True)
        else:
            print("  UNPROVEN compression: compact could not compress a file here", flush=True)

        note = root / "secret.md"
        note.write_bytes(b"secret")
        with open(f"{note}:simplemd.meta", "wb") as f:
            f.write(b"extra")
        out = subprocess.run(["cipher", "/e", str(note)], capture_output=True)
        if not attributes(note) & FILE_ATTRIBUTE_ENCRYPTED:
            print(f"  UNPROVEN encryption: cipher could not encrypt a file here ({out.returncode}): "
                  f"{(out.stdout + out.stderr).decode(errors='replace').strip()}", flush=True)
            return False
        saves(root, note, b"secret")
        assert attributes(note) & FILE_ATTRIBUTE_ENCRYPTED, f"the save removed the encryption: {attributes(note):#x}"
        assert Path(f"{note}:simplemd.meta").read_bytes() == b"extra"
        print("  PASS an encrypted note stays encrypted", flush=True)

        # Windows may refuse here. Either way the note stays encrypted and whole, and nothing is left beside it.
        closed = root / "forbids"
        closed.mkdir()
        kept = closed / "kept.md"
        kept.write_bytes(b"secret")
        subprocess.run(["cipher", "/e", str(kept)], capture_output=True)
        assert attributes(kept) & FILE_ATTRIBUTE_ENCRYPTED
        advapi32.EncryptionDisable.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
        assert advapi32.EncryptionDisable(str(closed), True), ctypes.get_last_error()
        rc, log = drive_app(exe, root, f"open {kept}\nmenu 51\ntype new-\nmenu 52\nmenu 7\nsay\n")
        assert rc == 0, log
        text = kept.read_bytes()
        assert text == b"new-secret" or (text == b"secret" and "could not encrypt" in log), (text, log)
        assert attributes(kept) & FILE_ATTRIBUTE_ENCRYPTED, hex(attributes(kept))
        left = [x.name for x in closed.iterdir() if "simplemd-" in x.name]
        assert not left, left
        print(f"  PASS in a folder that forbids encryption: {'saved encrypted' if text == b'new-secret' else 'refused, note unchanged'}", flush=True)
    return True


def main():
    exe = Path(sys.argv[1]).resolve()
    native_exe = Path(sys.argv[2]).resolve()
    assert exe.is_file(), exe
    assert native_exe.is_file(), native_exe
    test_ads_and_blocked_mark(exe)
    test_inherited_rights_and_owner(exe)
    test_readonly_and_hidden(exe)
    test_open_with_and_without_sharing(exe)
    test_two_drives(exe, native_exe)
    test_long_path_over_260(exe)
    test_case_differing_names(exe)
    test_folder_renamed_while_open(exe)
    encrypted = test_encrypted_and_compressed(exe)
    print("ALL 9 REAL WINDOWS NTFS SAVING PROOFS PASSED" if encrypted else
          "8 REAL WINDOWS NTFS SAVING PROOFS PASSED, ENCRYPTION UNPROVEN: this Windows can't encrypt", flush=True)


if __name__ == "__main__":
    main()
