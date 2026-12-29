"""Headless security boundary proofs: SEC-09, 11, 16, 38, 39, 41, 42, 49, 53,
55, 58, 59, 62, 68, 69, 70, 71, 72."""
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
blood_root = Path(__file__).resolve().parents[2]
png = (blood_root / "spikes/page/moon.png").read_bytes()


class ImgCounter(HTMLParser):
    def __init__(self):
        super().__init__()
        self.imgs = []
        self.links = []
        self.ids = []
        self.words = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "img" and d.get("src", "").startswith("data:image/png;base64,"):
            self.imgs.append(d.get("alt", ""))
        if tag == "a" and "href" in d:
            self.links.append(d["href"])
        if "id" in d:
            self.ids.append(d["id"])

    def handle_data(self, data):
        self.words.append(data)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "profile"
    home.mkdir()
    (home / "config").write_text("autosave = false\n")
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
        SIMPLEMD_BLOOD_DRAW="cpu",
    )
    steps = root / "steps"

    def drive(actions, *args, expected_code=0, custom_env=None, cwd=None):
        steps.write_text("\n".join(actions))
        r = subprocess.run(
            [exe, "--headless-drive", steps, *args],
            env=custom_env or env,
            cwd=cwd or root,
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert r.returncode == expected_code and "FAILED" not in r.stderr, (
            actions[:4],
            r.returncode,
            r.stderr[-600:],
        )
        return r.stderr

    # ------------------------------------------------------------------
    # 1. SEC-72: Stale context menu rejection + disk containment recheck before Reveal
    # ------------------------------------------------------------------
    ctx_dir = root / "ctx"
    ctx_dir.mkdir()
    (ctx_dir / "hill.png").write_bytes(png)
    outside_png = root / "outside-secret.png"
    outside_png.write_bytes(png)
    ctx_note = ctx_dir / "Note.md"
    ctx_note.write_text("# Harbor\n\n![Hill](hill.png)\n\n[Peer](peer.md)\n")
    (ctx_dir / "peer.md").write_text("# Peer\n")

    # 1a: Valid image reveal works
    drive([
        f"open {ctx_note}",
        "reader-idle",
        "inside-image",
        f"image-menu {ctx_dir / 'hill.png'}",
        "menu 201",
        f"clipboard-is reveal {ctx_dir / 'hill.png'}",
    ])
    # 1b: Replacing hill.png with an escaping symlink AFTER context menu opened is rejected!
    ready = root / "ctx-ready.png"
    done = root / ".writer-done"
    done.unlink(missing_ok=True)
    steps.write_text("\n".join([
        f"open {ctx_note}",
        "reader-idle",
        "inside-image",
        f"image-menu {ctx_dir / 'hill.png'}",
        "private-paste clean",
        f"shot {ready}",
        "wait-for-writer",
        "menu 201",
        "clipboard-is clean",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, text=True) as proc:
        until = time.monotonic() + 10
        while not ready.exists():
            assert proc.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        (ctx_dir / "hill.png").unlink()
        (ctx_dir / "hill.png").symlink_to(outside_png)
        done.touch()
        err = proc.stderr.read()
        assert proc.wait(timeout=10) == 0 and "FAILED" not in err, err[-600:]
    # Restore regular hill.png
    (ctx_dir / "hill.png").unlink()
    (ctx_dir / "hill.png").write_bytes(png)
    done.unlink(missing_ok=True)

    # 1c: Stale menu request after document edit (revision change) is rejected!
    drive([
        f"open {ctx_note}",
        "reader-idle",
        "inside-image",
        f"image-menu {ctx_dir / 'hill.png'}",
        "private-paste clean",
        "menu 51",
        "writing-select 0 0",
        "type X",
        "menu 54",
        "menu 187",
        "reader-idle",
        "menu 201",
        "clipboard-is clean",
    ])
    # 1d: Stale menu request after switching to another folder's note is rejected!
    other_dir = root / "other_ctx"
    other_dir.mkdir()
    other_note = other_dir / "Other.md"
    other_note.write_text("# Other\n\nBody\n")
    drive([
        f"open {ctx_note}",
        "menu 187",
        "reader-idle",
        "inside-image",
        f"image-menu {ctx_dir / 'hill.png'}",
        "private-paste clean",
        f"open {other_note}",
        "reader-idle",
        "menu 201",
        "clipboard-is clean",
    ])
    print("SEC-72 passed: stale context menus rejected and REVEAL_IMAGE rechecks disk containment.", flush=True)

    # ------------------------------------------------------------------
    # 2. SEC-39: Image upload size (0-byte, >25 MiB) and extension checks
    # ------------------------------------------------------------------
    up_dir = root / "upload"
    up_dir.mkdir()
    up_note = up_dir / "Doc.md"
    up_note.write_text("Keep")
    empty_img = root / "empty.png"
    empty_img.write_bytes(b"")
    dotless_img = root / "png"
    dotless_img.write_bytes(png)
    dotfile_img = root / ".png"
    dotfile_img.write_bytes(png)
    bad_ext = root / "script.sh"
    bad_ext.write_bytes(png)
    huge_img = root / "huge.png"
    with huge_img.open("wb") as f:
        f.truncate(25 * 1024 * 1024 + 1)
    good_img = root / "good.png"
    good_img.write_bytes(png)

    drive([
        f"open {up_note}",
        "menu 51",
        f"image-panel {empty_img}",
        "menu 73",
        "notice-is Could not open this image.",
        "source-bytes Keep",
        f"image-drop {dotless_img}",
        "notice-is Unsupported image type.",
        "source-bytes Keep",
        f"image-drop {dotfile_img}",
        "notice-is Unsupported image type.",
        "source-bytes Keep",
        f"image-drop {bad_ext}",
        "notice-is Unsupported image type.",
        "source-bytes Keep",
        f"image-panel {huge_img}",
        "menu 73",
        "notice-is Images must be 25 MiB or smaller.",
        "source-bytes Keep",
        f"image-panel {good_img}",
        "menu 73",
        "image-link assets/Doc-",
    ])
    print("SEC-39 passed: 0-byte, dotless, bad extension, >25 MiB rejected; valid PNG imported.", flush=True)

    # ------------------------------------------------------------------
    # 3. SEC-53 & SEC-58: Document 64 MiB limit, export image 25 MiB limit,
    #    missing, unsupported regular file, and escaped symlink images
    # ------------------------------------------------------------------
    lim_dir = root / "limits"
    lim_dir.mkdir()
    huge_md = lim_dir / "huge.md"
    with huge_md.open("wb") as f:
        f.truncate(64 * 1024 * 1024 + 1)
    r_big = subprocess.run([exe, str(huge_md)], env=env, capture_output=True, text=True, timeout=10)
    assert r_big.returncode == 1 and r_big.stderr, (r_big.returncode, r_big.stderr)

    (lim_dir / "ok.png").write_bytes(png)
    (lim_dir / "escape.png").symlink_to(outside_png)
    (lim_dir / "unsupported.tiff").write_bytes(b"NOT_A_REAL_TIFF_UNSUPPORTED")
    (lim_dir / "unsupported.bmp").write_bytes(b"BM_UNSUPPORTED_BYTES")
    big_pic = lim_dir / "over25m.png"
    with big_pic.open("wb") as f:
        f.write(png)
        f.truncate(25 * 1024 * 1024 + 1)
    lim_note = lim_dir / "Export.md"
    lim_note.write_text(
        "# Pics\n\n"
        "![OK](ok.png)\n\n"
        "![Escaped](escape.png)\n\n"
        "![Missing](missing.png)\n\n"
        "![UnsupportedTiff](unsupported.tiff)\n\n"
        "![UnsupportedBmp](unsupported.bmp)\n\n"
        "![Over25M](over25m.png)\n"
    )
    lim_out = root / "limits.html"
    r_exp = subprocess.run([exe, "--headless-render", lim_note, lim_out, "--html"], env=env, capture_output=True, text=True, timeout=15)
    assert r_exp.returncode == 0, r_exp.stderr[-400:]
    ic = ImgCounter()
    ic.feed(lim_out.read_text())
    assert ic.imgs == ["OK"], ic.imgs
    print("SEC-53 & SEC-58 passed: 64 MiB doc limit, 25 MiB image limit, unsupported/missing/escaped skipped.", flush=True)

    # ------------------------------------------------------------------
    # 4. SEC-55 & SEC-59: Immutable files (chflags uchg) open read-only,
    #    refuse saves without locked temp files, no immutable flag propagation
    # ------------------------------------------------------------------
    imm_dir = root / "immutable"
    imm_dir.mkdir()
    imm_note = imm_dir / "locked.md"
    imm_note.write_text("Protected bytes")
    subprocess.run(["chflags", "uchg", str(imm_note)], check=True)
    try:
        drive([
            f"open {imm_note}",
            "reader-idle",
            "menu 51",
            "source-bytes Protected␠bytes",
            "menu 52",
        ])
        assert sorted(p.name for p in imm_dir.iterdir()) == ["locked.md"]
        assert imm_note.read_text() == "Protected bytes"
        assert (os.stat(imm_note).st_flags & stat.UF_IMMUTABLE) != 0
    finally:
        for p in imm_dir.iterdir():
            subprocess.run(["chflags", "nouchg", str(p)], check=False)
    # Also verify a normal saved file never acquires UF_IMMUTABLE
    norm_note = imm_dir / "normal.md"
    norm_note.write_text("Hello")
    drive([
        f"open {norm_note}",
        "menu 51",
        "writing-select 5 5",
        "type !",
        "menu 52",
        "source-bytes Hello!",
    ])
    assert norm_note.read_text() == "Hello!"
    assert (os.stat(norm_note).st_flags & stat.UF_IMMUTABLE) == 0
    print("SEC-55 & SEC-59 passed: uchg file read-only without temp files; saves never set UF_IMMUTABLE.", flush=True)

    # ------------------------------------------------------------------
    # 5. SEC-71: Unix CLI lease directory & slot file owner/mode/type checks
    # ------------------------------------------------------------------
    wait_note = root / "WaitTarget.md"
    wait_note.write_text("Wait target")
    st_note = os.stat(wait_note)
    slot_name = f"{st_note.st_dev}-{st_note.st_ino}"

    def check_wait_rejected(label, setup_fn):
        w_home = root / f"wait-{label}"
        w_home.mkdir()
        wait_dir = w_home / "simplemd-blood-wait"
        setup_fn(wait_dir, slot_name)
        w_env = dict(env, SIMPLEMD_BLOOD_HOME=str(w_home), SIMPLEMD_BLOOD_CALLER_TEST="1")
        w_steps = root / f"wait-{label}.steps"
        w_steps.write_text("say\nquit?")
        r = subprocess.run([exe, "--headless-drive", w_steps, "--wait", str(wait_note)], env=w_env, capture_output=True, text=True, timeout=10)
        assert r.returncode == 1, (label, r.returncode, r.stderr[-400:])

    # 5a: Directory with world/group permissions (0755)
    check_wait_rejected("dirmode", lambda d, _: (d.mkdir(mode=0o755), os.chmod(d, 0o755)))
    # 5b: Directory is a symlink
    real_d = root / "real-wait-dir"
    real_d.mkdir(mode=0o700)
    check_wait_rejected("dirlink", lambda d, _: d.symlink_to(real_d))
    # 5c: Slot file is a symlink
    dummy_target = root / "dummy-slot"
    dummy_target.write_text("")
    os.chmod(dummy_target, 0o600)
    check_wait_rejected("slotlink", lambda d, s: (d.mkdir(mode=0o700), (d / s).symlink_to(dummy_target)))
    # 5d: Slot file is a FIFO
    check_wait_rejected("slotfifo", lambda d, s: (d.mkdir(mode=0o700), os.mkfifo(d / s, 0o600)))
    # 5e: Slot file has wrong mode (0644)
    check_wait_rejected("slotmode", lambda d, s: (d.mkdir(mode=0o700), (d / s).write_text(""), os.chmod(d / s, 0o644)))
    # 5f: Slot file is hardlinked (st_nlink == 2)
    extra_link = root / "extra-hardlink"
    check_wait_rejected("slotnlink", lambda d, s: (d.mkdir(mode=0o700), (d / s).write_text(""), os.chmod(d / s, 0o600), os.link(d / s, extra_link)))
    print("SEC-71 passed: CLI wait lease rejects bad dir/slot modes, symlinks, FIFOs, and hardlinks.", flush=True)

    # ------------------------------------------------------------------
    # 6. SEC-70: Inspect entitlements on SimpleMD Blood.app (zero allow-jit / extra entitlements)
    # ------------------------------------------------------------------
    app_bundle = exe.parents[2]
    if app_bundle.suffix == ".app":
        cs = subprocess.run(["codesign", "-d", "--entitlements", ":-", str(app_bundle)], capture_output=True, text=True, timeout=10)
        assert cs.returncode == 0, cs.stderr
        assert "allow-jit" not in cs.stdout and "allow-unsigned-executable-memory" not in cs.stdout, cs.stdout
        print("SEC-70 bundle check passed: zero JIT or unexpected entitlements declared.", flush=True)

    # ------------------------------------------------------------------
    # 7. SEC-38: CLI rejects file:///...%00, FILE:///...%00, >32768 UTF-16 path
    # ------------------------------------------------------------------
    for bad_arg in [
        "file:///notes/a%00.md",
        "FILE:///notes/a%00.md",
        "simplemd://open?path=relative.md",
        "simplemd://open?path=/nul%00.md",
        "/" + "a" * 32768 + ".md",
    ]:
        r_bad = subprocess.run([exe, bad_arg], env=env, capture_output=True, text=True, timeout=10)
        assert r_bad.returncode in (1, 2), (bad_arg[:40], r_bad.returncode, r_bad.stderr)
    print("SEC-38 CLI checks passed: NUL file URLs, relative scheme paths, and >32768 paths rejected.", flush=True)

    # ------------------------------------------------------------------
    # 8. SEC-11, 16, 42, 62, 68, 69: Schemes before/after resolution, Git/Astro
    #    containment for BOTH pictures and links, document scope, malformed remote,
    #    and leading slash scheme injection
    # ------------------------------------------------------------------
    proj = root / "proj"
    docs = proj / "src/content/blog"
    docs.mkdir(parents=True)
    (proj / "astro.config.mjs").write_text("")
    (proj / "public/images").mkdir(parents=True)
    (proj / "public/images/pub.png").write_bytes(png)
    (docs / "local.png").write_bytes(png)
    (docs / "sibling.md").write_text("# Sibling\n")
    (root / "secret.md").write_text("# Secret\n")

    url_note = docs / "Urls.md"
    url_note.write_text(
        "# URLs\n\n"
        "[JS](javascript:alert(1)) [MixedJS](JaVaScRiPt:x) [TabJS](java\tscript:x) "
        "[Data](data:image/png;base64,AA) [File](file:///tmp/a.png) [UNC](\\\\host\\image) [VBS](vbscript:x)\n\n"
        "[Mail](mailto:x@example.test) [Sib](./sibling.md) [Esc](../../../../secret.md)\n\n"
        "[SlashFile](/file:///etc/passwd) [SlashWeb](/https://evil.test/track.png) [SlashJS](/javascript:alert(1))\n\n"
        "[Http1](HTTP://127.0.0.1/pixel.svg) [Http2](http:/127.0.0.1/pixel.svg) [Http3](http:127.0.0.1/pixel.svg) [Http4](http:///127.0.0.1/pixel.svg)\n\n"
        "![Local](./local.png) ![Pub](/images/pub.png) ![EscPic](../../../../outside-secret.png)\n\n"
        "![SlashFilePic](/file:///etc/passwd) ![SlashProjPic](/file:///proj/secret.png) ![SlashHttpsPic](/https://evil.test/track.png)\n\n"
        "![BadHttp1](http:/127.0.0.1/pixel.svg) ![BadHttp2](http:127.0.0.1/pixel.svg) ![BadHttp3](http:///127.0.0.1/pixel.svg)\n"
    )
    url_out = root / "urls.html"
    assert subprocess.run([exe, "--headless-render", url_note, url_out, "--html"], env=env, capture_output=True, text=True, timeout=15).returncode == 0
    uic = ImgCounter()
    uic.feed(url_out.read_text())
    assert uic.imgs == ["Local", "Pub"], uic.imgs
    assert "mailto:x@example.test" in uic.links
    assert "HTTP://127.0.0.1/pixel.svg" in uic.links
    for bad_scheme in ("javascript:", "data:", "file:", "vbscript:", "http:/127", "http:127"):
        assert not any(bad_scheme in lk.lower() for lk in uic.links), (bad_scheme, uic.links)
    for label in ("Http1", "Http2", "Http3", "Http4"):
        assert label in "".join(uic.words), label

    # Link navigation containment + leading slash + scheme checks inside Astro & Git roots
    drive([
        f"open {url_note}",
        "reader-idle",
        "context-target follow ./sibling.md",
        "context-target blocked ../../../../secret.md",
        "context-target blocked /file:///etc/passwd",
        "context-target blocked /https://evil.test/track.png",
        "context-target blocked /javascript:alert(1)",
        "context-target blocked javascript:alert(1)",
        "context-target blocked file:///tmp/a.png",
        "context-target blocked data:text/plain,x",
        "context-target blocked vbscript:x",
    ])
    # Document scope check (SEC-42): stdin opened with cwd=docs cannot load local.png or sibling.md!
    stdin_steps = root / "stdin-scope.steps"
    stdin_steps.write_text("reader-idle\nno-image\ncontext-target blocked local.png\ncontext-target blocked ./sibling.md\n")
    r_sc = subprocess.run(
        [exe, "--headless-drive", stdin_steps, "-"],
        cwd=docs,
        env=env,
        input="![Local](local.png)\n\n[Sib](./sibling.md)\n",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert r_sc.returncode == 0 and "FAILED" not in r_sc.stderr, r_sc.stderr[-500:]
    # Package manifest alone (package.json without .git) must NOT grant sibling picture/link access (SEC-16)
    pkg_only = root / "pkg_only"
    (pkg_only / "docs").mkdir(parents=True)
    (pkg_only / "sibling").mkdir(parents=True)
    (pkg_only / "package.json").write_text("{}\n")
    (pkg_only / "sibling/secret.png").write_bytes(png)
    (pkg_only / "sibling/secret.md").write_text("# Secret Sibling\n")
    pkg_note = pkg_only / "docs/Note.md"
    pkg_note.write_text("# PkgOnly\n\n![Sib](../sibling/secret.png)\n\n[Sib](../sibling/secret.md)\n")
    pkg_out = root / "pkg_only.html"
    assert subprocess.run([exe, "--headless-render", pkg_note, pkg_out, "--html"], env=env, capture_output=True, text=True, timeout=15).returncode == 0
    assert "data:image/png;base64," not in pkg_out.read_text()
    drive([f"open {pkg_note}", "reader-idle", "no-image", "context-target blocked ../sibling/secret.md"])

    # Astro symlinked public/ directory and MDX import escapes must be blocked
    astro_sym = root / "astro_sym"
    (astro_sym / "src/content").mkdir(parents=True)
    (astro_sym / "astro.config.mjs").write_text("")
    outside_pub = root / "outside_pub_sec"
    outside_pub.mkdir()
    (outside_pub / "leak.png").write_bytes(png)
    (outside_pub / "leak.txt").write_text("TOP_SECRET_MDX_IMPORT_LEAK")
    (astro_sym / "public").symlink_to(outside_pub)
    (astro_sym / "src/content/link.md").symlink_to(outside_pub / "leak.txt")
    astro_sym_note = astro_sym / "src/content/Post.mdx"
    astro_sym_note.write_text(
        'import L1 from "../../../outside_pub_sec/leak.txt"\n'
        'import L2 from "./link.md"\n\n'
        '# AstroSym\n\n![PubLink](/leak.png)\n\n<L1 />\n\n<L2 />\n'
    )
    astro_sym_out = root / "astro_sym.html"
    assert subprocess.run([exe, "--headless-render", astro_sym_note, astro_sym_out, "--html"], env=env, capture_output=True, text=True, timeout=15).returncode == 0
    astro_sym_html = astro_sym_out.read_text()
    assert "data:image/png;base64," not in astro_sym_html and "TOP_SECRET_MDX_IMPORT_LEAK" not in astro_sym_html

    print("SEC-11, 16, 42, 62, 68, 69 passed: project containment, document scope, schemes, leading slash.", flush=True)

    # ------------------------------------------------------------------
    # 9. SEC-49 & SEC-09: Live edit removes first duplicate ID and recovers clean ID
    # ------------------------------------------------------------------
    dup_note = root / "Dup.md"
    dup_note.write_text('<a id="same"></a>\n\n<a id="same"></a>\n\n# Same\n\n[Jump](#same)\n')
    drive([
        f"open {dup_note}",
        "reader-idle",
        'html-has id="user-content-same"',
        'html-has id="user-content-same-1"',
        'html-has id="same"',
        "menu 51",
        "writing-select 0 19",
        "key 127 0",
        "reader-idle",
        'html-no id="user-content-same-1"',
        'html-has id="user-content-same"',
        'html-has id="same"',
    ])
    # Duplicate heading recovery on the same open pane
    dup_h = root / "DupH.md"
    dup_h.write_text("# Same\n\n# Same\n\n[Jump](#same)\n")
    drive([
        f"open {dup_h}",
        "reader-idle",
        'html-has id="same-1"',
        "menu 51",
        "writing-select 0 8",
        "key 127 0",
        "reader-idle",
        'html-no id="same-1"',
        'html-has id="same"',
    ])
    print("SEC-49 & SEC-09 passed: live edit removes earlier duplicate ID and recovers generated ID.", flush=True)

    # ------------------------------------------------------------------
    # 10. SEC-41: Vary remote-images=false vs true for BOTH HTML and PDF/print export
    # ------------------------------------------------------------------
    reqs = []

    class WebHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            reqs.append(self.path)
            if self.path == "/doctype.svg":
                body = b'<!DOCTYPE svg SYSTEM "http://127.0.0.1/dtd"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20"/></svg>'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Content-Type", "image/svg+xml")
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(png)))
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(png)

    subprocess.run(
        [
            "openssl", "req", "-new", "-x509", "-nodes", "-newkey", "ec",
            "-pkeyopt", "ec_paramgen_curve:prime256v1", "-keyout", "key", "-out", "cert",
            "-days", "1", "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1",
        ],
        cwd=root,
        check=True,
        capture_output=True,
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), WebHandler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(root / "cert", root / "key")
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base_url = f"https://127.0.0.1:{server.server_port}"
    cert_b64 = "".join((root / "cert").read_text().splitlines()[1:-1])

    web_dir = root / "web_sec41"
    web_dir.mkdir()
    web_note = web_dir / "Remote.md"
    web_note.write_text(f"# Remote\n\n![Net]({base_url}/pic.png)\n\n![Esc](../outside-secret.png)\n")

    # 10a: remote-images = false -> 0 server requests, neither HTML nor PDF embeds image
    h_off = root / "home-off"
    h_off.mkdir()
    (h_off / "config").write_text("autosave = false\nremote-images = false\n")
    env_off = dict(
        env,
        SIMPLEMD_BLOOD_HOME=str(h_off),
        SIMPLEMD_BLOOD_TEST_PICTURE_PORT=str(server.server_port),
        SIMPLEMD_BLOOD_TEST_PICTURE_CERT=cert_b64,
    )
    drive([f"open {web_note}", "reader-idle", "web-output missing"], custom_env=env_off)
    assert reqs == [], reqs

    # 10b: remote-images = true -> server hit once, BOTH HTML and PDF embed image, escaped local still blocked
    h_on = root / "home-on"
    h_on.mkdir()
    (h_on / "config").write_text("autosave = false\nremote-images = true\n")
    env_on = dict(
        env,
        SIMPLEMD_BLOOD_HOME=str(h_on),
        SIMPLEMD_BLOOD_TEST_PICTURE_PORT=str(server.server_port),
        SIMPLEMD_BLOOD_TEST_PICTURE_CERT=cert_b64,
    )
    drive([f"open {web_note}", "web-idle", "reader-idle", "web-image", "web-output loaded"], custom_env=env_on)
    assert reqs == ["/pic.png"], reqs

    # 10c: Remote SVG containing <!DOCTYPE must be rejected (state 7) even when remote-images = true
    svg_rem = web_dir / "RemoteDoctypeSvg.md"
    svg_rem.write_text(f"# SVG\n\n![DoctypeSvg]({base_url}/doctype.svg)\n")
    drive([f"open {svg_rem}", "web-idle", "reader-idle", "no-image"], custom_env=env_on)
    assert "/doctype.svg" in reqs, reqs
    server.shutdown()
    print("SEC-41 passed: remote-images off/on enforced across reader, HTML export, and PDF/print.", flush=True)
