function lis(pairs: readonly { old: number; current: number }[]): { old: number; current: number }[] {
  const nodes: { old: number; current: number; parent: number }[] = [];
  const tails: number[] = [];
  for (const pair of pairs) {
    let lo = 0, hi = tails.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (nodes[tails[mid]!]!.old < pair.old) lo = mid + 1;
      else hi = mid;
    }
    nodes.push({ old: pair.old, current: pair.current, parent: lo ? tails[lo - 1]! : -1 });
    tails[lo] = nodes.length - 1;
  }
  const anchors: { old: number; current: number }[] = [];
  for (let index = tails.at(-1) ?? -1; index >= 0; index = nodes[index]!.parent) {
    anchors.push({ old: nodes[index]!.old, current: nodes[index]!.current });
  }
  return anchors.reverse();
}

function repeatedMatches(before: readonly string[], aStart: number, aEnd: number, after: readonly string[], bStart: number, bEnd: number): { old: number; current: number }[] {
  const occurrences = new Map<string, { indices: number[]; used: number }>();
  for (let i = aStart; i < aEnd; i++) {
    const key = before[i]!;
    let entry = occurrences.get(key);
    if (!entry) { entry = { indices: [], used: 0 }; occurrences.set(key, entry); }
    entry.indices.push(i);
  }
  const pairs: { old: number; current: number }[] = [];
  for (let j = bStart; j < bEnd; j++) {
    const entry = occurrences.get(after[j]!);
    const previous = entry?.indices[entry.used++];
    if (previous !== undefined) pairs.push({ old: previous, current: j });
  }
  return lis(pairs);
}

/** Pairs of equal keys, in order on both sides. Prefers unique Patience anchors before falling back to repeated occurrence LIS. */
export function anchorMatches(before: readonly string[], after: readonly string[]): { old: number; current: number }[] {
  const anchors: { old: number; current: number }[] = [];
  const matchRange = (aStart: number, aEnd: number, bStart: number, bEnd: number, depth: number) => {
    while (aStart < aEnd && bStart < bEnd && before[aStart] === after[bStart]) {
      anchors.push({ old: aStart++, current: bStart++ });
    }
    if (aStart >= aEnd || bStart >= bEnd) return;
    if (depth >= 32) {
      anchors.push(...repeatedMatches(before, aStart, aEnd, after, bStart, bEnd));
      return;
    }
    const beforeIndex = new Map<string, number>();
    for (let i = aStart; i < aEnd; i++) {
      const key = before[i]!;
      beforeIndex.set(key, beforeIndex.has(key) ? -1 : i);
    }
    const afterIndex = new Map<string, number>();
    for (let j = bStart; j < bEnd; j++) {
      const key = after[j]!;
      if ((beforeIndex.get(key) ?? -1) >= 0) {
        afterIndex.set(key, afterIndex.has(key) ? -1 : j);
      }
    }
    const uniquePairs: { old: number; current: number }[] = [];
    for (const [key, j] of afterIndex) {
      if (j >= 0) uniquePairs.push({ old: beforeIndex.get(key)!, current: j });
    }
    const uniqueAnchors = lis(uniquePairs);
    if (uniqueAnchors.length) {
      let a = aStart, b = bStart;
      for (const anchor of uniqueAnchors) {
        matchRange(a, anchor.old, b, anchor.current, depth + 1);
        anchors.push(anchor);
        a = anchor.old + 1;
        b = anchor.current + 1;
      }
      matchRange(a, aEnd, b, bEnd, depth + 1);
    } else {
      anchors.push(...repeatedMatches(before, aStart, aEnd, after, bStart, bEnd));
    }
  };
  matchRange(0, before.length, 0, after.length, 0);
  return anchors;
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
