"""The Mac install action sees only a disposable prefix and a recording clipboard."""
import os
from pathlib import Path
import subprocess
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    exe=root/"dialog"
    subprocess.run(["xcrun","clang","-fobjc-arc","-framework","Foundation",
                    "app/proof/InstallCommand.m","-o",exe],check=True)
    for case in ("offer","present","blocked"):
        home=root/case
        local=home/".local/bin"
        local.mkdir(parents=True)
        if case=="blocked":
            (local/"simplemd-blood").write_text("mine")
        path="/usr/bin:/bin:"+str(local)+("" if case=="present" else "-extra")
        env=dict(HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),PATH=path)
        subprocess.run([exe,case],cwd=home,env=env,check=True,timeout=5)
