import { anchorMatches } from "./anchor-matches.js";

export const MAX_MERGE_CHARS = 4_000_000;

export type ThreeWayMergeResult =
  | { clean: true; merged: string; localChanges: number; diskChanges: number }
  | { clean: false; conflicts: number };

interface Hunk {
  start: number;
  end: number;
  lines: string[];
}

function splitPreservingLines(text: string): string[] {
  const lines: string[] = [];
  let start = 0;
  for (let i = 0; i < text.length; i++) {
    const code = text.charCodeAt(i);
    if (code === 13 /* \r */) {
      if (i + 1 < text.length && text.charCodeAt(i + 1) === 10 /* \n */) i++;
      lines.push(text.slice(start, i + 1));
      start = i + 1;
    } else if (code === 10 /* \n */) {
      lines.push(text.slice(start, i + 1));
      start = i + 1;
    }
  }
  if (start < text.length) lines.push(text.slice(start));
  return lines;
}

function diffHunks(base: readonly string[], side: readonly string[]): Hunk[] {
  const hunks: Hunk[] = [];
  const anchors = anchorMatches(base, side);
  let a = 0;
  let b = 0;
  for (let i = 0; i <= anchors.length; i++) {
    const anchor = i < anchors.length ? anchors[i]! : { old: base.length, current: side.length };
    let endA = anchor.old;
    let endB = anchor.current;
    // Repeated lines such as blank lines can anchor out of step; trim matching edges of each gap.
    while (a < endA && b < endB && base[a] === side[b]) { a++; b++; }
    while (a < endA && b < endB && base[endA - 1] === side[endB - 1]) { endA--; endB--; }
    if (a < endA || b < endB) {
      hunks.push({ start: a, end: endA, lines: side.slice(b, endB) });
    }
    a = anchor.old + 1;
    b = anchor.current + 1;
  }
  return hunks;
}

/** True when hunk `a` finishes strictly before `b` without overlapping or colliding at the same insertion point. */
function precedes(a: Hunk, b: Hunk): boolean {
  if (a.end < b.start) return true;
  if (a.end === b.start) return a.start < a.end || b.start < b.end;
  return false;
}

function sameLines(a: readonly string[], b: readonly string[]): boolean {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) return false;
  }
  return true;
}

/**
 * Pure non-overlapping 3-way merge of `local` and `disk` against their common `base`.
 * Preserves exact BOM, original line endings (`\r\n`, `\n`, `\r`), and trailing newline.
 * Rejects any overlapping edit or same-point differing insertion instead of guessing.
 */
export function threeWayMerge(base: string, local: string, disk: string): ThreeWayMergeResult {
  if (local === disk) return { clean: true, merged: local, localChanges: 0, diskChanges: 0 };
  if (base === disk) return { clean: true, merged: local, localChanges: 1, diskChanges: 0 };
  if (base === local) return { clean: true, merged: disk, localChanges: 0, diskChanges: 1 };
  if (base.length + local.length + disk.length > MAX_MERGE_CHARS) {
    return { clean: false, conflicts: 1 };
  }

  const baseBom = base.startsWith("\uFEFF");
  const localBom = local.startsWith("\uFEFF");
  const diskBom = disk.startsWith("\uFEFF");
  let mergedBom = baseBom;
  let localChanges = 0;
  let diskChanges = 0;
  if (localBom === diskBom) {
    mergedBom = localBom;
  } else if (baseBom === localBom) {
    mergedBom = diskBom;
    diskChanges++;
  } else {
    mergedBom = localBom;
    localChanges++;
  }

  const baseLines = splitPreservingLines(baseBom ? base.slice(1) : base);
  const localLines = splitPreservingLines(localBom ? local.slice(1) : local);
  const diskLines = splitPreservingLines(diskBom ? disk.slice(1) : disk);

  const localHunks = diffHunks(baseLines, localLines);
  const diskHunks = diffHunks(baseLines, diskLines);

  const out: string[] = [];
  let cursor = 0;
  let i = 0;
  let j = 0;
  let conflicts = 0;

  while (i < localHunks.length || j < diskHunks.length) {
    const localHunk = localHunks[i];
    const diskHunk = diskHunks[j];

    if (!diskHunk || (localHunk && precedes(localHunk, diskHunk))) {
      if (conflicts === 0) {
        for (let k = cursor; k < localHunk!.start; k++) out.push(baseLines[k]!);
        for (const line of localHunk!.lines) out.push(line);
        cursor = localHunk!.end;
      }
      localChanges++;
      i++;
      continue;
    }

    if (!localHunk || precedes(diskHunk, localHunk)) {
      if (conflicts === 0) {
        for (let k = cursor; k < diskHunk.start; k++) out.push(baseLines[k]!);
        for (const line of diskHunk.lines) out.push(line);
        cursor = diskHunk.end;
      }
      diskChanges++;
      j++;
      continue;
    }

    // Both hunks overlap (or insert at the exact same base line index).
    if (localHunk.start === diskHunk.start && localHunk.end === diskHunk.end && sameLines(localHunk.lines, diskHunk.lines)) {
      if (conflicts === 0) {
        for (let k = cursor; k < localHunk.start; k++) out.push(baseLines[k]!);
        for (const line of localHunk.lines) out.push(line);
        cursor = localHunk.end;
      }
      i++;
      j++;
      continue;
    }

    conflicts++;
    let clusterEnd = Math.max(localHunk.end, diskHunk.end);
    i++;
    j++;
    for (;;) {
      let extended = false;
      while (i < localHunks.length && localHunks[i]!.start < clusterEnd) {
        if (localHunks[i]!.end > clusterEnd) clusterEnd = localHunks[i]!.end;
        i++;
        extended = true;
      }
      while (j < diskHunks.length && diskHunks[j]!.start < clusterEnd) {
        if (diskHunks[j]!.end > clusterEnd) clusterEnd = diskHunks[j]!.end;
        j++;
        extended = true;
      }
      if (!extended) break;
    }
  }

  if (conflicts > 0) return { clean: false, conflicts };

  for (let k = cursor; k < baseLines.length; k++) out.push(baseLines[k]!);
  return {
    clean: true,
    merged: (mergedBom ? "\uFEFF" : "") + out.join(""),
    localChanges,
    diskChanges,
  };
}
