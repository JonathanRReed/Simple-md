"""Record the real search arguments and hold the worker at two barriers."""
import os
import subprocess
import tempfile
from pathlib import Path

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"search-proof"
    folder=root/"folder"
    folder.mkdir(parents=True)
    for name in ("A.md","B.mdx"):
        (folder/name).write_text("Coast")
    subprocess.run(["xcrun","clang","-fobjc-arc","-std=c23","-framework","Foundation","-I","app/native",
                    "app/proof/search_host.m","-o",root/"proof"],check=True)
    subprocess.run([root/"proof"],cwd=root,env={"HOME":str(root),"PATH":"/usr/bin:/bin"},timeout=10,check=True)
