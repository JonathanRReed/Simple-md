import assert from "node:assert/strict";
import { once } from "node:events";
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { buildTestCli } from "../build/native.mjs";
import { CLI_VERSION, FrameReader, frame, parseCliRequest } from "../src/main/cli-protocol";

assert(process.platform !== "win32", "The mock acceptor uses a Unix socket.");
const runs = Number(process.argv[2] ?? 30);
assert(Number.isSafeInteger(runs) && runs >= 1 && runs <= 1000, "Use 1 to 1000 iterations.");
const binary = process.env.SMD_BENCH_CLI ?? buildTestCli();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-cli-bench-"));
const endpoint = path.join(dir, "ipc.sock");
const input = path.join(dir, "fixture.md");
const secret = "a".repeat(64);
fs.writeFileSync(input, "# CLI measurement\n");
fs.writeFileSync(path.join(dir, "state.json"), JSON.stringify({ version: CLI_VERSION, pid: process.pid, secret }), { mode: 0o600 });

let accepted = 0, requestReceived = 0, replySubmitted = 0;
const server = net.createServer(socket => {
  accepted = performance.now();
  const reader = new FrameReader();
  socket.on("data", bytes => reader.push(Buffer.from(bytes), payload => {
    requestReceived = performance.now();
    const request = parseCliRequest(JSON.parse(payload.toString()), secret, payload.byteLength);
    assert(request.command === "open" && request.path === input);
    socket.end(frame(Buffer.from(JSON.stringify({ version: CLI_VERSION, id: request.id, status: "accepted" }))));
    replySubmitted = performance.now();
  }));
});

function summary(samples: number[]) {
  const sorted = samples.toSorted((a, b) => a - b);
  const pick = (p: number) => Number(sorted[Math.ceil(p * sorted.length) - 1]!.toFixed(3));
  return { p50: pick(0.5), p95: pick(0.95) };
}

try {
  server.listen(endpoint);
  await once(server, "listening");
  const samples: {
    startToConnection: number;
    connectionToFrame: number;
    mockFrameToReply: number;
    replyToExit: number;
    startToReply: number;
    startToExit: number;
  }[] = [];
  for (let i = 0; i < runs + 3; i++) {
    accepted = requestReceived = replySubmitted = 0;
    const started = performance.now();
    const child = Bun.spawn([binary, input], { env: { ...process.env, SMD_CLI_RUNTIME: dir }, stdin: "ignore", stderr: "pipe" });
    const timer = setTimeout(() => child.kill("SIGKILL"), 10_000);
    const exit = await child.exited.finally(() => clearTimeout(timer));
    const ended = performance.now();
    assert.equal(exit, 0, await new Response(child.stderr).text());
    assert(started <= accepted && accepted <= requestReceived && requestReceived <= replySubmitted && replySubmitted <= ended);
    if (i >= 3) samples.push({
      startToConnection: accepted - started,
      connectionToFrame: requestReceived - accepted,
      mockFrameToReply: replySubmitted - requestReceived,
      replyToExit: ended - replySubmitted,
      startToReply: replySubmitted - started,
      startToExit: ended - started,
    });
  }
  const first = samples[0];
  assert(first, "No measurements recorded.");
  console.log(JSON.stringify({ runs, warmups: 3, platform: process.platform, binary, unit: "ms",
    stages: Object.fromEntries(Object.keys(first).map(stage => [stage, summary(samples.map(sample => sample[stage as keyof typeof sample]))])),
  }, null, 2));
} finally {
  server.close();
  fs.rmSync(dir, { recursive: true, force: true });
}
