import { describe, expect, it } from "bun:test";

import {
  insertRankedSearchResult,
  scoreQueryMatch,
  scoreSubsequenceMatch,
} from "../src/shared/search-ranking";

describe("scoreQueryMatch", () => {
  it("treats boundary matches as stronger than generic contains matches", () => {
    const boundaryScore = scoreQueryMatch({
      value: "gh-fix-ci",
      query: "fix",
      exactBase: 0,
      prefixBase: 10,
      boundaryBase: 20,
      includesBase: 30,
      boundaryMarkers: ["-"],
    });
    const containsScore = scoreQueryMatch({
      value: "highfixci",
      query: "fix",
      exactBase: 0,
      prefixBase: 10,
      boundaryBase: 20,
      includesBase: 30,
      boundaryMarkers: ["-"],
    });

    expect(boundaryScore).not.toBeNull();
    expect(containsScore).not.toBeNull();
    expect(boundaryScore!).toBeLessThan(containsScore!);
  });
});

describe("scoreSubsequenceMatch", () => {
  it("scores tighter subsequences ahead of looser ones", () => {
    const compact = scoreSubsequenceMatch("ghfixci", "gfc");
    const spread = scoreSubsequenceMatch("github-fix-ci", "gfc");

    expect(compact).not.toBeNull();
    expect(spread).not.toBeNull();
    expect(compact!).toBeLessThan(spread!);
  });
});

import { normalizeSearchQuery, findMatchIndices } from "../src/shared/search-ranking";
it("normalizes queries and returns substring and subsequence highlight indices", () => {
  expect(normalizeSearchQuery("  ./README ", { trimLeadingPattern: /^[./]+/ })).toBe("readme");
  expect(normalizeSearchQuery("  ")).toBe("");
  expect(findMatchIndices("README.md", "rdm")).toEqual([0, 3, 4]);
  expect(findMatchIndices("read-readme", "readme")).toEqual([5, 6, 7, 8, 9, 10]);
  expect(findMatchIndices("note.md", "missing")).toEqual([]);
  expect(scoreSubsequenceMatch("note", "xyz")).toBeNull();
});
it("caps top-K at zero and sorts equal scores deterministically", () => {
  const ranked: { item: string; score: number; tieBreaker: string }[] = [];
  insertRankedSearchResult(ranked, { item: "x", score: 0, tieBreaker: "x" }, 0);
  expect(ranked).toEqual([]);
  for (const item of ["c", "a", "b"]) insertRankedSearchResult(ranked, { item, score: 1, tieBreaker: item }, 2);
  expect(ranked.map(x => x.item)).toEqual(["a", "b"]);
});

describe("upgraded search ranking", () => {
  it("supports multi-token space-separated matching and highlights all matched tokens", () => {
    const score = scoreQueryMatch({
      value: "docs/api-guide.md",
      query: "docs api",
      exactBase: 1000,
      prefixBase: 1100,
      boundaryBase: 1200,
      includesBase: 1300,
      fuzzyBase: 1400,
      boundaryMarkers: ["/", "-", "_", " "],
    });
    expect(score).not.toBeNull();
    expect(scoreQueryMatch({
      value: "docs/unrelated.md",
      query: "docs api",
      exactBase: 1000,
      prefixBase: 1100,
      boundaryBase: 1200,
      includesBase: 1300,
      fuzzyBase: 1400,
    })).toBeNull();
    expect(findMatchIndices("docs/api-guide.md", "docs api")).toEqual([0, 1, 2, 3, 5, 6, 7]);
  });

  it("rewards camelCase boundaries over generic substring matches", () => {
    const camel = scoreQueryMatch({
      value: "myapiguide.md",
      originalValue: "myApiGuide.md",
      query: "api",
      exactBase: 0,
      prefixBase: 100,
      boundaryBase: 200,
      includesBase: 300,
      fuzzyBase: 400,
    });
    const flat = scoreQueryMatch({
      value: "myapiguide.md",
      originalValue: "myapiguide.md",
      query: "api",
      exactBase: 0,
      prefixBase: 100,
      boundaryBase: 200,
      includesBase: 300,
      fuzzyBase: 400,
    });
    expect(camel).not.toBeNull();
    expect(flat).not.toBeNull();
    expect(camel!).toBeLessThan(flat!);
  });

  it("falls back to 1-edit transposition/typo matching when subsequence matching fails", () => {
    for (const [value, query] of [
      ["guide.md", "giude"],
      ["readme.md", "raedme"],
      ["guide.md", "guode"],
      ["readme.md", "readmee"],
    ] as const) {
      const score = scoreQueryMatch({
        value,
        query,
        exactBase: 0,
        prefixBase: 100,
        boundaryBase: 200,
        includesBase: 300,
        fuzzyBase: 400,
      });
      expect(score, `${value} vs ${query}`).not.toBeNull();
      expect(findMatchIndices(value, query).length).toBeGreaterThan(0);
    }
    expect(scoreQueryMatch({
      value: "guide.md",
      query: "zzzzz",
      exactBase: 0,
      fuzzyBase: 400,
    })).toBeNull();
  });
});
