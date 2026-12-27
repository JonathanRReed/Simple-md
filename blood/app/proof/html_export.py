"""Exercise the export binary on copies. Parse HTML without loading its resources."""
from html.parser import HTMLParser
import base64
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


class Inspect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.links = []
        self.text = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        assert tag not in ('script','iframe','object','video','svg','embed','form','base','link')
        for name, value in attrs:
            assert not name.startswith('on')
            if name == 'src':
                assert tag == 'img' and value.startswith('data:image/png;base64,')
                raw = base64.b64decode(value.partition(',')[2],validate=True)
                assert raw.startswith(b'\x89PNG\r\n\x1a\n')
                self.images.append(raw)
            if name == 'href':
                self.links.append(value)

    def handle_data(self, data):
        self.text.append(data)


assert os.environ.get('MAC_SLOT_HELD')
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
    root = Path(tmp).resolve()
    folder = root/'note'
    folder.mkdir()
    (folder/'.git').mkdir()  # its own project, so ../moon.png is outside
    for parent in [root,folder]:
        shutil.copyfile('spikes/page/moon.png',parent/'moon.png')
    (folder/'linked.png').symlink_to(root/'moon.png')
    source = folder/'note.md'
    source.write_text('''# Title & details

- [x] done
- [ ] left

A **bold** [link](https://example.org/?a=1&b=2).

![moon](moon.png) ![outside](../moon.png) ![alias](linked.png)
![refused](https://example.org/x.png) [bad](javascript:alert)

| Name | Value |
| --- | --- |
| x | 10 |

```html
</code><script>bad()</script><img onerror="bad()">
```

<iframe src="https://example.org/"></iframe>
''')
    dest = folder/'result.html'
    old = set(folder.iterdir())
    command = [sys.argv[1],'--headless-render',source,dest,'--html']
    subprocess.run(command,check=True)
    assert set(folder.iterdir()) == old | {dest}
    output = dest.read_text()
    inspect = Inspect()
    inspect.feed(output)
    assert inspect.links == ['https://example.org/?a=1&b=2'], inspect.links
    assert len(inspect.images) == 1
    assert '☑ done' in ''.join(inspect.text) and '☐ left' in ''.join(inspect.text)
    assert '<title>Title &amp; details</title>' in output
    assert set(['h1','strong','pre','code','table','th','td','style']) <= set(inspect.tags)
    assert '<script>bad()</script>' in ''.join(inspect.text)
    assert 'default-src \'none\'' in output and 'no-referrer' in output
    dest.write_bytes(b'untouched')
    assert subprocess.run(command).returncode != 0
    assert dest.read_bytes() == b'untouched'
    print("HTML, raster image, escaping, links and exclusive creation passed")
