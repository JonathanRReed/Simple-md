// External-change latency without a window: bundles the real session and file code and runs it under Node,
// because Electron's main process shares Node's watcher and fsync, and Bun's differ.
//   bun scripts/bench-watch.ts [--writes=200] [--bytes=20000] [--src=<another checkout's app/src>] [--electron] [--json=<file>]
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";

const app = path.resolve(import.meta.dir, "..");
const option = (name: string) => process.argv.find(arg => arg.startsWith(`--${name}=`))?.slice(name.length + 3);
const source = path.resolve(option("src") ?? path.join(app, "src"));
const directory = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-watch-bench-"));
try {
  const entry = path.join(directory, "entry.ts");
  fs.writeFileSync(entry, [
    `export { DocumentRegistry } from ${JSON.stringify(path.join(source, "main/document-registry.ts"))};`,
    `export { readDocument } from ${JSON.stringify(path.join(source, "main/files.ts"))};`,
  ].join("\n"));
  const built = await Bun.build({ entrypoints: [entry], outdir: directory, target: "node", format: "esm", naming: "session.mjs" });
  if (!built.success) throw new Error(built.logs.join("\n"));
  const harness = path.join(directory, "bench.mjs");
  fs.writeFileSync(harness, `
    import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
    import { DocumentRegistry, readDocument } from './session.mjs';
    const [writes, bytes, out] = [Number(process.argv[2]), Number(process.argv[3]), process.argv[4]];
    const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
    const quantile = (values, p) => { const sorted = [...values].sort((a, b) => a - b); return sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))] : NaN; };
    const round = value => Math.round(value * 10) / 10;
    const root = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), 'smd-watch-bench-'));
    const body = 'Lorem ipsum dolor sit amet. '.repeat(Math.ceil(bytes / 28));
    const result = { runtime: process.versions.electron ? 'electron ' + process.versions.electron : 'node ' + process.versions.node, writes, bytes, loadBefore: os.loadavg()[0], modes: {} };
    try {
      for (const mode of ['in-place', 'rename']) {
        const file = path.join(root, mode + '.md'); const first = '# 0\\n' + body; fs.writeFileSync(file, first);
        const registry = new DocumentRegistry(); const doc = registry.create(file, first, 'read');
        const written = new Set([first]); const latency = [];
        let started = 0, wanted = '', resolve, torn = 0, seen = [];
        doc.watch(change => {
          if (change.kind !== 'text') return;
          seen.push(change.text);
          // A text that no writer ever finished writing is a torn read.
          if (!written.has(change.text)) torn++;
          if (started && change.text === wanted) { latency.push(performance.now() - started); started = 0; }
          void doc.acceptDisk(change.text, true).then(() => { if (!started) resolve?.(); });
        });
        await sleep(500); seen = [];
        let missed = 0;
        for (let i = 1; i <= writes; i++) {
          const done = new Promise(r => { resolve = r; }); wanted = '# ' + mode + ' ' + i + '\\n' + body; written.add(wanted);
          if (mode === 'rename') { fs.writeFileSync(file + '.tmp', wanted); fs.renameSync(file + '.tmp', file); } else fs.writeFileSync(file, wanted);
          started = performance.now();
          await Promise.race([done, sleep(5000)]);
          if (started) { missed++; started = 0; }
          await sleep(140 + Math.random() * 60);
        }
        await sleep(400);
        registry.dispose();
        result.modes[mode] = {
          samples: latency.length, p50: round(quantile(latency, 0.5)), p95: round(quantile(latency, 0.95)), min: round(Math.min(...latency)), max: round(Math.max(...latency)),
          missed, events: seen.length, duplicateEvents: seen.length - new Set(seen).size, torn, finalTextSeen: seen.at(-1) === wanted,
        };
      }
      // A writer that keeps the file open while it writes, as a redirect or a streaming program does.
      result.stream = {};
      for (const follow of [false, true]) {
        const file = path.join(root, 'stream-' + follow + '.md'); fs.writeFileSync(file, 'start\\n');
        const registry = new DocumentRegistry(); const doc = registry.create(file, 'start\\n', 'read');
        const at = []; const zero = performance.now(); let bad = 0;
        doc.watch(change => {
          if (change.kind !== 'text') return;
          if (change.readOnlyReason || change.text.includes('\\uFFFD')) bad++;
          at.push(performance.now() - zero); void doc.acceptDisk(change.text, true);
        });
        doc.follow?.(follow);
        await sleep(400);
        const fd = fs.openSync(file, 'a'); const from = performance.now() - zero;
        for (let i = 0; i < 75; i++) { fs.writeSync(fd, 'caf\\u00e9 line ' + i + '\\n'); await sleep(40); }
        const to = performance.now() - zero; fs.closeSync(fd);
        await sleep(600);
        const during = at.filter(t => t > from && t < to);
        const gaps = during.slice(1).map((t, i) => t - during[i]);
        result.stream[follow ? 'followed' : 'hidden'] = {
          streamMs: Math.round(to - from), updatesDuring: during.length, medianGap: gaps.length ? round(quantile(gaps, 0.5)) : null,
          updatesAfter: at.filter(t => t >= to).length, tornOrUnreadable: bad, finalText: doc.diskText === fs.readFileSync(file, 'utf8'),
        };
        registry.dispose();
      }
      // Reading a large document, as an open does.
      result.read = {};
      for (const [label, size] of [['100 KB', 100e3], ['2 MB', 2e6], ['20 MB', 20e6]]) {
        const file = path.join(root, 'read-' + size + '.md'); fs.writeFileSync(file, '# Title\\n\\n' + 'The quick brown fox jumps over the lazy dog. '.repeat(Math.ceil(size / 45)));
        const times = [];
        for (let i = 0; i < (size > 5e6 ? 15 : 40); i++) { const t = performance.now(); await readDocument(file); times.push(performance.now() - t); }
        result.read[label] = { p50: round(quantile(times, 0.5)), p95: round(quantile(times, 0.95)) };
      }
    } finally { fs.rmSync(root, { recursive: true, force: true }); }
    result.loadAfter = os.loadavg()[0];
    if (out) fs.writeFileSync(out, JSON.stringify(result, null, 2));
    console.log(JSON.stringify(result, null, 2));
  `);
  const electron = process.argv.includes("--electron");
  const runtime = electron ? String((await import("electron")).default) : "node";
  const run = spawnSync(runtime, [harness, option("writes") ?? "200", option("bytes") ?? "20000", option("json") ? path.resolve(option("json")!) : ""], {
    stdio: "inherit", env: { ...process.env, ...(electron ? { ELECTRON_RUN_AS_NODE: "1" } : {}) },
  });
  if (run.error) throw run.error;
  process.exitCode = run.status ?? 1;
} finally { fs.rmSync(directory, { recursive: true, force: true }); }
