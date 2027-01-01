# SimpleMD Blood on Linux

SimpleMD Blood reads, edits, saves, watches and recovers Markdown and MDX
notes on x86-64 Linux. Edits write to a private recovery journal and publish
to disk through staged atomic exchange (`renameat2`) with `fsync`. Keep a
separate backup of important notes as usual, especially on network or
unusual filesystems.

## Start

Unpack the archive on x86-64 Ubuntu 24.04 and open the folder.

```sh
tar xzf SimpleMD-Blood-Linux-x64.tar.gz
cd simplemd-blood
./SimpleMD
./SimpleMD "My notes.md"
```

The launcher opens a window on X11 or Wayland. The command in
`bin/simplemd-blood` prints help when run without arguments. Use
`--new-window` to open a blank window. The archive includes a desktop
entry and icon in `share`. It doesn't install them or change the default
app. Keep the folder in place if you link the command into your PATH.

The package loads the system print, spelling and download libraries when you first use them. You can find their names in
`libraries.txt`. To install them on Ubuntu 24.04, along with Git, fonts, an English
dictionary, SVG and WebP support, run

```sh
sudo apt-get install libatk1.0-0t64 libc6 libcairo2 libcurl4t64 libenchant-2-2 \
  libfontconfig1 libgdk-pixbuf-2.0-0 libglib2.0-0t64 libgtk-3-0t64 \
  libharfbuzz0b libicu74 libpango-1.0-0 libpangocairo-1.0-0 libpangoft2-1.0-0 \
  libpoppler-glib8t64 librsvg2-common webp-pixbuf-loader git xdg-utils hunspell-en-us fonts-dejavu-extra \
  fonts-inter fonts-noto-core fonts-noto-color-emoji fonts-noto-cjk
```

## Use

| Action | Shortcut |
| --- | --- |
| Open a file | Ctrl+O |
| Search project files | Ctrl+Shift+O |
| Open the command palette | Ctrl+Shift+P |
| Toggle the tab sidebar | Ctrl+Alt+B |
| Toggle the outline | Ctrl+Alt+Shift+O |
| Read, Live Preview, Side by Side or Source | Ctrl+Alt+0, 1, 2 or 3 |
| Find | Ctrl+F |
| Print | Ctrl+P |
| Settings | Ctrl+, |

Drop a file into the window to open it. In an editor, you can drop an
image or paste a PNG. The app can create a new attachment even if you
undo the link. Press Ctrl+S to save or turn on Autosave in Settings.

Use the File menu for HTML and PDF. The command reads the file on disk
and also exports PNG. Pick a new name for the output.

```sh
./SimpleMD export Trip.md --format html -o Trip.html
./SimpleMD export Trip.md --format pdf -o Trip.pdf
./SimpleMD export Trip.md --format png -o Trip.png
./SimpleMD --wait Trip.md
```

Open Quickly looks in the project. In a Git repository it includes
tracked notes and untracked notes that Git would accept. Everywhere
searches a bounded part of your home folder. Each scan stops after
20,000 entries. The fallback walk descends up to six folders.

GTK handles the display, keyboard focus, clipboard and input methods.
The display scale follows the desktop. You can set
`SIMPLEMD_BLOOD_SCALE=1` or `SIMPLEMD_BLOOD_SCALE=2` to override it.
For Chinese and Japanese composition, use an active IBus session with
`ibus-gtk3` and the appropriate engine.

## Build from source

Run these commands from `blood`. Use the pinned Linux compiler and
package cache described in PLATFORMS.md. Set `SIMPLEMD_BLOOD_ROOT` to
the absolute path of the folder containing `toolchain` and `cache`.

```sh
sudo apt-get install clang rsync binutils desktop-file-utils xdg-utils libgtk-3-dev \
  libpoppler-glib-dev libcurl4-openssl-dev libenchant-2-dev libicu-dev \
  libpango1.0-dev libcairo2-dev libharfbuzz-dev libfreetype-dev \
  libfontconfig-dev libgdk-pixbuf-2.0-dev
./linux/package
```

This builds `app.main`, checks library resolution and validates the desktop
entry. It leaves `build/SimpleMD-Blood-Linux-x64.tar.gz` in the checkout.

## Check the build

The proofs use generated notes and temporary profiles. Run them in a
disposable Linux session with the repository's theme and corpus fixtures.
ImageMagick 6 needs a `magick` wrapper that routes `compare` to the compare
program and other calls to convert.

```sh
sudo apt-get install xvfb xauth xdotool xclip x11-xkb-utils xsettingsd \
  python3-xlib python3-pil python3-gi python3-dbus python3-pyatspi \
  python3-fitz dbus-daemon at-spi2-core imagemagick vim-nox time poppler-utils \
  ibus-gtk3 ibus-mozc ibus-libpinyin weston
mkdir -p build
mkdir -p build/unpacked
tar -C build/unpacked -xzf build/SimpleMD-Blood-Linux-x64.tar.gz
exe="$PWD/build/unpacked/simplemd-blood/bin/simplemd-blood"
python3 -B linux/pdf.py "$exe"
python3 -B linux/app-spelling.py "$exe"
export SIMPLEMD_XVFB=1
for name in window clipboard drop settings start; do
  xvfb-run -a -s "-screen 0 2200x1800x24" python3 -B "linux/app-$name.py" "$exe"
done
for name in access background ibus wayland; do
  xvfb-run -a -s "-screen 0 1920x1250x24" dbus-run-session -- python3 -B "linux/app-$name.py" "$exe"
done
xvfb-run -a -s "-screen 0 1024x900x24 -noreset" dbus-run-session -- \
  sh -ec 'setxkbmap -layout us -variant intl; python3 -B linux/app-portal.py "$1"' sh "$exe"
./linux/app-proofs "$exe"
```

The last command runs the shared headless proofs and retains each log
under `build/linux-proofs`. A failed proof gives a nonzero exit. Append
script names without the extension to repeat a subset.

## Limits

The app keeps preferences, recent file names and private recovery journals
in the profile. File watching uses `inotify` and `sm_moved` tracks renames
of open notes by descriptor. Linux cannot set file creation time (`btime`),
so a replacement notes when birth time changed. Settings has General,
Appearance, Text and Editing pages. Tab switches pages. Click
a font name to choose an installed family. Autosave can be turned on or off
in Editing. The status icon needs a desktop with a tray. Share asks the desktop email portal to
compose a message with a clean file attached. Right-click a misspelled
word for suggestions. In General, Launch at Login adds a per-user autostart entry. It starts the reader
in the background. Setting the default app installs a per-user desktop entry
and asks xdg-mime to open recognized Markdown types. Keep the unpacked folder
in place. If two tabs have the same name, look for the folder first.
Automatic correction, dictionary lookup and the Mac Dock menu are unavailable. Find in the editor uses a bounded ICU
scan and treats replacement text literally. The screen reader sees a flat
list of reader elements. Cairo preserves searchable text and navigation
in the PDF. It doesn't provide the Mac's tagged text for every figure.
