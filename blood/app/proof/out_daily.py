"""Headless OUT proof covering OUT-01, OUT-02, OUT-11, OUT-22, OUT-23, OUT-24, OUT-50, OUT-55."""
from io import BytesIO
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from PIL import Image
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "profile"
    home.mkdir()
    steps = root / "steps"
    base_env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home),
                    SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu", TMPDIR=str(root))

    # 1. OUT-01: Standalone light HTML with reading typography (from BOTH light and dark mode configs).
    note = root / "Typography.md"
    note.write_text("# Pier\n\nProse with [a link](https://example.invalid) and `code`.\n")
    htmls = []
    for appearance in ("light", "dark"):
        (home / "config").write_text(f"appearance = {appearance}\ntheme-dark = contrast-dark\n")
        dest = root / f"out-{appearance}.html"
        subprocess.run([exe, "export", note, "--format", "html", "-o", dest],
                       env=base_env, check=True, timeout=15)
        html = dest.read_text()
        for expected in (
            "color-scheme:light",
            "background:white",
            "color:#242426",
            "font:19px/1.68 Charter,Georgia,serif",
            "max-width:58ch",
            "a{color:#315cc5}",
            "pre,code{background:#f2f2f4;font:14px/1.55 monospace}",
        ):
            assert expected in html, (appearance, expected)
        htmls.append(html)
    assert htmls[0] == htmls[1]
    (home / "config").write_text("")
    print("OUT-01 standalone light HTML & reading typography passed", flush=True)

    # 2. OUT-02: Bracket exact 64 UTF-16 unit cutoff vs 65 UTF-16 units for frontmatter lang/language.
    # Valid BCP-47 tag with extension subtags totaling exact 64 chars:
    # "fr-u-ca-" (8) + 6 * "12345678-" (54) + "ab" (2) = 64!
    tag64 = "fr-u-ca-" + "12345678-" * 6 + "ab"
    tag65 = "fr-u-ca-" + "12345678-" * 6 + "abc"
    assert len(tag64) == 64 and len(tag65) == 65
    for front, want in [
        (f"lang: {tag64}", "fr"),
        (f"lang: {tag65}", "en"),
        (f"language: {tag64}", "fr"),
        (f"language: {tag65}", "en"),
        ("language: de-ch\nlang: [fr]", "en"),
    ]:
        note.write_text(f"---\n{front}\n---\nBody\n")
        dest = root / "lang.html"
        dest.unlink(missing_ok=True)
        subprocess.run([exe, "export", note, "--format", "html", "-o", dest],
                       env=base_env, check=True, timeout=15)
        html = dest.read_text()
        assert f'<html lang="{want}">' in html, (front, html[:120])
    print("OUT-02 exact 64 vs 65 UTF-16 unit lang bracket passed", flush=True)

    # 3. OUT-11, OUT-24 & OUT-55: Print (menu 45 / Command+P) in light palette at full page width,
    #    with PDF Title metadata set to document title, keeping the current tab active.
    north = root / "North.md"
    south = root / "South.md"
    north.write_text("---\ntitle: Harbor Crossing\n---\n\nferry " + ("a " * 300) + "\n")
    south.write_text("# South Pier\n\nOther document.\n")
    printed_pages = []
    for theme_tag, name in [(24, "light"), (25, "dark")]:
        print_pdf = root / f"print-{name}.pdf"
        print_pdf.unlink(missing_ok=True)
        steps.write_text("\n".join([
            f"open {south}",
            f"open {north}",
            f"menu {theme_tag}",
            "menu 45",
            "at ferry",
        ]))
        env = dict(base_env, SIMPLEMD_BLOOD_OUTPUT_TEST="real", SIMPLEMD_BLOOD_PRINT_PDF=str(print_pdf))
        p = subprocess.run([exe, "--headless-drive", steps], env=env, capture_output=True, text=True, timeout=15)
        assert p.returncode == 0, p.stderr[-600:]
        assert print_pdf.exists(), p.stderr[-400:]
        info = subprocess.check_output(["pdfinfo", print_pdf], text=True)
        assert "Title:" in info and "Harbor Crossing" in info and "SimpleMD" not in info, info
        raw = subprocess.check_output(["pdftoppm", "-r", "72", "-gray", "-singlefile", print_pdf])
        sheet = Image.open(BytesIO(raw))
        dark_px = sheet.point(lambda g: 255 if g < 155 else 0)
        x, _, right, _ = dark_px.getbbox()
        assert 41 <= x <= 46 and sheet.width - 58 <= right <= sheet.width - 41, (name, x, right, sheet.width)
        assert sheet.histogram()[255] > sheet.width * sheet.height * 0.85
        printed_pages.append(raw)
    assert printed_pages[0] == printed_pages[1]
    # Also verify H1 and filename fallback titles in PDF metadata (OUT-24)
    for body, want_title in [("# Heading Title\n\nText\n", "Heading Title"), ("Plain body only.\n", "FallbackTitle")]:
        f = root / "FallbackTitle.md"
        f.write_text(body)
        dest = root / "meta.pdf"
        dest.unlink(missing_ok=True)
        subprocess.run([exe, "export", f, "--format", "pdf", "-o", dest], env=base_env, check=True, timeout=15)
        info = subprocess.check_output(["pdfinfo", dest], text=True)
        assert want_title in info and "SimpleMD" not in info, (want_title, info)
    print("OUT-11 full-width light print, OUT-24 PDF title metadata & OUT-55 active tab passed", flush=True)

    # 4. OUT-50: Print/PDF selects light picture sources while honoring responsive width conditions
    #    (positive width, negative too-wide width, negative dark-only, and #gh-light/dark-mode-only).
    pic_dir = root / "pics"
    pic_dir.mkdir()
    shutil.copyfile("spikes/page/moon.png", pic_dir / "moon.png")
    pic_note = pic_dir / "responsive.md"

    def pdf_image_count(md):
        pic_note.write_text(md + "\n")
        dest = root / "resp.pdf"
        dest.unlink(missing_ok=True)
        subprocess.run([exe, "--headless-render", pic_note, dest, "--pdf"],
                       env=base_env, stdout=subprocess.DEVNULL, check=True, timeout=10)
        listing = subprocess.check_output(["pdfimages", "-list", dest], text=True)
        return sum(1 for row in listing.splitlines()[2:] if len(row.split()) > 2 and row.split()[2] == "image")

    assert pdf_image_count('<picture><source media="(prefers-color-scheme: light) and (min-width: 350px)" srcset="moon.png 2x"><img src="gone.png"></picture>') == 1
    assert pdf_image_count('<picture><source media="(min-width: 900px)" srcset="moon.png 2x"><img src="gone.png"></picture>') == 0
    assert pdf_image_count('<picture><source media="(prefers-color-scheme: dark)" srcset="moon.png 2x"><img src="gone.png"></picture>') == 0
    assert pdf_image_count('![DarkOnly](moon.png#gh-dark-mode-only)') == 0
    assert pdf_image_count('![LightOnly](moon.png#gh-light-mode-only)') == 1
    print("OUT-50 positive & negative print picture conditions passed", flush=True)

    # 5. OUT-22 (closing tab discards queued export) & OUT-23 (remote-images off drops cached pictures).
    steps.write_text("\n".join([
        f"open {south}",
        f"open {north}",
        "hold-output 46",
        "menu 101",
        "resume-output",
    ]))
    env_out = dict(base_env, SIMPLEMD_BLOOD_OUTPUT_TEST="real")
    p = subprocess.run([exe, "--headless-drive", steps], env=env_out, capture_output=True, text=True, timeout=15)
    assert p.returncode == 0 and "prepared:" not in p.stderr, p.stderr[-500:]
    assert not (root / "result1.pdf").exists()

    png_bytes = (pic_dir / "moon.png").read_bytes()
    class ImgHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(png_bytes)))
            self.end_headers()
            self.wfile.write(png_bytes)
        def log_message(self, *args):
            pass

    subprocess.run(["openssl", "req", "-new", "-x509", "-nodes", "-newkey", "ec",
                    "-pkeyopt", "ec_paramgen_curve:prime256v1", "-keyout", "key", "-out", "cert",
                    "-days", "1", "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"],
                   cwd=root, check=True, capture_output=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), ImgHandler) as server:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(root / "cert", root / "key")
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            web_note = root / "Web.md"
            web_note.write_text(f"# Web\n\n![Remote](https://127.0.0.1:{server.server_port}/pic.png)\n")
            (home / "config").write_text("remote-images = true\n")
            env_web = dict(base_env,
                           SIMPLEMD_BLOOD_OUTPUT_TEST="real",
                           SIMPLEMD_BLOOD_TEST_PICTURE_PORT=str(server.server_port),
                           SIMPLEMD_BLOOD_TEST_PICTURE_CERT="".join((root / "cert").read_text().splitlines()[1:-1]))
            steps.write_text("\n".join([
                f"open {web_note}",
                "reader-idle",
                "menu 47",     # Export with remote image loaded -> result1.html has data:image/png
                "web-off",     # Turn remote-images off -> drops cached picture!
                "menu 47",     # Export again -> result2.html has NO data:image/png
            ]))
            p = subprocess.run([exe, "--headless-drive", steps], env=env_web, capture_output=True, text=True, timeout=15)
            assert p.returncode == 0, p.stderr[-600:]
            h1 = (root / "result1.html").read_text()
            h2 = (root / "result2.html").read_text()
            assert "data:image/png;base64," in h1
            assert "data:image/png;base64," not in h2
        finally:
            server.shutdown()
    print("OUT-22 closing export & OUT-23 remote-images invalidation passed", flush=True)
