"""Drive the real export command with private panels and a controlled clock."""
from pathlib import Path
import os, ssl, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import subprocess
import sys
import tempfile
from fixtures import desk_path

exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"North.md"
    other = root/"South.md"
    note.write_bytes("# Ferry\n\nOriginal text.\n\nMore text.\n".encode("utf-8"))
    other.write_bytes("# South\n\nDifferent file.".encode("utf-8"))
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu", TMPDIR=tmp)
    def drive(clock, *commands):
        steps.write_text("\n".join([f"open {note}", *commands]))
        result = subprocess.run([exe, "--headless-drive", steps], env=dict(env,SIMPLEMD_BLOOD_OUTPUT_TEST=clock),
                                capture_output=True, timeout=12, text=True)
        assert not result.returncode, (commands,result.stderr[-1000:])
        return result.stderr

    for tag, message in [(45,"Preparing to print"), (46,"Preparing export"), (47,"Preparing export")]:
        for ms in [299,300,14999,15000]:
            log = drive(str(ms),f"menu {tag}","source-bytes # Ferry␊␊Original text.␊␊More text.␊")
            late = ms==15000
            assert log.count(message)==int(300<=ms<15000), (tag,ms,log)
            assert ("longer than 15 seconds" in log)==late,log
            if tag==45:
                assert ("print:" in log)==(not late),log
                if not late: assert "Original text" in log,log
            else:
                ext = "pdf" if tag==46 else "html"
                dest = root/("result1."+ext)
                assert dest.exists()==(not late),log
                if late:
                    assert "prepared:" not in log
                    continue
                row = next(r for r in log.splitlines() if r.startswith("prepared: "))
                path = Path(row.split(" in ")[0][10:])
                assert path.suffix=="."+ext and path.read_bytes()==dest.read_bytes()
                assert f"in {desk_path(root)} filter " in row and ("com.adobe.pdf" if tag==46 else "public.html") in row
                dest.unlink()
    log = drive("late-print","menu 45")
    assert "print preview took longer than 15 seconds" in log and "print:" not in log,log
    print("Progress, deadlines, filters, completed copies and print dispatch passed",flush=True)

    # OUT-16 & OUT-17: Actual edit and format switch produce fresh prepared exports (no stale artifact).
    edit_note = root/"LiveEdit.md"
    edit_note.write_text("# Rev1\n\nAlpha\n")
    steps.write_text("\n".join([
        f"open {edit_note}", "menu 47", "menu 51", "writing-select 0 6", "type # Rev2",
        "menu 187", "menu 47", "menu 46",
    ]))
    r_inv = subprocess.run([exe, "--headless-drive", steps], env=dict(env, SIMPLEMD_BLOOD_OUTPUT_TEST="real"),
                           capture_output=True, timeout=12, text=True)
    assert not r_inv.returncode, r_inv.stderr[-600:]
    h1, h2, p1 = root/"result1.html", root/"result2.html", root/"result3.pdf"
    assert "Rev1" in h1.read_text() and "Rev2" not in h1.read_text()
    assert "Rev2" in h2.read_text() and "Rev1" not in h2.read_text()
    pdf_txt = subprocess.check_output(["pdftotext", p1, "-"], text=True)
    assert "Rev2" in pdf_txt and "Rev1" not in pdf_txt
    for f in (h1, h2, p1): f.unlink()
    print("OUT-16 & OUT-17 live edit and format-switch export invalidation passed",flush=True)

    for tag in [45,46,47]:
        note = root/f"Revision-{tag}.md"
        note.write_bytes("# Ferry\n\nOriginal text.\n\nMore text.\n".encode("utf-8"))
        ext = "pdf" if tag==46 else "html"
        taken = root/("result1."+ext)
        taken.write_text("winner")
        log = drive("retry",f"hold-output {tag}","menu 51","writing-select 0 0","type Changed",
                    "source-bytes Changed# Ferry␊␊Original text.␊␊More text.␊",
                    f"open {other}","source-bytes # South␊␊Different file.","resume-output","source-bytes # South␊␊Different file.")
        if tag==45:
            assert "print preview took longer" in log and "Original text." in log and "Different file." not in log,log
        else:
            assert "File already exists" in log and log.count("prepared: ")==2,log
            dest = root/("result2."+ext)
            text = subprocess.check_output(["pdftotext",dest,"-"],text=True) if tag==46 else dest.read_text()
            assert "Original text." in text and "Different file." not in text and "Changed" not in text
            assert taken.read_text()=="winner"
            dest.unlink()
        taken.unlink()
    print("Queued revision survived an edit, a new document, occupied output and retry")

    note = root/"North.md"
    home = root/"profile"
    home.mkdir(exist_ok=True)
    (home/"config").write_text("remote-images = true\n")
    log = drive("real","hold-output 46","web-off","resume-output")
    assert "prepared:" not in log and not (root/"result1.pdf").exists(),log
    (home/"config").write_text("")
    print("A changed picture preference discarded the earlier request")

    from PIL import Image
    from io import BytesIO
    note.write_bytes(("# Ferry\n\n"+"a "*300).encode("utf-8"))
    sheets=[]
    for theme in (24,25):
        log=drive("real",f"menu {theme}","menu 46")
        pdf=root/"result1.pdf"
        assert pdf.exists(),(theme,sorted(x.name for x in root.iterdir()),log)
        raw=subprocess.check_output(["pdftoppm","-r","72","-gray","-singlefile",pdf])
        sheet=Image.open(BytesIO(raw))
        dark=sheet.point(lambda gray: 255 if gray<155 else 0)
        x,_,right,_=dark.getbbox()
        assert 41<=x<=46 and sheet.width-58<=right<=sheet.width-41, (x,right,sheet.width)
        assert sheet.histogram()[255]>sheet.width*sheet.height*.85
        sheets.append(raw)
        pdf.unlink()
    assert sheets[0]==sheets[1]
    print("Light and dark readers produced the same full-width light page")
    picture = root/"Map #1.png"
    Image.new("RGB",(120,60),"navy").save(picture)
    os.link(picture,root/"Alias.png")
    note.write_bytes("![Map](Map%20%231.png)\n\n![Alias](Alias.png)".encode("utf-8"))
    log = drive("real","menu 47")
    assert log.count("reused raster")==1,log
    html=(root/"result1.html").read_text()
    assert html.count("data:image/png;base64,")==2 and str(root) not in html and desk_path(root) not in html
    print("Two appearances of one local image used one encoding")

    # Let the reader start a permitted loopback image. Neither delivery nor
    # a new fetch should occur while print and PDF wait on this transfer.
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            done.wait(12)
        def log_message(self,*args):
            pass

    hits = []
    done = threading.Event()
    subprocess.run(["openssl","req","-new","-x509","-nodes","-newkey","ec","-pkeyopt","ec_paramgen_curve:prime256v1",
                    "-keyout","key","-out","cert","-days","1","-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1"],cwd=root,check=True,capture_output=True)
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(root/"cert",root/"key")
        server.socket = context.wrap_socket(server.socket,server_side=True)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        env["SIMPLEMD_BLOOD_TEST_PICTURE_PORT"] = str(server.server_port)
        env["SIMPLEMD_BLOOD_TEST_PICTURE_CERT"] = "".join((root/"cert").read_text().splitlines()[1:-1])
        try:
            for tag in (45,46):
                note.write_bytes(f"# Ferry\n\n![Boat](https://127.0.0.1:{server.server_port}/{tag})".encode("utf-8"))
                start = time.monotonic()
                log = drive("real","menu 295","web-states 0",f"menu {tag}")
                assert 2 <= time.monotonic()-start < 7,log
                assert "Pictures took longer than 2 seconds" in log and "progress:" in log,log
                assert "prepared:" not in log and "print:" not in log,log
            assert hits==["/45","/46"],hits
        finally:
            done.set()
            server.shutdown()
    print("The print and PDF image deadlines stopped both delayed transfers before dispatch")
