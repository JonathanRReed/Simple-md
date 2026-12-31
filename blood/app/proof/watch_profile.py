"""Synchronize a config replacement with a live headless reader."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from drive_cases import wait_marker, finish_drive

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    note=root/"Pier.md"
    note.write_text("Pier")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    steps=root/"steps"
    config=home/"config"
    for healthy in (False,True):
        if healthy:
            config.write_text("reading-font-size=21\n")
        else:
            config.mkdir()
        marker=root/"ready.png"
        done=root/".writer-done"
        actions="reader-idle\n"* (1 if healthy else 6)
        steps.write_text(f"""open {note}
typography {21 if healthy else 19} 1
config-watch {'healthy' if healthy else 'retry'}
shot {marker}
wait-for-writer
{actions}typography 24 1
config-watch healthy
say
""")
        with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as proc:
            wait_marker(proc,marker)
            if not healthy:
                config.rmdir()
            staged=root/"new"
            staged.write_text("reading-font-size=24\nzoom=3\nwindow=0 0 1 1\n")
            staged.replace(config)
            done.touch()
            finish_drive(proc)
        marker.unlink()
        done.unlink()
        assert config.read_text().endswith("zoom=3\nwindow=0 0 1 1\n")
        print("atomic edit" if healthy else "startup outage and recovery","passed")

    # Hold the second write until the app has processed events for 130 ms.
    # The pending check also requires that the first notification reached the app.
    config.write_text("reading-font-size=21\n")
    steps.write_text(f"""open {note}
typography 21 1
say-status
stay 130
config-watch pending
stay 500
typography 26 1
notice-is
config-details
shot {root}/good.png
wait-for-writer 2
stay 500
notice-is 1 config problem. Line 2: Expected key = value.
config-details 1 config problem. Line 2: Expected key = value.
shot {root}/bad.png
wait-for-writer 3
stay 500
typography 19 1
notice-is Config missing. Using defaults.
shot {root}/gone.png
wait-for-writer 4
stay 500
typography 22 1
config-watch healthy
config-details
notice-is
""")
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as proc:
        assert proc.stderr.readline().startswith("status [")
        config.write_text("reading-font-size")
        assert proc.stderr.readline().startswith("stayed,")
        config.write_text("reading-font-size=26\n")
        wait_marker(proc,root/"good.png")
        config.write_text("reading-font-size=26\nbroken\n")
        (root/".writer-done2").touch()
        wait_marker(proc,root/"bad.png")
        config.unlink()
        (root/".writer-done3").touch()
        wait_marker(proc,root/"gone.png")
        config.write_text("reading-font-size=22\n")
        (root/".writer-done4").touch()
        finish_drive(proc)
    print("Partial write, persistent error, deletion and return passed")

    # Replacing the directory leaves the old watch on a different folder.
    steps.write_text(f"""open {note}
typography 22 1
shot {root}/folder.png
wait-for-writer 5
stay 850
typography 27 1
config-watch healthy
""")
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as proc:
        wait_marker(proc,root/"folder.png")
        home.rename(root/"old-profile")
        home.mkdir()
        config.write_text("reading-font-size=27\n")
        (root/".writer-done5").touch()
        finish_drive(proc)
    print("Replacement of the whole profile passed")

    # A Wine launcher is a script, so LD_PRELOAD would instrument the launcher.
    with Path(sys.argv[1]).open("rb") as executable:
        native_linux = sys.platform=="linux" and executable.read(4)==b"\x7fELF"
    if sys.platform=="darwin" or native_linux:
        mac=sys.platform=="darwin"
        layer=root/"reads.so"
        subprocess.run(["cc",*(["-dynamiclib"] if mac else ["-shared","-fPIC"]),
                        "-Wall","-Werror",Path(__file__).with_name("config_reads.c"),"-o",layer,
                        *([] if mac else ["-ldl"])],check=True)
        env["DYLD_INSERT_LIBRARIES" if mac else "LD_PRELOAD"]=str(layer)
        env["WATCH_CONFIG"]=str(config)
        refused=root/"refuse"
        env["REFUSE_CONFIG"]=str(refused)
        for case in ("quiet","retry","startup"):
            config.write_text("reading-font-size=21\n")
            if case=="retry":
                refused.touch()
            if case=="startup":
                env["HOLD_CONFIG"]="1"
            steps.write_text(f"""open {note}
stay {2300 if case!="startup" else 550}
typography {24 if case=="startup" else 21} 1
config-watch {"retry" if case=="retry" else "healthy"}
""")
            with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stdin=subprocess.PIPE,
                                  stderr=subprocess.PIPE,text=True) as proc:
                if case=="startup":
                    # The first pread already has the old bytes. Do the swap
                    # before the application can parse them or arm a late watch.
                    log=[]
                    while True:
                        line=proc.stderr.readline()
                        assert line,log
                        log.append(line)
                        if line.startswith("config read "):
                            break
                    staged=root/"replacement"
                    staged.write_text("reading-font-size=24\n")
                    staged.replace(config)
                    proc.stdin.write("x")
                    proc.stdin.flush()
                    tail=proc.communicate(timeout=10)[1]
                    log="".join(log)+tail
                else:
                    log=proc.communicate(timeout=10)[1]
                assert proc.returncode==0,log[-600:]
            events=[(line.split()[1],int(line.split()[2])) for line in log.splitlines()
                    if line.startswith(("config read ","config watch "))]
            reads=[t for what,t in events if what=="read"]
            watches=[t for what,t in events if what=="watch"]
            if case=="quiet":
                assert len(reads)==1 and len(watches)==1,events[:20]
            if case=="retry":
                assert len(watches)==len(reads)==2,events[:20]
                assert 1950<=watches[1]-watches[0]<=2600,events
                refused.unlink()
            if case=="startup":
                assert events[0][0]=="watch" and len(reads)>=2,events
            print(case,events)

        # Pause the settings command after it has read the bytes to patch.
        # A second writer need not take the app's directory lock.
        for at,extra in [(3,b""),(2,b"x"*1_000_000)]:
            config.write_text("reading-font-size=21\n")
            steps.write_text(f"open {note}\nmenu 9\n")
            env["HOLD_CONFIG"]=str(at)
            replacement=b"# from another editor\nreading-font-size=21\n"+extra
            with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stdin=subprocess.PIPE,
                                  stderr=subprocess.PIPE,text=True) as proc:
                reads=0
                while reads<at:
                    line=proc.stderr.readline()
                    assert line,reads
                    if line.startswith("config read "): reads+=1
                staged=root/"replacement"
                staged.write_bytes(replacement)
                staged.replace(config)
                tail=proc.communicate("x",timeout=10)[1]
                assert proc.returncode==0,tail[-600:]
            expected=replacement if extra else replacement.replace(b"=21",b"=23")
            assert config.read_bytes()==expected,(at,config.read_bytes()[:80])
            print("Concurrent config replacement passed",at)
