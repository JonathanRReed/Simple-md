import { expect, test } from "bun:test";
import { blockAnchor, restoreBlockAnchor } from "../src/renderer/scroll-sync";

test("deep Split scrolling finds the same passage with bounded geometry reads", () => {
  const count = 10_000;
  let reads = 0;
  const children = Array.from({ length: count }, (_, i) => ({
    dataset: { blockKey: String(i), sourceStart: String(i * 2), sourceEnd: String(i * 2 + 2) },
    getBoundingClientRect: () => {
      reads++;
      return { top: i * 20, bottom: i * 20 + 20, height: 20 };
    },
  }));
  const root = { children, querySelectorAll: () => { throw new Error("Unexpected scan of rendered blocks"); } } as unknown as HTMLElement;
  const scroller = {
    scrollTop: 180_007, scrollHeight: count * 20, clientHeight: 600,
    getBoundingClientRect: () => ({ top: 180_007 }),
  } as unknown as HTMLElement;
  const anchor = blockAnchor(root, scroller);
  expect(anchor).toMatchObject({ kind: "line", line: 18_000, block: { key: "9000", fraction: 0.35 } });
  expect(reads).toBeLessThanOrEqual(16);
  console.log(`Deep scroll block geometry reads: 9002 before, ${reads} after`);

  const mounted = new Map([["9000", children[9000] as unknown as HTMLElement]]);
  scroller.scrollTop = 180_014;
  scroller.getBoundingClientRect = () => ({ top: 180_014 }) as DOMRect;
  restoreBlockAnchor(root, scroller, anchor, mounted);
  expect(scroller.scrollTop).toBe(180_007);
});
