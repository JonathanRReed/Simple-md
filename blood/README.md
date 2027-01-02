# SimpleMD 0.6.0

SimpleMD is a Markdown editor for [Mac](#mac), [Windows](#windows) and [Linux](#linux). You can edit a note in Live Preview or put the source and the formatted page side by side. You can also open MDX files without running the code in them. This version is a rewrite in a language called Blood, with the code name SimpleMD Blood.

![An AGENTS.md in the light theme, with rules and a table of commands](pictures/light.png)

![An ARCHITECTURE.md in the dark theme, with the Markdown on the left and the diagram on the right](pictures/dark.png)

## Download

On the [releases page](https://github.com/JonathanRReed/Simple-md/releases), open SimpleMD 0.6.0. Download the `.dmg` for Mac, the installer ending in `Setup.exe` for Windows or the `.deb` for Ubuntu.

You can keep SimpleMD 0.5.0 installed on a Mac if you [rename it first](#mac). On Windows, use this version. SimpleMD 0.5.0 wouldn't start properly on any of the three Windows versions I tried. The two apps have separate settings and commands. If you've picked an app for your Markdown files, they keep opening there. If you never have, your computer may start opening them with this one.

The Mac app is signed and Apple has checked it. The Windows installer is unsigned, so Windows shows a warning the first time. If you got the file from the releases page, choose Run, or More info and then Run anyway.

## Mac

You'll need an Apple silicon Mac with macOS 15 or later. Open `SimpleMD-macOS-arm64.dmg` and drag SimpleMD to Applications. Open it in Applications and press Command+O to choose a note.

If you already have SimpleMD 0.5.0 on your Mac, Finder asks whether to replace it, because both apps are called SimpleMD. Only 0.5.0 has Finder previews and the `simplemd` command, so they go away when you replace it. Markdown files that opened in the old app then open in the new one. To keep both, rename the old app first, to SimpleMD 0.5 for example. Keep Both in Finder's question works too, and then the new app is called SimpleMD 2. Your notes stay where they are either way, and so do the old app's settings and drafts.

The first time you print, macOS may ask whether SimpleMD can find devices on your local network. It needs that to find a network printer, and you can say no if you don't have one.

To use it for all Markdown files, select a note in Finder, press Command+I, choose SimpleMD under Open with and click Change All.

To add the Terminal command, run

```sh
"/Applications/SimpleMD.app/Contents/MacOS/simplemd-blood" --install-command
simplemd-blood "My note.md"
```

Keep the path the first command prints. If it prints an `export` line, run that line before the second command.

Quit the app before replacing it with a newer copy. To remove it, move the app to the Trash. If you installed the Terminal command, remove its link at the path you kept.

## Windows

On a 64-bit PC with an NTFS drive, run `SimpleMD-Windows-x64-Setup.exe`. It installs for your account. Open SimpleMD 0.6 from Start and press Ctrl+O, or open a new terminal and run `simplemd-blood "My note.md"`.

To make it your default, open Settings in SimpleMD and choose the default app option. Windows opens Default apps so you can choose SimpleMD for `.md` and any other extensions you use.

Quit the app and run the next installer to update. To remove it, choose SimpleMD with the version 0.6.0 in Windows Settings under Apps, then Installed apps, then Uninstall.

## Linux

On Ubuntu 24.04 for x86-64, open a terminal in the download folder and run

```sh
sudo apt install ./SimpleMD-Linux-x64.deb
simplemd-blood "My note.md"
```

You can also open SimpleMD from the applications menu and press Ctrl+O. To make it the default for Markdown, use the default app option in General settings.

Quit the app and repeat the install command with the new package to update. To remove it, run `sudo apt remove simplemd-blood`.

## What stays on your computer

Removal leaves your documents where you saved them. Your settings live in `~/.config/simplemd-blood`, with recovery copies in its `drafts` folder. On Windows, look under `%USERPROFILE%\.config\simplemd-blood` unless you set `HOME`. If you set `XDG_CONFIG_HOME`, look for `simplemd-blood` there instead.

If you enabled Launch at Login, turn it off before removing the app. Pick another default editor first if you chose this one.

## When another program changes your note

Say a coding agent and you have the same note open. If the agent adds a paragraph, it shows up next to your words. If you both changed the same line, the app shows you both versions and asks which one to keep.

An agent can also read your note, think for a minute and then write its older copy back over what you just typed. The app usually notices and tells you that words were removed. Press Undo right away and they come back. It can't tell when the app was closed at the time, when the note is very long, or when the program replaced your line with a different one. So don't let an agent work from an old copy of a note you're typing in.

Don't save a note while another program is still writing to it, like a log. A save swaps the whole file for a new one, so if the program keeps writing to the old one, its last words can be lost. Once it's done, its changes show up in your note and you can save as usual.

After a crash, you may see two versions of a note. Read both before you choose. "Save My Version" replaces the one on disk.

If the app says it can't keep a recovery copy, save the note before you close it. That happens when the disk is full or when Windows refuses to encrypt the copy. If a Windows PC loses power in the middle of a save, the note can seem to be gone. Open SimpleMD again and save once to bring it back.

On a Mac and on Linux you can read notes that are on a network drive, and a change from another computer shows up on the page. The app can't save there yet. It says so when you open the note, and Save As puts a copy on your own computer. The Windows app doesn't open notes from network drives. If a drive stops answering, the window keeps working and what you typed stays in a recovery copy.

If the drive goes away in the middle of a save, you can find a file next to your note with a name that starts with `simplemd-conflict-` or `simplemd-old-`. It holds one version of the note. Compare the two before you delete it.

I tried iCloud Drive with test notes on one Mac, but that Mac wasn't uploading anything at the time, so syncing itself is untested. OneDrive and Dropbox have only been tested with stand-ins, never with a real account. If a note lives there, keep another copy somewhere else.

An encrypted note on Windows stays encrypted in the app's own recovery copies. PDFs, HTML exports, printed pages and anything you copy aren't encrypted.

## What's missing

The app doesn't update itself. Get the Latest Version in the Help menu brings you to the downloads. The Mac package leaves out Finder previews. See [platform differences](PLATFORMS.md) and the [feature list](FEATURES.md) for the other gaps.
