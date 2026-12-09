/** The Markdown files beside one document. One folder only: no subfolders and nothing remembered. */
export interface FolderFile { name: string; path: string }
export interface FolderListing {
  /** The folder's own name. */
  folder: string;
  files: FolderFile[];
  /** Files left out of a very large folder. */
  more: number;
}

const order = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
export const compareFileNames = (a: string, b: string): number => order.compare(a, b) || (a < b ? -1 : a > b ? 1 : 0);
// A volume can store a name in another case or Unicode form than the path that opened it.
const fold = (name: string) => name.normalize("NFC").toLowerCase();

/** Where `name` is in a sorted list, or where it would be when it is not listed. */
export function locateFile(files: readonly { name: string }[], name: string): { at: number; listed: boolean } {
  let at = files.findIndex(file => file.name === name);
  if (at < 0) at = files.findIndex(file => fold(file.name) === fold(name));
  if (at >= 0) return { at, listed: true };
  const after = files.findIndex(file => compareFileNames(file.name, name) > 0);
  return { at: after < 0 ? files.length : after, listed: false };
}

export function hasOtherFiles(listing: FolderListing, name: string): boolean {
  return listing.files.length > Number(locateFile(listing.files, name).listed);
}

/** The next or previous file. It wraps around, except in a cut list, whose ends are not the folder's ends. */
export function stepFile(listing: FolderListing, name: string, delta: 1 | -1): FolderFile | undefined {
  if (!hasOtherFiles(listing, name)) return;
  const { at, listed } = locateFile(listing.files, name);
  const index = listed || delta < 0 ? at + delta : at;
  const count = listing.files.length;
  if (listing.more && (index < 0 || index >= count)) return;
  return listing.files[(index + count) % count];
}
