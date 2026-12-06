import { expect, test } from "bun:test";
import { MDX_PREVIEW_DELAY, PREVIEW_DELAY, previewDelay } from "../src/renderer/preview-delay";

test("the preview wait is never longer than the fixed delay it replaced", () => {
  expect([PREVIEW_DELAY, MDX_PREVIEW_DELAY]).toEqual([110, 200]);
  for (const [mdx, fixed] of [[false, 110], [true, 200]] as const) {
    // Nothing timed yet, or a reading that cannot be trusted: the fixed delay.
    for (const cost of [undefined, Number.NaN, -1]) expect(previewDelay(cost, mdx)).toBe(fixed);
    let last = 0;
    for (const cost of [0, 0.4, 1, 3, 7.5, 8, 12, 20, 27, 27.5, 28, 49, 50, 51, 120, 5000, Infinity]) {
      const delay = previewDelay(cost, mdx);
      expect(delay).toBeLessThanOrEqual(fixed);
      expect(delay).toBeGreaterThanOrEqual(30);
      // A slower document never waits less than a faster one.
      expect(delay).toBeGreaterThanOrEqual(last);
      last = delay;
    }
    expect(last).toBe(fixed);
  }
  // A small document previews after 30 ms instead of 110. A slow one keeps the delay it had.
  expect(previewDelay(3, false)).toBe(30);
  expect(previewDelay(12, false)).toBe(48);
  expect(previewDelay(40, false)).toBe(110);
  expect(previewDelay(40, true)).toBe(160);
  expect(previewDelay(60, true)).toBe(200);
});
