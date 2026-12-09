import { expect, test } from "bun:test";
import { fileOpenIntent, opensAsText, opensInSource, refusedFile } from "../src/shared/open-policy";

test("ordinary opens read; editor jobs and line targets use Source", () => {
  for (const file of ["/notes/README.md", "C:\\notes\\note.mdx", "/notes/plain.txt"]) {
    expect(fileOpenIntent(file)).toBe("read");
    expect(opensInSource(file)).toBe(false);
    expect(fileOpenIntent(file, false, { kind: "heading", heading: "intro" })).toBe("read");
    expect(opensInSource(file, true)).toBe(true);
    expect(opensInSource(file, false, { kind: "line", line: 42 })).toBe(true);
  }
  for (const file of ["/repo/.git/COMMIT_EDITMSG", "/notes/AGENTS", "/notes/.gitignore", "C:\\repo\\LICENSE"]) {
    expect(fileOpenIntent(file)).toBe("edit");
    expect(opensInSource(file)).toBe(true);
  }
});

test("a file that is not text is refused by its extension", () => {
  for (const file of ["/a/note.MD", "/a/plain.txt", "/a/LICENSE", "/a/.gitignore"]) expect(opensAsText(file)).toBe(true);
  expect(opensAsText("/a/data.json")).toBe(false);
  expect(refusedFile("/a.b/data.json")).toBe("SimpleMD can’t open .json files.");
});

test("relayed opens keep the mode of a locked tab", async () => {
  const { existingTabMode } = await import("../src/shared/open-policy");
  expect(existingTabMode(true, true, "edit")).toBeUndefined();
  expect(existingTabMode(true, false, "read")).toBeUndefined();
  expect(existingTabMode(false, true, "edit")).toBe("mode-source");
  expect(existingTabMode(false, false, "read")).toBe("mode-read");
});
