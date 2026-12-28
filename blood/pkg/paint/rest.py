"""tools/proofs "$PWD/build" ../../pkg/paint/rest.py. Samples four seconds after opening."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
root=Path(sys.argv[1])
report=root/"rest.txt"
with report.open("w") as stream:
    for length in (1300,5000000):
        for variant in os.environ["STARTS"].split():
            name,mode=variant.split("-")
            exe=root/(name+".app")/"Contents/MacOS/simplemd-blood"
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                p=Path(tmp)
                note=p/"note.md"
                line=b"The cabin stands beside the lake.\n\n"
                note.write_bytes((line*(1+length//len(line)))[:length])
                steps=p/"steps"
                steps.write_text("mark 0\n"+"reader-idle\n"*10+"mark 200\nat cabin")
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/profile",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
                if mode=="default": env.pop("SIMPLEMD_BLOOD_DRAW",None)
                else: env["SIMPLEMD_BLOOD_DRAW"]=mode
                result=subprocess.run([exe,"--window-drive",steps,note],env=env,capture_output=True,text=True,timeout=12)
                assert not result.returncode,result.stderr[-500:]
                assert ("metal device" in result.stderr)==(mode=="metal")
                print(length,variant,os.getloadavg()[0],result.stderr,flush=True,file=stream)
