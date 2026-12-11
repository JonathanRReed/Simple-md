import { describe, expect, spyOn, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import net from "node:net";
import { spawn } from "node:child_process";
import { DocumentWaiters, FRAME_CAP, STDIN_CAP, FrameReader, frame, parseCliRequest, parseOpenUrl } from "../src/main/cli-protocol";
import { cliRuntime, cliSocketEndpoint, prepareCliRuntime } from "../src/main/cli-runtime";
import { startCliServer, startOptionalCliServer } from "../src/main/cli-server";
import { DocumentRegistry } from "../src/main/document-registry";
import { makeDocumentId, makeRevisionId } from "../src/shared/types";
const secret = "a".repeat(64);
const request = { version: 1, id: "test-1", secret, command: "open", path: path.resolve("note.md"), wait: true };

let testBinary: string | undefined;
async function testCli(): Promise<string> {
  if (testBinary) return testBinary;
  return testBinary = (await import("../build/native.mjs")).buildTestCli();
}

describe("CLI boundary", () => {
  test("validates authentication, version, IDs, paths, commands and stdin lengths", () => {
    expect(parseCliRequest(request, secret, 128).command).toBe("open");
    expect(parseCliRequest({ ...request, wait: false, follow: true }, secret, 128)).toMatchObject({ command: "open", wait: false, follow: true });
    expect("follow" in parseCliRequest({ ...request, wait: false }, secret, 128)).toBe(false);
    for (const change of [{ secret: "b".repeat(64) }, { secret: "é".repeat(64) }, { version: 2 }, { id: "" }, { command: "write" }, { path: "relative.md" }, { path: "/a\0b" }, { line: 0 }, { line: 4, heading: "x" }, { wait: "true" }, { wait: false, follow: "true" }, { wait: true, follow: true }]) expect(() => parseCliRequest({ ...request, ...change }, secret, 128)).toThrow();
    expect(() => parseCliRequest(request, secret, FRAME_CAP + 1)).toThrow();
    for (const length of [-1, 0.1, STDIN_CAP + 1]) expect(() => parseCliRequest({ ...request, command: "stdin", name: "stdin.md", length }, secret, 128)).toThrow();
    expect(parseCliRequest({ ...request, command: "stdin", name: "stdin.mdx", length: STDIN_CAP }, secret, 128).command).toBe("stdin");
    expect(() => parseCliRequest({ ...request, command: "stdin", name: "../x", length: 0 }, secret, 128)).toThrow();
  });
  test("URL scheme accepts only decoded absolute open paths and one location", () => {
    const file = path.resolve("a b#c.md");
    expect(parseOpenUrl(`simplemd://open?path=${encodeURIComponent(file)}&line=42`)).toEqual({ path: file, location: { kind: "line", line: 42 } });
    expect(parseOpenUrl(`simplemd://open?path=${encodeURIComponent(file)}&heading=same-1`).location).toEqual({ kind: "heading", heading: "same-1" });
    for (const value of ["simplemd://export?path=/tmp/a", "simplemd://open?path=relative", "simplemd://open?path=%00", "simplemd://open?path=/a&path=/b", "simplemd://open?path=/a&line=-1", "simplemd://open?path=/a&line=2&heading=x", "simplemd://open?path=/a&wait=true", "simplemd://open/extra?path=/a", "simplemd://open?path=/a#line=2"]) expect(() => parseOpenUrl(value)).toThrow();
  });
  test("frames survive fragmentation and reject oversize declarations before allocation", () => {
    const reader = new FrameReader(); const received: string[] = [];
    const bytes = Buffer.concat([frame(Buffer.from("one")), frame(Buffer.from("two"))]);
    for (const byte of bytes) reader.push(Buffer.from([byte]), bytes => received.push(bytes.toString()));
    expect(received).toEqual(["one", "two"]);
    for (const size of [0, FRAME_CAP + 1]) {
      const header = Buffer.alloc(4); header.writeUInt32BE(size);
      expect(() => new FrameReader().push(header, () => {})).toThrow();
    }
  });
  test("wait tokens survive save and Save As, support multiple callers and end at removal", async () => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-wait-"));
    const waiters = new DocumentWaiters(); const registry = new DocumentRegistry(id => waiters.closed(id));
    try {
      const doc = registry.create(null, "hello"); let completed = 0;
      waiters.add(doc.documentId, () => completed++); const cancel = waiters.add(doc.documentId, () => completed++);
      await doc.save(path.join(root, "first.md"), makeRevisionId(0));
      await doc.save(path.join(root, "second.md"), makeRevisionId(0));
      expect(completed).toBe(0); expect(waiters.size).toBe(2);
      cancel(); expect(waiters.size).toBe(1);
      registry.remove(doc.documentId); expect(completed).toBe(1); expect(waiters.size).toBe(0);
    } finally { registry.dispose(); fs.rmSync(root, { recursive: true, force: true }); }
  });
});

describe.skipIf(process.platform === "win32")("private Unix CLI transport", () => {
  test("rejects unsafe runtime directories without changing them", async () => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-unsafe-")); const runtime = cliRuntime(root);
    try {
      fs.mkdirSync(runtime, { mode: 0o755 });
      await expect(prepareCliRuntime("unused", root)).rejects.toThrow("Unsafe");
      expect(fs.statSync(runtime).mode & 0o777).toBe(0o755);
      fs.rmdirSync(runtime); fs.symlinkSync(root, runtime);
      await expect(prepareCliRuntime("unused", root)).rejects.toThrow("Unsafe");
    } finally { fs.rmSync(runtime, { force: true }); fs.rmSync(root, { recursive: true, force: true }); }
  });
  test("Rust client waits for close, rejects app failure, and disconnect removes its token", async () => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-wire-")); const runtime = cliRuntime(root);
    const binary = await testCli();
    const callbacks = new Set<() => void>();
    let accepted!: () => void; let dispatched = new Promise<void>(resolve => { accepted = resolve; });
    const server = await startCliServer({ binary, profile: root, dispatch: async (_request, _stdin, closed) => { callbacks.add(closed); accepted(); return () => { callbacks.delete(closed); }; } });
    const children: ReturnType<typeof spawn>[] = [];
    const client = () => {
      const child = spawn(binary, ["--wait", path.join(root, "COMMIT_EDITMSG")], { env: { ...process.env, SMD_CLI_RUNTIME: runtime }, stdio: "pipe" }); children.push(child);
      return { child, exited: new Promise<number | null>(resolve => child.once("close", resolve)) };
    };
    try {
      expect(fs.statSync(runtime).mode & 0o777).toBe(0o700);
      const wrong = net.createConnection(path.join(runtime, "ipc.sock"));
      await new Promise<void>(resolve => wrong.once("connect", resolve));
      const rejected = new Promise<void>(resolve => wrong.once("close", resolve));
      wrong.write(frame(Buffer.from(JSON.stringify({ ...request, secret: "b".repeat(64) })))); await rejected;
      expect(callbacks.size).toBe(0);
      const one = client(); await dispatched;
      await new Promise(resolve => setTimeout(resolve, 30)); expect(one.child.exitCode).toBeNull();
      for (const closed of callbacks) closed(); expect(await one.exited).toBe(0);
      dispatched = new Promise<void>(resolve => { accepted = resolve; });
      const two = client(); await dispatched; two.child.kill("SIGINT"); expect(await two.exited).toBe(1);
      await new Promise(resolve => setTimeout(resolve, 30)); expect(callbacks.size).toBe(0);
      dispatched = new Promise<void>(resolve => { accepted = resolve; });
      const three = client(); await dispatched; server.close(); expect(await three.exited).toBe(1);
    } finally { for (const child of children) child.kill("SIGKILL"); server.close(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
  }, 180_000);
});

test("Windows URL and CLI paths reject UNC and device names before filesystem access", () => {
  const url = (file: string) => `simplemd://open?path=${encodeURIComponent(file)}`;
  const local = path.win32.join("C:\\", "notes", "note.md");
  expect(parseOpenUrl(url(local), "win32").path).toBe(local);
  for (const file of ["\\\\attacker\\share\\note.md", "//attacker/share/note.md", "\\\\?\\C:\\note.md", "\\\\.\\C:\\note.md", "C:/note.md", "\\note.md", "C:note.md"]) expect(() => parseOpenUrl(url(file), "win32")).toThrow();
  for (const file of ["\\\\attacker\\share\\note.md", "//attacker/share/note.md", "\\\\?\\UNC\\attacker\\share\\note.md", "\\\\.\\pipe\\x"]) expect(() => parseCliRequest({ ...request, path: file }, secret, 128, "win32")).toThrow();
  expect(parseCliRequest({ ...request, path: local }, secret, 128, "win32").command).toBe("open");
  expect(() => parseOpenUrl(url("C:\\secret.txt"), "win32")).toThrow("Markdown");
});

test.skipIf(process.platform === "win32")("runtime uses private user storage and ignores stale PID 1", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-stale-")), runtime = cliRuntime(root);
  try {
    expect(runtime.startsWith((process.platform === "darwin" ? Bun.spawnSync(["/usr/bin/getconf", "DARWIN_USER_TEMP_DIR"]).stdout.toString().trim().replace(/\/$/, "") : process.env.XDG_RUNTIME_DIR ?? path.join(os.homedir(), ".cache", "simplemd-cli")) + path.sep)).toBe(true);
    fs.mkdirSync(runtime, { mode: 0o700 });
    fs.writeFileSync(path.join(runtime, "state.json"), JSON.stringify({ pid: 1 }), { mode: 0o600 });
    const prepared = await prepareCliRuntime("unused", root);
    expect(fs.statSync(runtime).uid).toBe(os.userInfo().uid);
    expect(fs.statSync(runtime).mode & 0o777).toBe(0o700);
    expect(JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8")).pid).toBe(process.pid);
    prepared.cleanup();
  } finally { fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
});
test.skipIf(process.platform === "win32")("refused socket is stale even when its state names a live PID", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-refused-")), runtime = cliRuntime(root);
  try {
    fs.mkdirSync(runtime, { mode: 0o700 });
    fs.writeFileSync(path.join(runtime, "state.json"), JSON.stringify({ pid: 1 }), { mode: 0o600 });
    const child = spawn("node", ["-e", "require('net').createServer().listen(process.argv[1], () => process.exit(0))", path.join(runtime, "ipc.sock")], { stdio: "pipe" });
    expect(await new Promise(resolve => child.once("close", resolve))).toBe(0);
    const prepared = await prepareCliRuntime("unused", root);
    expect(fs.existsSync(prepared.endpoint)).toBe(false); prepared.cleanup();
  } finally { fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
});

test.skipIf(process.platform === "win32")("a squatted runtime disables only the optional CLI server", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-squatted-")), runtime = cliRuntime(root);
  const report = spyOn(console, "error").mockImplementation(() => {});
  try {
    fs.mkdirSync(runtime, { mode: 0o755 });
    expect(await startOptionalCliServer({ binary: "unused", profile: root, dispatch: async () => undefined })).toBeUndefined();
    expect(report).toHaveBeenCalledWith("simplemd: CLI unavailable", expect.objectContaining({ message: "Unsafe CLI runtime directory." }));
    expect(fs.statSync(runtime).mode & 0o777).toBe(0o755);
  } finally { report.mockRestore(); fs.rmdirSync(runtime); fs.rmSync(root, { recursive: true, force: true }); }
});

test.skipIf(process.platform === "win32")("authenticated waiters have a separate 256-connection cap", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-cap-")), runtime = cliRuntime(root);
  const server = await startCliServer({ binary: "unused", profile: root, dispatch: async () => () => {} });
  const sockets: net.Socket[] = [];
  async function connect(index: number): Promise<unknown> {
    const socket = net.createConnection(path.join(runtime, "ipc.sock")); sockets.push(socket);
    const state = JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8"));
    return new Promise((resolve, reject) => {
      const reader = new FrameReader();
      socket.once("connect", () => socket.write(frame(Buffer.from(JSON.stringify({ ...request, id: `cap-${index}`, secret: state.secret })))));
      socket.on("data", bytes => reader.push(typeof bytes === "string" ? Buffer.from(bytes) : bytes, frame => resolve(JSON.parse(frame.toString()))));
      socket.once("error", reject); socket.once("close", () => reject(new Error("Closed before response")));
    });
  }
  try {
    for (let i = 0; i < 256; i++) expect(await connect(i)).toMatchObject({ status: "accepted" });
    expect(await connect(256)).toMatchObject({ status: "error", message: "Too many authenticated CLI connections. Close a waiting session and retry." });
  } finally { for (const socket of sockets) socket.destroy(); server.close(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
}, 15000);

test.skipIf(process.platform === "win32")("runtime cleanup removes its empty directory after listener shutdown", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-cleanup-")), runtime = cliRuntime(root);
  try {
    const prepared = await prepareCliRuntime("unused", root); prepared.cleanup();
    expect(fs.existsSync(runtime)).toBe(false);
    const server = await startCliServer({ binary: "unused", profile: root, dispatch: async () => undefined });
    server.close();
    const deadline = Date.now() + 2000;
    while (fs.existsSync(runtime) && Date.now() < deadline) await Bun.sleep(5);
    expect(fs.existsSync(runtime)).toBe(false);
    server.close();
  } finally { fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
});

test.skipIf(process.platform === "win32")("a live listener is never reclaimed even if the PID is stale", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-live-")), runtime = cliRuntime(root);
  const server = await startCliServer({ binary: "unused", profile: root, dispatch: async () => undefined });
  try {
    const state = JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8")); state.pid = 1;
    fs.writeFileSync(path.join(runtime, "state.json"), JSON.stringify(state));
    await expect(prepareCliRuntime("unused", root)).rejects.toThrow("stale");
    expect(fs.existsSync(path.join(runtime, "ipc.sock"))).toBe(true);
    expect(JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8")).secret).toBe(state.secret);
  } finally { server.close(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
});

test.skipIf(process.platform !== "win32")("Windows quit drains closed replies before stopping the private-pipe broker", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-win-quit-")), runtime = cliRuntime(root);
  const binary = await testCli();
  const waiters = new DocumentWaiters();
  const registry = new DocumentRegistry(); const doc = registry.create(null, "commit message");
  let dispatched!: () => void;
  const accepted = new Promise<void>(resolve => { dispatched = resolve; });
  const server = await startCliServer({ binary, profile: root, dispatch: async (_request, _stdin, closed) => { const remove = waiters.add(doc.documentId, closed); dispatched(); return remove; } });
  const child = spawn(binary, ["--wait", path.join(root, "COMMIT_EDITMSG")], { env: { ...process.env, SMD_CLI_RUNTIME: runtime }, stdio: "pipe" });
  const exited = new Promise<number | null>(resolve => child.once("close", resolve));
  try {
    await accepted;
    // Dispatch can finish before the server emits accepted. Completion must queue behind it.
    waiters.closeAll(); await server.drain(); server.close();
    expect(await exited).toBe(0);
    expect(waiters.size).toBe(0);
  } finally { child.kill(); server.close(); registry.dispose(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
}, 30_000);

test.skipIf(process.platform !== "darwin")("CLI runtime ignores an ambient macOS TMPDIR", () => {
  const result = Bun.spawnSync([process.execPath, "-e",
    'import { cliRuntime } from "./src/main/cli-runtime.ts"; console.log(cliRuntime())'], {
    cwd: path.resolve(import.meta.dir, ".."), env: { ...process.env, TMPDIR: "/tmp/simplemd-custom" },
  });
  expect(result.exitCode).toBe(0);
  const base = Bun.spawnSync(["/usr/bin/getconf", "DARWIN_USER_TEMP_DIR"]).stdout.toString().trim();
  expect(result.stdout.toString().trim()).toBe(path.join(base, `smd-${process.getuid?.()}`));
});

test.skipIf(process.platform === "win32")("CLI sends a literal dash as a file in singleton and batch opens", async () => {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "smd-dash-")));
  const runtime = cliRuntime(root);
  const binary = await testCli();
  const received: unknown[] = [];
  const server = await startCliServer({ binary, profile: root, dispatch: async request => { received.push(request); } });
  try {
    for (const args of [["--", "-"], ["note.md", "--", "-"], ["-"]]) {
      const child = Bun.spawn([binary, ...args], { cwd: root, env: { ...process.env, SMD_CLI_RUNTIME: runtime }, stdin: "ignore", stderr: "pipe" });
      const message = await new Response(child.stderr).text();
      expect({ code: await child.exited, message }).toEqual({ code: 0, message: "" });
    }
    expect(received).toMatchObject([
      { command: "open", path: path.join(root, "-") },
      { command: "open-many", files: [{ path: path.join(root, "note.md") }, { path: path.join(root, "-") }] },
      { command: "stdin", name: "stdin.md", length: 0 },
    ]);
  } finally { server.close(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
}, 180_000);

test.skipIf(process.platform === "win32")("CLI rejects socket paths longer than the platform limit before bind or connect", async () => {
  const limit = process.platform === "darwin" ? 103 : 107;
  const dir = "/" + "a".repeat(limit - "/ipc.sock".length - 1);
  expect(Buffer.byteLength(cliSocketEndpoint(dir))).toBe(limit);
  expect(() => cliSocketEndpoint(dir + "é")).toThrow("socket path");
  const binary = await testCli();
  const result = Bun.spawnSync([binary, "note.md"], {
    env: { ...process.env, SMD_CLI_RUNTIME: dir + "é", SMD_CLI_APP: "/wrong-launcher" }, timeout: 2000,
  });
  expect(result.exitCode).toBe(1);
  expect(result.stderr.toString()).toContain(`socket path must use at most ${limit} bytes`);
}, 180_000);

test("native follow sends UTF-8 before EOF and exits when the app closes an idle stream", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-native-follow-")), runtime = cliRuntime(root);
  const binary = await testCli();
  const waiters = new DocumentWaiters();
  const started = Promise.withResolvers<void>(), finished = Promise.withResolvers<string>();
  const server = await startCliServer({ binary, profile: root, dispatch: async (request, _, close, _signal, input) => {
    expect(request.command).toBe("follow");
    input?.subscribe(async (text, done) => { if (done) finished.resolve(text); else if (text.includes("🐈")) started.resolve(); });
    return waiters.add(makeDocumentId(1), close);
  } });
  const child = spawn(binary, ["--follow", "-"], { env: { ...process.env, SMD_CLI_RUNTIME: runtime }, stdio: "pipe" });
  const exited = new Promise<number | null>(resolve => child.once("close", resolve));
  try {
    child.stdin.write("# Café ");
    const cat = Buffer.from("🐈\r\n");
    child.stdin.write(cat.subarray(0, 2));
    child.stdin.write(cat.subarray(2));
    await started.promise;
    expect(child.exitCode).toBeNull();
    waiters.closeAll();
    await server.drain();
    expect(await exited).toBe(0);
    expect(await finished.promise).toBe("# Café 🐈\r\n");
  } finally { child.kill(); server.close(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
}, 30_000);

test.skipIf(process.platform === "win32")("native follow accepts a disk file and sends follow on open", async () => {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "smd-follow-file-")));
  const runtime = cliRuntime(root);
  const binary = await testCli();
  const received: unknown[] = [];
  const server = await startCliServer({ binary, profile: root, dispatch: async request => { received.push(request); } });
  try {
    const child = Bun.spawn([binary, "--follow", "PROGRESS.md#status"], { cwd: root, env: { ...process.env, SMD_CLI_RUNTIME: runtime }, stdin: "ignore", stderr: "pipe" });
    const message = await new Response(child.stderr).text();
    expect({ code: await child.exited, message }).toEqual({ code: 0, message: "" });
    expect(received).toMatchObject([
      { command: "open", path: path.join(root, "PROGRESS.md"), location: { kind: "heading", heading: "status" }, wait: false, follow: true },
    ]);
  } finally { server.close(); fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
}, 30_000);

test.skipIf(process.platform === "win32")("startup includes a slow launcher and invalid state never launches the app", async () => {
  const binary = await testCli();
  const root = fs.mkdtempSync("/tmp/smd-budget-");
  try {
    const runtime = path.join(root, "runtime"), launcher = path.join(root, "launcher");
    const marker = path.join(root, "started");
    fs.writeFileSync(launcher, `#!/bin/sh\nprintf started > "${marker}"\nexec /bin/sleep 5\n`, { mode: 0o700 });
    const env = { ...process.env, SMD_CLI_RUNTIME: runtime, SMD_CLI_APP: launcher, SMD_CLI_STARTUP_MS: "1100" };
    const started = performance.now();
    const result = Bun.spawnSync([binary, "note.md"], { env, timeout: 3600 });
    expect(result.exitCode).toBe(1);
    expect(result.stderr.toString()).toContain("startup timed out");
    expect(performance.now() - started).toBeLessThan(3600);
    expect(fs.readFileSync(marker, "utf8")).toBe("started");
    fs.unlinkSync(marker);
    fs.mkdirSync(runtime, { mode: 0o700 });
    fs.writeFileSync(path.join(runtime, "state.json"), "invalid", { mode: 0o600 });
    const invalid = Bun.spawnSync([binary, "note.md"], { env, timeout: 3600 });
    expect(invalid.exitCode).toBe(1);
    expect(invalid.stderr.toString()).toContain("Invalid CLI runtime");
    expect(fs.existsSync(marker)).toBe(false);
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
}, 180_000);

test.skipIf(process.platform !== "linux")("Linux cold launch finds the packaged app or names the required fallback", async () => {
  const binary = await testCli();
  const root = fs.mkdtempSync("/tmp/smd-linux-launch-");
  try {
    const native = path.join(root, "resources/native"), runtime = path.join(root, "runtime");
    fs.mkdirSync(native, { recursive: true });
    const installedCli = path.join(native, "simplemd"), installedApp = path.join(root, "simplemd-app");
    fs.copyFileSync(binary, installedCli);
    fs.chmodSync(installedCli, 0o700);
    const marker = path.join(root, "started");
    fs.writeFileSync(installedApp, `#!/bin/sh\n[ "$1" = "--background" ] && printf started > "${marker}"\n`, { mode: 0o700 });
    const env = { ...process.env, PATH: root, SMD_CLI_RUNTIME: runtime, SMD_CLI_STARTUP_MS: "1100" };
    const packaged = Bun.spawnSync([installedCli, "note.md"], { env, timeout: 3600 });
    expect(packaged.exitCode).toBe(1);
    expect(packaged.stderr.toString()).toContain("startup timed out");
    expect(fs.readFileSync(marker, "utf8")).toBe("started");
    fs.unlinkSync(installedApp);
    const standalone = Bun.spawnSync([installedCli, "note.md"], { env, timeout: 3600 });
    expect(standalone.exitCode).toBe(1);
    expect(standalone.stderr.toString()).toContain("Could not launch SimpleMD with gtk-launch");
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
}, 180_000);

test.skipIf(process.platform !== "darwin")("macOS launches once after PID reuse or a busy listener disappears", async () => {
  const binary = await testCli();
  const root = fs.mkdtempSync("/tmp/smd-stale-");
  try {
    const launcher = path.join(root, "launcher");
    const marker = path.join(root, "launches");
    fs.writeFileSync(launcher, "#!/bin/sh\nprintf 'launch\\n' >> \"$SMD_TEST_LAUNCHES\"\n", { mode: 0o700 });
    const launches: string[] = [];
    for (const scenario of ["reused-pid", "busy-then-absent"]) {
      const runtime = path.join(root, scenario);
      fs.mkdirSync(runtime, { mode: 0o700 });
      const endpoint = path.join(runtime, "ipc.sock");
      const crashed = Bun.spawn([process.execPath, "-e",
        "Bun.listen({ unix: process.argv[1], socket: { data() {} } }); console.log('ready')", endpoint], { stdout: "pipe" });
      const reader = crashed.stdout.getReader();
      try {
        expect(new TextDecoder().decode((await reader.read()).value)).toBe("ready\n");
      } finally { crashed.kill("SIGKILL"); await crashed.exited; reader.releaseLock(); }
      expect(fs.lstatSync(endpoint).isSocket()).toBe(true);
      const state = path.join(runtime, "state.json");
      fs.writeFileSync(state, JSON.stringify({ version: 1, pid: process.pid, secret }), { mode: 0o600 });
      if (scenario === "reused-pid") fs.utimesSync(state, 1, 1);
      fs.writeFileSync(marker, "");
      const client = Bun.spawn([binary, "note.md"], {
        env: { ...process.env, SMD_CLI_RUNTIME: runtime, SMD_CLI_APP: launcher, SMD_CLI_STARTUP_MS: "750", SMD_TEST_LAUNCHES: marker },
        stderr: "pipe",
      });
      if (scenario === "busy-then-absent") {
        await Bun.sleep(150);
        expect(fs.readFileSync(marker, "utf8")).toBe("");
        fs.unlinkSync(endpoint);
      }
      expect(await client.exited).toBe(1);
      expect(await new Response(client.stderr).text()).toContain("startup timed out");
      launches.push(fs.readFileSync(marker, "utf8"));
    }
    expect(launches).toEqual(["launch\n", "launch\n"]);
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
}, 180_000);

test.skipIf(process.platform === "win32")("corrupt state.json recovers when socket is dead and Unix protocol errors send an error frame", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-corrupt-")), runtime = cliRuntime(root);
  try {
    fs.mkdirSync(runtime, { mode: 0o700 });
    fs.writeFileSync(path.join(runtime, "state.json"), "{truncated", { mode: 0o600 });
    const server = await startCliServer({ binary: "unused", profile: root, dispatch: async () => undefined });
    try {
      const { secret } = JSON.parse(fs.readFileSync(path.join(runtime, "state.json"), "utf8"));
      const socket = net.createConnection(cliSocketEndpoint(runtime));
      const reply = await new Promise<Record<string, unknown>>((resolve, reject) => {
        const reader = new FrameReader();
        socket.once("connect", () => socket.write(frame(Buffer.from(JSON.stringify({ version: 1, id: "bad-cmd", secret, command: "bogus" })))));
        socket.on("data", bytes => reader.push(Buffer.from(bytes), payload => resolve(JSON.parse(payload.toString()))));
        socket.once("error", reject);
        socket.once("close", () => reject(new Error("Closed without error frame")));
      });
      socket.destroy();
      expect(reply).toMatchObject({ version: 1, id: "bad-cmd", status: "error", message: "Unknown command." });
    } finally { server.close(); }
  } finally { fs.rmSync(runtime, { recursive: true, force: true }); fs.rmSync(root, { recursive: true, force: true }); }
});
