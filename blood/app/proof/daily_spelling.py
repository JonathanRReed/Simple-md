"""The same made-up word is eligible in prose only, in both Source and Live."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
word = "qzxvvqzxvv"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    for which, mode in enumerate([51,59]):
        for omit in [True,False]:
            body = f"---\ntitle: {word}\n---\n\nThe {word} bird. `{word}` https://{word}.test/\n\n```js\n{word}\n```\n\nEnd."
            start = body.index("The ")+4
            if omit:
                body = body.replace("The "+word, "The blue")
            note = root/f"words{which}-{omit}.md"
            note.write_text(body)
            actions = [f"open {note}", f"menu {mode}", "reader-idle", "reader-idle",
                       f"spelling-range {start} {start+len(word)}", "cmd q", "quit?"]
            steps.write_text("\n".join(actions))
            result = subprocess.run([sys.argv[1], "--window-drive", steps], env=env, timeout=18,
                                    capture_output=True, text=True)
            if "active 1" in result.stderr:
                sys.exit(result.stderr)
            if omit:
                assert result.returncode==1 and "FAILED spelling-range" in result.stderr, result.stderr
            else:
                assert result.returncode==0, (mode,result.stderr)
            assert note.read_text()==body
    html=root/"html.md"
    html.write_text(f'<div algn="center">\n  {word}\n</div>\n\nAfter.')
    steps.write_text(f"open {html}\nmenu 51\nreader-idle\nreader-idle\nspelling-range 22 32\ncmd q\nquit?\n")
    subprocess.run([sys.argv[1],"--window-drive",steps],env=env,check=True,timeout=18)
print("Source and Live identified only the misspelling in prose")
