# SimpleMD Blood on Linux

You can open Markdown files and edit them in memory. **Copy your changes
before closing the app.** Linux has no note saving or recovery yet.

The entry point is `app.main`. Blood handles the document, commands, layout
and editing on both platforms. The Linux links in the app, ui and mactext
packages select the X11 host, text shaper and local file reader. The sample
in this folder has its own entry point and is independent of the app.

## Build

Run from `blood` on Ubuntu 24.04 x86-64. Use the [pinned Linux compiler
and package cache](../PLATFORMS.md#repeating-the-run). The compiler archive
contains the executable and its standard library. Extract both into the
directory that `bloodw` uses. Set `SIMPLEMD_BLOOD_ROOT` to the absolute
folder containing `toolchain` and `cache`.

```sh
sudo apt-get install clang rsync libpango1.0-dev libcairo2-dev libharfbuzz-dev \
    libfreetype-dev libfontconfig-dev libicu-dev libgdk-pixbuf-2.0-dev \
    librsvg2-common libx11-dev libxext-dev fonts-dejavu-extra fonts-inter \
    fonts-noto-core fonts-noto-color-emoji fonts-noto-cjk
mkdir -p build
./app/alone build app.main --release -o "$PWD/build/simplemd-blood"
export SIMPLEMD_BLOOD_HOME="$(mktemp -d)"
build/simplemd-blood app/proof/first.md app/proof/second.md
```

| Action | Shortcut |
| --- | --- |
| Open a project file | Ctrl+Shift+O |
| Choose a local file through the portal | Ctrl+O |
| Open the command palette | Ctrl+Shift+P |
| Toggle the tab sidebar | Ctrl+Alt+B |
| Toggle the outline | Ctrl+Alt+Shift+O |
| Live Preview, Side by Side or Source | Ctrl+Alt+1, 2 or 3 |
| Find | Ctrl+F |
| Settings | Ctrl+, |

The window uses MIT-SHM when available and XPutImage otherwise. To set the
scale explicitly, use `SIMPLEMD_BLOOD_SCALE=1` or `SIMPLEMD_BLOOD_SCALE=2`.
The CPU painter fills the frame. Cairo draws the same Pango lines that
supplied the caret positions. Fontconfig selects installed fonts, including
a monospace fallback for code. GdkPixbuf decodes local pictures.

## Check

Use generated notes in a private Xvfb session. The portal test starts a
stand-in on its own session bus. The input test uses the US international
keyboard layout inside that display.

```sh
sudo apt-get install xvfb xauth xdotool xclip x11-xkb-utils python3-xlib \
    python3-pil python3-gi python3-dbus dbus-daemon imagemagick vim-nox
exe="$PWD/build/simplemd-blood"
clang linux/shaper-test.c -o build/shaper-test \
    $(pkg-config --cflags --libs pangocairo pangoft2 gdk-pixbuf-2.0 icu-i18n) -lm
build/shaper-test
export SIMPLEMD_XVFB=1
xvfb-run -a -s "-screen 0 2200x1800x24" python3 -B linux/app-window.py "$exe"
xvfb-run -a -s "-screen 0 1200x1000x24" python3 -B linux/app-start.py "$exe"
xvfb-run -a -s "-screen 0 1024x900x24 -noreset" dbus-run-session -- \
    sh -ec 'setxkbmap -layout us -variant intl; python3 -B linux/app-portal.py "$1"' sh "$exe"
./linux/app-proofs "$exe"
```

The last command runs the existing headless scripts and keeps a log for
each under `build/linux-proofs`. It exits with a failure if any script fails.
Pass one or more script names without the extension after the executable
to repeat a subset. The atlas script expects ImageMagick 7. With version 6,
route `magick compare` to `compare` and ordinary `magick` calls to `convert`.

## Limits

The editor requires a journal at startup. On Linux its records live only
in anonymous memory. The reader opens regular files read-only and checks
the path and descriptor after reading. No operation publishes a note.
The app still records preferences and recent file names in the profile.

The settings panel exposes a subset of preferences. Project search uses a
bounded folder walk. It does not read the Git index or search the whole
desktop. Printing, export, file watching, spell checking, accessibility,
remote pictures, file drops and large incremental clipboard transfers
still need Linux support. XIM accepts committed text. Preedit and candidate
placement need a real input method and further work.
