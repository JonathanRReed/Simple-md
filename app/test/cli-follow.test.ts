import { expect, test } from "bun:test";
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { FrameReader, frame } from "../src/main/cli-protocol";
import { cliRuntime, cliSocketEndpoint } from "../src/main/cli-runtime";
import { startCliServer, type CliDispatch } from "../src/main/cli-server";

test.skipIf(process.platform === "win32")("follow delivers Markdown before EOF and completes after the final bytes", async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "smd-follow-"));
  const published: { text: string; done: boolean }[] = [];
  const dispatch: CliDispatch = async (_request, _stdin, _close, _signal, input) => {
    input?.subscribe(async (text, done) => { published.push({ text, done }); });
  };
  const server = await startCliServer({ binary: "unused", profile, dispatch });
  const runtime = cliRuntime(profile);
  const socket = net.createConnection(cliSocketEndpoint(runtime));
  const statuses: string[] = [];
  const reader = new FrameReader();
  socket.on("data", data => reader.push(Buffer.from(data), bytes => statuses.push(JSON.parse(bytes.toString()).status)));
  try {
    const { secret } = JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8"));
    socket.write(frame(Buffer.from(JSON.stringify({ version: 1, id: "follow", secret, command: "follow", name: "plan.md" }))));
    const until = async (check: () => boolean) => {
      for (let i = 0; i < 400 && !check(); i++) await Bun.sleep(5);
      expect(check()).toBe(true);
    };
    await until(() => statuses.includes("accepted"));
    socket.write(frame(Buffer.from("# Plan\r\n")));
    await until(() => published.some(update => update.text === "# Plan\r\n"));
    expect(statuses).toEqual(["accepted", "received"]);
    socket.write(frame(Buffer.from("\r\nShip café.")));
    await until(() => statuses.filter(s => s === "received").length === 2);
    socket.write(frame(Buffer.from([0])));
    await until(() => statuses.includes("closed"));
    expect(published.at(-1)).toEqual({ text: "# Plan\r\n\r\nShip café.", done: true });
  } finally { socket.destroy(); server.close(); fs.rmSync(profile, { recursive: true, force: true }); }
});

test.skipIf(process.platform === "win32")("closing the followed document completes the command with stdin still open", async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "smd-follow-close-"));
  const finished = Promise.withResolvers<void>();
  let closed = () => {};
  const server = await startCliServer({ binary: "unused", profile, dispatch: async (_request, _stdin, close, _, input) => {
    closed = close;
    input?.subscribe(async (_text, done) => { if (done) finished.resolve(); });
  } });
  const runtime = cliRuntime(profile);
  const socket = net.createConnection(cliSocketEndpoint(runtime));
  const reader = new FrameReader(), statuses: string[] = [];
  try {
    const ended = new Promise<void>((resolve, reject) => { socket.once("end", resolve); socket.once("error", reject); });
    socket.on("data", data => reader.push(Buffer.from(data), bytes => {
      const { status } = JSON.parse(bytes.toString());
      statuses.push(status);
      if (status === "accepted") closed();
    }));
    const { secret } = JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8"));
    socket.write(frame(Buffer.from(JSON.stringify({ version: 1, id: "idle", secret, command: "follow", name: "stdin.md" }))));
    await ended;
    await finished.promise;
    expect(statuses).toEqual(["accepted", "closed"]);
  } finally { socket.destroy(); server.close(); fs.rmSync(profile, { recursive: true, force: true }); }
});

test("follow coalesces input while a render is pending and keeps only the accepted bytes at the limit", async () => {
  const { FollowInput } = await import("../src/main/cli-follow");
  const { FOLLOW_CAP, FOLLOW_CHUNK_CAP } = await import("../src/main/cli-protocol");
  const published: string[] = [];
  const entered = Promise.withResolvers<void>();
  const release = Promise.withResolvers<void>();
  const completed = Promise.withResolvers<unknown>();
  const input = new FollowInput(completed.resolve);
  input.subscribe(async (text, done) => {
    published.push(text);
    if (!done) { entered.resolve(); await release.promise; }
  });
  const chunk = "x".repeat(FOLLOW_CHUNK_CAP);
  input.receive(chunk);
  await entered.promise;
  for (let sent = FOLLOW_CHUNK_CAP; sent < FOLLOW_CAP; sent += FOLLOW_CHUNK_CAP) input.receive(chunk);
  expect(() => input.receive("y")).toThrow("exceeds 1 MiB");
  expect(published.map(text => text.length)).toEqual([FOLLOW_CHUNK_CAP]);
  release.resolve();
  input.end();
  expect(await completed.promise).toBeUndefined();
  expect(published.map(text => text.length)).toEqual([FOLLOW_CHUNK_CAP, FOLLOW_CAP]);
  expect(published.at(-1)?.endsWith("x")).toBe(true);
});

test("crash recovery keeps edits after EOF and clears them when undone to the stream text", async () => {
  const { DocumentRegistry } = await import("../src/main/document-registry");
  const { makeRevisionId } = await import("../src/shared/types");
  const docs = new DocumentRegistry();
  try {
    const doc = docs.create(null, "", "read");
    doc.stdinStreaming = true;
    const text = "\uFEFF# Unsaved\r\n";
    expect(doc.edit(text, makeRevisionId(1))).toBe(true);
    expect(doc.recoveryText).toBeUndefined();
    doc.stdinStreaming = false;
    doc.stdinBaseline = text;
    expect(doc.dirty).toBe(true);
    expect(doc.recoveryText).toBeUndefined();
    expect(doc.text).toBe(text);
    const insert = "My note\r\n";
    expect(doc.editDelta({ baseRevision: makeRevisionId(1), baseLength: text.length,
      changes: [{ from: text.length, to: text.length, insert }] }, makeRevisionId(2))).toBe(true);
    expect(doc.recoveryText).toBe(text + insert);
    expect(doc.edit(text, makeRevisionId(3))).toBe(true);
    expect(doc.recoveryText).toBeUndefined();
    expect(doc.edit("", makeRevisionId(4))).toBe(true);
    expect(doc.recoveryText).toBe("");
  } finally { docs.dispose(); }
});
