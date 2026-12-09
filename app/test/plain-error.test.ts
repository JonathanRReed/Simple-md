import { expect, spyOn, test } from "bun:test";
import { fileErrorDetail } from "../src/main/plain-error";
import { FileConflictError } from "../src/main/files";

test("file errors are one plain sentence, never a system code or path", () => {
  const log = spyOn(console, "error").mockImplementation(() => {});
  const system = (code: string) => Object.assign(new Error(`${code}: open '/private/x.md'`), { code });
  expect(fileErrorDetail(system("ENOENT"), "open")).toBe("The file is no longer there.");
  expect(fileErrorDetail(system("EACCES"), "open")).toBe("You don’t have permission to open this file.");
  expect(fileErrorDetail(system("EBUSY"), "write")).toBe("SimpleMD could not complete the operation. Try again.");
  expect(fileErrorDetail(new Error("The destination already exists. Choose an unused name."), "write")).toBe("The destination already exists. Choose an unused name.");
  log.mockRestore();
});

test("SimpleMD's own save and move messages reach the user", () => {
  expect(fileErrorDetail(new FileConflictError("/notes/kept.md"), "write")).toContain("/notes/kept.md");
  const volume = "This volume cannot move the file atomically. Save a copy and keep the original.";
  expect(fileErrorDetail(Object.assign(new Error(volume), { code: "ENOTSUP" }), "write")).toBe(volume);
});
