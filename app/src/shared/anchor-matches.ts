/** Pairs of equal keys, in order on both sides. Occurrence matching plus an increasing subsequence avoids a quadratic LCS table. */
export function anchorMatches(before: readonly string[], after: readonly string[]): { old: number; current: number }[] {
  const occurrences = new Map<string, { indices: number[]; used: number }>();
  before.forEach((key, index) => {
    let entry = occurrences.get(key);
    if (!entry) { entry = { indices: [], used: 0 }; occurrences.set(key, entry); }
    entry.indices.push(index);
  });
  const pairs: { old: number; current: number; parent: number }[] = [];
  const tails: number[] = [];
  after.forEach((key, index) => {
    const entry = occurrences.get(key);
    const previous = entry?.indices[entry.used++];
    if (previous === undefined) return;
    let lo = 0, hi = tails.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (pairs[tails[mid]!]!.old < previous) lo = mid + 1;
      else hi = mid;
    }
    pairs.push({ old: previous, current: index, parent: lo ? tails[lo - 1]! : -1 });
    tails[lo] = pairs.length - 1;
  });
  const anchors: { old: number; current: number }[] = [];
  for (let index = tails.at(-1) ?? -1; index >= 0; index = pairs[index]!.parent) anchors.push(pairs[index]!);
  return anchors.reverse();
}

/** The line numbers on each side that the other side does not have. */
export function differingLines(before: readonly string[], after: readonly string[]): { before: Set<number>; after: Set<number> } {
  const result = { before: new Set<number>(), after: new Set<number>() };
  let a = 0, b = 0;
  for (const anchor of [...anchorMatches(before, after), { old: before.length, current: after.length }]) {
    let endA = anchor.old, endB = anchor.current;
    // Repeated lines such as blank ones can pair out of step, so equal lines at either end of a gap still match.
    while (a < endA && b < endB && before[a] === after[b]) { a++; b++; }
    while (a < endA && b < endB && before[endA - 1] === after[endB - 1]) { endA--; endB--; }
    for (; a < endA; a++) result.before.add(a);
    for (; b < endB; b++) result.after.add(b);
    a = anchor.old + 1;
    b = anchor.current + 1;
  }
  return result;
}
