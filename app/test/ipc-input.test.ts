import { expect, test } from "bun:test";
import { isDocumentText, ipcHref, ipcPath, isImageUpload } from "../src/main/ipc-input";
import { validateEditorSettings } from "../src/main/settings-store";

test("document text limits count bytes and retain UTF-8 at the boundary", () => {
  expect(isDocumentText("aé", 3)).toBe(true);
  expect(isDocumentText("aé", 2)).toBe(false);
  expect(isDocumentText("aaaa", 3)).toBe(false);
  expect(isDocumentText("😀", 4)).toBe(true);
  expect(isDocumentText("😀", 3)).toBe(false);
  expect(isDocumentText(Buffer.from("test"), 64)).toBe(false);
});

test("document path arguments require absolute local filenames", () => {
  expect(ipcPath("/notes/With spaces.md", "darwin")).toBe("/notes/With spaces.md");
  expect(ipcPath("C:/Notes/a.md", "win32")).toBe("C:/Notes/a.md");
  for (const value of ["relative.md", "file:///notes/a.md", "/nul\0.md", "/" + "a".repeat(32_768)]) {
    expect(() => ipcPath(value, "darwin")).toThrow();
  }
  for (const value of ["C:drive-relative.md", "\\root-relative.md", "//server/share/note.md", "C:/a.md:stream"]) {
    expect(() => ipcPath(value, "win32")).toThrow();
  }
  expect(() => ipcHref("file:///notes/a%00.md")).toThrow();
  expect(() => ipcHref("FILE:///notes/a%00.md")).toThrow();
  expect(ipcHref("https://127.0.0.1/readme")).toBe("https://127.0.0.1/readme");
});

test("image uploads have a bounded size and a short extension", () => {
  expect(isImageUpload(new Uint8Array(1), ".png")).toBe(true);
  expect(isImageUpload(new Uint8Array(0), "png")).toBe(false);
  expect(isImageUpload(new Uint8Array(25 * 1024 * 1024 + 1), "png")).toBe(false);
  expect(isImageUpload(new Uint8Array(1), "folder/png")).toBe(false);
});

test("editor settings cannot patch persisted application state", () => {
  expect(validateEditorSettings({ mode: "split", readingFontSize: 22, zenMode: true }))
    .toEqual({ mode: "split", readingFontSize: 22, zenMode: true });
  for (const patch of [{ mode: "live", recents: [] }, { pinnedPaths: [] }, { bounds: {} }, { zoom: 1 }, { zenMode: "true" }, { readingFontSize: 1 }]) {
    expect(() => validateEditorSettings(patch)).toThrow();
  }
});
