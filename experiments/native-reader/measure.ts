import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { sha256, writePerfFixtures } from "../../app/scripts/perf-fixtures";

const experiment = import.meta.dir;
const repo = path.resolve(experiment, "../..");
const simpleMD = path.join(repo, "app");
const build = path.join(experiment, ".build");
const nativeBundle = path.join(build, "Native Reader.app");
const nativeExe = path.join(nativeBundle, "Contents/MacOS/NativeReader");
const fixtures = {
  "small.md": "a small synthetic readme",
  "medium.md": "a deterministic paragraph",
  "huge.md": "a deterministic paragraph",
  "ceiling.md": "a deterministic paragraph",
  "ceiling-paragraph.md": "perf paragraph opening without a heading",
};
type Fixture = keyof typeof fixtures;
const names = Object.keys(fixtures) as Fixture[];
const [mode, count = "20", installedBundle = "/Applications/SimpleMD.app"] = process.argv.slice(2);
const samples = Number(count);
if (!["--prepare", "--headless", "--windowed"].includes(mode ?? "") || !Number.isSafeInteger(samples) || samples < 1 || samples > 100) {
  throw new Error("Usage: bun experiments/native-reader/measure.ts --prepare | --headless [samples] [installed SimpleMD.app] | --windowed [samples]");
}
assert.equal(process.platform, "darwin");
assert.equal(process.arch, "arm64");

function command(args: string[], cwd = repo) {
  const run = Bun.spawnSync(args, { cwd, stderr: "inherit" });
  assert.equal(run.exitCode, 0, args.join(" ") + "\n" + run.stdout.toString());
  return run.stdout.toString().trim();
}

function prepareBundle() {
  console.error(command(["nice", "-n", "19", "swift", "build", "-c", "release", "--jobs", "2", "--package-path", experiment]));
  const bin = command(["swift", "build", "-c", "release", "--show-bin-path", "--package-path", experiment]);
  fs.mkdirSync(path.dirname(nativeExe), { recursive: true });
  fs.mkdirSync(path.join(nativeBundle, "Contents/Resources"), { recursive: true });
  fs.copyFileSync(path.join(bin, "NativeReader"), nativeExe);
  fs.chmodSync(nativeExe, 0o755);
  fs.copyFileSync(path.join(experiment, "Info.plist"), path.join(nativeBundle, "Contents/Info.plist"));
  const license = path.join(nativeBundle, "Contents/Resources/cmark-COPYING");
  fs.rmSync(license, { force: true });
  fs.writeFileSync(license, fs.readFileSync(path.join(build, "checkouts/swift-cmark/COPYING")));
}

function logicalBytes(entry: string): number {
  const stat = fs.lstatSync(entry);
  if (stat.isDirectory()) {
    return fs.readdirSync(entry).reduce((sum, child) => sum + logicalBytes(path.join(entry, child)), 0);
  }
  return stat.size;
}

function appSize(bundle: string) {
  const info = (key: string) => command(["/usr/bin/plutil", "-extract", key, "raw", "-o", "-", path.join(bundle, "Contents/Info.plist")]);
  const exe = path.join(bundle, "Contents/MacOS", info("CFBundleExecutable"));
  const framework = path.join(bundle, "Contents/Frameworks/Electron Framework.framework/Electron Framework");
  return {
    version: info("CFBundleShortVersionString"),
    bundleVersion: info("CFBundleVersion"),
    bundleBytes: logicalBytes(bundle),
    mainExecutableBytes: logicalBytes(exe),
    mainExecutableSha256: sha256(fs.readFileSync(exe)),
    electronFrameworkBytes: fs.existsSync(framework) ? fs.statSync(framework).size : null,
  };
}

function byFixture<T>(make: (fixture: Fixture) => T): Record<Fixture, T> {
  return Object.fromEntries(names.map((name) => [name, make(name)])) as Record<Fixture, T>;
}

function stats(values: number[]) {
  const sorted = values.toSorted((a, b) => a - b);
  return { median: sorted[Math.ceil(sorted.length / 2) - 1], p95: sorted[Math.ceil(sorted.length * 0.95) - 1] };
}

type HeadlessResult = {
  bytes: number;
  utf16Units: number;
  inkPixels: number;
  readMs: number;
  parseAndStyleMs: number;
  bitmapMs: number;
  firstScreenFootprintBytes: number;
  firstScreenPeakFootprintBytes: number;
  fullLayoutExtraMs?: number;
  fullLayoutHeight?: number;
  fullLayoutFootprintBytes?: number;
  fullLayoutPeakFootprintBytes?: number;
};

async function headless(file: string, full = false) {
  const started = performance.now();
  const child = Bun.spawn([nativeExe, "--headless", file, ...(full ? ["--full"] : [])], {
    stdout: "pipe", stderr: "inherit",
  });
  const timeout = setTimeout(() => child.kill("SIGKILL"), 120_000);
  try {
    const output = child.stdout.getReader();
    const decoder = new TextDecoder();
    let data = "";
    let firstScreenMs: number | undefined;
    for (;;) {
      const chunk = await output.read();
      if (chunk.done) break;
      data += decoder.decode(chunk.value, { stream: true });
      if (firstScreenMs === undefined && data.startsWith("first-screen\n")) firstScreenMs = performance.now() - started;
    }
    assert.equal(await child.exited, 0, file);
    assert(firstScreenMs !== undefined, "Missing first-screen marker");
    const result: HeadlessResult = JSON.parse(data.slice("first-screen\n".length));
    assert.equal(result.bytes, fs.statSync(file).size);
    assert(result.inkPixels > 100, "First screen is blank");
    assert(result.utf16Units > result.bytes * 0.85, "Rendered text appears truncated");
    if (full) assert(result.fullLayoutHeight! > 0, "Full layout is empty");
    return { firstScreenMs, ...result };
  } finally {
    clearTimeout(timeout);
  }
}

type WindowResult = {
  displayMs: number;
  footprintAfter5s?: { pid: number; physicalBytes: number; rssBytes: number }[];
};

function appRequest(method: "native" | "electron", electronExe: string, file: string, profile: string) {
  const env: Record<string, string | undefined> = { ...process.env };
  for (const key of Object.keys(env)) {
    if (/^(SMD_|SIMPLEMD_|ELECTRON_)/.test(key)) delete env[key];
  }
  Object.assign(env, { SMD_USER_DATA: profile, XDG_CONFIG_HOME: profile, NODE_COMPILE_CACHE: path.join(profile, "../compile-cache") });
  return {
    env,
    args: method === "native" ? [nativeExe, file] : [electronExe, simpleMD, file],
  };
}

function windowed(probe: string, method: "native" | "electron", electronExe: string,
                  fixture: Fixture, root: string, sample: number): WindowResult {
  const profile = path.join(root, `profile-${fixture}-${sample}`);
  fs.mkdirSync(profile, { recursive: true });
  const request = appRequest(method, electronExe, path.join(root, fixture), profile);
  const run = Bun.spawnSync([
    probe, fixtures[fixture], sample === samples - 1 ? "memory" : "timing", ...request.args,
  ], { env: request.env, cwd: simpleMD, stderr: "inherit" });
  assert.equal(run.exitCode, 0, `${method} ${fixture}, sample ${sample + 1}`);
  return JSON.parse(run.stdout.toString());
}

prepareBundle();
if (mode === "--prepare") {
  console.log(nativeExe);
  process.exit(0);
}

const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "native-reader-trial-")));
try {
  const manifest = writePerfFixtures(root);
  const receipt = {
    mode,
    revision: command(["git", "rev-parse", "HEAD"]),
    host: {
      model: command(["sysctl", "-n", "machdep.cpu.brand_string"]),
      memoryBytes: Number(command(["sysctl", "-n", "hw.memsize"])),
      macOS: command(["sw_vers", "-productVersion"]),
      build: command(["sw_vers", "-buildVersion"]),
      swift: command(["swift", "--version"]).replaceAll("\n", " | "),
      loadBefore: os.loadavg(),
    },
    fixtureGeneratorSha256: manifest.generatorSha256,
    fixtures: manifest.fixtures.filter((fixture) => names.some((name) => name === fixture.name)),
    nativeBundle: appSize(nativeBundle),
  };

  if (mode === "--headless") {
    const runs = byFixture((): Awaited<ReturnType<typeof headless>>[] => []);
    for (let sample = 0; sample < samples; sample++) {
      for (const fixture of names) runs[fixture].push(await headless(path.join(root, fixture)));
      console.error(`Headless pass ${sample + 1}/${samples}`);
    }
    const summary = byFixture((fixture) => {
      const values = runs[fixture];
      return {
        startToBitmapMs: stats(values.map((sample) => sample.firstScreenMs)),
        parseAndStyleMs: stats(values.map((sample) => sample.parseAndStyleMs)),
        bitmapMs: stats(values.map((sample) => sample.bitmapMs)),
        firstScreenFootprintBytes: stats(values.map((sample) => sample.firstScreenFootprintBytes)),
        firstScreenPeakFootprintBytes: stats(values.map((sample) => sample.firstScreenPeakFootprintBytes)),
      };
    });
    const full: Record<string, Awaited<ReturnType<typeof headless>>> = {};
    for (const fixture of names) full[fixture] = await headless(path.join(root, fixture), true);
    const electronInstalledBundle = fs.existsSync(installedBundle) ? appSize(installedBundle) : null;
    console.log(JSON.stringify({ ...receipt, loadAfter: os.loadavg(), electronInstalledBundle, summary, full, runs }, null, 2));
  } else {
    const electronExe = path.join(simpleMD, "node_modules/electron/dist/Electron.app/Contents/MacOS/Electron");
    assert(fs.existsSync(electronExe), "Run bun install --cwd app --frozen-lockfile and bun run --cwd app install-electron first.");
    assert(fs.existsSync(path.join(simpleMD, "dist/main.mjs")), "Run bun run build first.");
    const probe = path.join(build, "WindowProbe");
    command(["xcrun", "swiftc", "-swift-version", "6", "-parse-as-library", "-O", path.join(experiment, "WindowProbe.swift"), "-o", probe]);
    const compared = byFixture((): Record<"native" | "electron", WindowResult[]> => ({ native: [], electron: [] }));
    for (let sample = 0; sample < samples; sample++) {
      const order = sample % 2 === 0 ? ["native", "electron"] as const : ["electron", "native"] as const;
      for (const fixture of names) {
        for (const method of order) {
          compared[fixture][method].push(windowed(probe, method, electronExe, fixture, root, sample));
        }
      }
      console.error(`Windowed pair ${sample + 1}/${samples}`);
    }
    const summary = byFixture((fixture) => Object.fromEntries(
      (["native", "electron"] as const).map((method) => {
        const runs = compared[fixture][method];
        const footprint = runs.at(-1)?.footprintAfter5s;
        return [method, {
          startToVisibleTextMs: stats(runs.map((sample) => sample.displayMs)),
          physicalBytesAfter5s: footprint?.reduce((sum, sample) => sum + sample.physicalBytes, 0),
        }];
      }),
    ));
    console.log(JSON.stringify({ ...receipt, loadAfter: os.loadavg(), summary, compared }, null, 2));
  }
} finally {
  fs.rmSync(root, { recursive: true, force: true });
}
