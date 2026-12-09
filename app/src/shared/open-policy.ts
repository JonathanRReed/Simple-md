import type { DocumentLocation, OpenIntent } from "./types.js";

/** Reading is the default. Editor jobs and explicit line targets start in Source. */
export function opensInSource(file: string, wait = false, location?: DocumentLocation): boolean {
  const name = file.split(/[\\/]/).pop() ?? file;
  return wait || location?.kind === "line" || name === "COMMIT_EDITMSG" || name.lastIndexOf(".") <= 0;
}
export function opensAsText(file: string): boolean {
  return /\.(?:md|markdown|mdown|mkd|mdx|txt)$/i.test(file) || opensInSource(file);
}
/** Why a file that is not text cannot open. */
export function refusedFile(file: string): string {
  return `SimpleMD can’t open ${/\.[^.\\/]*$/.exec(file)?.[0] ?? "these"} files.`;
}
export function fileOpenIntent(file: string, wait = false, location?: DocumentLocation): OpenIntent {
  return opensInSource(file, wait, location) ? "edit" : "read";
}

export function existingTabMode(locked: boolean, forceSource: boolean, intent: OpenIntent): "mode-source" | "mode-read" | undefined {
  if (locked) return;
  if (forceSource) return "mode-source";
  if (intent === "read") return "mode-read";
}

/** Linked notes keep the alias filename for display and the target path for parsing. */
export function isMdxDocument({ path, name }: { path: string | null; name: string }): boolean {
  return /\.mdx$/i.test(path ?? name);
}
