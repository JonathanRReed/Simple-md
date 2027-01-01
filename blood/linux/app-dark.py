"""Appearance on System follows the desktop: its GTK theme, its portal, and a change while the app runs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib
from Xlib import X, display

assert os.environ["SIMPLEMD_XVFB"] == "1"
AT = "/org/freedesktop/portal/desktop"
SETTINGS = "org.freedesktop.portal.Settings"
LOOK = ("org.freedesktop.appearance", "color-scheme")
server = display.Display()


class Portal(dbus.service.Object):
    look = 1
    asked = False

    @dbus.service.method(SETTINGS, in_signature="ss", out_signature="v")
    def Read(self, group, key):
        assert (group, key) == LOOK
        if self.look is None:
            self.asked = True
            # A new choice reaches the app before the old read completes.
            self.SettingChanged(*LOOK, dbus.UInt32(1, variant_level=1))
            return dbus.UInt32(2, variant_level=1)
        return dbus.UInt32(self.look, variant_level=1)

    @dbus.service.signal(SETTINGS, signature="ssv")
    def SettingChanged(self, group, key, value): pass


def dark_page():
    """The middle of the window, once it is drawn."""
    wid = int(subprocess.check_output(["xdotool", "search", "--onlyvisible", "--name", "Ferry"], text=True).split()[0])
    window = server.create_resource_object("window", wid)
    size = window.get_geometry()
    pixel = window.get_image(size.width//2, size.height*3//4, 1, 1, X.ZPixmap, 0xffffffff).data
    return max(pixel[:3]) < 100


def follows(want, what):
    end = time.monotonic()+6
    while time.monotonic() < end:
        while GLib.MainContext.default().iteration(False): pass
        try:
            if dark_page() == want: return print(what, "passed", flush=True)
        except (subprocess.CalledProcessError, IndexError): pass
        time.sleep(.05)
    raise AssertionError(what)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    note = root/"Ferry.md"
    note.write_text("# Ferry\n\nAt eight.")

    def start(**more):
        env = {k: v for k, v in os.environ.items() if k != "GTK_THEME"}
        return subprocess.Popen([sys.argv[1], note], env=dict(env, HOME=tmp, SIMPLEMD_BLOOD_HOME=str(root/"profile"), **more))

    def stop(app):
        app.terminate()
        app.wait(5)
    app = start()
    try: follows(False, "light desktop")
    finally: stop(app)
    for theme, dark in [("Adwaita:dark", True), ("Adwaita-dark", True),
                        ("HighContrast", False), ("HighContrastInverse", True)]:
        app = start(GTK_THEME=theme)
        try: follows(dark, theme)
        finally: stop(app)
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    name = dbus.service.BusName("org.freedesktop.portal.Desktop", bus)
    portal = Portal(bus, AT)
    app = start()
    try:
        follows(True, "dark portal")
        for portal.look in (2, 1):
            portal.SettingChanged(*LOOK, dbus.UInt32(portal.look, variant_level=1))
            follows(portal.look == 1, "changed to "+("dark" if portal.look == 1 else "light"))
    finally: stop(app)

    # Keep the GNOME settings in the disposable profile. The portal can
    # decline to choose, or send an unusable value.
    gnome = dict(GSETTINGS_BACKEND="keyfile", XDG_CONFIG_HOME=tmp)
    def prefer(value):
        subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", value],
                       env={**os.environ, **gnome}, check=True)

    if "org.gnome.desktop.interface" in subprocess.check_output(["gsettings", "list-schemas"], text=True).splitlines():
        prefer("prefer-light")
        portal.look = 0
        app = start(**gnome)
        try:
            follows(False, "GNOME light")
            prefer("prefer-dark")
            follows(True, "GNOME changed while the portal has no preference")
            for value, want in [(2, False), (0, True), (2, False), (99, False), (1, True)]:
                portal.SettingChanged(*LOOK, dbus.UInt32(value, variant_level=1))
                time.sleep(.2)
                follows(want, f"portal value {value} on dark GNOME")
        finally: stop(app)

    portal.look = None
    app = start()
    try:
        # An undrawn window is black and counts as a dark page. Keep answering
        # until the app has asked, or the page stays light for want of an answer.
        end = time.monotonic()+20
        while not portal.asked and time.monotonic() < end: GLib.MainContext.default().iteration(False) or time.sleep(.01)
        assert portal.asked, "the app never asked for the appearance"
        time.sleep(.3)
        follows(True, "new choice before the initial answer")
        # A replaced choice stays light. One light reading can be a window between two frames.
        seen = [dark_page()]
        while not seen[-1] and len(seen) < 10:
            time.sleep(.1)
            seen.append(dark_page())
        if len(seen) > 1: print("light readings before the dark page:", len(seen)-1, flush=True)
        assert seen[-1], "late read replaced the new choice"
    finally: stop(app)

    # This portal only offers Settings. A session bus alone is not a file chooser.
    app = start(GSETTINGS_BACKEND="memory")
    try:
        wid = subprocess.check_output(["xdotool","search","--sync","--onlyvisible","--all","--pid",str(app.pid),
                                       "--name","Ferry"],timeout=6).splitlines()[0]
        subprocess.run(["xdotool","windowfocus",wid,"key","ctrl+o"],check=True,timeout=5)
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            while GLib.MainContext.default().iteration(False): pass
            if subprocess.run(["xdotool","search","--onlyvisible","--all","--pid",str(app.pid),"--name","^Open$"],
                              capture_output=True).returncode==0:
                break
            time.sleep(.05)
        else:
            raise AssertionError("GTK Open dialog missing without a portal file chooser")
    finally: stop(app)
