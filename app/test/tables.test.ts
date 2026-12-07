import { describe, expect, test } from "bun:test";
import { splitRow } from "../src/renderer/tables";

describe("splitRow", () => {
  test("escaped pipes stay inside their cell", () => {
    expect(splitRow("| a \\| b | c |")).toEqual(["a \\| b", "c"]);
  });
});

test("even backslashes leave a following pipe as a cell boundary", () => {
  expect(splitRow("| a \\\\| b |")).toEqual(["a \\\\", "b"]);
});
