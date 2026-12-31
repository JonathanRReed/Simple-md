# Every way a save can go

The rule: a save somebody asked for either happens or is plainly reported as not done. It never ends quietly. No word is lost, and with autosave off nothing is saved that nobody asked for.

The outcomes come from that rule, not from what the code does today. `save_table_tests.blood` walks through them, and `save_message_tests.blood` lets the app run alone and reads its line. "Choice" marks a place where the rule allows more than one answer and the calmer one was taken.

"Told" means that the line in the window names this very thing. There are two kinds of messages, and one never hides the other:

- What keeps the page out of its file (`failure`, the question `incoming`, or `missing`). It stays until that is over.
- News about a failed copy, a move that did not happen, or a second file beside the note (`news`). It keeps nothing waiting. It stays until the user's next command, or until the user types on after it stood there for eight seconds. The name of a second file only goes with the next command. Answers, looks at the file and autosave neither end nor lengthen it. Closing the note shows it once, and that is enough (choice). It says what did not happen and why, so that it makes sense by itself: "The copy was not made: that name is taken."

Whatever has to wait keeps the page of the moment it was chosen, and that page is written. Words typed later stay unsaved on the page. So does text of another program that came in while a Save As or Duplicate waited (choice).

## States

| State | Meaning |
| --- | --- |
| Rest | Nothing on its way. The page is saved or not. |
| Look | The app compares the file with the page. |
| On its way | A save, Save As, Duplicate or Move is at the disk. |
| Waits | Another request stands behind one of those two. |
| Met | The save found another version. The file has not been read yet. |
| Question | Both changed the same place. The user has to choose. |
| Gone | The file is missing. |
| Refused | Busy, read-only, name taken, disk full. |
| Hangs | On its way for more than a second. |

## What the user does

| Event | Rest | Look, On its way | Met, Refused | Question | Gone |
| --- | --- | --- | --- | --- | --- |
| Command S | The page of this moment is saved. If the file has it already, the news has been read and goes. | It waits. Then the page of the moment it was pressed is saved, also when the user typed on or took something back. If a key makes the look begin again, that is one long wait, and it is told after a second. If another program's text came in between and the user touched the page as well, nothing is written and that is told (choice). With autosave on, the page of now is saved then. | Tried again. | Not started, the question stays. | Told. Recreate or Save As. |
| Types, Undo, Redo | Not saved. | The running save keeps its page. The new text stays unsaved. | The save is not repeated. Told as long as asked-for words are missing in the file. | The question stays. | Still told. |
| Undo past their text | A question before anything is saved. Redo ends it, the app looks at the file again, and a Command S from before the question is done or told. | The same, once the answer is there. | The same. | It stays. | Still told. |
| Save As | The note gets the new file. The old one is never written again. | It waits, with its page. If the job hangs, it goes past it and takes the place of a hanging save (choice). Once it is done, an older Command S that waited for the old file is over, and so is an older Save As under the same name. An older Move is told as not done. An older Save As to another place still gets its file, but the window stays with the place that was chosen last, and the older file is told once by name, like a second file beside the note. If the later one fails and the older one works, the note gets the older place, because no other has the page, and the failure is told. | Ends the old message once it succeeds. If it fails, both are told. | The same. | The same. |
| Duplicate | A copy, or told. The note's own state does not change. | It waits its turn, with its page. Its failure stays readable while the next request runs and after it (choice). | The note's message stays while the copy is made and after it. | The question stays. | The missing file stays told. |
| Move | Moved, or told. An unsaved page is saved first. | It waits. It saves only the page of the moment it was chosen, and nothing if that page was in the file then. Later words stay unsaved on the page. If its page can't be saved, nothing moves and that is told. Two moves go in the order they were chosen. One that still waits when a later one is done is over, and that is told. | It follows the repeated save, or it is told that it did not happen. | Not started, told. | Not started, told. |
| Stop Waiting | Nothing. | Nothing asked for is repeated. If the disk had already done it, the app shows what is there: the new name, or the second file. | Nothing. | Nothing. | Nothing. |
| Recreate | Not offered. | It waits. Then it writes the page of the moment it was chosen, like Command S. | Not offered. | Not offered. | The page becomes the file again. If a file is back under that name, it is not overwritten and that is told. The app looks at that file, and then Command S saves the note there again. |
| Keep mine | Not offered. | After the look. | Not offered. | Their text offered in the question goes, the page is saved. | Told. |
| Use theirs, Revert | The page is the file. No earlier save is repeated. | Refused until the answer is there. | The page is the file. | The page is the file. | Told. |
| Autosave on or off | Decides only about saves that begin later. | The same. | On: tries again later. Off: only repeats the page that was asked for. | Saves nothing. | Saves nothing. |

## What the answer says

| Answer | Outcome |
| --- | --- |
| Saved | "Saved" for exactly the page that was written. Later text stays unsaved. If another program had just written the very same page, that counts as saved too. |
| Met another version | A look. Different places: both texts are on the page and the untouched page is saved again, three times at most, then it is told. |
| Met it, and the user touched the page | Nothing is written. Told. |
| Met it, and the file now has the page already | Done. A Move behind it still happens. |
| Busy, a read error, read-only, missing, name taken | Told, each time with the true reason, until a save works, the reason is gone or the user decides. When a look finds that the file can be written again, the save comes again, by itself for a page that was asked for and with autosave on. |
| There is no file, as after a crash in which the note went away | Command S and Move are told: the file is gone. Save As and Duplicate work. |
| A failure while another request waits | Told while the next one runs and together with its result (choice). |
| A Duplicate, Move or Save As that a later Save As went past fails | Told (choice). |
| The answer of a Command S that Save As replaced | Changes nothing. |

## What other programs do

| Event | Page saved | Page unsaved, or a save on its way | Question |
| --- | --- | --- | --- |
| Change elsewhere in the text | It comes onto the page. | Both are on the page. Undo past it asks. | The question shows the newer text. |
| Change in the same place | It comes onto the page. | Question. | The question shows the newer text. |
| Put the old text back | The page follows. If that takes out words the user had saved, it is told and Undo has them. | The user's unsaved words stay. If words went that the user had saved, the waiting save is not done and that is told. | If nothing contradicts any more, it goes away and the untouched page is saved. If it was touched, told. |
| Replace the file | The same as a change. If the old file lives on under another name, it is another document: question. | The same. | The same. |
| Remove the file | Told. The page keeps the text. | Told. | Told. |
| Bring it back | Compared like a change. An untouched page that was asked for is saved. | The same. | The same. |
| Lock it | Nothing to do. | Told as busy. The next try saves. | Nothing until the answer. |
| Make it read-only | Shown. | Told. | Shown. |

## The moments of the exchange

The new version is written beside the note. Where the disk can do it, the two files change places in one step. Elsewhere the note steps aside first and its name is free for a moment. The outcomes are the same for both.

| Another program | Outcome for an open note |
| --- | --- |
| Writes before the exchange | The note keeps their version, our file goes, the save has met another version. |
| Writes into the old version | It gets its name back, our file goes, the save has met another version. |
| Writes into the new version | It stays, the old version goes. Our words count as saved. |
| Puts its own file in place of the new version | It stays, the old version goes. If it has our words, they count as saved. |
| Two programs, one into each version | One file stays beside the note, and the message names it until the user's next command (choice). The words in the note count as saved. |
| Two programs, and a new file takes the free name | As above: at most one file stays beside the note, and it is named. Our own copy goes, the page has its words. |
| Holds the new version for a moment, as a virus scanner does | Told as busy until the next look. The old version goes, because the page has its words. |
| The disk loses an answer | The app looks what is there. The note keeps its name, and only a file that exists is named. |
| Any of these | Every word another program wrote is in the note or in the file that is named. |

## A program that goes on writing into the old version

A program that opened the note before a save writes into the version it opened. The save waits a quarter of a second for it. If it is still there after that, the save is done, and the app keeps the old version open. It has no name any more, so nothing lies on the disk for it and a crash leaves nothing behind. `store/late.blood` and `store/native/late.h` do this on Mac and Linux.

Words that come later go into the note file, merged against the text that program had opened. From there it is a change by another program like any other: it comes onto the page, or it is a question with both texts, and Undo past it asks.

That happens only if nothing is in doubt. The file under the note's name has to be the very one the last save left there, an ordinary file with that one name that can be read and written, and the words have to belong to a place nobody else changed. Otherwise the whole text of the other program goes into a file beside the note, the message names it, and the note stays as it is. `into_note` in `store/late.blood` decides this, and nothing else does. A program that goes on writing after that gets one more file when it is done.

The app looks after a quarter of a second, then less and less often, every 30 seconds at last. "Still" means no change for one second, or ten seconds after the first change if it never rests.

| The old version | Nothing new in it | New words, still being written | New words, and still | The program closes it |
| --- | --- | --- | --- | --- |
| Longer than before, or as long | Kept, for as long as the program has it open. No file, no message, no slower saves (choice). | Wait. | Into the note, and told. Kept. The next words are compared with these. | The last words go into the note, and that is told. Without new words it goes, and nothing is told. |
| Shorter | | Wait. The program is probably halfway through writing it anew. | Wait for the program to close it, 30 seconds at most. Then into a file beside the note, and told. Kept. | Into the note, and told. |
| Empty | | Wait. | Wait. | It goes. The program wrote no words, and the note has its text (choice). |

| Meanwhile | Outcome |
| --- | --- |
| More saves | The program is still in the version it opened first, so there is one old version and not one for each save. Only a program that opens every new version and closes none leaves more. |
| The page has unsaved words | They stay on the page and unsaved. Only the other program's words are written. |
| The note is saved, or another program writes, at the same moment | One of the two meets a change and tries again. |
| The tab closes | The words still go into the note, as long as the app runs, and the window in front says it. Without a window nobody is told. |
| The app moves the note | The words go into it under its new name. |
| The note is gone, moved or replaced by another program, a link, read-only, over 64 MB or not UTF-8, or both changed the same place | The words go into a second file beside the place of the note, and the message names it. |
| The disk is full or the note is busy | The app keeps the old version and tries again. |
| Quit | One last look. New words go into the note. Half a new version goes into a second file. What the program writes after that is lost, and nobody is told. |
| Crash | The note is whole and nothing is left behind. What the program had written into the old version, and the app had not taken yet, is lost. |
| Large notes | The app keeps the old text in memory to compare with. At most 16 old versions and 256 MB. Above that the oldest one without new words goes. |
| It grows over 64 MB | The app reads no notes of that size. It looks every 30 seconds whether the version got shorter. What it holds when the program closes it is lost, and nobody is told. |
| Network drive | Nothing. The app only reads notes there. |
| The program belongs to another user of the computer | Mac does not tell the app about it, so the save does not wait and nothing is kept. Linux tells it for every file of the user. |
| Windows | Nothing yet. A program that opened a note without sharing it for deletion makes the save fail as busy, so no words are lost. One that did share it can still lose its last words. |
