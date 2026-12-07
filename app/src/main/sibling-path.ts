import path from "node:path";

/** The most bytes one name may have on APFS, ext4 and most other volumes. */
const NAME_BYTES = 255;

/**
 * A name beside `target`, made of the target's own name with `before` and `after` around it.
 * A long name is cut at a character boundary so the result always fits, and the longest
 * name a volume allows can still be saved, moved and kept for recovery.
 */
export function siblingPath(target: string, before: string, after: string): string {
  const room = NAME_BYTES - Buffer.byteLength(before) - Buffer.byteLength(after);
  let name = path.basename(target);
  if (Buffer.byteLength(name) > room) {
    let kept = "", used = 0;
    for (const char of name) {
      used += Buffer.byteLength(char);
      if (used > room) break;
      kept += char;
    }
    name = kept;
  }
  return path.join(path.dirname(target), before + name + after);
}
