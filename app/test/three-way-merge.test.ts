import { expect, test } from "bun:test";
import { MAX_MERGE_CHARS, threeWayMerge } from "../src/shared/three-way-merge";

test("fast paths handle unchanged, single-sided, and identical edits", () => {
  expect(threeWayMerge("a\nb\n", "a\nb\n", "a\nb\n")).toEqual({
    clean: true,
    merged: "a\nb\n",
    localChanges: 0,
    diskChanges: 0,
  });
  expect(threeWayMerge("a\nb\n", "A\nb\n", "a\nb\n")).toEqual({
    clean: true,
    merged: "A\nb\n",
    localChanges: 1,
    diskChanges: 0,
  });
  expect(threeWayMerge("a\nb\n", "a\nb\n", "a\nB\n")).toEqual({
    clean: true,
    merged: "a\nB\n",
    localChanges: 0,
    diskChanges: 1,
  });
  expect(threeWayMerge("a\nb\n", "X\nY\n", "X\nY\n")).toEqual({
    clean: true,
    merged: "X\nY\n",
    localChanges: 0,
    diskChanges: 0,
  });
});

test("merges strictly disjoint edits at top and bottom cleanly", () => {
  const base = "# Title\n\nIntro\n\nMiddle\n\nOutro\n";
  const local = "# Better Title\n\nIntro\n\nMiddle\n\nOutro\n";
  const disk = "# Title\n\nIntro\n\nMiddle\n\nUpdated Outro\nAdded line\n";
  expect(threeWayMerge(base, local, disk)).toEqual({
    clean: true,
    merged: "# Better Title\n\nIntro\n\nMiddle\n\nUpdated Outro\nAdded line\n",
    localChanges: 1,
    diskChanges: 1,
  });
});

test("preserves exact BOM, CRLF, CR, and mixed line endings without rewriting", () => {
  const base = "\uFEFF# Heading\r\nFirst\r\nSecond\rThird\nFourth\r\n";
  const local = "\uFEFF# Local Heading\r\nFirst\r\nSecond\rThird\nFourth\r\n";
  const disk = "\uFEFF# Heading\r\nFirst\r\nSecond\rThird\nDisk Fourth\r\n";
  expect(threeWayMerge(base, local, disk)).toEqual({
    clean: true,
    merged: "\uFEFF# Local Heading\r\nFirst\r\nSecond\rThird\nDisk Fourth\r\n",
    localChanges: 1,
    diskChanges: 1,
  });

  // Inserting a new top line on one side preserves the leading BOM at index 0.
  const bomBase = "\uFEFF# Title\r\nBody\r\nEnd\r\n";
  const bomLocal = "\uFEFF# Title\r\nBody\r\nEnd local\r\n";
  const bomDisk = "\uFEFF<!-- note -->\r\n# Title\r\nBody\r\nEnd\r\n";
  expect(threeWayMerge(bomBase, bomLocal, bomDisk)).toEqual({
    clean: true,
    merged: "\uFEFF<!-- note -->\r\n# Title\r\nBody\r\nEnd local\r\n",
    localChanges: 1,
    diskChanges: 1,
  });
});

test("preserves presence or absence of trailing newline faithfully", () => {
  const noTrailingBase = "one\ntwo\nthree";
  const noTrailingLocal = "ONE\ntwo\nthree";
  const noTrailingDisk = "one\ntwo\nTHREE";
  expect(threeWayMerge(noTrailingBase, noTrailingLocal, noTrailingDisk)).toEqual({
    clean: true,
    merged: "ONE\ntwo\nTHREE",
    localChanges: 1,
    diskChanges: 1,
  });

  // One side adds a trailing newline while the other edits the top line.
  const addedNewlineDisk = "one\ntwo\nthree\n";
  expect(threeWayMerge(noTrailingBase, noTrailingLocal, addedNewlineDisk)).toEqual({
    clean: true,
    merged: "ONE\ntwo\nthree\n",
    localChanges: 1,
    diskChanges: 1,
  });
});

test("merges identical overlapping hunks cleanly alongside disjoint edits", () => {
  const base = "a\nb\nc\nd\ne\n";
  const local = "A\nb\nC-local\nd\ne\n";
  const disk = "A\nb\nc\nd\nE-disk\n";
  expect(threeWayMerge(base, local, disk)).toEqual({
    clean: true,
    merged: "A\nb\nC-local\nd\nE-disk\n",
    localChanges: 1,
    diskChanges: 1,
  });
});

test("rejects overlapping edits with different text and counts distinct conflict regions", () => {
  const base = "a\nb\nc\nd\ne\n";
  const local = "a\nB-local\nc\nD-local\ne\n";
  const disk = "a\nB-disk\nc\nD-disk\ne\n";
  expect(threeWayMerge(base, local, disk)).toEqual({ clean: false, conflicts: 2 });

  // Partial span overlap counts as one conflict cluster.
  const spanLocal = "a\nB-local\nC-local\nd\ne\n";
  const spanDisk = "a\nb\nC-disk\nD-disk\ne\n";
  expect(threeWayMerge(base, spanLocal, spanDisk)).toEqual({ clean: false, conflicts: 1 });
});

test("rejects different insertions at the exact same base line index instead of guessing", () => {
  const base = "first\nsecond\n";
  const local = "first\nlocal-insert\nsecond\n";
  const disk = "first\ndisk-insert\nsecond\n";
  expect(threeWayMerge(base, local, disk)).toEqual({ clean: false, conflicts: 1 });

  // Same-point insertion at start of file.
  expect(threeWayMerge(base, "top-local\n" + base, "top-disk\n" + base)).toEqual({ clean: false, conflicts: 1 });
  // Same-point insertion at end of file.
  expect(threeWayMerge(base, base + "end-local\n", base + "end-disk\n")).toEqual({ clean: false, conflicts: 1 });
  // Empty base with differing content.
  expect(threeWayMerge("", "local\n", "disk\n")).toEqual({ clean: false, conflicts: 1 });

  // Identical same-point insertions with a disjoint edit elsewhere merge cleanly.
  const base3 = "first\nsecond\nthird\n";
  expect(threeWayMerge(base3, "first\nsame\nsecond\nthird\n", "first\nsame\nsecond\nTHIRD\n")).toEqual({
    clean: true,
    merged: "first\nsame\nsecond\nTHIRD\n",
    localChanges: 0,
    diskChanges: 1,
  });
});

test("rejects insertion strictly inside a span deleted or replaced by the other side", () => {
  const base = "a\nb\nc\nd\n";
  const local = "a\nreplaced\nd\n"; // replaces lines 1..3 (b, c)
  const disk = "a\nb\ninserted\nc\nd\n"; // inserts at index 2 (between b and c)
  expect(threeWayMerge(base, local, disk)).toEqual({ clean: false, conflicts: 1 });
});

test("bails out cleanly on huge inputs without expensive diffing", () => {
  const chunk = "line\n".repeat(Math.ceil((MAX_MERGE_CHARS / 3 + 1000) / 5));
  const local = "local\n" + chunk;
  const disk = chunk + "disk\n";
  const started = Date.now();
  expect(threeWayMerge(chunk, local, disk)).toEqual({ clean: false, conflicts: 1 });
  expect(Date.now() - started).toBeLessThan(200);
});
