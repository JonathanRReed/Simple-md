"""An empty include, an absent one, and a populated one must stay distinct."""
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from lxml import html

assert os.environ["MAC_SLOT_HELD"]
with TemporaryDirectory() as d:
    root = Path(d)
    (root / ".git").mkdir()
    (root / ".git/HEAD").write_text("ref: refs/heads/main\n")
    for folder in ("src", "content", "website/content"):
        base = root / folder
        note = base / "topic/guide.mdx"
        note.parent.mkdir(parents=True)
        (base / "snippets").mkdir()
        (base / "snippets/part.mdx").write_text("Train **station**")
        (base / "partials").mkdir()
        (base / "partials/empty.mdx").touch()
        (base / "partials/caption.mdx").write_text("Go west")
        raw = """import Part from '/snippets/part.mdx'

Start

<Part />

@include "caption.mdx"

@include "empty.mdx"

@include "absent.mdx"

Finish"""
        note.write_text(raw)
        dest = base / "out.html"
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=d)
        subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=3)
        assert note.read_text() == raw
        article = html.parse(str(dest)).xpath("//article")[0]
        for node in article.xpath(".//details"):
            node.drop_tree()
        text = article.text_content()
        for word in ("Train station", "Go west", "Empty file", "Missing absent.mdx", "Finish"):
            assert word in text, (folder, word, text[:280])
            text = text.partition(word)[2]
    print("Site snippets, partials, empty files and missing files passed")

    (root / "docs").mkdir()
    (root / "src/components").mkdir()
    (root / "docs/guide.mdx").write_text("First **stop**")
    (root / "src/components/Note.mdx").write_text("Then home")
    note = root / "src/topic/aliases.mdx"
    raw = """import One from '@site/docs/guide.mdx'
import Two from '@/components/Note.mdx'

<One />

<Two />
"""
    note.write_text(raw)
    dest = root / "aliases.html"
    subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=3)
    text = html.parse(str(dest)).xpath("//article")[0].text_content()
    assert text.index("First stop") < text.index("Then home")
    assert note.read_text() == raw
    print("Two explicit aliases supplied the Markdown in source order.")

    code = "const el = <Panel a={42} />;\n" * 180
    (root / "src/topic/long.mdx").write_text("```tsx\n" + code + "```\n\nLast.")
    note.write_text("import Long from './long.mdx'\n\n<Long />")
    dest = root / "long.html"
    subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=3)
    article = html.parse(str(dest)).xpath("//article")[0]
    blocks = article.xpath(".//pre/code")
    assert len(blocks) == 1 and blocks[0].text_content() == code.rstrip()
    assert "Last." in article.text_content() and not article.xpath(".//panel")
    print("One complete imported code block, with no markup exposed after a slice.")

    note.write_text("import Demo from './long.mdx'\n\n<Demo />")
    dest = root / "demo.html"
    subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=3)
    article = html.parse(str(dest)).xpath("//article")[0]
    text = article.text_content()
    assert text.index("Interactive example") < text.index("From long.mdx") < text.index("Last.")
    assert article.xpath(".//pre/code")[0].text_content() == code.rstrip()
    print("A static example names the interaction and preserves its complete file.")

    (root / "content/_partials").mkdir()
    (root / "content/_partials/item.mdx").write_text("Early **arrival**")
    note = root / "content/topic/partials.mdx"
    note.write_text("""<$Partial path="item.mdx" />

<Partial path="item.mdx" variables={{name: run()}} />""")
    dest = root / "partials.html"
    subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=3)
    article = html.parse(str(dest)).xpath("//article")[0]
    for node in article.xpath(".//details"):
        node.drop_tree()
    text = article.text_content()
    assert text.count("Early arrival") == 2 and "substitutions unavailable" in text and "run()" not in text
    print("Partial text survived. No expression supplied a substitution.")

    note = root / "content/topic/prose.mdx"
    note.write_text("""Now prepare the example and
export your handler as the **default export**. It's a module.

Keep this.

```ts title="handler.ts"
import { send } from 'post'
import { api } from '@site/api'

interface Example {
  command: string
}

const a = { run: send }
```

After.""")
    dest = root / "prose.html"
    subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=3)
    article = html.parse(str(dest)).xpath("//article")[0]
    blocks = article.xpath(".//pre/code")
    assert len(blocks) == 1 and "const a = { run: send }" in blocks[0].text_content()
    assert "Keep this." in article.text_content() and "After." in article.text_content()
    print("Prose containing the word export left the next example intact.")

    (root / "content/_partials/city.mdx").write_text("Take **{{ .train }}** to {{ .city }}.")
    for n, props in enumerate(['{train:"Local",city:"York"}', '{train:"WRONG"}',
                               '{train:"WRONG",city:load()}', '{train:"WRONG",...more}',
                               '{train:"WRONG",city:"<Include src=bad />"}']):
        note.write_text('<$Partial path="city.mdx" variables={' + props + '} />')
        dest = root / f"variables{n}.html"
        subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=5)
        a = html.parse(str(dest)).xpath("//article")[0]
        for node in a.xpath(".//details"):
            node.drop_tree()
        words = a.text_content()
        if n == 0:
            assert "Take Local to York." in words and "unavailable" not in words, words
            assert a.xpath(".//strong[text()='Local']")
        else:
            assert "substitutions unavailable" in words and "WRONG" not in words, words
    print("Complete literal variables only, with Markdown preserved.")

    # @components can be either conventional site directory. Never try
    # the second one when the named file exists but was refused.
    (root / "components").mkdir()
    (root / "components/Ready.mdx").write_text("Take **the train**.")
    (root / "components/Note.mdx").write_text("Wrong duplicate")
    (root / "components/Link.mdx").write_text("Wrong fallback")
    (root / "src/components/Link.mdx").symlink_to(root / "components/Ready.mdx")
    (note.parent / "Empty.mdx").touch()
    raw = """import Ready from '@components/Ready.mdx'
import Note from '@components/Note.mdx'
import Link from '@components/Link.mdx'
import Escape from '@components/../components/Ready.mdx'
import Empty from './Empty.mdx'

<Ready />

<Note />

<Link />

<Escape />

<Empty />"""
    note.write_text(raw)
    dest = root / "component-parts.html"
    subprocess.run([sys.argv[1], "--headless-render", note, dest, "--html"], env=env, check=True, timeout=5)
    article = html.parse(str(dest)).xpath("//article")[0]
    text = article.text_content()
    assert text.count("Take the train.") == 1 and "Then home" in text, text
    assert "Wrong" not in text and "Empty file" in text and "Missing Empty.mdx" not in text, text
    print("Site component directories, refusals and empty Markdown passed.")
