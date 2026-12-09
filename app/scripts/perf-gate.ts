import { waitForGuiLoad } from "./host-load";
import { buildTestCli } from "../build/native.mjs";
import { calibratedTyping, typingInput, typingLetters, typingProbe, typingRecord, type InputMethod } from "./perf-typing";
import assert from "node:assert/strict";
import type { KeyboardInputEvent } from "electron";
import { spawn, execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { measureDriverRun, type DriverEvent } from "../bench";
import type { DriverStep } from "../src/main/driver";
import { cliRuntime } from "../src/main/cli-runtime";
import { perfFixtures, sha256, typingDenseFixture, writePerfFixtures } from "./perf-fixtures";
import { renderReceipt } from "./render-sample";
import { cpuDelta, cpuSampler, type CpuSnapshot, type CpuWork } from "./perf-cpu";

type State = "process-cold-fresh-profile" | "process-cold-reused-profile" | "resident-cli" | "resident-visible" | "resident-hidden" | "resident-closed" | "resident-new-file-miss" | "A-to-B-to-A";
const largeFixtures = ["huge.md", "ceiling.md", "huge-frontmatter.md", "ceiling-paragraph.md"];
export function percentile(values: number[], fraction: number): number | null {
  if (!values.length) return null;
  if (values.some((value) => !Number.isFinite(value) || value < 0)) throw new Error("Invalid performance sample");
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.max(0, Math.ceil(sorted.length * fraction) - 1)]!;
}
export function summarizeGate(values: number[], target: number, minimum: number, statistic: "p95" | "median" = "p95") {
  const median = percentile(values, 0.5), p95 = percentile(values, 0.95), p99 = percentile(values, 0.99);
  const measured = statistic === "median" ? median : p95;
  return { status: values.length >= minimum && measured !== null && measured < target ? "pass" : "fail", count: values.length, median, p95, p99, target, statistic, minimum };
}
type ProcessMemory = { pid: number; physicalBytes: number; rssBytes: number };
function stableWindow(window: { processes: { measured: ProcessMemory[] } }[]): boolean {
  const pids = window[0]!.processes.measured.map(process => process.pid);
  return pids.length > 0 && window.every(sample => sample.processes.measured.length === pids.length) && pids.every(pid => {
    const bytes = window.map(sample => sample.processes.measured.find(process => process.pid === pid)?.physicalBytes);
    return bytes.every((value): value is number => value !== undefined) && Math.max(...bytes) - Math.min(...bytes) <= 2_000_000;
  });
}
// Use the latest stable window ending within the final five observations and
// sharing the final process set. The gate also includes the final total.
export function settledWindow<T extends { processes: { measured: ProcessMemory[] } }>(samples: T[]): T[] | null {
  for (let end = samples.length; end >= Math.max(5, samples.length - 4); end--) {
    const window = samples.slice(end - 5, end);
    const finalPids = samples.at(-1)!.processes.measured.map(process => process.pid).sort((a, b) => a - b);
    const windowPids = window[0]!.processes.measured.map(process => process.pid).sort((a, b) => a - b);
    if (JSON.stringify(finalPids) === JSON.stringify(windowPids) && stableWindow(window)) return window;
  }
  return null;
}
export function settledMemory(samples: { processes: { measured: ProcessMemory[] } }[]) {
  return settledWindow(samples) !== null;
}
export function gatedMemoryMB(samples: { processes: { measured: ProcessMemory[] } }[]): number | null {
  const window = settledWindow(samples);
  if (!window) return null;
  const total = (sample: typeof samples[number]) => sample.processes.measured.reduce((sum, process) => sum + process.physicalBytes, 0) / 1_000_000;
  return Math.max(percentile(window.map(total), 0.5)!, total(samples.at(-1)!));
}
const MEMORY_OBSERVATIONS = 30;

export function memorySettlement(samples: { processes: { measured: ProcessMemory[] } }[], expected = MEMORY_OBSERVATIONS) {
  const final = samples.at(-1)?.processes.measured;
  const finalMB = final ? final.reduce((sum, process) => sum + process.physicalBytes, 0) / 1e6 : null;
  if (samples.length !== expected) return { physicalMB: null, finalMB, reason: `Received ${samples.length} of ${expected} complete process samples before the deadline.` };
  const physicalMB = gatedMemoryMB(samples);
  if (physicalMB !== null) return { physicalMB, finalMB, reason: null };
  const pids = (processes: ProcessMemory[]) => processes.map(process => process.pid).sort((a, b) => a - b).join(",");
  const finalPids = pids(final!);
  if (!samples.slice(-5).every(sample => pids(sample.processes.measured) === finalPids)) {
    return { physicalMB: null, finalMB, reason: "The process set changed during the final five observations." };
  }
  const ranges = final!.map(({ pid }) => {
    const bytes = samples.slice(-5).map(sample => sample.processes.measured.find(process => process.pid === pid)!.physicalBytes);
    return [pid, (Math.max(...bytes) - Math.min(...bytes)) / 1e6];
  });
  return { physicalMB: null, finalMB, reason: "No recent five-observation window with the final process set stayed within 2 MB per process.", finalFiveRangeMB: Object.fromEntries(ranges) };
}

export function coefficientOfVariation(values: number[]): number | null {
  if (values.length < 2) return null;
  const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
  if (!(mean > 0)) return null;
  return Math.sqrt(values.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (values.length - 1)) / mean;
}

type EventQuantile = { lower: number; upper: number; upperExclusive: boolean };
export function summarizeEventTiming(record: { counts: { keydown: number; beforeinput: number }; events: { name: string; duration: number }[] }) {
  function summarize(name: "keydown" | "beforeinput") {
    const durations = record.events.filter((event) => event.name === name).map((event) => event.duration).sort((a, b) => a - b);
    const total = record.counts[name];
    if (!Number.isSafeInteger(total) || total < 0 || durations.length > total || durations.some(value => !Number.isFinite(value) || value < 16)) throw new Error("Invalid Event Timing denominator or duration");
    const censored = total - durations.length;
    const quantile = (fraction: number): EventQuantile | null => {
      if (!total) return null;
      const rank = Math.ceil(total * fraction);
      const value = durations[rank - censored - 1];
      return value === undefined ? { lower: 0, upper: 16, upperExclusive: true } : { lower: value, upper: value, upperExclusive: false };
    };
    return { total, reported: durations.length, censoredBelow16: censored, p50: quantile(0.5), p95: quantile(0.95), p99: quantile(0.99), reason: "Trusted DOM event counts supply the denominator. Unreported durations are censored below 16 ms, with 8 ms quantization." };
  }
  return { keydown: summarize("keydown"), beforeinput: summarize("beforeinput") };
}
function parseTiming(record: unknown): ReturnType<typeof summarizeEventTiming> {
  if (typeof record !== "object" || record === null || !("events" in record) || !Array.isArray(record.events) || !("counts" in record) || typeof record.counts !== "object" || record.counts === null || !("keydown" in record.counts) || typeof record.counts.keydown !== "number" || !("beforeinput" in record.counts) || typeof record.counts.beforeinput !== "number" || !("supported" in record) || !Array.isArray(record.supported) || !record.supported.includes("event")) throw new Error("Missing trusted Event Timing evidence");
  const events = record.events.map((event: unknown) => {
    if (typeof event !== "object" || event === null || !("name" in event) || typeof event.name !== "string" || !("duration" in event) || typeof event.duration !== "number") throw new Error("Invalid Event Timing entry");
    return { name: event.name, duration: event.duration };
  });
  return summarizeEventTiming({ counts: { keydown: record.counts.keydown, beforeinput: record.counts.beforeinput }, events });
}
const appRoot = path.resolve(import.meta.dirname, "..");
const repo = path.dirname(appRoot);
const quote = JSON.stringify;
const mod = process.platform === "darwin" ? "meta" : "control";
const evaluate = (code: string): DriverStep => ({ eval: `(async () => { ${code} })()` });
const waitFor = `const waitFor = async (predicate) => { const deadline = performance.now() + 30000; while (!predicate()) { if (performance.now() > deadline) throw new Error('Timed out waiting for perf assertion'); await new Promise(r => setTimeout(r, 10)); } };`;
function command(executable: string, args: string[]): string | null {
  try { return execFileSync(executable, args, { cwd: repo, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim(); } catch { return null; }
}
function treeHash(directory: string) {
  if (!fs.existsSync(directory)) return null;
  const files = fs.readdirSync(directory, { recursive: true, encoding: "utf8" }).filter((name) => fs.statSync(path.join(directory, name)).isFile()).sort();
  const manifest = files.map((name) => ({ name, sha256: sha256(fs.readFileSync(path.join(directory, name))) }));
  return { sha256: sha256(JSON.stringify(manifest)), files: manifest };
}
function dirtyHash() {
  const patch = execFileSync("git", ["diff", "HEAD", "--binary"], { cwd: repo });
  const names = execFileSync("git", ["ls-files", "--others", "--exclude-standard", "-z"], { cwd: repo, encoding: "utf8" }).split("\0").filter(Boolean).sort();
  return sha256(Buffer.concat([patch, Buffer.from(JSON.stringify(names.map((name) => ({ name, sha256: sha256(fs.readFileSync(path.join(repo, name))) }))))]));
}
function recordValue(events: DriverEvent[], name: string): unknown {
  const matches = events.filter(({ data }) => data.kind === "record" && data.name === name);
  if (matches.length !== 1) throw new Error(`Missing or duplicate driver record: ${name}`);
  return matches[0]!.data.value;
}
export function readableSample(events: DriverEvent[], start: number, expectedPath: string): number {
  const arrival = events.find(({ elapsedMs, data }) => elapsedMs >= start && data.marker === "file-open-arrival" && data.path === expectedPath);
  const readable = events.find(({ elapsedMs, data }) => elapsedMs >= start && data.marker === "first-readable" && data.path === expectedPath);
  if (!arrival || !readable || readable.elapsedMs < arrival.elapsedMs) throw new Error(`Missing matching first-readable marker: ${expectedPath}`);
  return readable.elapsedMs - start;
}
export function residentTiming(events: DriverEvent[], start: number, file: string) {
  const externalMs = readableSample(events, start, file);
  const arrival = events.find(event => event.elapsedMs >= start && event.data.marker === "file-open-arrival" && event.data.path === file);
  if (!arrival) throw new Error(`Missing file-open arrival: ${file}`);
  const deliveryMs = arrival.elapsedMs - start;
  return { ms: externalMs, externalMs, deliveryMs, afterArrivalMs: externalMs - deliveryMs };
}
const markerAt = (events: DriverEvent[], marker: string): number | null => {
  const at = events.find(({ data }) => data.marker === marker)?.data.at;
  return typeof at === "number" ? at : null;
};
/**
 * Diagnostic only: where one cold launch spent its time, on the app's own clock. The renderer
 * waits between its ready call and the arrival of the document. No gate reads this.
 */
export function coldStages(events: DriverEvent[]) {
  const readable = events.find(({ data }) => data.marker === "first-readable" && typeof data.at === "number" && typeof data.rendererEpochMs === "number" && typeof data.receiverEpochMs === "number");
  if (!readable) return null;
  const file = readable.data.path;
  // Renderer markers carry the renderer's wall clock. The marker that main received last ties it to main's clock.
  const skew = Number(readable.data.receiverEpochMs) - Number(readable.data.at);
  const renderer = (marker: string): number | null => {
    const stamp = events.find(({ data }) => data.marker === marker && data.path === file)?.data.rendererEpochMs;
    return typeof stamp === "number" ? stamp - skew : null;
  };
  const ready = markerAt(events, "renderer-ready"), received = renderer("renderer-receive"), created = markerAt(events, "window-created"), dispatched = markerAt(events, "worker-dispatch");
  const firstReadable = renderer("first-readable"), preload = renderer("editor-preload");
  const duration = (start: string, end: string) => {
    const a = markerAt(events, start), b = markerAt(events, end);
    return a === null || b === null || a > b ? null : b - a;
  };
  return {
    launchPrefetchMs: markerAt(events, "launch-prefetch"), firstWorkerDispatchMs: dispatched, appReadyMs: markerAt(events, "app-ready"), windowCreatedMs: created,
    rendererReadyMs: ready, rendererReceiveMs: received, firstReadableMs: firstReadable, fullyHighlightedMs: renderer("fully-highlighted"),
    rendererIdleWaitMs: ready !== null && received !== null ? received - ready : null,
    renderDispatchedBeforeWindow: dispatched !== null && created !== null ? dispatched < created : null,
    editorPreloadAfterReadableMs: preload !== null && firstReadable !== null ? preload - firstReadable : null,
    synchronousPrefetchReadMs: duration("launch-read-start", "launch-read-end"),
    openReadMs: duration("read-start", "read-end"),
    diskRenderCacheReadMs: duration("read-and-hash-start", "read-and-hash-end"),
  };
}
/** Diagnostic only: the median physical footprint of each process type over the observations of one run, in decimal MB. */
export function footprintByProcess(samples: { processes: { metrics: unknown; measured: ProcessMemory[] }; physicalBytes: number }[]) {
  if (!samples.length) return null;
  const byType = new Map<string, number[]>();
  for (const sample of samples) {
    const types = new Map<number, string>();
    if (Array.isArray(sample.processes.metrics)) for (const metric of sample.processes.metrics as unknown[]) {
      if (typeof metric === "object" && metric !== null && "pid" in metric && typeof metric.pid === "number" && "type" in metric && typeof metric.type === "string") types.set(metric.pid, metric.type);
    }
    const sums = new Map<string, number>();
    for (const measured of sample.processes.measured) sums.set(types.get(measured.pid) ?? "unknown", (sums.get(types.get(measured.pid) ?? "unknown") ?? 0) + measured.physicalBytes);
    for (const [type, bytes] of sums) byType.set(type, [...(byType.get(type) ?? []), bytes / 1_000_000]);
  }
  return { observations: samples.length, totalMB: percentile(samples.map(sample => sample.physicalBytes / 1_000_000), 0.5), processesMB: Object.fromEntries([...byType].map(([type, values]) => [type, percentile(values, 0.5)])) };
}
/** Diagnostic only: wakeups per second and CPU of each process between the "start" and "end" idle observations of one run. */
export function idleSummary(events: DriverEvent[]) {
  const observation = (name: string) => events.find(({ data }) => data.kind === "idle" && data.name === name)?.data;
  const start = observation("start"), end = observation("end");
  if (!start || !end || typeof start.at !== "number" || typeof end.at !== "number" || !Array.isArray(start.processes) || !Array.isArray(end.processes)) return null;
  const seconds = (end.at - start.at) / 1000;
  const cpuOf = (list: unknown[], pid: unknown) => {
    const found = list.find(item => typeof item === "object" && item !== null && "pid" in item && item.pid === pid);
    return typeof found === "object" && found !== null && "cpu" in found && typeof found.cpu === "object" && found.cpu !== null ? found.cpu as { cumulativeCPUUsage?: number; idleWakeupsPerSecond?: number } : undefined;
  };
  const processes = (end.processes as unknown[]).flatMap(item => {
    if (typeof item !== "object" || item === null || !("pid" in item) || !("type" in item) || typeof item.type !== "string") return [];
    const before = cpuOf(start.processes as unknown[], item.pid), after = cpuOf(end.processes as unknown[], item.pid);
    // A process that started inside the interval has no earlier CPU total to subtract.
    const cpuSeconds = before?.cumulativeCPUUsage !== undefined && after?.cumulativeCPUUsage !== undefined ? after.cumulativeCPUUsage - before.cumulativeCPUUsage : null;
    return [{ type: item.type, wakeupsPerSecond: after?.idleWakeupsPerSecond ?? null, cpuSeconds, percentOfOneCore: cpuSeconds === null || seconds <= 0 ? null : 100 * cpuSeconds / seconds }];
  });
  const total = (pick: (process: typeof processes[number]) => number | null) => processes.some(process => pick(process) === null) ? null : processes.reduce((sum, process) => sum + pick(process)!, 0);
  return { seconds, processes, wakeupsPerSecond: total(process => process.wakeupsPerSecond), cpuSeconds: total(process => process.cpuSeconds), percentOfOneCore: total(process => process.percentOfOneCore) };
}
export function assertDocument(file: string, text: string): DriverStep {
  const heading = /^# (.+)$/m.exec(text.replace(/^\uFEFF/, ""))?.[1];
  const marker = heading ?? text.split(/\r\n|[\r\n]/, 1)[0];
  return evaluate(`${waitFor}
    const file = ${quote(file)};
    await waitFor(() => document.documentElement.dataset.firstReadable === file && document.documentElement.dataset.documentPainted === file && (document.documentElement.dataset.renderComplete === undefined || document.documentElement.dataset.renderComplete === file));
    if (document.documentElement.dataset.documentPath !== file) throw new Error('Wrong perf file');
    const pane = document.querySelector('.document-pane[data-active="true"]');
    const doc = pane?.querySelector('[data-element="doc"]');
    if (doc?.querySelector(${quote(heading ? "h1" : "p")})?.textContent !== ${quote(marker)}) throw new Error('Failed perf opening block render');
    // First-readable has already been recorded. Exercise lazy diagrams through
    // real scrolling, keeping diagram correctness outside the timed region.
    const scroller = pane.querySelector('[data-element="read-scroll"]');
    const top = scroller.scrollTop;
    const diagramCount = doc.querySelectorAll('pre.mermaid, .diagram').length;
    try {
      for (const node of doc.querySelectorAll('pre.mermaid')) {
        node.scrollIntoView({ block: 'center' });
        await waitFor(() => !node.isConnected);
      }
    } finally { scroller.scrollTop = top; }
    if ([...doc.querySelectorAll('.diagram-error')].some(el => !el.hidden)) throw new Error('Failed perf diagram render');
    if (doc.querySelectorAll('.diagram-canvas svg').length !== diagramCount) throw new Error('Missing perf diagram SVG');
    if (${quote(file.endsWith("math.md"))} && !doc.querySelector('.katex')) throw new Error('Failed perf math render');
    if (${quote(file.endsWith("fences.md") || file.endsWith("small.md"))} && !doc.querySelector('.shiki')) throw new Error('Failed perf highlight render');
  `);
}
function keys(keyCode: string, modifiers: KeyboardInputEvent["modifiers"] = []): DriverStep[] {
  return [{ input: { type: "keyDown", keyCode, modifiers } }, { input: { type: "keyUp", keyCode, modifiers } }];
}

export async function perfGate(): Promise<void> {
  const testCli = buildTestCli();
  const smoke = process.argv.includes("--smoke");
  const coldLaunchPrefetch = !process.argv.includes("--without-launch-prefetch") && process.env.SMD_LAUNCH_PREFETCH !== "0";
  const cpuBaselinePath = process.argv.find(arg => arg.startsWith("--cpu-baseline="))?.slice("--cpu-baseline=".length);
  if (cpuBaselinePath !== undefined && (smoke || !cpuBaselinePath)) throw new Error("A CPU baseline requires a full sample count and a receipt path.");
  const count = Number(process.argv.find(arg => arg.startsWith("--samples="))?.split("=")[1] ?? (smoke ? 2 : 20));
  if (!Number.isSafeInteger(count) || count < 2) throw new Error("At least two samples are required");
  const only = process.argv.find(arg => arg.startsWith("--only="))?.split("=")[1];
  const includes = (name: string) => !only || only.split(",").includes(name);
  if (only && only.split(",").some(name => !["cold", "resident-cli", "resident-visible", "resident-hidden", "resident-closed", "resident-new-file-miss", "A-to-B-to-A", "memory", "typing", "tab-switch-100k", "highlight-memory", "idle", "split-scroll"].includes(name))) throw new Error("Unknown performance subset");
  const typingCases = process.argv.find(arg => arg.startsWith("--typing-cases="))?.slice("--typing-cases=".length).split(",");
  if (typingCases?.some(value => !/^(live|source|split)\/(top|middle|end)\/(native|cdp)$/.test(value))) throw new Error("Unknown typing case");
  const typingPaneCounts = process.argv.includes("--two-panes") ? [2] : [1, 2];
  const electronSwitch = process.argv.find(arg => arg.startsWith("--electron-switch="))?.split("=")[1];
  if (electronSwitch && !["disable-backgrounding-occluded-windows", "disable-renderer-backgrounding", "disable-background-timer-throttling"].includes(electronSwitch)) throw new Error("Unknown Electron performance switch");
  const hiddenDwellMs = Number(process.argv.find(arg => arg.startsWith("--hidden-dwell-ms="))?.split("=")[1] ?? 1000);
  if (!Number.isSafeInteger(hiddenDwellMs) || hiddenDwellMs < 0 || hiddenDwellMs > 60_000) throw new Error("Invalid hidden dwell");
  const hiddenDwell = (sample: number) => process.argv.includes("--compare-hidden-dwell") && sample % 2 === 0 ? 30 : hiddenDwellMs;
  const fixtureFilter = process.argv.find(arg => arg.startsWith("--fixtures="))?.split("=")[1]?.split(",");
  fs.mkdirSync(path.join(repo, ".audit"), { recursive: true });
  const root = fs.mkdtempSync(path.join(repo, ".audit/perf-"));
  const fixtureDirectory = path.join(root, "fixtures");
  const manifest = writePerfFixtures(fixtureDirectory);
  const fixtureText = perfFixtures();
  const normalFixtures = smoke ? ["small.md", "unicode.md"] : Object.keys(fixtureText).filter(name => name !== "typing-100k.md" && !largeFixtures.includes(name));
  const firstScreenFixtures = smoke ? normalFixtures : [...normalFixtures, ...largeFixtures];
  if (fixtureFilter?.some(name => !Object.hasOwn(fixtureText, name))) throw new Error("Unknown performance fixture");
  const executable = path.join(appRoot, "node_modules/electron/dist", fs.readFileSync(path.join(appRoot, "node_modules/electron/path.txt"), "utf8").trim());
  const sourceDirtyHash = dirtyHash();
  const samples: { state: State; fixture: string; sample: number; ms: number; externalMs: number; deliveryMs: number; afterArrivalMs: number | null; cpu: CpuWork; cache: object; loadAverage: number[]; run: string }[] = [];
  const memory: { run: string; at: number; processes: { metrics: unknown; measured: ProcessMemory[] }; physicalBytes: number; rssBytes: number; loadAverage: number[] }[] = [];
  const typing: { panes: number; method: InputMethod; controls: { kind: string; eventTiming: ReturnType<typeof summarizeEventTiming>; raw: unknown }[]; frameMs: number; displayFrameMs: number; mode: string; position: string; eventTiming: ReturnType<typeof summarizeEventTiming>; rawEventTiming: unknown; lowerBound: unknown; finalSha256: string; expectedSha256: string }[] = [];
  const tabSwitch: Record<"read" | "live", number[]> = { read: [], live: [] };
  let splitScroll: { samples: { ms: number; blockReads: number }[]; handlerP95Ms: number | null } | null = null;
  const runs: object[] = [];
  const failures: string[] = [];
  const failedSamples: { state: State; fixture: string; sample: number; run: string; error: string }[] = [];
  const runResults = new Map<string, Awaited<ReturnType<typeof measureDriverRun>>>();
  const loadAtBarrier = new Map<string, number[]>();
  const sampleCpu = cpuSampler();
  const cpuAtBarrier = new Map<string, CpuSnapshot>();
  const cpuAtReadable = new WeakMap<DriverEvent, CpuSnapshot>();
  const memoryErrors: { run: string; observation: unknown; reason: string }[] = [];
  const receipt = {
    schemaVersion: 3, subset: only ?? null, typingCases: typingCases ?? null, typingPaneCounts, sampleCount: count, hiddenDwellMs, coldLaunchPrefetch, createdAt: new Date().toISOString(), command: process.argv, reducedSmoke: smoke,
    revision: command("git", ["rev-parse", "HEAD"]), branch: command("git", ["branch", "--show-current"]), dirtyPatchHash: sourceDirtyHash,
    memoryHelper: { sha256: null as string | null, sourceSha256: sha256(fs.readFileSync(path.join(appRoot, "native/src/bin/perf-memory.rs"))) },
    lockfileHash: sha256(fs.readFileSync(path.join(appRoot, "bun.lock"))), dist: treeHash(path.join(appRoot, "dist")),
    asar: { sha256: null, reason: "Development Electron app with production Bun bundles; no ASAR is launched." },
    versions: { bun: Bun.version, harnessNode: process.versions.node, electron: null as unknown, appNode: null as unknown },
    host: { platform: process.platform, arch: process.arch, model: command("sysctl", ["-n", "hw.model"]) ?? os.cpus()[0]?.model, osRelease: os.release(), macOSBuild: command("sw_vers", ["-buildVersion"]), powerSource: command("pmset", ["-g", "batt"]), thermalState: { pmset: command("pmset", ["-g", "therm"]), electron: null as unknown }, onBatteryPower: null as unknown, displayRefreshRate: null as unknown, displays: null as unknown, logicalCores: os.cpus().length, loadAverageStart: os.loadavg(), uptime: command("uptime", []) },
    fixtures: manifest, cachePolicy: {
      osFileCache: "Not purged. Process cold does not mean filesystem cold.",
      fresh: "New user-data and NODE_COMPILE_CACHE directories, worker inherits this compile-cache directory. No disk render cache, Shiki starts unloaded, no retained DOM.",
      reused: "Explicit seed process exits cleanly and flushes compile and disk render caches, then a new process uses those directories. Shiki and DOM start empty in each process.",
      residentClock: "The gate keeps parent acknowledgement to first-readable. deliveryMs and afterArrivalMs split command delivery from work after file-open-arrival; neither is subtracted from the gate.",
      resident: "Seeded small document; main/worker compile caches and Shiki TS loaded. Disk render cache reused. Hidden is confirmed with BrowserWindow.isVisible and held for hiddenDwellMs before the external barrier so preceding native window-ordering work can settle. Resident-closed issues close-tab until no pane remains, confirms the last window is hidden and dwells before reopening through the same renderer. Revisit explicitly opens A, then B, then A. DOM follows current implementation; replacements destroy old blocks.",
      cli: "The resident-cli state spawns the Rust CLI after the parent barrier and includes process startup, authentication, socket delivery and first-readable. It reopens the seeded reading tab through the real CLI. No second Electron process starts.",
      miss: "Unique fixture path for every sample. Not in recents or disk cache before the timed open. In-process Shiki/block caches remain warm and are not called cold.",
      memory: "One medium document in Live mode. Wait 5 seconds, then observe every second for 30 samples. Gate the latest stable five-sample window ending within the final five observations, with the final PID set, using max(window median, final total). All observations, including startup GPU allocations, remain in memory. No forced GC or low-value selection.",
    },
    limits: ["Parent stdout receipt timestamps include IPC and pipe scheduling. Double rAF marks a paint opportunity, not physical display scanout.", "First-readable does not await diagrams, fonts, deferred highlighting or streamed remainder blocks. Final assertions wait for the complete stream.", "Typing Event Timing has a 16 ms reporting floor and 8 ms quantization. Sub-threshold events are censored, never treated as zero. beforeinput support and trusted counts are recorded separately.", "Editor tokenization has no fully-highlighted completion signal. That marker applies to read and split previews only; CodeMirror background parsing is not timed.", "CDP IME is a composition-path exercise, not a physical keyboard or native input-method qualification.", "ASAR packaging and Windows runtime are not measured by a development macOS run."],
    runs, samples, failedSamples, typing, tabSwitch, memory, memoryErrors, failures, gates: {} as Record<string, unknown>, loadAverageEnd: [] as number[],
    // The render bench lines under Bun and under the app's Node. They are a record only: no gate reads them.
    render: null as object | null,
    // Cold-launch stages, memory with the highlighter loaded, and idle wakeups while hidden. A record only: no gate reads them.
    diagnostics: {} as Record<string, unknown>,
  };
  function profile(name: string, mode = "source") {
    const directory = path.join(root, name);
    fs.mkdirSync(directory, { recursive: true });
    fs.writeFileSync(path.join(directory, "settings.json"), JSON.stringify({ mode, autosave: false, launchAtLogin: false, spellcheck: false, recents: [] }));
    return directory;
  }
  const targetDirectory = path.join(root, "native");
  const helper = path.join(targetDirectory, "release", `perf-memory${process.platform === "win32" ? ".exe" : ""}`);
  async function launch(name: string, file: string, userData: string, steps: DriverStep[], intent = "read") {
    await waitForGuiLoad();
    const directory = path.join(root, name);
    fs.mkdirSync(directory, { recursive: true });
    const drive = path.join(directory, "drive.json");
    fs.writeFileSync(drive, JSON.stringify(steps));
    const env: NodeJS.ProcessEnv = { ...process.env, SMD_PERF: "1", SMD_TRACE: "1", SMD_DRIVE: drive, SMD_USER_DATA: userData, SMD_INTENT: intent, NODE_COMPILE_CACHE: path.join(userData, "compile-cache") };
    if (name.startsWith("process-cold-")) env.SMD_LAUNCH_PREFETCH = coldLaunchPrefetch ? "1" : "0";
    if (process.argv.includes("--trace-edit-ipc") && name.startsWith("typing-")) env.SMD_PERF_EDIT_IPC = "1";
    delete env.ELECTRON_RUN_AS_NODE;
    delete env.NODE_DISABLE_COMPILE_CACHE;

    const startedLoad = os.loadavg();
    const partialEvents: DriverEvent[] = [];
    const measureCpu = /^(?:process-cold-|resident-|A-to-B-to-A-)/.test(name);
    let appPid: number | undefined;
    const snapshot = (): CpuSnapshot => appPid === undefined ? { reason: "No application PID in the startup marker." } : sampleCpu(appPid);
    let result: Awaited<ReturnType<typeof measureDriverRun>>;
    try { result = await measureDriverRun({ executable, args: [...(electronSwitch ? [`--${electronSwitch}`] : []), appRoot, file], cwd: appRoot, env, logPath: path.join(directory, "electron.log"), timeoutMs: /^(?:settled-memory|five-tab-memory)$/.test(name) ? 120_000 : 600_000,
      async onBarrier(name) {
        if (measureCpu) cpuAtBarrier.set(name, snapshot());
        if (!name.startsWith("resident-cli-")) return;
        const match = /^resident-cli-(\d+)-(.+)$/.exec(name);
        if (!match) throw new Error("Invalid CLI performance barrier");
        const measuredFile = path.join(fixtureDirectory, match[2]!);
        const child = spawn(testCli, [measuredFile], { env: { ...env, SMD_CLI_RUNTIME: cliRuntime(userData) }, stdio: ["ignore", "ignore", "pipe"] });
        let error = ""; child.stderr.on("data", data => { error += String(data); });
        await new Promise<void>((resolve, reject) => { child.once("error", reject); child.once("close", code => code === 0 ? resolve() : reject(new Error(`CLI performance open failed: ${error}`))); });
      },
      onEvent(event) {
        partialEvents.push(event);
        if (event.data.marker === "main-import-start" && typeof event.data.pid === "number") appPid = event.data.pid;
        if (measureCpu && event.data.marker === "first-readable") cpuAtReadable.set(event, snapshot());
        if (event.data.kind === "barrier" && typeof event.data.name === "string") loadAtBarrier.set(event.data.name, os.loadavg());
        if (event.data.kind === "record" && event.data.name === "environment") {
          const value = event.data.value;
          if (typeof value !== "object" || value === null || !("displays" in value) || !Array.isArray(value.displays) || !("versions" in value) || typeof value.versions !== "object" || value.versions === null || !("electron" in value.versions) || !("node" in value.versions)) throw new Error("Invalid runtime diagnostics");
          if (!process.argv.includes("--compare-throttling")) assert.equal("backgroundThrottling" in value && value.backgroundThrottling, false, "Tray window must disable renderer throttling");
          receipt.host.displays = value.displays;
          receipt.host.displayRefreshRate = value.displays.map(display => ({ id: display.id, hz: display.displayFrequency }));
          receipt.versions.electron = value.versions.electron; receipt.versions.appNode = value.versions.node;
        }
        if (event.data.kind !== "memory") return;
        const processes = event.data.processes;
        if (!Array.isArray(processes) || !processes.length) throw new Error("Missing app.getAppMetrics processes");
        const pids = processes.map((value: unknown) => {
          if (typeof value !== "object" || value === null || !("pid" in value) || typeof value.pid !== "number" || !Number.isSafeInteger(value.pid) || value.pid <= 0) throw new Error("Invalid app metric PID");
          return String(value.pid);
        });
        if (new Set(pids).size !== pids.length) throw new Error("Duplicate app metric PID");
        try {
          const measured: unknown = JSON.parse(execFileSync(helper, pids, { encoding: "utf8", timeout: 2_000 }));
          if (!Array.isArray(measured) || measured.length !== pids.length) throw new Error("Incomplete process memory sample");
          let physicalBytes = 0, rssBytes = 0;
          const measuredProcesses: ProcessMemory[] = [];
          for (const value of measured) {
            if (typeof value !== "object" || value === null || !("physicalBytes" in value) || typeof value.physicalBytes !== "number" || !("rssBytes" in value) || typeof value.rssBytes !== "number" || !("pid" in value) || typeof value.pid !== "number" || !pids.includes(String(value.pid))) throw new Error("Invalid memory helper result");
            physicalBytes += value.physicalBytes; rssBytes += value.rssBytes;
            measuredProcesses.push({ pid: value.pid, physicalBytes: value.physicalBytes, rssBytes: value.rssBytes });
          }
          memory.push({ run: name, at: event.elapsedMs, processes: { metrics: processes, measured: measuredProcesses }, physicalBytes, rssBytes, loadAverage: os.loadavg() });
        } catch (error) {
          memoryErrors.push({ run: name, observation: event.data.name, reason: String(error) });
        }
        const versions = event.data.versions;
        if (typeof versions === "object" && versions !== null && "electron" in versions && "node" in versions) { receipt.versions.electron = versions.electron; receipt.versions.appNode = versions.node; }
        receipt.host.thermalState.electron = event.data.thermalState;
        receipt.host.onBatteryPower = event.data.onBatteryPower;
        receipt.host.displays = event.data.displays;
        receipt.host.displayRefreshRate = Array.isArray(event.data.displays) ? event.data.displays.map((display: Record<string, unknown>) => ({ id: display.id, hz: display.displayFrequency })) : null;
      },
    });
    } catch (error) {
      const barriers: Record<string, number> = {};
      for (const event of partialEvents) if (event.data.kind === "barrier" && typeof event.data.name === "string") barriers[event.data.name] = event.elapsedMs;
      runResults.set(name, { events: partialEvents, barriers, elapsedMs: partialEvents.at(-1)?.elapsedMs ?? 0 });
      runs.push({ name, file, profile: userData, loadAverageStart: startedLoad, loadAverageEnd: os.loadavg(), events: partialEvents, error: String(error) });
      throw error;
    } finally {
      const runtime = cliRuntime(userData);
      for (const name of ["state.json", "ipc.sock"]) fs.rmSync(path.join(runtime, name), { force: true });
      // Never throw from finally: it would replace the run's own error.
      try { fs.rmdirSync(runtime); } catch (error) { if (!(error instanceof Error && "code" in error && error.code === "ENOENT")) console.warn(`perf-gate: could not remove ${runtime}`, error); }
    }
    runs.push({ name, file, profile: userData, compileCache: env.NODE_COMPILE_CACHE, loadAverageStart: startedLoad, loadAverageEnd: os.loadavg(), ...result });
    runResults.set(name, result);
    return result;
  }
  function addSample(state: State, fixture: string, sample: number, result: Awaited<ReturnType<typeof launch>>, run: string, file: string, barrier?: string) {
    const start = barrier ? result.barriers[barrier] : 0;
    if (start === undefined) throw new Error(`Missing barrier ${barrier}`);
    const timing = state.startsWith("process-cold") ? { ms: readableSample(result.events, start, file), externalMs: readableSample(result.events, start, file), deliveryMs: 0, afterArrivalMs: null } : residentTiming(result.events, start, file);
    const readable = result.events.find(event => event.elapsedMs >= start && event.data.marker === "first-readable" && event.data.path === file);
    const before = barrier ? cpuAtBarrier.get(barrier) ?? { reason: "No CPU snapshot at the open barrier." } : undefined;
    const cpu = cpuDelta(readable ? cpuAtReadable.get(readable) : undefined, before);
    samples.push({ state, fixture, sample, ...timing, cpu, run, loadAverage: barrier ? loadAtBarrier.get(barrier) ?? os.loadavg() : os.loadavg(), cache: { hiddenDwellMs: ["resident-hidden", "resident-closed"].includes(state) ? hiddenDwell(sample) : null, backgroundThrottling: ["resident-hidden", "resident-new-file-miss"].includes(state) && process.argv.includes("--compare-throttling") ? sample % 2 === 0 : "app default", profile: state.includes("fresh") ? "fresh" : "reused", compile: state.includes("fresh") ? "empty at spawn" : "seeded", diskRender: state === "resident-new-file-miss" ? "miss" : "see read-and-hash-end markers", shiki: state.startsWith("process-cold") ? "worker starts on demand; Shiki loads for deferred highlighting" : "resident, languages reused", retainedDOM: state === "resident-visible" || state === "resident-hidden" ? "same-file mount may reuse blocks" : "document replaced" } });
  }
  async function attempt(name: string, operation: () => Promise<void>) {
    console.log(`perf: ${name}`);
    try { await operation(); } catch (error) { failures.push(`${name}: ${error instanceof Error ? error.message : String(error)}`); console.error(failures.at(-1)); }
  }
  const highlightRuns: { name: string; file: string; text: string }[] = [];
  const closeAllTabs = evaluate(`while (document.querySelectorAll(".document-pane").length) { window.simplemd.command("close-tab"); await new Promise(r => setTimeout(r, 30)); }`);
  try {
    if (!receipt.dist) throw new Error("Build dist before running perf:gate");
    if (process.platform !== "darwin" && process.platform !== "win32") throw new Error("Absolute memory gate requires macOS or Windows");
    execFileSync(process.platform === "win32" ? "cargo" : "nice", [...(process.platform === "win32" ? [] : ["-n", "19", "cargo"]), "build", "--locked", "--release", "--manifest-path", path.join(appRoot, "native/Cargo.toml"), "--bin", "perf-memory", "--target-dir", targetDirectory], { stdio: "inherit" });
    receipt.memoryHelper.sha256 = sha256(fs.readFileSync(helper));
    const smallFile = path.join(fixtureDirectory, "small.md");
    const coldFiles = ["small.md", "medium.md"];
    const reused = profile("cold-reused");
    if (includes("cold")) await launch("seed-reused", smallFile, reused, [assertDocument(smallFile, fixtureText["small.md"]!), evaluate(`await window.simplemd.openPath(${quote(path.join(fixtureDirectory, "medium.md"))}, 'read');`), assertDocument(path.join(fixtureDirectory, "medium.md"), fixtureText["medium.md"]!), { wait: 500 }]);
    for (let i = 0; includes("cold") && i < count; i++) {
      for (const state of ["process-cold-fresh-profile", "process-cold-reused-profile"] as const) await attempt(`${state}-${i}`, async () => {
        const fixture = coldFiles[i % coldFiles.length]!;
        const file = path.join(fixtureDirectory, fixture);
        const name = `${state}-${i}`;
        // Capture after the compositor has had time to present the timed frame.
        const result = await launch(name, file, state === "process-cold-fresh-profile" ? profile(`fresh-${i}`) : reused, [assertDocument(file, fixtureText[fixture]!), { diagnostics: "environment" }, { wait: 200 }, { shot: path.join(root, `${name}.png`) }]);
        addSample(state, fixture, i, result, name, file);
      });
    }
    for (const state of ["resident-cli", "resident-visible", "resident-hidden", "resident-closed", "resident-new-file-miss", "A-to-B-to-A"] as const) {
      if (!includes(state)) continue;
      const names = state === "resident-new-file-miss" ? firstScreenFixtures : normalFixtures;
      for (const fixture of names.filter(name => !fixtureFilter || fixtureFilter.includes(name))) await attempt(`${state}/${fixture}`, async () => {
        const run = `${state}-${fixture}`;
        const scheduled: { file: string; sample: number; barrier: string }[] = [];
        const steps: DriverStep[] = [{ diagnostics: "environment" }, assertDocument(smallFile, fixtureText["small.md"]!)];
        const original = path.join(fixtureDirectory, fixture);
        if (state !== "resident-new-file-miss") steps.push(evaluate(`if (!(await window.simplemd.openPath(${quote(original)}, 'read'))) throw new Error('Warm seed failed');`), assertDocument(original, fixtureText[fixture]!));
        for (let sample = 0; sample < count; sample++) {
          let file = original;
          if (state === "resident-new-file-miss") { file = path.join(fixtureDirectory, `miss-${sample}-${fixture}`); fs.copyFileSync(original, file); }
          if (state === "A-to-B-to-A") {
            steps.push(evaluate(`if (!(await window.simplemd.openPath(${quote(file)}, 'read'))) throw new Error('A seed open failed');`), assertDocument(file, fixtureText[fixture]!), evaluate(`if (!(await window.simplemd.openPath(${quote(path.join(fixtureDirectory, "typing-100k.md"))}, 'read'))) throw new Error('B seed open failed');`));
          }
          const barrier = `${state}-${sample}-${fixture}`;
          if (["resident-hidden", "resident-new-file-miss"].includes(state) && process.argv.includes("--compare-throttling")) steps.push({ throttling: sample % 2 === 0 });
          if (state === "resident-closed") steps.push(closeAllTabs, { wait: hiddenDwell(sample) }, { visibility: false });
          if (state === "resident-hidden") steps.push(evaluate("window.simplemd.hide();"), { wait: hiddenDwell(sample) }, { visibility: false });
          if (state === "resident-cli") steps.push(evaluate("delete document.documentElement.dataset.firstReadable;"));
          const assertion = assertDocument(file, fixtureText[fixture]!);
          if (!("eval" in assertion)) throw new Error("Invalid document assertion step");
          steps.push({ barrier }, { record: { name: barrier, eval: `(async () => {
            try {
              ${state === 'resident-cli' ? '' : `if (!(await window.simplemd.openPath(${quote(file)}, 'read'))) throw new Error('Measured open failed');`}
              await ${assertion.eval};
              return true;
            } catch (error) { return String(error); }
          })()` } });
          if (sample === 0) steps.push({ shot: path.join(root, `${state}-${fixture}.png`) });
          scheduled.push({ file, sample, barrier });
        }
        try { await launch(run, smallFile, profile(`${run}-profile`), steps); }
        finally {
          const result = runResults.get(run);
          if (result) for (const entry of scheduled) {
            const outcome = result.events.find(({ data }) => data.kind === "record" && data.name === entry.barrier)?.data.value;
            if (outcome === true) addSample(state, fixture, entry.sample, result, run, entry.file, entry.barrier);
            else {
              const error = typeof outcome === "string" ? outcome : "Driver ended before this sample completed";
              failedSamples.push({ state, fixture, sample: entry.sample, run, error });
              failures.push(`${run}/${entry.sample}: ${error}`);
            }
          }
        }
      });
    }
    if (includes("memory")) await attempt("settled-memory", async () => {
      const file = path.join(fixtureDirectory, "medium.md");
      await launch("settled-memory", file, profile("memory-profile", "live"), [
        evaluate(`${waitFor} await waitFor(() => document.querySelector('.cm-content[contenteditable="true"]')); if (document.documentElement.dataset.documentPath !== ${quote(file)} || document.querySelector('.cm-content').cmTile.root.view.state.doc.toString() !== ${quote(fixtureText['medium.md'])}) throw new Error('Wrong settled memory document');`),
        { wait: 5000 }, ...Array.from({ length: MEMORY_OBSERVATIONS }, (_, i): DriverStep[] => [{ memory: `observation-${i}` }, { wait: 1000 }]).flat(),
      ], "edit");
    });
    if (includes("memory")) await attempt("five-tab-memory", async () => {
      const file = path.join(fixtureDirectory, "medium.md");
      const others = Array.from({ length: 4 }, (_, i) => {
        const target = path.join(fixtureDirectory, `memory-tab-${i}.md`);
        fs.writeFileSync(target, fixtureText["medium.md"]!);
        return target;
      });
      await launch("five-tab-memory", file, profile("five-tab-profile", "live"), [
        evaluate(`${waitFor}
          for (const target of ${quote(others)}) await window.simplemd.openPath(target, 'edit');
          await waitFor(() => document.querySelectorAll('[role="tab"]').length === 5 && document.querySelectorAll('.cm-editor').length === 1);
          if (document.querySelectorAll('.document-pane').length !== 1) throw new Error('Five-tab memory requires one visible pane');
        `),
        { wait: 5000 }, ...Array.from({ length: MEMORY_OBSERVATIONS }, (_, i): DriverStep[] => [{ memory: `observation-${i}` }, { wait: 1000 }]).flat(),
      ], "edit");
    });
    // The memory gate opens a document with no code in Live mode, so it never loads the highlighter. These runs record what it costs.
    if (includes("highlight-memory")) {
      const languages = ["js", "ts", "python", "bash", "json", "rust", "go", "html", "css", "yaml"];
      const text = "# Perf languages\n\n" + languages.map(language => `\`\`\`${language}\nconst answer = 42;\nfunction add(a, b) { return a + b; }\n// A comment and a "string".\n\`\`\`\n\n`).join("");
      const file = path.join(fixtureDirectory, "highlight-ten-languages.md");
      fs.writeFileSync(file, text);
      highlightRuns.push(
        { name: "highlight-memory-plain", file: path.join(fixtureDirectory, "medium.md"), text: fixtureText["medium.md"]! },
        { name: "highlight-memory-fences", file: path.join(fixtureDirectory, "fences.md"), text: fixtureText["fences.md"]! },
        { name: "highlight-memory-ten-languages", file, text },
      );
      for (const run of highlightRuns) await attempt(run.name, async () => {
        await launch(run.name, run.file, profile(`${run.name}-profile`), [
          assertDocument(run.file, run.text),
          evaluate(`if (${quote(run.name !== "highlight-memory-plain")} && !document.querySelector('.document-pane[data-active="true"] [data-element="doc"] .shiki')) throw new Error('The highlighter did not run');`),
          { wait: 5000 }, ...Array.from({ length: 5 }, (_, i): DriverStep[] => [{ memory: `observation-${i}` }, { wait: 1000 }]).flat(),
        ]);
      });
    }
    // A resident app should be close to idle while hidden. This records how often its processes wake over 30 seconds.
    if (includes("resident-closed")) await attempt("resident-closed-memory", async () => {
      const file = path.join(fixtureDirectory, "medium.md");
      await launch("resident-closed-memory", file, profile("resident-closed-memory"), [
        assertDocument(file, fixtureText["medium.md"]!), closeAllTabs, { visibility: false }, { wait: 5000 },
        ...Array.from({ length: 5 }, (_, i): DriverStep[] => [{ memory: `observation-${i}` }, { wait: 1000 }]).flat(),
      ]);
    });
    if (includes("idle")) await attempt("idle-hidden", async () => {
      const file = path.join(fixtureDirectory, "medium.md");
      await launch("idle-hidden", file, profile("idle-profile"), [
        assertDocument(file, fixtureText["medium.md"]!), evaluate("window.simplemd.hide();"), { visibility: false }, { wait: 5000 },
        { idle: "start" }, { wait: 30_000 }, { idle: "end" },
      ]);
    });
    if (only?.split(",").includes("split-scroll")) await attempt("split-scroll", async () => {
      const file = path.join(fixtureDirectory, "split-scroll.md");
      fs.writeFileSync(file, typingDenseFixture());
      const result = await launch("split-scroll", file, profile("split-scroll", "split"), [evaluate(`${waitFor}
        const selector = '[data-element="preview"]';
        await waitFor(() => (document.querySelector(selector)?.children.length ?? 0) >= 1000);
        const article = document.querySelector(selector);
        const scroller = article.closest('.scroller');
        if (!scroller) throw new Error('Split preview scroller is missing');
        const geometry = HTMLElement.prototype.getBoundingClientRect;
        let blockReads = 0;
        window.splitScroll = [];
        HTMLElement.prototype.getBoundingClientRect = function() {
          if (this.parentElement === article && this.classList.contains('block')) blockReads++;
          return geometry.call(this);
        };
        try {
          for (let i = 0; i < ${count}; i++) {
            scroller.dispatchEvent(new WheelEvent('wheel'));
            const fraction = i % 2 ? 0.8 : 0.9;
            scroller.scrollTop = (scroller.scrollHeight - scroller.clientHeight) * fraction;
            blockReads = 0;
            const started = performance.now();
            scroller.dispatchEvent(new Event('scroll'));
            window.splitScroll.push({ ms: performance.now() - started, blockReads });
            await new Promise(r => requestAnimationFrame(r));
          }
        } finally { HTMLElement.prototype.getBoundingClientRect = geometry; }
      `), { record: { name: "split-scroll", eval: "window.splitScroll" } }], "edit");
      const observed = recordValue(result.events, "split-scroll");
      if (!Array.isArray(observed) || observed.length !== count || observed.some(sample =>
        !Number.isFinite(sample?.ms) || !Number.isSafeInteger(sample?.blockReads) || sample.blockReads < 1)) throw new Error("Missing Split scroll measurements");
      splitScroll = { samples: observed, handlerP95Ms: percentile(observed.map(sample => sample.ms), 0.95) };
    });
    if (includes("tab-switch-100k")) for (const mode of ["read", "live"] as const) await attempt(`tab-switch-100k-${mode}`, async () => {
      const text = fixtureText["typing-100k.md"]!;
      const a = path.join(fixtureDirectory, `tab-${mode}-a.md`), b = path.join(fixtureDirectory, `tab-${mode}-b.md`);
      fs.writeFileSync(a, text); fs.writeFileSync(b, text.replace('typing', 'tab-B!'));
      const steps: DriverStep[] = [{ diagnostics: "environment" }, ...(mode === "read" ? [assertDocument(a, text)] : []), evaluate(`${waitFor}
        window.tabA = Number(document.documentElement.dataset.documentId);
        if (${quote(mode)} === 'read') {
          window.readAnchor = () => {
            const scroller = document.querySelector('[data-element="read-scroll"]');
            const top = scroller.getBoundingClientRect().top;
            const block = [...document.querySelectorAll('[data-element="doc"] > .block')].find(node => node.getBoundingClientRect().bottom > top);
            return block && { line: block.dataset.sourceStart, px: block.getBoundingClientRect().top - top };
          };
          window.seedReadAnchor = async (index) => {
            const scroller = document.querySelector('[data-element="read-scroll"]');
            const block = document.querySelectorAll('[data-element="doc"] > .block')[index];
            scroller.scrollTop += block.getBoundingClientRect().top - scroller.getBoundingClientRect().top + 12;
            await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
            return window.readAnchor();
          };
          window.anchorA = await window.seedReadAnchor(9);
        }
        await window.simplemd.openPath(${quote(b)}, ${quote(mode === 'read' ? 'read' : 'edit')});
        await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)});
        window.tabB = Number(document.documentElement.dataset.documentId);
      `)];
      if (mode === "read") steps.push(assertDocument(b, text.replace('typing', 'tab-B!')),
        evaluate("window.anchorB = await window.seedReadAnchor(15); if (!window.anchorA || !window.anchorB || window.anchorA.line === window.anchorB.line) throw new Error('Read anchors did not reach distinct passages');"));
      for (let i = 0; i < count; i++) {
        const file = i % 2 === 0 ? a : b;
        steps.push({ barrier: `tab-switch-${i}` }, evaluate(`${waitFor}
          await window.simplemd.activateTab(${i % 2 === 0 ? 'window.tabA' : 'window.tabB'});
          await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)});
          if (${quote(mode)} === 'live') {
            if (document.querySelectorAll('.cm-editor').length !== 1 || document.querySelector('.cm-content').cmTile.root.view.state.doc.toString() !== ${quote(file === a ? text : text.replace('typing', 'tab-B!'))}) throw new Error('Live tab mount mismatch');
          } else {
            if (document.querySelector('.document-pane').dataset.view !== 'read' || document.querySelectorAll('.cm-editor').length || document.querySelector('#doc h1')?.textContent !== ${quote(file === a ? 'Perf typing' : 'Perf tab-B!')}) throw new Error('Read tab mount mismatch');
            const expected = ${file === a ? "window.anchorA" : "window.anchorB"}, actual = window.readAnchor();
            if (!actual || actual.line !== expected.line || Math.abs(actual.px - expected.px) > 2) throw new Error('Read tab lost its passage: ' + JSON.stringify({ expected, actual }));
          }
          if (document.documentElement.dataset.documentPath !== ${quote(file)}) throw new Error('Wrong tab');
        `));
      }
      const result = await launch(`tab-switch-100k-${mode}`, a, profile(`tab-switch-${mode}-profile`, "live"), steps, mode === "read" ? "read" : "edit");
      for (let i = 0; i < count; i++) {
        const start = result.barriers[`tab-switch-${i}`];
        if (start === undefined) throw new Error('Missing tab switch barrier');
        const file = i % 2 === 0 ? a : b;
        const readable = result.events.find(event => event.elapsedMs >= start && event.data.marker === 'first-readable' && event.data.path === file);
        if (!readable) throw new Error('Missing matching tab readable marker');
        tabSwitch[mode].push(readable.elapsedMs - start);
      }
      assert.equal(fs.readFileSync(a, 'utf8'), text);
    });
    fs.writeFileSync(path.join(fixtureDirectory, "typing-companion.md"), fixtureText["typing-100k.md"]!);
    const calibration = path.join(root, "calibration");
    if (includes("typing")) {
      fs.mkdirSync(calibration);
      const entry = path.join(calibration, "control.ts");
      fs.writeFileSync(entry, `import { EditorView } from ${quote(path.join(appRoot, 'node_modules/@codemirror/view/dist/index.js'))};
        import { EditorState } from ${quote(path.join(appRoot, 'node_modules/@codemirror/state/dist/index.js'))};
        if (document.body.dataset.control === 'codemirror') window.controlView = new EditorView({ state: EditorState.create({doc: ''}), parent: document.body });
        else document.body.appendChild(document.createElement('textarea'));
      `);
      const build = await Bun.build({ entrypoints: [entry], outdir: calibration, target: "browser", format: "esm" });
      if (!build.success) throw new Error(build.logs.join("\n"));
      for (const kind of ["textarea", "codemirror"]) fs.writeFileSync(path.join(calibration, `${kind}.html`), `<!doctype html><html><body data-control="${kind}"><script type="module" src="./control.js"></script></body></html>`);
    }
    for (const typingPanes of typingPaneCounts) for (const mode of includes("typing") ? smoke ? ["source"] : ["live", "source", "split"] : []) for (const position of smoke ? ["top"] : ["top", "middle", "end"]) for (const method of ["native", "cdp"] as const) {
      if (typingCases && !typingCases.includes(`${mode}/${position}/${method}`)) continue;
      await attempt(`typing-${typingPanes}-${method}-${mode}-${position}`, async () => {
      const text = fixtureText["typing-100k.md"]!;
      const file = path.join(fixtureDirectory, `typing-${typingPanes}-${mode}-${position}.md`);
      fs.writeFileSync(file, text);
      const at = position === "top" ? 0 : position === "middle" ? 50_000 : text.length;
      const steps: DriverStep[] = [{ diagnostics: "environment" }, evaluate(`${waitFor}
        await waitFor(() => document.querySelector('.cm-content[contenteditable="true"]'));
        let content = document.querySelector('.cm-content');
        let view = content.cmTile?.root?.view;
        if (!view || view.state.doc.length !== 100000) throw new Error('100k editor driver unavailable');
        if (${typingPanes} === 2) {
          const companion = ${quote(path.join(fixtureDirectory, "typing-companion.md"))};
          const originalId = Number(document.documentElement.dataset.documentId);
          await window.simplemd.openPath(companion, 'edit');
          await window.simplemd.activateTab(originalId);
          await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)});
          content = document.querySelector('.cm-content'); view = content.cmTile.root.view;
          window.simplemd.command('split-panes');
          await waitFor(() => document.querySelectorAll('.cm-editor').length === 2);
          const views = [...document.querySelectorAll('.cm-content')].map(node => node.cmTile.root.view);
          const other = views.find(candidate => candidate !== view);
          if (!other || other.state.doc.length !== 100000) throw new Error('Second real 100k pane missing');
          other.dispatch({ selection: { anchor: ${at} }, scrollIntoView: true });
          const target = content.closest('.document-pane');
          await window.simplemd.focusPane(Number(target.dataset.paneId));
          const panes = [...document.querySelectorAll('.document-pane')];
          if (panes.length !== 2 || panes.some(pane => pane.getBoundingClientRect().width < 200)) throw new Error('Two visible panes required');
        }
        view.dispatch({ selection: { anchor: ${at} }, scrollIntoView: true }); view.focus();
        ${typingProbe}
        window.perfFrames = [];
        await new Promise(resolve => {
          let previous; const tick = now => { if (previous !== undefined) window.perfFrames.push(now - previous); previous = now;
            if (window.perfFrames.length >= 30) resolve(); else requestAnimationFrame(tick); }; requestAnimationFrame(tick);
        });
      `)];
      const letters = smoke ? "abcd" : typingLetters;
      for (const letter of letters) steps.push(...typingInput(letter, method), { wait: 25 });
      // Let Chromium deliver Event Timing entries before classifying omissions as censored.
      steps.push({ wait: 150 }, evaluate(`${waitFor} await waitFor(() => window.perfRaf.length === ${letters.length}); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));`),
        { record: { name: "paced-typing", eval: `({...${typingRecord}, frames: window.perfFrames})` } },
        evaluate("window.perfObserver.disconnect();"));
      // A burst, selection replacement, backspace, and undo all exercise real input.
      for (const letter of "burst") steps.push(...keys(letter.toUpperCase()).slice(0, 1), { input: { type: "char", keyCode: letter } }, ...keys(letter.toUpperCase()).slice(1));
      steps.push({ wait: 700 }, ...keys("Backspace"), ...keys("Z", [mod]), { wait: 100 });
      // Undo returns the deleted final t. Replace it through a selection with t.
      steps.push(...keys("Left", ["shift"]), { input: { type: "char", keyCode: "t" } }, { wait: 100 });
      // Paste through Chromium's clipboard command; IME through Chromium's input protocol.
      steps.push({ paste: "PASTE" }, { wait: 200 });
      steps.push({ debug: { method: "Input.imeSetComposition", params: { text: "に", selectionStart: 1, selectionEnd: 1 } } }, { wait: 30 }, { debug: { method: "Input.imeSetComposition", params: { text: "日本", selectionStart: 2, selectionEnd: 2 } } }, { debug: { method: "Input.insertText", params: { text: "日本" } } }, { wait: 200 });
      const inserted = letters + "burstPASTE日本";
      const expected = text.slice(0, at) + inserted + text.slice(at);
      steps.push(evaluate(`${waitFor}
        const view = document.querySelector('.cm-content').cmTile.root.view;
        const expected = ${quote(expected)};
        await waitFor(() => view.state.doc.toString() === expected);
        window.simplemd.command('save');
        await waitFor(() => document.querySelector('#dirty').hidden);
        await new Promise(r => setTimeout(r, 200));
      `), { record: { name: "typing", eval: `({ supported: PerformanceObserver.supportedEntryTypes, counts: window.perfCounts, events: window.perfEvents, lowerBound: window.perfRaf, finalText: document.querySelector('.cm-content').cmTile.root.view.state.doc.toString() })` } }, { shot: path.join(root, `typing-${mode}-${position}.png`) });
      for (const kind of ["textarea", "codemirror"]) {
        steps.push({ page: path.join(calibration, `${kind}.html`) }, evaluate(`${waitFor}
          await waitFor(() => document.querySelector('textarea, .cm-content'));
          const content = document.querySelector('textarea, .cm-content'); content.focus();
          await document.fonts.ready;
          await new Promise(resolve => { let frames = 0; const tick = () => ++frames === 30 ? resolve() : requestAnimationFrame(tick); requestAnimationFrame(tick); });
          ${typingProbe}
        `));
        for (const letter of letters) steps.push(...typingInput(letter, method), { wait: 25 });
        steps.push({ wait: 150 }, evaluate(`${waitFor} await waitFor(() => window.perfRaf.length === ${letters.length});
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          const actual = document.querySelector('textarea')?.value ?? window.controlView.state.doc.toString();
          if (actual !== ${quote(letters)}) throw new Error('Control typing text mismatch');
        `), { record: { name: `control-${kind}`, eval: typingRecord } }, evaluate("window.perfObserver.disconnect();"));
      }
      const result = await launch(`typing-${typingPanes}-${method}-${mode}-${position}`, file, profile(`typing-${typingPanes}-${method}-${mode}-${position}-profile`, mode), steps, "edit");
      const record = recordValue(result.events, "typing");
      const paced = recordValue(result.events, "paced-typing");
      if (typeof record !== "object" || record === null || !("events" in record) || !Array.isArray(record.events) || !("lowerBound" in record) || !("finalText" in record) || record.finalText !== expected) throw new Error("Missing or invalid typing evidence");
      assert.equal(fs.readFileSync(file, "utf8"), expected, "Final saved typing bytes differ");
      if (typingPanes === 2) assert.equal(fs.readFileSync(path.join(fixtureDirectory, "typing-companion.md"), "utf8"), text, "Typing changed the companion document");
      const eventTiming = parseTiming(paced);
      if (typeof paced !== "object" || paced === null || !("frames" in paced) || !Array.isArray(paced.frames) || !paced.frames.every(value => typeof value === "number")) throw new Error("Missing frame calibration");
      const frameMs = percentile(paced.frames, 0.5);
      if (!frameMs || frameMs <= 0) throw new Error("Invalid frame calibration");
      if (eventTiming.keydown.total !== letters.length || eventTiming.beforeinput.total !== letters.length) throw new Error("Editor event counts differ from injected input");
      const controls = ["textarea", "codemirror"].map(kind => {
        const raw = recordValue(result.events, `control-${kind}`);
        const eventTiming = parseTiming(raw);
        if (eventTiming.keydown.total !== letters.length || eventTiming.beforeinput.total !== letters.length) throw new Error("Control event counts differ from injected input");
        return { kind, eventTiming, raw };
      });
      const environment = recordValue(result.events, "environment");
      if (typeof environment !== "object" || environment === null || !("display" in environment) || typeof environment.display !== "object" || environment.display === null || !("displayFrequency" in environment.display) || typeof environment.display.displayFrequency !== "number" || !Number.isFinite(environment.display.displayFrequency) || environment.display.displayFrequency <= 0) throw new Error("Missing window display refresh rate");
      const displayFrameMs = 1000 / environment.display.displayFrequency;
      typing.push({ panes: typingPanes, method, controls, frameMs, displayFrameMs, mode, position, eventTiming, rawEventTiming: paced, lowerBound: "lowerBound" in paced ? paced.lowerBound : null, finalSha256: sha256(fs.readFileSync(file)), expectedSha256: sha256(expected) });
    });
    }
  } catch (error) { failures.push(error instanceof Error ? error.message : String(error)); }
  for (const state of ["process-cold-fresh-profile", "process-cold-reused-profile"] as const) receipt.gates[state] = summarizeGate(samples.filter((sample) => sample.state === state).map((sample) => sample.ms), 800, smoke ? 2 : 20);
  for (const state of ["resident-cli", "resident-visible", "resident-hidden", "resident-closed", "resident-new-file-miss", "A-to-B-to-A"] as const) {
    for (const fixture of normalFixtures) receipt.gates[`${state}/${fixture}`] = summarizeGate(samples.filter((sample) => sample.state === state && sample.fixture === fixture).map((sample) => sample.ms), 150, smoke ? 2 : 20);
  }
  for (const fixture of firstScreenFixtures) receipt.gates[`first-screen/${fixture}`] = summarizeGate(samples.filter((sample) => sample.state === "resident-new-file-miss" && sample.fixture === fixture).map((sample) => sample.ms), 200, smoke ? 2 : 20);
  const oneDocumentMemory = memory.filter(sample => sample.run === "settled-memory");
  const fiveTabMemory = memory.filter(sample => sample.run === "five-tab-memory");
  const fiveTabSettled = settledWindow(fiveTabMemory);
  const settled = settledWindow(oneDocumentMemory) ?? [];
  const oneDoc = memorySettlement(oneDocumentMemory);
  const fiveTab = memorySettlement(fiveTabMemory);
  const oneDocMB = oneDoc.physicalMB;
  const fiveTabMB = fiveTab.physicalMB;
  receipt.gates.memory = { status: oneDocMB !== null && oneDocMB < 200 ? "pass" : "fail", count: settled.length, minimum: 5, target: 200,
    statistic: "max(window median, final total)", ...oneDoc,
    windowMedianMB: percentile(settled.map(sample => sample.physicalBytes / 1_000_000), 0.5),
    windowEnd: settled.at(-1)?.at ?? null, settled: oneDocMB !== null, observations: oneDocumentMemory.length, unit: "MB decimal", metric: process.platform === "win32" ? "private working set" : "ri_phys_footprint", rssMB: { median: percentile(settled.map((sample) => sample.rssBytes / 1_000_000), 0.5), p95: percentile(settled.map((sample) => sample.rssBytes / 1_000_000), 0.95) } };
  for (const panes of typingPaneCounts) for (const method of ["native", "cdp"] as const) for (const mode of smoke ? ["source"] : ["live", "source", "split"]) for (const position of smoke ? ["top"] : ["top", "middle", "end"]) {
    if (typingCases && !typingCases.includes(`${mode}/${position}/${method}`)) continue;
    const sample = typing.find((value) => value.panes === panes && value.method === method && value.mode === mode && value.position === position);
    const keydown = sample?.eventTiming.keydown;
    const p95 = keydown?.p95;
    receipt.gates[`typing/${panes}/${method}/${mode}/${position}`] = {
      ...calibratedTyping(p95 ?? null, sample?.controls.find(value => value.kind === "textarea")?.eventTiming.keydown.p95 ?? null, sample?.displayFrameMs ?? null, keydown?.total ?? 0, smoke ? 4 : 40),
      median: keydown?.p50 ?? null, p95: p95 ?? null, p99: keydown?.p99 ?? null,
      eventTiming: sample?.eventTiming ?? null, controls: sample?.controls ?? null, observedFrameMs: sample?.frameMs ?? null,
      lowerBound: sample && Array.isArray(sample.lowerBound) ? { median: percentile(sample.lowerBound, 0.5), p95: percentile(sample.lowerBound, 0.95), p99: percentile(sample.lowerBound, 0.99) } : null,
    };
  }
  if (process.argv.includes("--compare-throttling")) {
    for (const state of ["resident-hidden", "resident-new-file-miss"]) for (const fixture of state === "resident-hidden" ? normalFixtures.filter(name => !fixtureFilter || fixtureFilter.includes(name)) : fixtureFilter ?? firstScreenFixtures) {
      delete receipt.gates[`${state}/${fixture}`];
      if (state === "resident-new-file-miss") delete receipt.gates[`first-screen/${fixture}`];
      for (const throttled of [true, false]) receipt.gates[`${state}/${fixture}/throttling-${throttled}`] = summarizeGate(samples.filter(sample => sample.state === state && sample.fixture === fixture && "backgroundThrottling" in sample.cache && sample.cache.backgroundThrottling === throttled).map(sample => sample.ms), state === "resident-hidden" ? 150 : 200, smoke ? 2 : 20);
    }
  }
  if (process.argv.includes("--compare-hidden-dwell")) {
    for (const fixture of normalFixtures.filter(name => !fixtureFilter || fixtureFilter.includes(name))) {
      delete receipt.gates[`resident-hidden/${fixture}`];
      for (const dwell of new Set([30, hiddenDwellMs])) receipt.gates[`resident-hidden/${fixture}/dwell-${dwell}`] = summarizeGate(samples.filter(sample => sample.state === "resident-hidden" && sample.fixture === fixture && "hiddenDwellMs" in sample.cache && sample.cache.hiddenDwellMs === dwell).map(sample => sample.ms), 150, smoke ? 2 : 20);
    }
  }
  if (only) for (const name of Object.keys(receipt.gates)) {
    const group = name.startsWith("process-cold") ? "cold" : name.startsWith("first-screen/") ? "resident-new-file-miss" : name.split("/")[0]!;
    if (!includes(group) || fixtureFilter && name.includes("/") && !name.startsWith("typing/") && !fixtureFilter.includes(name.split("/")[1]!)) delete receipt.gates[name];
  }
  if (includes("tab-switch-100k")) for (const mode of ["read", "live"] as const) receipt.gates[`tab-switch-100k/${mode}`] = { ...summarizeGate(tabSwitch[mode], 50, smoke ? 2 : 20), mode };
  if (includes("typing")) receipt.gates["typing-two-panes"] = {
    status: typing.filter(sample => sample.panes === 2).length > 0 && Object.entries(receipt.gates).filter(([name]) => name.startsWith("typing/2/")).every(([, gate]) => (gate as { status: string }).status === "pass") ? "pass" : "fail",
    cases: typing.filter(sample => sample.panes === 2).length,
    reason: "Two different 100k documents mounted through the production tab and pane controllers. Every mode, position and input method uses matched controls and verifies saved bytes.",
  };
  if (includes("memory")) receipt.gates["five-tab-memory"] = {
    status: oneDocMB !== null && fiveTabMB !== null && (fiveTabMB - oneDocMB) / 4 <= 25 ? "pass" : "fail", documents: 5, visible: 1,
    ...fiveTab, extraDocumentMB: oneDocMB !== null && fiveTabMB !== null ? (fiveTabMB - oneDocMB) / 4 : null,
    rssMB: percentile((fiveTabSettled ?? []).map(sample => sample.rssBytes / 1_000_000), 0.5),
    observations: fiveTabMemory.length, target: 25, reason: fiveTab.reason ?? (oneDoc.reason && `One-document baseline: ${oneDoc.reason}`),
  };
  // CPU comparisons use identical fixture, cache state, settings, runtime and host identity.
  // A per-fixture group keeps the alternating cold fixtures out of each other's noise estimate.
  const cpuGroups = new Map<string, typeof samples>();
  for (const sample of samples) {
    const key = `${sample.state}/${sample.fixture}/${JSON.stringify(sample.cache)}`;
    const group = cpuGroups.get(key);
    if (group) group.push(sample);
    else cpuGroups.set(key, [sample]);
  }
  const cpuIdentity = sha256(JSON.stringify({
    hostname: os.hostname(), model: receipt.host.model, platform: receipt.host.platform, arch: receipt.host.arch, build: receipt.host.macOSBuild,
    electron: receipt.versions.electron, node: receipt.versions.appNode, bun: receipt.versions.bun, lockfile: receipt.lockfileHash, fixtures: manifest,
    switch: electronSwitch, hiddenDwellMs, compareHiddenDwell: process.argv.includes("--compare-hidden-dwell"), coldLaunchPrefetch,
    compareThrottling: process.argv.includes("--compare-throttling"),
  }));
  type WorkStats = { wall: ReturnType<typeof workStats>; cpuMs: ReturnType<typeof workStats>; instructions: ReturnType<typeof workStats> };
  function workStats(values: (number | null)[]) {
    const measured = values.filter((value): value is number => value !== null);
    return { samples: measured.length, p95: percentile(measured, .95), cv: coefficientOfVariation(measured) };
  }
  const work = Object.fromEntries([...cpuGroups].map(([key, group]) => [key, {
    wall: workStats(group.map(sample => sample.ms)), cpuMs: workStats(group.map(sample => sample.cpu.cpuMs)),
    instructions: workStats(group.map(sample => sample.cpu.instructions)),
  }]));
  if (cpuBaselinePath) {
    try {
      const baseline = JSON.parse(fs.readFileSync(cpuBaselinePath, "utf8")) as { schemaVersion: number; reducedSmoke: boolean; diagnostics?: { openCpu?: { identity: string; work: Record<string, WorkStats> } } };
      if (baseline.schemaVersion !== receipt.schemaVersion || baseline.reducedSmoke || baseline.diagnostics?.openCpu?.identity !== cpuIdentity) throw new Error("CPU baseline fixture, runtime, host or settings differ.");
      if (!cpuGroups.size) throw new Error("No open samples to compare.");
      for (const [key, current] of Object.entries(work)) {
        const previous = baseline.diagnostics.openCpu.work[key];
        const minimum = key.startsWith("process-cold-") ? 10 : 20;
        const usable = (part: WorkStats["instructions"] | undefined, count: number | undefined) => part !== undefined && part.samples === count && part.samples >= minimum && typeof part.p95 === "number" && Number.isFinite(part.p95) && part.p95 > 0;
        const metric = usable(current.instructions, current.wall.samples) && usable(previous?.instructions, previous?.wall.samples) ? "instructions" : "cpuMs";
        const comparable = usable(current[metric], current.wall.samples) && usable(previous?.[metric], previous?.wall.samples);
        const target = comparable ? previous![metric].p95! * 1.03 : null;
        receipt.gates[`cpu/${key}`] = {
          status: comparable && current[metric].p95! <= target! ? "pass" : "fail", metric, target,
          ...current[metric], reason: comparable ? null : "Missing enough matching complete CPU samples.",
        };
      }
    } catch (error) { failures.push(`CPU baseline: ${String(error)}`); }
  }
  receipt.gates.correctness = { status: failures.length ? "fail" : "pass", failures };
  receipt.loadAverageEnd = os.loadavg();
  // Taken after every gate has its samples, so it cannot disturb them. A subset run leaves it out.
  const coldRuns = [...runResults].filter(([name]) => name.startsWith("process-cold-")).flatMap(([name, result]) => { const stages = coldStages(result.events); return stages ? [{ run: name, ...stages }] : []; });
  const idleWaits = coldRuns.flatMap(run => run.rendererIdleWaitMs === null ? [] : [run.rendererIdleWaitMs]);
  const highlightMemory = Object.fromEntries(highlightRuns.map(run => [run.name.replace("highlight-memory-", ""), footprintByProcess(memory.filter(sample => sample.run === run.name))]));
  receipt.diagnostics = {
    openCpu: { identity: cpuIdentity, work, baseline: cpuBaselinePath ?? null },
    closedWindow: includes("resident-closed") ? {
      reopenTargetMs: 70,
      byFixture: Object.fromEntries([...new Set(samples.filter(sample => sample.state === "resident-closed").map(sample => sample.fixture))]
        .map(fixture => [fixture, summarizeGate(samples.filter(sample => sample.state === "resident-closed" && sample.fixture === fixture).map(sample => sample.ms), 70, smoke ? 2 : 20)])),
      memory: footprintByProcess(memory.filter(sample => sample.run === "resident-closed-memory")),
    } : null,
    splitScroll,
    editIpc: process.argv.includes("--trace-edit-ipc")
      ? [...runResults].filter(([name]) => name.startsWith("typing-")).map(([run, result]) => ({
        run, edits: result.events.filter(event => event.data.marker === "edit-ipc").map(event => event.data),
      })) : null,
    coldStages: coldRuns.length ? { rendererIdleWaitMs: { median: percentile(idleWaits, 0.5), p95: percentile(idleWaits, 0.95), count: idleWaits.length }, renderDispatchedBeforeWindow: coldRuns.filter(run => run.renderDispatchedBeforeWindow).length, runs: coldRuns } : null,
    highlighterMemory: highlightRuns.length ? { unit: "MB decimal, median of five observations in Read mode after highlighting finished", ...highlightMemory } : null,
    idleHidden: runResults.has("idle-hidden") ? idleSummary(runResults.get("idle-hidden")!.events) : null,
  };
  if (!only) receipt.render = await renderReceipt(path.join(appRoot, "bench.ts"));
  const output = path.join(root, "receipt.json");
  fs.writeFileSync(output, JSON.stringify(receipt, null, 2) + "\n");
  const failed = Object.values(receipt.gates).some((gate) => typeof gate === "object" && gate !== null && "status" in gate && gate.status === "fail");
  console.log(`Performance gates: ${failed ? "FAIL" : "PASS"}${smoke ? " (reduced smoke, absolute thresholds are non-blocking)" : ""}`);
  console.log(`Receipt: ${output}`);
  process.exitCode = smoke ? (failures.length ? 1 : 0) : failed ? 1 : 0;
}
