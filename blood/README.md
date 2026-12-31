# SimpleMD Blood

SimpleMD Blood is a Markdown editor for [Mac](#mac), [Windows](#windows) and [Linux](#linux). You can edit a note in Live Preview or put the source and the formatted page side by side. You can also open MDX files without running the code in them.

![A ferry schedule and checklist in the light theme](pictures/light.png)

![A walking route in the dark theme, with the Markdown on the left and the diagram on the right](pictures/dark.png)

## Download

On the [releases page](https://github.com/JonathanRReed/Simple-md/releases), look for files that start with `SimpleMD-Blood`. Download the `.dmg` for Mac, the installer ending in `Setup.exe` for Windows or the `.deb` for Ubuntu.

You can keep SimpleMD installed. The two apps have separate settings and commands. Installing SimpleMD Blood leaves your default editor alone. On a Mac where you've never opened an app for Markdown files, macOS may pick this one after you open it for the first time.

Apple hasn't notarized the Mac app and the Windows downloads are unsigned. Your system may block them. If it does, wait for a signed build.

## Mac

You'll need an Apple silicon Mac with macOS 15 or later. Open `SimpleMD-Blood-macOS-arm64.dmg` and drag SimpleMD Blood to Applications. If you downloaded `SimpleMD-Blood-macOS-arm64.zip`, unzip it and move the app there. Open it in Applications and press Command+O to choose a note.

To use it for all Markdown files, select a note in Finder, press Command+I, choose SimpleMD Blood under Open with and click Change All.

To add the Terminal command, run

```sh
"/Applications/SimpleMD Blood.app/Contents/MacOS/simplemd-blood" --install-command
simplemd-blood "My note.md"
```

Keep the path the first command prints. If it prints an `export` line, run that line before the second command.

Quit the app before replacing it with a newer copy. To remove it, move the app to the Trash. If you installed the Terminal command, remove its link at the path you kept.

## Windows

On a 64-bit PC with an NTFS drive, run `SimpleMD-Blood-Windows-x64-Setup.exe`. It installs for your account. Open SimpleMD Blood from Start and press Ctrl+O, or open a new terminal and run `simplemd-blood "My note.md"`.

To make it your default, open Settings in SimpleMD Blood and choose the default app option. Windows opens Default apps so you can choose SimpleMD Blood for `.md` and any other extensions you use.

Quit the app and run the next installer to update. To remove it, choose SimpleMD Blood in Windows Settings under Apps, then Installed apps, then Uninstall.

You can also extract `SimpleMD-Blood-Windows-x64.zip` and open `SimpleMD Blood.exe` directly. It skips the Start menu and the terminal command. Replace or delete the extracted folder when you're finished with that version. Keep your own notes outside it.

## Linux

On Ubuntu 24.04 for x86-64, open a terminal in the download folder and run

```sh
sudo apt install ./SimpleMD-Blood-Linux-x64.deb
simplemd-blood "My note.md"
```

You can also open SimpleMD Blood from the applications menu and press Ctrl+O. To make it the default for Markdown, use the default app option in General settings.

Quit the app and repeat the install command with the new package to update. To remove it, run `sudo apt remove simplemd-blood`.

For a per-user install, check the [Linux libraries](linux/APP.md) first. Then run

```sh
tar xzf SimpleMD-Blood-Linux-x64.tar.gz
./simplemd-blood/install
~/.local/bin/simplemd-blood "My note.md"
```

To remove that copy, run `~/.local/lib/simplemd-blood/uninstall`. Run it before installing the next archive too.

## What stays on your computer

Removal leaves your documents where you saved them. Your settings live in `~/.config/simplemd-blood`, with recovery copies in its `drafts` folder. On Windows, look under `%USERPROFILE%\.config\simplemd-blood` unless you set `HOME`. If you set `XDG_CONFIG_HOME`, look for `simplemd-blood` there instead.

If you enabled Launch at Login, turn it off before removing the app. Pick another default editor first if you chose this one.

## When another program changes your note

Say a coding agent and you have the same note open. If the agent adds a paragraph, it shows up next to your words. If you both changed the same line, the app shows you both versions and asks which one to keep.

An agent can also read your note, think for a minute and then write its older copy back over what you just typed. The app usually notices and tells you that words were removed. Press Undo right away and they come back. It can't tell when the app was closed at the time, when the note is very long, or when the program replaced your line with a different one. So don't let an agent work from an old copy of a note you're typing in.

A save swaps the whole file for a new one, and a program that opened the note earlier can keep writing to the old one. On a Mac and on Linux the app stays with the old file for as long as that program has it open, and what the program adds later ends up in your note. If you both changed the same place, or somebody moved or replaced the note, it goes into a file next to it instead. The app tells you the name, which starts with `simplemd-conflict-`. None of this works after you quit, after a crash, or once the program's version is over 64 MB. On a Mac it also can't see programs that run under another user account. The Windows app doesn't do this yet, so leave files alone there that a program is still writing to, like a log.

After a crash, you may see two versions of a note. Read both before you choose. "Save My Version" replaces the one on disk.

If the app says it can't keep a recovery copy, save the note before you close it. That happens when the disk is full or when Windows refuses to encrypt the copy. If a Windows PC loses power in the middle of a save, the note can seem to be gone. Open SimpleMD Blood again and save once to bring it back.

On a Mac and on Linux you can read notes that are on a network drive, and a change from another computer shows up on the page. The app can't save there yet. It says so when you open the note, and Save As puts a copy on your own computer. The Windows app doesn't open notes from network drives. If a drive stops answering, the window keeps working and what you typed stays in a recovery copy.

If the drive goes away in the middle of a save, you can find a file next to your note with a name that starts with `simplemd-conflict-` or `simplemd-old-`. It holds one version of the note. Compare the two before you delete it.

iCloud Drive, OneDrive and Dropbox have only been tested with stand-ins, never with a real account. If a note lives there, keep another copy somewhere else.

An encrypted note on Windows stays encrypted in the app's own recovery copies. PDFs, HTML exports, printed pages and anything you copy aren't encrypted.

## What's missing

These builds don't check for updates. You need to download each new version yourself. The Mac package leaves out Finder previews. See [platform differences](PLATFORMS.md) and the [feature list](FEATURES.md) for the other gaps.
