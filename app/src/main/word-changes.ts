import { anchorMatches } from "../shared/anchor-matches.js";
import type { WordEdit } from "../shared/change-highlights.js";

// The budget is in operations, so a slow or preempted worker makes the same decisions.
const MAX_CELLS = 65_536;
const MAX_BLOCK = 20_000;
const MAX_EDITS = 24;
const ANCHOR_TOKENS = 5;
const tokenize = (source: string) => [
  ...source.matchAll(/\p{Script=Han}|\p{Script=Hiragana}|\p{Script=Katakana}|(?:(?![\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}])[\p{L}\p{N}\p{M}_])+(?:['’](?:(?![\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}])[\p{L}\p{N}\p{M}_])+)*|\s+|[^\s]/gu),
];
const word = /[\p{L}\p{N}\p{M}_]/u;
const offset = (tokens: RegExpMatchArray[], index: number, length: number) => tokens[index]?.index ?? length;

export function wordChanges(before: string, after: string, budget: { remaining: number }): WordEdit[] | undefined {
  if (before === after || Math.max(before.length, after.length) > MAX_BLOCK || budget.remaining < before.length + after.length) return;
  budget.remaining -= before.length + after.length;
  const old = tokenize(before), current = tokenize(after);
  let totalWords = 0;
  for (const [token] of old) if (word.test(token!)) totalWords++;
  for (const [token] of current) if (word.test(token!)) totalWords++;
  const edits: WordEdit[] = [];
  let changed = 0;
  let changedWords = 0;
  const append = (a: number, endA: number, b: number, endB: number) => {
    const start = offset(old, a, before.length), end = offset(old, endA, before.length);
    let removed = before.slice(start, end);
    let from = offset(current, b, after.length), to = offset(current, endB, after.length);
    const added = after.slice(from, to);
    if (removed === added || !removed.trim() && !added.trim()) return;
    changed += removed.trim().length + added.trim().length;
    for (let i = a; i < endA; i++) if (word.test(old[i]![0]!)) changedWords++;
    for (let j = b; j < endB; j++) if (word.test(current[j]![0]!)) changedWords++;
    if (added.trim()) {
      from += added.length - added.trimStart().length;
      to -= added.length - added.trimEnd().length;
    } else to = from;
    // Keep shared punctuation with the surviving sentence when the other one is deleted.
    const boundary = !added && removed.match(/^[.!?]\s+/)?.[0];
    if (boundary && before.startsWith(boundary, end) && after.startsWith(boundary, from)) {
      removed = before.slice(start + boundary.length, end + boundary.length);
      from += boundary.length;
      to = from;
    }
    edits.push({ from, to, ...(removed.trim() ? { removed } : {}) });
  };
  const diff = (a: number, endA: number, b: number, endB: number): boolean => {
    while (a < endA && b < endB && old[a]![0] === current[b]![0]) { a++; b++; }
    while (a < endA && b < endB && old[endA - 1]![0] === current[endB - 1]![0]) { endA--; endB--; }
    if (a === endA || b === endB) { append(a, endA, b, endB); return true; }
    const stride = endB - b + 1;
    const cells = (endA - a + 1) * stride;
    if (cells > MAX_CELLS || cells > budget.remaining) return false;
    budget.remaining -= cells;

    // Keep whole runs of text together when words repeat across a rewrite.
    const rows = new Uint32Array(stride), lengths = new Uint16Array(stride);
    const weights = old.slice(a, endA).map(([token]) => word.test(token!) ? 8 : token!.trim() ? 2 : 1);
    let score = 0, length = 0, matchA = a, matchB = b;
    for (let i = endA - 1; i >= a; i--) {
      for (let j = b; j < endB; j++) {
        const index = j - b;
        if (old[i]![0] !== current[j]![0]) { rows[index] = 0; lengths[index] = 0; continue; }
        const run = rows[index] = rows[index + 1]! + weights[i - a]!;
        const count = lengths[index] = lengths[index + 1]! + 1;
        if (run > score || run === score && i < matchA) {
          score = run; length = count; matchA = i; matchB = j;
        }
      }
    }
    if (score < 8) { append(a, endA, b, endB); return true; }
    return diff(a, matchA, b, matchB) && diff(matchA + length, endA, matchB + length, endB);
  };
  if (!diff(0, old.length, 0, current.length)) {
    edits.length = 0;
    changed = 0;
    changedWords = 0;
    // Long passages with scattered edits still have runs of unchanged words.
    const keys = (tokens: RegExpMatchArray[], text: string) => Array.from({ length: Math.max(0, tokens.length - ANCHOR_TOKENS + 1) },
      (_, i) => text.slice(offset(tokens, i, text.length), offset(tokens, i + ANCHOR_TOKENS, text.length)));
    const cost = ANCHOR_TOKENS * (old.length + current.length);
    if (cost > budget.remaining) return;
    budget.remaining -= cost;
    let a = 0, b = 0;
    for (const match of anchorMatches(keys(old, before), keys(current, after))) {
      if (match.old < a || match.current < b) continue;
      if (!diff(a, match.old, b, match.current)) return;
      a = match.old + ANCHOR_TOKENS;
      b = match.current + ANCHOR_TOKENS;
    }
    if (!diff(a, old.length, b, current.length)) return;
  }
  const charOk = changed * 2 <= before.trim().length + after.trim().length;
  const wordOk = totalWords > 0 && changedWords * 2 <= totalWords;
  if (!edits.length || edits.length > MAX_EDITS || (!charOk && !wordOk)) return;
  return edits;
}
