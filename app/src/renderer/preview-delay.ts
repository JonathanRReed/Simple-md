/** The wait after a keystroke before the preview renders, as it has always been for every document. */
export const PREVIEW_DELAY = 110, MDX_PREVIEW_DELAY = 200;
const SHORTEST = 30;

/**
 * A document that renders quickly does not need the full wait. The delay is four times what the
 * last preview of this document took, so preview work stays a small share of typing time. It is
 * never longer than the fixed delay, and it is the fixed delay until one preview has been timed.
 */
export function previewDelay(lastCostMs: number | undefined, mdx: boolean): number {
  const longest = mdx ? MDX_PREVIEW_DELAY : PREVIEW_DELAY;
  if (lastCostMs === undefined || !(lastCostMs >= 0)) return longest;
  return Math.min(longest, Math.max(SHORTEST, Math.ceil(lastCostMs * 4)));
}
