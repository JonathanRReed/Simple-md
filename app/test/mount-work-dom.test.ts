import { expect, test } from "bun:test";
import path from "node:path";
import { runDom } from "./dom-runner";
import { mountDocument } from "./mount-work-document";

// Work is what the page was asked to do: DOM changes, selector queries and observers. None of it is time.
test("mounting a render touches the blocks that changed, and a stream costs what it adds", async () => {
  const input = await mountDocument(400);
  const result = await runDom(path.join(import.meta.dir, "renderer/mount-work.ts"), input);
  expect(result.blocks).toBe(1600);
  expect(result.batches).toBe(24);

  // One paragraph changed in 1600 blocks. Before, this was 10,801 DOM changes and 3,206 queries.
  expect(result.keptNodes).toBe(true);
  expect(result.edit.mutations).toBeLessThan(20);
  expect(result.edit.queries).toBeLessThan(20);

  // A paragraph inserted at the top moves every block down. Each block gets its two new line
  // numbers and each list item its own, and nothing else is written or searched.
  expect(result.insert.mutations).toBeLessThan(3.1 * result.blocks);
  expect(result.insert.queries).toBeLessThan(result.blocks / 3);

  // A stream of twice the batches is twice the work. Before, the ratio was 3.7.
  expect(result.streamFull.mutations / result.streamHalf.mutations).toBeLessThan(2.3);
  expect(result.streamFull.queries / result.streamHalf.queries).toBeLessThan(2.3);
  expect(result.streamFull.mutations).toBeLessThan(1.5 * result.blocks);
  expect(result.streamed).toBe(result.mounted);

  // No block gets an observer unless it holds a diagram. Before, every block had one.
  expect(result.open.observers).toBe(0);
  expect(result.streamFull.observers).toBe(0);
  expect(result.diagrams.observers).toBe(1);

  // The document is the same as a full pass leaves it.
  expect(result.uniqueIds).toBe(true);
  expect(result.ids).toBe(400);
  expect(result.boxes).toBe(800);
  expect(result.labelled).toBe(true);
  expect(result.focusable).toBe(true);
  expect(result.insertedHtml).toContain("INSERTED PARAGRAPH");
  expect(result.lines.split(",")).toHaveLength(1601);

  // References to elements that arrive in a later batch end up where one pass over the whole document puts them.
  expect(result.linksStreamed).toBe(result.linksAtOnce);
  expect(new Set(result.linkIds).size).toBe(result.linkIds.length);
  expect(result.linksAtOnce).toContain('<a href="#user-content-dup-1">dup</a>');
  expect(result.linksAtOnce).toContain('<a href="#user-content-alpha-1">back</a>');
  expect(result.linksAtOnce).toContain('headers="user-content-h1 user-content-late-h user-content-nowhere"');

  // A tab left in Read and returned to is at the same place. The stand-in blocks shown while its
  // render is on the way are laid out differently, so none of them may stay in the document.
  expect(result.anchor).toEqual({ scrolled: true, drift: expect.any(Number), forcedVisible: 0 });
  expect(result.anchor.drift).toBeLessThan(4);
  expect(result.reopenedDeep).toBe(true);
  expect(result.visibilityChecks).toBeGreaterThan(0);
  expect(result.visibilityChecks).toBeLessThan(40);
  expect(result.prefixMarkers).toEqual([null, "/tmp/mount-work.md"]);
  expect(result.recovered).toEqual([true, true]);
}, 120_000);
