import { perfMark } from "./perf.js";
import fs from "node:fs";
import net from "node:net";
import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import { createInterface } from "node:readline";
import { CLI_VERSION, STDIN_CAP, FOLLOW_CHUNK_CAP, FrameReader, frame, parseCliRequest, type CliRequest } from "./cli-protocol.js";
import { prepareCliRuntime } from "./cli-runtime.js";
import { FollowInput } from "./cli-follow.js";

perfMark("cli-module-loaded");

export type CliDispatch = (request: CliRequest, stdin: string, closed: () => void, signal: AbortSignal, follow?: FollowInput) => Promise<(() => void) | undefined>;
export async function startCliServer(options: { binary: string; profile?: string; dispatch: CliDispatch }, io = {
  platform: process.platform,
  runtime: prepareCliRuntime,
  broker: (binary: string, profile: string | undefined, directory: string): Pick<ChildProcessWithoutNullStreams, "stdin" | "stdout" | "stderr" | "kill" | "once"> => spawn(binary, ["--ipc-broker"], { env: profile ? { ...process.env, SMD_CLI_RUNTIME: directory } : process.env, windowsHide: true, stdio: ["pipe", "pipe", "pipe"] }),
}): Promise<{ close(): void; drain(): Promise<void> }> {
  perfMark("cli-runtime-start");
  const runtime = await io.runtime(options.binary, options.profile);
  perfMark("cli-runtime-ready");
  let stopTransport = () => {};
  try {
    const active = new Set<() => void>();
    const pendingClosed = new Set<Promise<void>>();
    let activeStreams = 0;
    const handle = (send: (value: object) => void, end: () => void) => {
      const controller = new AbortController(); let remove: (() => void) | undefined; let id = "invalid"; let closed = false;
      let follow: FollowInput | undefined;
      let eof = false;
      let delivered = () => {};
      const closedReply = new Promise<void>(resolve => { delivered = resolve; });
      const cleanup = () => {
        if (controller.signal.aborted) return;
        controller.abort(); remove?.(); active.delete(cleanup); pendingClosed.delete(closedReply); delivered();
        if (follow) { activeStreams--; follow.end(); }
      };
      active.add(cleanup);
      let accepted = false;
      const complete = () => {
        if (controller.signal.aborted) return;
        send({ version: CLI_VERSION, id, status: "closed" }); cleanup(); end();
      };
      const fail = (error: unknown) => {
        if (controller.signal.aborted) return;
        send({ version: CLI_VERSION, id, status: "error", message: error instanceof Error ? error.message : String(error) }); cleanup(); end();
      };
      return { cleanup, receive(chunk: string | null) {
        try {
          if (!follow || !accepted || eof || controller.signal.aborted) throw new Error("Unexpected follow frame.");
          if (chunk === null) { eof = true; follow.end(); }
          else {
            follow.receive(chunk);
            send({ version: CLI_VERSION, id, status: "received" });
          }
        } catch (error) { fail(error); }
      }, async request(request: CliRequest, stdin: string) {
        id = request.id;
        try {
          if (request.command === "follow") {
            if (activeStreams >= 4) throw new Error("Close a stdin stream before starting another.");
            activeStreams++;
            follow = new FollowInput(error => error === undefined ? complete() : fail(error));
          }
          remove = await options.dispatch(request, stdin, () => { if (controller.signal.aborted) return; closed = true; pendingClosed.add(closedReply); if (accepted) complete(); }, controller.signal, follow);
          if (controller.signal.aborted) { remove?.(); return; }
          send({ version: CLI_VERSION, id, status: "accepted" }); accepted = true;
          if (request.command !== "follow" && (request.command === "export" || !request.wait)) { cleanup(); end(); return; }
          if (closed) complete();
        } catch (error) { fail(error); }
      } };
    };
    if (io.platform === "win32") {
      const broker = io.broker(options.binary, options.profile, runtime.directory);
      stopTransport = () => { broker.kill(); };
      const clients = new Map<number, ReturnType<typeof handle>>();
      let drained = () => {};
      let brokerError = "";
      broker.stderr.on("data", chunk => { brokerError = (brokerError + String(chunk)).slice(-4096); });
      broker.stdin.on("error", error => console.error("simplemd: CLI broker input failed", error));
      const lines = createInterface({ input: broker.stdout });
      await new Promise<void>((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error("Private pipe did not start.")), 5000);
        broker.once("error", reject); broker.once("exit", () => { clearTimeout(timer); reject(new Error(`Private pipe stopped. ${brokerError.trim()}`)); for (const client of clients.values()) client.cleanup(); runtime.cleanup(); });
        lines.on("line", line => {
          try {
            const value: unknown = JSON.parse(line);
            if (!value || typeof value !== "object") throw new Error("Invalid broker message.");
            if ("drained" in value && value.drained === true) { drained(); return; }
            if ("ready" in value && value.ready === true) { clearTimeout(timer); resolve(); return; }
            if (!("connection" in value) || typeof value.connection !== "number") throw new Error("Missing pipe connection.");
            const connection = value.connection;
            if ("disconnected" in value) { clients.get(connection)?.cleanup(); clients.delete(connection); return; }
            if ("chunk" in value && (typeof value.chunk === "string" || value.chunk === null)) {
              clients.get(connection)?.receive(value.chunk); return;
            }
            if (!("request" in value) || !("stdin" in value) || typeof value.stdin !== "string") throw new Error("Invalid pipe request.");
            let request: CliRequest;
            try {
              request = parseCliRequest(value.request, runtime.secret, Buffer.byteLength(JSON.stringify(value.request)));
              if (request.command === "stdin" && Buffer.byteLength(value.stdin) !== request.length) throw new Error("Invalid stdin payload.");
            } catch (error) {
              const raw = value.request;
              const id = raw && typeof raw === "object" && "id" in raw && typeof raw.id === "string" && raw.id.length <= 128 ? raw.id : "invalid";
              broker.stdin.write(JSON.stringify({ connection, response: { version: CLI_VERSION, id, status: "error", message: error instanceof Error ? error.message : "Invalid request." } }) + "\n");
              return;
            }
            const client = handle(response => broker.stdin.write(JSON.stringify({ connection, response }) + "\n"), () => { clients.delete(connection); });
            clients.set(connection, client);
            void client.request(request, value.stdin);
          } catch { broker.kill(); }
        });
      });
      return {
        async drain() {
          await Promise.all(pendingClosed);
          await new Promise<void>((resolve, reject) => {
            const timer = setTimeout(() => reject(new Error("CLI replies could not finish. Try quitting again.")), 2000);
            drained = () => { clearTimeout(timer); resolve(); };
            broker.stdin.write(JSON.stringify({ drain: true }) + "\n", error => { if (error) { clearTimeout(timer); reject(error); } });
          });
        },
        close() { for (const cleanup of active) cleanup(); broker.kill(); runtime.cleanup(); },
      };
    }
    const sockets = new Set<net.Socket>();
    const unauthenticated = new Set<net.Socket>();
    const authenticated = new Set<net.Socket>();
    const server = net.createServer(socket => {
      if (unauthenticated.size >= 16) { socket.destroy(); return; }
      sockets.add(socket); unauthenticated.add(socket);
      const reader = new FrameReader();
      let pending: CliRequest | undefined; let started = false;
      let following = false;
      let requestId = "invalid";
      let closedByError = false;
      let closeTimer: ReturnType<typeof setTimeout> | undefined;
      const client = handle(value => {
        if (following && socket.writableLength > FOLLOW_CHUNK_CAP) socket.destroy();
        else socket.write(frame(Buffer.from(JSON.stringify(value))));
      }, () => socket.end());
      const dispatch = (request: CliRequest, text: string) => {
        started = true; following = request.command === "follow"; reader.cap = following ? FOLLOW_CHUNK_CAP : 0; clearTimeout(authenticationTimer);
        void client.request(request, text);
      };
      const authenticationTimer = setTimeout(() => socket.destroy(), 20_000);
      socket.on("data", chunk => {
        if (closedByError) return;
        let raw: unknown;
        try { reader.push(typeof chunk === "string" ? Buffer.from(chunk) : chunk, bytes => {
          if (following) {
            client.receive(bytes.length === 1 && bytes[0] === 0 ? null : new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes));
            return;
          }
          if (started) throw new Error("Only one request per connection is allowed.");
          if (pending) {
            if (pending.command !== "stdin" || bytes.length !== pending.length) throw new Error("Invalid stdin frame.");
            const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes);
            dispatch(pending, text); return;
          }
          raw = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
          const request = parseCliRequest(raw, runtime.secret, bytes.length);
          requestId = request.id;
          if (authenticated.size >= 256) {
            started = true; reader.cap = 0;
            socket.end(frame(Buffer.from(JSON.stringify({ version: CLI_VERSION, id: request.id, status: "error", message: "Too many authenticated CLI connections. Close a waiting session and retry." }))));
            return;
          }
          unauthenticated.delete(socket); authenticated.add(socket);
          if (request.command === "stdin" && request.length) { pending = request; reader.cap = Math.min(STDIN_CAP, request.length); }
          else dispatch(request, "");
        }); } catch (error) {
          closedByError = true;
          const message = error instanceof Error ? error.message : "Invalid request.";
          const unauthorized = !authenticated.has(socket) && (message === "Unauthorized request." || message === "Invalid protocol version or request ID.");
          if (unauthorized) { socket.destroy(); return; }
          const id = authenticated.has(socket) ? requestId
            : raw && typeof raw === "object" && "id" in raw && typeof raw.id === "string" && raw.id.length <= 128 ? raw.id : "invalid";
          started = true; reader.cap = 0;
          client.cleanup();
          socket.end(frame(Buffer.from(JSON.stringify({ version: CLI_VERSION, id, status: "error", message }))));
          closeTimer = setTimeout(() => socket.destroy(), 2000);
          closeTimer.unref?.();
        }
      });
      socket.on("error", () => {});
      socket.on("close", () => { clearTimeout(authenticationTimer); clearTimeout(closeTimer); sockets.delete(socket); unauthenticated.delete(socket); authenticated.delete(socket); client.cleanup(); });
    });
    stopTransport = () => { server.close(() => runtime.cleanup()); };
    await new Promise<void>((resolve, reject) => { server.once("error", reject); server.listen(runtime.endpoint, () => resolve()); });
    fs.chmodSync(runtime.endpoint, 0o600);
    perfMark("cli-listening");
    let closed = false;
    return {
      async drain() {
        await Promise.all(pendingClosed);
        server.close();
        await Promise.all([...sockets].map(socket => new Promise<void>((resolve, reject) => {
          if (socket.destroyed || socket.writableFinished) { resolve(); return; }
          const done = () => { clearTimeout(timer); socket.off("close", done); resolve(); };
          const timer = setTimeout(() => { socket.off("close", done); reject(new Error("CLI replies could not finish. Try quitting again.")); }, 2000);
          socket.once("close", done);
          socket.end(done);
        })));
      },
      close() { if (closed) return; closed = true; for (const cleanup of active) cleanup(); for (const socket of sockets) socket.destroy(); stopTransport(); runtime.cleanup(); },
    };
  } catch (error) { stopTransport(); runtime.cleanup(); throw error; }
}

export async function startOptionalCliServer(options: Parameters<typeof startCliServer>[0]): Promise<Awaited<ReturnType<typeof startCliServer>> | undefined> {
  try { return await startCliServer(options); }
  catch (error) { console.error("simplemd: CLI unavailable", error); return undefined; }
}
