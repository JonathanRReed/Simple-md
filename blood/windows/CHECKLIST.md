# First run on a Windows PC

**Use disposable copies first.** Saving, draft recovery, autosave and file
watching have been implemented and stress-tested **only under Wine 9 on
Linux**. Real Windows 10 and 11 NTFS, antivirus scanners, sync folders and
ACLs still need hands-on runs before trusting real documents.

1. Extract the entire folder on a local drive. Open SimpleMD Blood.exe.
   You should see a welcome page.
2. Press Ctrl+O and pick Ferry.md on the same drive. You should see
   "Wind and weather", a quote and "Last stop". Drop another Markdown file
   on the window. It should open alongside the first one.
3. Try Ctrl+Shift+O. Type part of the second name. The list should narrow
   to matching files and Enter should open your choice.
4. Double-click a word and copy it into a blank document in another app.
   You should get the word. Try Source and type an accent and an emoji.
   Undo should restore the previous text. Press Ctrl+S on a disposable copy
   and confirm the edited bytes reach disk, and try editing the same copy
   outside the app to check file watching and conflict prompts.
5. With Japanese and Chinese keyboards, compose a word, cancel it, then
   compose and confirm it. The candidate window should follow the caret.
   Each confirmed word should appear once. Check spelling with a language
   that has a dictionary installed. You can also set
   `SIMPLEMD_BLOOD_WORDLIST` to a local UTF-8 file with one word per line
   before launching. This replaces the system dictionary for this process.
   Learned words then last until the app exits.
6. Paste a small PNG into Source in a disposable folder. Expect a local
   image link and a new image in assets. Undo should remove the link.
   Copy formatted text into a rich text editor and check the formatting.
7. Try Narrator in Read and Source. Check the title, current word,
   selection and a focused task. Check again after changing tabs.
8. Drag the window between displays at different scales. Click a word
   near the end of a line. The hit should stay on that word. Check dark
   mode and a contrast theme, including the title bar and selected text.
9. Export HTML and PDF under new names. Check the quote and page breaks.
   Select and copy a sentence from the PDF. Try a link to another page.
   Try Print and cancel the dialog. If a printer is available, print a
   disposable page and compare it with the PDF.
10. In PowerShell in the extracted folder, run
    `& '.\SimpleMD Blood.exe' export Ferry.md --format png -o Ferry.png`.
    Wait for the PNG and open it. Run the same command again. The PNG
    should stay unchanged. Check Autosave in Settings and verify recovery
    after closing a disposable edited note or forcing the process to stop.

Test `--wait` in two terminals with the same local note. Closing its tab
should release both callers. In a project, try an ignored note and a tracked
one with the same pattern. SVG supports plain rectangles and paths with
straight lines and quadratic curves. Other markup should stay unloaded.

For a one-time association, use Open with, Choose another app and browse
to the executable. Choose Just once or leave Always unchecked for .md,
.mdx, .markdown, .mdown and .mkd. Opening the app leaves your defaults alone. Test the following in a disposable account.
These checks still need a PC. The tests under Wine used a temporary registry and local files.

* In Settings, switch sections and check the height with animations on and off.
  At 420 points wide, try Find, Replace and Replace all on a disposable note
  with an emoji. Confirm that only the intended text changed.
* Turn Launch at Login on. Sign out and back in. Check for one reader window,
  then turn it off and repeat. Try Set default. Check that Default apps lets you
  choose SimpleMD Blood. Try all five suffixes and check the recent list.
* Run `--install-command` with a new folder on the same NTFS volume. Check
  `simplemd-blood.exe --version`, paths with spaces and non-English letters,
  and the exit status in a terminal. The command leaves your PATH alone.
* With a generated note, check that pictures stay offline until you allow them.
  Try an approved HTTPS test server. Check a redirect, cancel a transfer and
  look for a notice when an operation fails.
