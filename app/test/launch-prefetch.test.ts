import { afterEach, expect, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { LaunchPrefetch } from "../src/main/launch-prefetch";
import { readDocument, readDocumentSync } from "../src/main/files";

const dirs: string[] = [];
function fixture(name: string, bytes: string | Uint8Array): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-launch-"));
  dirs.push(dir);
  const file = path.join(dir, name);
  fs.writeFileSync(file, bytes);
  return file;
}
afterEach(() => { for (const dir of dirs.splice(0)) fs.rmSync(dir, { recursive: true, force: true }); });

test("the launch document is read and its render dispatched before anything waits", () => {
  const file = fixture("note.md", "# Launch\n\nText.\n");
  const events: string[] = [];
  const prefetch = new LaunchPrefetch(
    (target: string) => { events.push("read"); return readDocumentSync(target, 1024); },
    (_file, read) => { events.push(`dispatch ${JSON.stringify(read.text)}`); return new Promise<string>(() => {}); },
  );
  // No await and no timer between the offer and the window: both steps finished inside the call.
  expect(prefetch.offer(file, "read")).toBe(true);
  events.push("window-created", "window-show");
  expect(events).toEqual(["read", 'dispatch "# Launch\\n\\nText.\\n"', "window-created", "window-show"]);
});

test("only the first document of a launch is prepared, and only its own open takes it", async () => {
  const first = fixture("first.md", "first"), second = fixture("second.md", "second");
  const read: string[] = [];
  const prefetch = new LaunchPrefetch(
    (target: string) => { read.push(target); return { text: fs.readFileSync(target, "utf8") }; },
    async (_file, doc, intent) => `${intent}:${doc.text}`,
  );
  expect(prefetch.offer(first, "read")).toBe(true);
  expect(prefetch.offer(second, "read")).toBe(false);
  expect(read).toEqual([first]);
  // Another file, or the same file opened for another purpose, reads and renders the ordinary way.
  expect(prefetch.take(second, "read")).toBeUndefined();
  expect(prefetch.take(first, "edit")).toBeUndefined();
  const taken = prefetch.take(first, "read");
  expect(taken?.read.text).toBe("first");
  expect(await taken?.render).toBe("read:first");
  // It is handed out once. A second open of the file does not reuse a stream that has an owner.
  expect(prefetch.take(first, "read")).toBeUndefined();
  expect(prefetch.discard()).toBeUndefined();
});

test("a launch file that cannot be read, or is too large, is left to the ordinary open", () => {
  const dispatched: string[] = [];
  const make = () => new LaunchPrefetch((target: string) => readDocumentSync(target, 8), (target) => { dispatched.push(target); return Promise.resolve(target); });
  const missing = path.join(os.tmpdir(), "smd-launch-missing", "gone.md");
  const gone = make();
  expect(gone.offer(missing, "read")).toBe(false);
  expect(gone.take(missing, "read")).toBeUndefined();
  const large = fixture("large.md", "0123456789");
  const big = make();
  expect(big.offer(large, "read")).toBe(false);
  expect(big.take(large, "read")).toBeUndefined();
  const folder = make();
  expect(folder.offer(path.dirname(large), "read")).toBe(false);
  expect(dispatched).toEqual([]);
});

test("a render that fails or is never taken is not an unhandled rejection, and can be released", async () => {
  const file = fixture("note.md", "text");
  const failing = new LaunchPrefetch(() => ({ text: "text" }), () => Promise.reject(new Error("worker failed")));
  expect(failing.offer(file, "read")).toBe(true);
  await expect(failing.take(file, "read")!.render).rejects.toThrow("worker failed");
  const unused = new LaunchPrefetch(() => ({ text: "text" }), async () => 7);
  unused.offer(file, "read");
  expect(await unused.discard()).toBe(7);
  expect(unused.take(file, "read")).toBeUndefined();
  // An editing open renders nothing, but still uses the text that was read.
  const edit = new LaunchPrefetch(() => ({ text: "text" }), () => undefined);
  expect(edit.offer(file, "edit")).toBe(true);
  expect(edit.take(file, "edit")).toEqual({ read: { text: "text" }, render: undefined });
});

test("the waiting-free read returns what the ordinary read returns", async () => {
  for (const [name, bytes] of [["plain.md", "# Title\r\n\r\ntext\n"], ["bom.md", "﻿text"], ["empty.md", ""], ["utf16.md", Buffer.from("﻿text", "utf16le")], ["invalid.md", new Uint8Array([0x66, 0xff, 0x6f])]] as const) {
    const file = fixture(name, bytes);
    const sync = readDocumentSync(file, 1024)!;
    const { stat, ...rest } = sync;
    expect(rest).toEqual(await readDocument(file));
    expect(stat.size).toBe(fs.statSync(file).size);
  }
  const locked = fixture("locked.md", "text");
  fs.chmodSync(locked, 0o444);
  const { stat: _stat, ...lockedRead } = readDocumentSync(locked, 1024)!;
  expect(lockedRead).toEqual(await readDocument(locked));
  expect(lockedRead.readOnlyReason).toContain("Read only");
  expect(() => readDocumentSync(path.join(path.dirname(locked), "missing.md"), 1024)).toThrow();
});
