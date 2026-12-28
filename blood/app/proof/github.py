"""Compare Blood's offscreen images with single-source controls. No browser."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def render(source, theme):
    note.write_text(source)
    image = root/"render.png"
    image.unlink(missing_ok=True)  # The renderer only creates new files.
    subprocess.run([exe, "--headless-render", note, image, "--theme", theme, "--height", "340"],
                   check=True, stderr=subprocess.PIPE, timeout=8)
    return image.read_bytes()


with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)
    note = root/"note.md"
    shutil.copyfile(Path(__file__).resolve().parents[2]/"spikes/page/moon.png", root/"moon.png")
    for theme, other in [("light","dark"), ("dark","light")]:
        control = render("![a](moon.png)",theme)
        assert render(f"![a](moon.png#gh-{theme}-mode-only)", theme) == control
        assert render(f"![a](moon.png#gh-{other}-mode-only)", theme) != control
        # Match the saved DOM fixture's compound media query. First match wins, then the 2x picture.
        source = (f'<picture><source media="(prefers-color-scheme: {other})" srcset="other.png">'
                  f'<source media="(prefers-color-scheme: {theme}) and (min-width: 0px)" srcset="b.png 1x, moon.png 2x">'
                  f'<source media="(prefers-color-scheme:{theme})" srcset="later.png">'
                  '<img src="fallback.png" alt="a" onerror="no()"></picture>')
        assert render(source, theme) == render('<img src="moon.png" alt="a">',theme), theme
        fallback = (f'<picture><source media="(prefers-color-scheme: {other})" srcset="other.png">'
                    '<img src="moon.png" alt="a"></picture>')
        assert render(fallback,theme) == render('<img src="moon.png" alt="a">',theme)
    note.write_bytes(b"--- \r\ntitle: Metadata title\r\n---   \r\n\r\n# Body heading\r\n\r\n")
    with note.open("a") as f:
        for entity in ["&#61;", "&#x3D;", "&equals;"]:
            f.write(f"See https://example.com/?a{entity}1&amp;b=2&quot; now.\n\n")
        f.write("https://example.com/?value&#61;\n\nhttps://example.com/?value&#61;&#x3D;1&quot; now\n\n"
                "https://example.com/?value&#61;&amp;other&equals;\n\nhttps://example.com&#61; text\n\n"
                "![dark](moon.png#gh-dark-mode-only) ![light](moon.png#gh-light-mode-only)")
    out = root/"output.html"
    subprocess.run([exe,"export",note,"--format=html","-o",out],check=True,timeout=8)
    html = out.read_text()
    assert html.count('href="https://example.com/?a=1&amp;b=2">https://example.com/?a=1&amp;b=2</a>&quot;') == 3
    for query in ["value=", "value==1", "value=&amp;other="]:
        assert f'href="https://example.com/?{query}"' in html, query
    assert 'href="https://example.com">https://example.com</a>= text' in html
    assert '<title>Metadata title</title>' in html and '<td>Metadata title</td>' in html
    assert '</table><h1 id="body-heading">Body heading</h1>' in html
    assert 'alt="light"' in html and 'alt="dark"' not in html
    print("Theme sources, fragments, bare queries and padded frontmatter passed")
