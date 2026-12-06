const NEIGHBORS = 40;

/**
 * Remembers which rendered blocks sit at the top of the reading view and exactly where.
 * After the article is rendered again, the returned function puts the first of them that
 * survived back at the same place, so the passage being read does not move when text
 * above it changes. It returns false when none survived and the caller must decide.
 */
export function holdReadingPosition(article: HTMLElement, scroller: HTMLElement): (() => boolean) | undefined {
  // At the very top the reader is looking at the start of the document, whatever it becomes.
  if (scroller.scrollTop <= 1) return undefined;
  const top = scroller.getBoundingClientRect().top;
  const blocks = [...article.querySelectorAll<HTMLElement>(":scope > .block")];
  let lo = 0, hi = blocks.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (blocks[mid]!.getBoundingClientRect().bottom > top) hi = mid; else lo = mid + 1;
  }
  if (lo === blocks.length) return undefined;
  // The block under the top edge first, then its neighbors by distance, later ones before earlier ones.
  const held: { key: string; offset: number }[] = [];
  for (let distance = 0; distance <= NEIGHBORS; distance++) {
    for (const index of distance ? [lo + distance, lo - distance] : [lo]) {
      const key = blocks[index]?.dataset.blockKey;
      if (key) held.push({ key, offset: blocks[index]!.getBoundingClientRect().top - top });
    }
  }
  const restore = (): boolean => {
    const wanted = new Set(held.map(entry => entry.key)), found = new Map<string, HTMLElement>();
    for (const block of article.children) {
      if (block instanceof HTMLElement && block.dataset.blockKey && wanted.has(block.dataset.blockKey)) found.set(block.dataset.blockKey, block);
    }
    for (const { key, offset } of held) {
      const block = found.get(key);
      if (!block) continue;
      scroller.scrollTop += block.getBoundingClientRect().top - scroller.getBoundingClientRect().top - offset;
      return true;
    }
    return false;
  };
  return () => {
    if (!restore()) return false;
    // New blocks near the top edge get their real height on the next frame. Correct once more, unless the reader moved meanwhile.
    const gestures = ["wheel", "touchmove", "keydown", "pointerdown"];
    let moved = false;
    const move = () => { moved = true; };
    for (const gesture of gestures) scroller.addEventListener(gesture, move, { passive: true });
    requestAnimationFrame(() => {
      for (const gesture of gestures) scroller.removeEventListener(gesture, move);
      if (!moved && article.isConnected) restore();
    });
    return true;
  };
}

/** The rendered element a change jump should show: the changed list item or deletion marker itself, not the block after it. */
export function changeTarget(article: HTMLElement, line: number): HTMLElement | undefined {
  const start = (element: HTMLElement) => Number(element.dataset.sourceStart), end = (element: HTMLElement) => Number(element.dataset.sourceEnd);
  const blocks = [...article.querySelectorAll<HTMLElement>(":scope > .block, :scope > .change-deleted")];
  const target = blocks.find(block => start(block) === line)
    ?? blocks.find(block => block.classList.contains("block") && start(block) <= line && line < end(block))
    ?? blocks.find(block => start(block) >= line) ?? blocks.at(-1);
  if (!target?.classList.contains("block")) return target;
  // Nested items follow their parents, so the last item holding the line is the innermost one.
  return [...target.querySelectorAll<HTMLElement>("li[data-source-start]")].filter(item => start(item) <= line && line < end(item)).at(-1) ?? target;
}
