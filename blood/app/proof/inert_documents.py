"""Read generated notes, then inspect static output without a browser."""
from html.parser import HTMLParser
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.images = []
        self.words = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        assert tag not in {"script","iframe","video","object","base","embed","form","link","source","svg"}, tag
        for key,value in attrs:
            assert not key.startswith("on") and key not in {"is","srcset","action"}, key
            assert "Forgery" not in (value or ""), key
            if key == "href":
                self.links.append(value)
            if key == "src":
                assert tag == "img" and value.startswith("data:image/png;base64,")
                self.images.append(dict(attrs)["alt"])
            if key == "id":
                assert value not in self.ids
                self.ids.add(value)

    def handle_data(self, data):
        self.words.append(data)


with tempfile.TemporaryDirectory() as tmp, socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    listener.setblocking(False)
    root = Path(tmp).resolve()
    folder = root/"notes"
    folder.mkdir()
    marker = root/"ran"
    url = f"http://127.0.0.1:{listener.getsockname()[1]}/forbidden"
    action = f'fetch("{url}");require("fs").writeFileSync("{marker}","ran")'
    win = sys.platform == "win32" or bool(os.getenv("SIMPLEMD_WINE_CLI"))
    suffix = "%" if win else "?"
    code = "%25" if suffix=="%" else "%3F"
    for name in (folder/f"image #1{suffix}.png", root/"outside.png"):
        shutil.copyfile("spikes/page/moon.png",name)
    (folder/"alias.png").symlink_to(root/"outside.png")
    if hasattr(os, "mkfifo"):
        os.mkfifo(folder/"pipe.png")
    docs = {
        "author.md": f"""<figure><figcaption>Harbor</figcaption></figure>

<p is="Forgery" class="Forgery" style="color:Forgery" data-widget="Forgery"
 aria-label="Forgery" onclick='{action}'>Landing</p>

<iframe src="{url}"></iframe>

<video src="{url}"></video>

<img src="{url}" onerror='{action}'>

- [x] Checked
""",
        "links.md": f"""[Unsafe](javascript:alert) [File](file:///tmp/ignored) [Inline](data:text/plain,ignored)
[Page]({url}) [Mail](mailto:reader@example.invalid) [Local](other.md)

$\\href{{{url}}}{{math}}$

![Mail](mailto:reader@example.invalid) ![Remote]({url})
""",
        "paths.md": f"""![Allowed](image%20%231{code}.png)

![Escaped](../outside.png) ![Alias](alias.png) ![Missing](absent.png)
![Pipe](pipe.png) ![Directory](.) ![File]({(root/'outside.png').as_uri()})
![Localhost](file://localhost{root}/outside.png) ![Inline](data:image/png;base64,AAAA)
![Slash](/file:///outside.png) ![Web](/https://127.0.0.1/ignored)
""",
        "component.mdx": f"""<Card onClick={{() => fetch("{url}")}}>Shore</Card>

<span className="Forgery" onClick={{() => fetch("{url}")}}>East</span>
"""
    }
    for name, body in docs.items():
        note = folder/name
        note.write_text(f"# Ferry\n\n{body}\n\n<script>{action}</script>\n\nReturn\n")
        original = note.read_bytes()
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/(name+"-home")),
                   SIMPLEMD_BLOOD_EDIT_ONLY=str(folder),SIMPLEMD_BLOOD_DRAW="cpu")
        steps = root/"steps"
        click = "at Unsafe\nclick\n" if name=="links.md" else ""
        steps.write_text(f"open {note}\nat Ferry\n{click}say\nshot {root}/{name}-frame.png\n")
        def run(*args):
            result = subprocess.run([sys.argv[1],*args],env=env,capture_output=True,text=True,timeout=10)
            assert not marker.exists()
            try:
                connection, _ = listener.accept()
            except BlockingIOError:
                pass
            else:
                connection.close()
                raise AssertionError("unexpected request for "+name)
            assert result.returncode==0, (name,result.stderr[-500:])
            return result.stderr
        log = run("--headless-drive",steps)
        if click:
            assert "This kind of link isn't opened" in log, log[-300:]
        dest = root/(name+".html")
        run("--headless-render",note,dest,"--html")
        html = dest.read_text()
        parsed = Article()
        parsed.feed(html)
        words = "".join(parsed.words)
        assert "Ferry" in words and "Return" in words and "writeFileSync" not in words, name
        assert "default-src 'none'" in html and "no-referrer" in html
        if name=="author.md":
            assert all(word in words for word in ["Harbor","Landing","☑ Checked"]), words[-200:]
        assert parsed.links == ([url,"mailto:reader@example.invalid"] if click else []), parsed.links
        assert parsed.images == (["Allowed"] if name=="paths.md" else []), parsed.images
        pdf = root/(name+".pdf")
        run("--headless-render",note,pdf,"--pdf")
        paper = subprocess.check_output(["pdftotext","-raw",pdf,"-"],text=True,timeout=5)
        assert "Ferry" in paper and "Return" in paper and "writeFileSync" not in paper, name
        images = subprocess.check_output(["pdfimages","-list",pdf],text=True,timeout=5)
        assert sum(row.split()[2]=="image" for row in images.splitlines()[2:])==len(parsed.images), (name,images)
        assert note.read_bytes()==original
        print(name,"passed")
