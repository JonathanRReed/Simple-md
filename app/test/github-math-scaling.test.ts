import { expect, test } from "bun:test";
import { inlineMath } from "../src/shared/github-math";

test("inline math preserves candidate order as mixed plain and code spans scale", () => {
  const sample = '$x$ $`y`$ ';
  const scan = (size: number) => {
    const input = sample.repeat(size);
    const start = performance.now();
    const matches = inlineMath(input);
    const duration = performance.now() - start;
    expect(matches).toHaveLength(2 * size);
    expect(matches.at(-2)).toEqual({ from: input.length - 10, to: input.length - 7, raw: "$x$", source: "x" });
    expect(matches.at(-1)).toEqual({ from: input.length - 6, to: input.length - 1, raw: '$`y`$', source: "y" });
    return duration;
  };
  const best = (size: number) => Math.min(scan(size), scan(size), scan(size));
  const small = best(1600);
  const large = best(6400);
  expect(large).toBeLessThan(Math.max(80, small * 6));
});
