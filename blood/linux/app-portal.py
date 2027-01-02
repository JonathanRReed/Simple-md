"""A private D-Bus chooser checks the X11 parent, cancel and UTF-8 file open."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib

assert os.environ["SIMPLEMD_XVFB"] == "1"
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
name = dbus.service.BusName("org.freedesktop.portal.Desktop", bus)
base = "/org/freedesktop/portal/desktop"


class Request(dbus.service.Object):
    @dbus.service.signal("org.freedesktop.portal.Request", signature="ua{sv}")
    def Response(self, code, options):
        pass


class Chooser(dbus.service.Object):
    calls = 0
    shares = 0

    @dbus.service.method("org.freedesktop.portal.Email", in_signature="sa{sv}", out_signature="o")
    def ComposeEmail(self, parent, options):
        files = options["attachment_fds"]
        assert len(files) == 1
        with os.fdopen(files[0].take(), "rb") as attached:
            assert attached.read() == target.read_bytes()
        self.shares += 1
        return base + "/request/sample/share"

    @dbus.service.method("org.freedesktop.portal.FileChooser", in_signature="ssa{sv}", out_signature="o")
    def OpenFile(self, parent, title, options):
        assert parent == f"x11:{int(wid):x}" and title == "Open" and options["multiple"]
        self.calls += 1
        path = base + "/request/sample/test" + str(self.calls)
        self.request = Request(bus, path)
        if self.calls == 2:
            GLib.timeout_add(600, self.respond)
        elif self.calls < 4:
            GLib.idle_add(self.respond)
        return path

    def respond(self):
        if self.calls == 1:
            self.request.Response(1, {})
        elif self.calls == 2:
            self.request.Response(2, {})  # Escape
        else:
            self.request.Response(0, {"uris": dbus.Array([target.as_uri()], signature="s")})
        return False


def call(*cmd):
    return subprocess.check_output(cmd, timeout=5)


def choosers():
    return subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^Open$"], capture_output=True).stdout


def pump():
    end = time.monotonic() + 0.8
    while time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.005)


service = Chooser(bus, base)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    first = root / "Pier.md"
    first.write_text("# Pier")
    target = root / "Café notes.md"
    target.write_text("# Crossing")
    env = dict(
        os.environ, HOME=tmp, SIMPLEMD_BLOOD_HOME=str(root / "profile"), XMODIFIERS="@im=none", LANG="C.UTF-8"
    )
    proc = subprocess.Popen([sys.argv[1], first], env=env)
    try:
        wid = call("xdotool", "search", "--sync", "--onlyvisible", "--name", "SimpleMD").splitlines()[0]
        call("xdotool", "windowfocus", wid)
        time.sleep(0.4)
        for i, expected in enumerate([b"Pier", b"Pier", b"Crossing"], 1):
            call("xdotool", "key", "ctrl+o")
            pump()
            pump()
            assert service.calls == i and expected in call("xdotool", "getwindowname", wid)
            assert not choosers()
        print("Mock chooser cancel, Escape and open passed")
        call("xdotool","mousemove","--window",wid,"280","280","click","3")
        time.sleep(.25)
        call("xdotool","mousemove","--window",wid,"300","350","click","1")
        pump()
        assert service.shares == 1
        print("Mock email portal received exactly the chosen file by descriptor")
        call("xdotool", "key", "ctrl+alt+3")
        time.sleep(0.3)
        call("xdotool", "key", "--delay", "90", "dead_acute", "e", "ctrl+a", "ctrl+c")
        time.sleep(0.25)
        assert call("xclip", "-selection", "clipboard", "-out") == "é# Crossing".encode()
        print("XIM dead acute and e committed one é")

        # A delayed portal failure belongs to the window that asked, even
        # when a new window has already taken its place.
        original = wid
        windows = ["xdotool", "search", "--onlyvisible", "--pid", str(proc.pid), "--all", "--name", "SimpleMD"]
        subprocess.run([sys.argv[1], "--new-window"], env=env, check=True, timeout=6)
        pump()
        wid, = set(call(*windows).splitlines()) - {original}
        call("xdotool", "windowfocus", wid, "key", "ctrl+o")
        pump()
        assert service.calls == 4
        call("xdotool", "key", "ctrl+w")
        pump()
        assert call(*windows).splitlines() == [original]
        subprocess.run([sys.argv[1], "--new-window"], env=env, check=True, timeout=6)
        pump()
        assert len(call(*windows).splitlines()) == 2
        service.request.Response(3, {})
        pump()
        assert not choosers()
    finally:
        proc.terminate()
        proc.wait(4)
