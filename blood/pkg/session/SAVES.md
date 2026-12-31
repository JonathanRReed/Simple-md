# Every way a save can go

The rule: a save somebody asked for either happens or is plainly reported as not done. It never ends quietly. No word is lost, and with autosave off nothing is saved that nobody asked for.

The outcomes come from that rule, not from what the code does today. `save_table_tests.blood` walks through them. "Choice" marks a place where the rule allows more than one answer and the calmer one was taken. "Open" marks an outcome the app does not reach yet, with the number of its test ("save table fault N").

"Told" means `failure` or `incoming` is set, or the note is marked missing: the window then shows a line until the user acts or the reason is gone.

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
| Command S | The page of this moment is saved. | It waits. Then the page of the moment it was pressed is saved. If the page changed since, nothing more is written and that is told (choice). Open: 2, 4 | Tried again. | Not started, the question stays. | Told. Recreate or Save As. |
| Types, Undo, Redo | Not saved. | The running save keeps its page. The new text stays unsaved. | The save is not repeated. Told as long as asked-for words are missing in the file. | The question stays. | Still told. |
| Undo past their text | A question before anything is saved. | The same, once the answer is there. | The same. | It stays. | Still told. |
| Save As | The note gets the new file. The old one is never written again. | It waits. If the job hangs, it goes past it and takes the place of a hanging save (choice). | Ends the old message once it succeeds. | The same. | The same. |
| Duplicate | A copy, or told. The note's own state does not change. | It waits its turn. Its failure stays readable when another request follows (choice). Open: 1 | The note's message comes back after the copy. | The question stays. | The missing file stays told. |
| Move | Moved, or told. An unsaved page is saved first. | It waits. It saves only the page of the moment it was chosen. If that changed, it is told and nothing moves (choice). Open: 2 | It follows the repeated save, or it is told that it did not happen. Open: 3 | Not started, told. | Not started, told. |
| Stop Waiting | Nothing. | Nothing asked for is repeated. If the disk had already done it, the app shows what is there: the new name, or the second file. Open: 6 | Nothing. | Nothing. | Nothing. |
| Recreate | Not offered. | It waits. Then it writes the page of the moment it was chosen, like Command S. Open: 2 | Not offered. | Not offered. | The page becomes the file again. If a file is back under that name, it is not overwritten and that is told. |
| Keep mine | Not offered. | After the look. | Not offered. | Their text offered in the question goes, the page is saved. | Told. |
| Use theirs, Revert | The page is the file. No earlier save is repeated. | Refused until the answer is there. | The page is the file. | The page is the file. | Told. |
| Autosave on or off | Decides only about saves that begin later. | The same. | On: tries again later. Off: only repeats the page that was asked for. | Saves nothing. | Saves nothing. |

## What the answer says

| Answer | Outcome |
| --- | --- |
| Saved | "Saved" for exactly the page that was written. Later text stays unsaved. |
| Met another version | A look. Different places: both texts are on the page and the untouched page is saved again, three times at most, then it is told. |
| Met it, and the user touched the page | Nothing is written. Told. |
| Met it, and the file now has the page already | Done. A Move behind it still happens. Open: 3 |
| Busy, read-only, missing, name taken | Told until a save works, the reason is gone or the user decides. |
| A failure while another request waits | Told before the next one begins, or together with its result (choice). Open: 1 |
| A Duplicate or Move that a Save As went past fails | Told (choice). Open: 7 |
| The answer of a save that Save As replaced | Changes nothing. |

## What other programs do

| Event | Page saved | Page unsaved, or a save on its way | Question |
| --- | --- | --- | --- |
| Change elsewhere in the text | It comes onto the page. | Both are on the page. Undo past it asks. | The question shows the newer text. |
| Change in the same place | It comes onto the page. | Question. | The question shows the newer text. |
| Put the old text back | The page follows. If that takes out words the user had saved, it is told and Undo has them. Open: 5 | The user's unsaved words stay. | If nothing contradicts any more, it goes away and the untouched page is saved. If it was touched, told. |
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
| Puts its own file in place of the new version | It stays, the old version goes. If it has our words, they count as saved. Open: 5 |
| Two programs, one into each version | One file stays beside the note, and the message names it until the next save the user starts after reading it (choice). The words in the note count as saved. Open: 1, 5, 6 |
| Two programs, and a new file takes the free name | As above: at most one file stays beside the note, and it is named. Our own copy goes, the page has its words. Open: 8 |
| Any of these | Every word another program wrote is in the note or in the file that is named. |
