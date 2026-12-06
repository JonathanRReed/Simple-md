import { describe, expect, setDefaultTimeout, test } from "bun:test";
import { measureStartup } from "../bench";

setDefaultTimeout(60_000);
const trace = (script: string, expectedName = "expected.md", timeoutMs = 30_000) => measureStartup({
  executable: process.execPath, args: ["-e", script], expectedName, timeoutMs,
});

describe("startup measurement", () => {
  test("requires the matching usable document after page load", async () => {
    const ms = await trace(`
      console.error('trace page-loaded: 1ms');
      setTimeout(() => console.error('trace document-usable id=1 name=expected.md: 2ms'), 30);
    `);
    expect(ms).toBeGreaterThanOrEqual(30);
  });

  test("rejects page-load-only and different-document launches", async () => {
    await expect(trace("console.error('trace page-loaded: 1ms')")).rejects.toThrow("usable=false");
    await expect(trace("console.error('trace document-usable id=1 name=other.md: 2ms')")).rejects.toThrow("usable=false");
  });

  test("rejects driver assertions even if a legacy driver exits successfully", async () => {
    await expect(trace(`
      console.error('trace document-usable id=1 name=expected.md: 2ms');
      console.error('driver eval failed: bad document');
    `)).rejects.toThrow("Startup failed");
  });

  test("rejects nonzero exits after a usable mark", async () => {
    await expect(trace(`
      console.error('trace document-usable id=1 name=expected.md: 2ms');
      process.exitCode = 1;
    `)).rejects.toThrow("exit=1");
  });

  test("rejects a missing completion before the deadline", async () => {
    await expect(trace("setInterval(() => {}, 1000)", "expected.md", 50)).rejects.toThrow("timeout=true");
  });
});

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { measureDriverRun } from "../bench";
import { coldStages, footprintByProcess, idleSummary, percentile, readableSample, residentTiming, settledMemory, settledWindow, gatedMemoryMB, summarizeGate, summarizeEventTiming } from "../scripts/perf-gate";
import { fixtureManifest, perfFixtures, sha256, writePerfFixtures } from "../scripts/perf-fixtures";

describe("performance gate receipts", () => {
  test("requires a stable final memory window and keeps high plateaus eligible", () => {
    const sample = (physicalBytes: number, pid = 1) => ({ processes: { measured: [{ pid, physicalBytes, rssBytes: physicalBytes }] } });
    expect(settledMemory([sample(400e6), ...Array.from({ length: 5 }, () => sample(180e6))])).toBe(true);
    expect(settledMemory(Array.from({ length: 5 }, () => sample(400e6)))).toBe(true);
    expect(settledMemory([sample(180e6), sample(180e6), sample(400e6), sample(320e6), sample(180e6)])).toBe(false);
    // A recent stable window qualifies, but its final spike still fails the ceiling.
    const finalSpike = gatedMemoryMB([...Array.from({ length: 5 }, () => sample(150e6)), sample(400e6)]);
    expect(finalSpike).toBe(400);
    expect(summarizeGate([finalSpike!], 200, 1).status).toBe("fail");
    expect(settledWindow([...Array.from({ length: 5 }, () => sample(150e6)), sample(400e6), ...Array.from({ length: 5 }, () => sample(170e6))])?.[0]).toEqual(sample(170e6));
    expect(settledMemory([sample(180e6), sample(180e6), sample(180e6), sample(180e6), sample(180e6, 2)])).toBe(false);
    expect(settledMemory(Array.from({ length: 4 }, () => sample(180e6)))).toBe(false);
  });
  test("rejects old stable memory, growth, and late process changes", () => {
    const sample = (mb: number, pid = 1) => ({ processes: { measured: [{ pid, physicalBytes: mb * 1e6, rssBytes: mb * 1e6 }] } });
    const early = Array.from({ length: 24 }, () => sample(150));
    expect(gatedMemoryMB([...early, ...[220, 240, 260, 280, 300, 320].map(mb => sample(mb))])).toBeNull();
    expect(gatedMemoryMB([...Array.from({ length: 29 }, () => sample(150)), sample(151, 2)])).toBeNull();
    expect(gatedMemoryMB([...Array.from({ length: 29 }, () => sample(150)), sample(400)])).toBe(400);
    expect(summarizeGate([gatedMemoryMB([...Array.from({ length: 29 }, () => sample(150)), sample(400)])!], 200, 1).status).toBe("fail");
    expect(gatedMemoryMB(Array.from({ length: 30 }, (_, i) => sample(150 + i * 0.4)))).toBeCloseTo(161.6);
  });
  test("uses nearest-rank percentiles and strict targets without mutating samples", () => {
    const samples = [9, 1, 5, 3, 7];
    expect(percentile(samples, 0.5)).toBe(5);
    expect(percentile(samples, 0.95)).toBe(9);
    expect(samples).toEqual([9, 1, 5, 3, 7]);
    expect(summarizeGate([150], 150, 1).status).toBe("fail");
    expect(summarizeGate([149], 150, 20).status).toBe("fail");
    expect(summarizeGate(Array(20).fill(149), 150, 20).status).toBe("pass");
    expect(summarizeGate([], 150, 20).status).toBe("fail");
    expect(() => percentile([NaN], 0.95)).toThrow();
  });
  test("requires a matching arrival and readable marker after the external start", () => {
    const events = [
      { elapsedMs: 1, data: { marker: "first-readable", path: "/old.md" } },
      { elapsedMs: 10, data: { marker: "file-open-arrival", path: "/new.md" } },
      { elapsedMs: 30, data: { marker: "first-readable", path: "/new.md" } },
    ];
    expect(readableSample(events, 5, "/new.md")).toBe(25);
    expect(residentTiming(events, 5, "/new.md")).toEqual({ ms: 25, externalMs: 25, deliveryMs: 5, afterArrivalMs: 20 });
    expect(residentTiming(events, 0, "/new.md")).toEqual({ ms: 30, externalMs: 30, deliveryMs: 10, afterArrivalMs: 20 });
    expect(() => residentTiming(events, 31, "/new.md")).toThrow();
    expect(() => readableSample(events, 5, "/old.md")).toThrow();
    expect(() => readableSample(events, 31, "/new.md")).toThrow();
  });
  test("cold-launch stages come from the app's markers and put renderer times on main's clock", () => {
    const epoch = 1_700_000_000_000;
    const marker = (name: string, at: number, extra: Record<string, unknown> = {}): { elapsedMs: number; data: Record<string, unknown> } => ({ elapsedMs: at + 40, data: { kind: "marker", marker: name, at, ...extra } });
    // Renderer markers reach main late. Their own wall-clock stamp says when they happened.
    const fromRenderer = (name: string, happenedAt: number, receivedAt: number) => marker(name, receivedAt, { path: "/note.md", rendererEpochMs: epoch + happenedAt, receiverEpochMs: epoch + receivedAt });
    const events = [
      marker("main-bundle-loaded", 90), marker("launch-prefetch", 91, { path: "/note.md" }), marker("worker-dispatch", 92, { requestId: 1 }),
      marker("app-ready", 140), marker("window-created", 215), marker("renderer-ready", 285),
      fromRenderer("renderer-receive", 291, 300), fromRenderer("renderer-mount", 293, 301), fromRenderer("first-readable", 309, 309), fromRenderer("fully-highlighted", 318, 320), fromRenderer("editor-preload", 330, 331),
      marker("worker-dispatch", 310, { requestId: 2 }),
    ];
    expect(coldStages(events)).toEqual({
      launchPrefetchMs: 91, firstWorkerDispatchMs: 92, appReadyMs: 140, windowCreatedMs: 215, rendererReadyMs: 285, rendererReceiveMs: 291, firstReadableMs: 309, fullyHighlightedMs: 318,
      rendererIdleWaitMs: 6, renderDispatchedBeforeWindow: true, editorPreloadAfterReadableMs: 21,
    });
    // A launch that started its render after the window, as every launch did before, says so.
    const late = events.filter(event => event.data.marker !== "launch-prefetch" && event.data.requestId !== 1);
    expect(coldStages(late)).toMatchObject({ launchPrefetchMs: null, firstWorkerDispatchMs: 310, renderDispatchedBeforeWindow: false });
    expect(coldStages(events.filter(event => event.data.marker !== "first-readable"))).toBeNull();
  });
  test("memory diagnostics take the median footprint of each process type and change no gate", () => {
    const observation = (browser: number, gpu: number, tab: number) => ({
      physicalBytes: (browser + gpu + tab) * 1_000_000,
      processes: { metrics: [{ pid: 1, type: "Browser" }, { pid: 2, type: "GPU" }, { pid: 3, type: "Tab" }, { pid: 4, type: "Tab" }], measured: [{ pid: 1, physicalBytes: browser * 1_000_000, rssBytes: 0 }, { pid: 2, physicalBytes: gpu * 1_000_000, rssBytes: 0 }, { pid: 3, physicalBytes: tab * 500_000, rssBytes: 0 }, { pid: 4, physicalBytes: tab * 500_000, rssBytes: 0 }] },
    });
    expect(footprintByProcess([observation(60, 30, 50), observation(64, 30, 52), observation(62, 31, 51)])).toEqual({ observations: 3, totalMB: 144, processesMB: { Browser: 62, GPU: 30, Tab: 51 } });
    expect(footprintByProcess([])).toBeNull();
  });
  test("idle diagnostics report wakeups and CPU between the two observations", () => {
    const idle = (name: string, at: number, browser: [number, number], tab: [number, number]) => ({ elapsedMs: at, data: { kind: "idle", name, at, processes: [
      { pid: 1, type: "Browser", cpu: { cumulativeCPUUsage: browser[0], idleWakeupsPerSecond: browser[1] } }, { pid: 2, type: "Tab", cpu: { cumulativeCPUUsage: tab[0], idleWakeupsPerSecond: tab[1] } },
    ] } });
    const summary = idleSummary([idle("start", 1000, [2, 40], [1, 9]), idle("end", 31_000, [2.06, 2], [1.03, 0.5])])!;
    expect(summary.seconds).toBe(30);
    expect(summary.wakeupsPerSecond).toBe(2.5);
    expect(summary.cpuSeconds).toBeCloseTo(0.09, 10);
    expect(summary.percentOfOneCore).toBeCloseTo(0.3, 10);
    expect(summary.processes.map(process => [process.type, process.wakeupsPerSecond])).toEqual([["Browser", 2], ["Tab", 0.5]]);
    expect(idleSummary([idle("start", 0, [0, 0], [0, 0])])).toBeNull();
  });
  test("keeps censored events in the denominator without inventing zero durations", () => {
    const result = summarizeEventTiming({ counts: { keydown: 40, beforeinput: 40 }, events: [{ name: "keydown", duration: 24 }] });
    expect(result.keydown.total).toBe(40);
    expect(result.keydown.p95).toEqual({ lower: 0, upper: 16, upperExclusive: true });
    expect(result.keydown.p99).toEqual({ lower: 24, upper: 24, upperExclusive: false });
    expect(result.beforeinput.censoredBelow16).toBe(40);
    expect(result.beforeinput.p95).toEqual({ lower: 0, upper: 16, upperExclusive: true });
  });
  test("binds generated and committed fixture bytes to the manifest", () => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-perf-fixtures-"));
    try {
      const manifest = writePerfFixtures(root);
      expect(manifest).toEqual(fixtureManifest());
      for (const entry of manifest.fixtures) {
        const bytes = fs.readFileSync(path.join(root, entry.name));
        expect(bytes.length).toBe(entry.bytes);
        expect(sha256(bytes)).toBe(entry.sha256);
        if (!entry.generated) expect(fs.readFileSync(path.join(import.meta.dirname, "fixtures/perf", entry.name))).toEqual(bytes);
      }
      expect(perfFixtures()["typing-100k.md"]?.length).toBe(100000);
      expect(Buffer.byteLength(perfFixtures()["ceiling.md"]!)).toBe(20000000);
      expect(perfFixtures()["crlf.md"]?.replaceAll("\r\n", "")).not.toContain("\n");
    } finally { fs.rmSync(root, { recursive: true, force: true }); }
  });
  test("times acknowledgements outside the child and rejects errors after markers", async () => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-perf-protocol-"));
    const run = (script: string) => measureDriverRun({ executable: process.execPath, args: ["-e", script], cwd: root, env: process.env, logPath: path.join(root, "driver.log"), timeoutMs: 30_000 });
    try {
      const result = await run(`console.log('smd-perf {"kind":"barrier","name":"open"}'); process.stdin.once('data', data => { if (data.toString().trim() !== 'open') process.exit(1); setTimeout(() => { console.log('smd-perf {"kind":"marker","marker":"first-readable"}'); process.exit(0); }, 30); });`);
      expect(result.events[1]!.elapsedMs - result.barriers.open!).toBeGreaterThanOrEqual(25);
      await expect(run(`console.log('smd-perf {"kind":"marker","marker":"first-readable"}'); console.error('driver failed');`)).rejects.toThrow("Performance driver failed");
      await expect(run(`console.log('smd-perf not-json'); setInterval(() => {}, 1000);`)).rejects.toThrow();
    } finally { fs.rmSync(root, { recursive: true, force: true }); }
  }, 100_000);
});

import { calibratedTyping } from "../scripts/perf-typing";
import { runDriver } from "../src/main/driver";

test("calibrated typing keeps censoring bounds, requires evidence, and catches added frames", () => {
  const exact = (value: number) => ({ lower: value, upper: value, upperExclusive: false });
  const censored = { lower: 0, upper: 16, upperExclusive: true };
  expect(calibratedTyping(exact(32), exact(24), 1000 / 120, 40).status).toBe("pass");
  expect(calibratedTyping(exact(48), exact(24), 1000 / 120, 40).status).toBe("fail");
  expect(calibratedTyping(censored, censored, 1000 / 120, 40).excessP95Ms).toEqual({ lower: 0, upper: 16 });
  expect(calibratedTyping(exact(24), censored, 1000 / 120, 40).status).toBe("fail");
  expect(calibratedTyping(exact(24), null, 1000 / 120, 40).status).toBe("fail");
  expect(calibratedTyping(exact(24), exact(24), null, 40).status).toBe("fail");
  expect(calibratedTyping(exact(24), exact(24), NaN, 40).status).toBe("fail");
  expect(calibratedTyping(exact(24), exact(24), 0, 40).status).toBe("fail");
  expect(calibratedTyping(exact(24), exact(24), 1000 / 120, 39).status).toBe("fail");
  expect(() => summarizeEventTiming({ counts: { keydown: 0, beforeinput: 0 }, events: [{ name: "keydown", duration: 24 }] })).toThrow();
});

test("driver alternates actual renderer throttling and loads calibration pages in sequence", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "smd-perf-driver-"));
  try {
    const file = path.join(root, "drive.json");
    fs.writeFileSync(file, JSON.stringify([{ throttling: true }, { throttling: false }, { page: "/control.html" }]));
    const received: unknown[] = [];
    await runDriver({ webContents: {
      executeJavaScript: async () => undefined,
      capturePage: async () => { throw new Error("No screenshot expected"); },
      sendInputEvent: () => {},
      setBackgroundThrottling: value => { received.push(value); },
      loadFile: async file => { received.push(file); },
    } }, file, async () => {});
    expect(received).toEqual([true, false, "/control.html"]);
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
});
