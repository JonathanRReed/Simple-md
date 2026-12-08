# Linux file opening

Open notes through File > Open, the file manager's Open With menu, or the command line. Linux builds stay in CI while public downloads are paused.

## DEB packages

The package registers `simplemd.desktop` for `text/markdown`, `text/x-markdown` and `simplemd:` links. Its unquoted `%U` passes multiple local files or SimpleMD links. Choose SimpleMD in your file manager's Open With menu.

Use the file manager's Properties or Open With controls if you want to change a default application. MIME handling varies by desktop and installed MIME database. Check `.mdx` separately because some systems associate it with another type.

## Portable AppImage or unpacked app

Keep the executable at a stable absolute path. For an AppImage, mark it executable first. The desktop-entry generator only prints text. It does not install files, change defaults, or enable autostart.

Run from `app/`, replacing the sample path with your own:

```sh
bun integrations/linux/desktop-entry.mjs "/absolute/path/SimpleMD.AppImage" > /tmp/simplemd.desktop
```

Review the result. To register it for your user account yourself:

```sh
mkdir -p "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
install -m 644 /tmp/simplemd.desktop "${XDG_DATA_HOME:-$HOME/.local/share}/applications/simplemd.desktop"
update-desktop-database "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
```

`update-desktop-database` comes from `desktop-file-utils` on many distributions. If it is unavailable, use the desktop's application registration controls. This entry registers the same Markdown types and SimpleMD links as the DEB. Choose the executable through Open With for files your desktop treats as generic text.

The generator quotes the executable path and leaves `%U` outside quotes. Regenerate the entry if you move the AppImage. See the [desktop-entry Exec specification](https://specifications.freedesktop.org/desktop-entry/latest/exec-variables.html).

To remove this user registration, remove the `simplemd.desktop` file you created and refresh the desktop database. Package-managed registrations should be removed through the package manager.

## Shell launcher

`simple-md-open` forwards arguments without shell evaluation and clears `ELECTRON_RUN_AS_NODE` before launching Electron. It defaults to a `simplemd` executable on `PATH`. To use an AppImage or unpacked executable:

```sh
SIMPLE_MD_EXECUTABLE="/absolute/path/SimpleMD.AppImage" \
  sh integrations/linux/simple-md-open "/absolute/path/note with spaces.md"
```

The launcher does not change associations or login settings. AppImage execution may require FUSE support, and Electron needs a working desktop session and sandbox support. Do not add `--no-sandbox` as a general installation step. File-manager integration, tray behavior, and X11 or Wayland shortcuts still need runtime checks on Linux.
