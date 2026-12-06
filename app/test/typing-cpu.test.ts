import { expect, test } from "bun:test";
import { perfFixtures, typingDenseFixture } from "../scripts/perf-fixtures";
import { typingCpu } from "../scripts/perf-typing-cpu";

test("the dense typing fixture is real Markdown and stays out of the gate fixture set", () => {
  const dense = typingDenseFixture();
  expect(dense.length).toBeGreaterThanOrEqual(100_000);
  expect(dense.length).toBeLessThan(100_300);
  expect(dense.match(/^## /gm)!.length).toBeGreaterThan(800);
  // Existing gates iterate perfFixtures(). A new entry there would add cases to them.
  expect(Object.keys(perfFixtures())).not.toContain("typing-dense-100k.md");
});

test("the typing CPU receipt reports microseconds and size-independent Live work for every case", async () => {
  const receipt = await typingCpu(24, { "typing-dense-100k.md": typingDenseFixture(), "typing-dense-25k.md": typingDenseFixture(25_000) });
  expect(receipt.unit).toBe("microseconds");
  expect(receipt.cases).toHaveLength(6);
  for (const item of receipt.cases) {
    for (const value of [item.floorUs, item.sourceUs, item.liveUs]) { expect(value.median).toBeGreaterThan(0); expect(value.p95).toBeGreaterThanOrEqual(value.median); }
    expect(item.liveWholeWalksPerKey).toBe(0);
  }
  // Work counts, not wall time: what Live enters per key is bounded by the edited block, at 25k and at 100k alike.
  for (const item of receipt.cases) expect(item.liveTreeNodesPerKey).toBeLessThanOrEqual(64);
  console.log(`typing CPU: ${receipt.cases.filter(item => item.fixture === "typing-dense-100k.md").map(item => `${item.position} floor ${item.floorUs.median} us, live ${item.liveUs.median} us, ${item.liveTreeNodesPerKey} nodes/key`).join("; ")}`);
}, 120_000);
