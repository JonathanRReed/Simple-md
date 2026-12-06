import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";

// A large synthetic document: 6000 sections with code fences, ~2MB.
function bigDoc(): string {
  const parts: string[] = [];
  for (let i = 0; i < 6000; i++) {
    parts.push(
      `## Section ${i}\n\nSome *text* with \`code\` and a [link](http://x.com/${i}). ` +
        "lorem ipsum ".repeat(20) +
        `\n\n- item a\n- item b\n\n\`\`\`ts\nconst x${i} = ${i}\n\`\`\`\n`,
    );
  }
  return parts.join("\n");
}

export const note = `# Small note\n\nSome **text** and a [link](https://example.com).\n\n\`\`\`ts\nconst a = 1\n\`\`\`\n\n$$\nE=mc^2\n$$\n`;

export const RENDER_LINES = [
  { key: "cold", name: "cold first render including Shiki" },
  { key: "small", name: "warm small render, each sample averages 50 renders" },
  { key: "big", name: "first render, 2MB document" },
  { key: "unchanged", name: "unchanged 2MB render" },
  { key: "edit", name: "one heading edited in 2MB" },
] as const;

export type RenderSample = Record<(typeof RENDER_LINES)[number]["key"], number>;

export function isRenderSample(value: unknown): value is RenderSample {
  if (typeof value !== "object" || value === null) return false;
  return RENDER_LINES.every(({ key }) => {
    const field: unknown = Object.getOwnPropertyDescriptor(value, key)?.value;
    return typeof field === "number" && Number.isFinite(field) && field >= 0;
  });
}

export async function renderSample(): Promise<RenderSample> {
  let t = performance.now();
  await renderBlocks(note, null);
  const cold = performance.now() - t;
  t = performance.now();
  for (let i = 0; i < 50; i++) await renderBlocks(note, null);
  const small = (performance.now() - t) / 50;
  const text = bigDoc();
  t = performance.now();
  const first = await renderBlocks(text, "/tmp/bench/big.md");
  const big = performance.now() - t;
  t = performance.now();
  await renderBlocks(text, "/tmp/bench/big.md");
  const unchanged = performance.now() - t;
  t = performance.now();
  const second = await renderBlocks(text.replace("## Section 3000", "## Section 3000 edited"), "/tmp/bench/big.md");
  const edit = performance.now() - t;
  if (first.blocks.length !== second.blocks.length) throw new Error("Block count drifted after one heading edit");
  const changed = first.blocks.filter((block, index) => block.key !== second.blocks[index]!.key).length;
  if (changed !== 1) throw new Error(`One heading edit changed ${changed} blocks`);
  return { cold, small, big, unchanged, edit };
}

/** One fresh process per sample. The time to start the process is not part of any number. */
async function sampleProcesses(executable: string, args: string[], env: NodeJS.ProcessEnv, count: number): Promise<RenderSample[]> {
  const samples: RenderSample[] = [];
  for (let sample = 0; sample < count; sample++) {
    const child = spawn(executable, args, { cwd: path.resolve(import.meta.dirname, ".."), env, stdio: ["ignore", "pipe", "pipe"] });
    let output = "";
    let errors = "";
    child.stdout.on("data", (data: Buffer) => { output += data.toString(); });
    child.stderr.on("data", (data: Buffer) => { errors += data.toString(); });
    const timer = setTimeout(() => child.kill("SIGKILL"), 30_000);
    const code = await new Promise<number | null>((resolve, reject) => {
      child.once("error", reject);
      child.once("close", resolve);
    }).finally(() => clearTimeout(timer));
    if (code !== 0) throw new Error(`Render sample failed with exit ${code}\n${errors}`);
    const result: unknown = JSON.parse(output);
    if (!isRenderSample(result)) throw new Error("Render sample returned invalid timings");
    samples.push(result);
  }
  return samples;
}

/** The benchmark's own runtime. These are the samples its budgets are checked against. */
export const bunRenderSamples = (entry: string, count = 5) => sampleProcesses(process.execPath, [entry, "--render-sample"], process.env, count);

/**
 * The same sample in the app's runtime: the render worker runs on the Node and V8 inside Electron,
 * not on Bun. The Electron binary is started as plain Node, so no window opens.
 */
export async function nodeRenderSamples(count = 5): Promise<{ runtime: string; samples: RenderSample[] }> {
  const appRoot = path.resolve(import.meta.dirname, "..");
  const electron = path.join(appRoot, "node_modules/electron/dist", fs.readFileSync(path.join(appRoot, "node_modules/electron/path.txt"), "utf8").trim());
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-render-sample-"));
  try {
    const built = await Bun.build({ entrypoints: [path.join(import.meta.dirname, "render-sample-node.ts")], target: "node", format: "esm" });
    if (!built.success || built.outputs.length !== 1) throw new Error(built.logs.join("\n"));
    const bundle = path.join(temp, "render-sample.mjs");
    await Bun.write(bundle, built.outputs[0]!);
    const env: NodeJS.ProcessEnv = { ...process.env, ELECTRON_RUN_AS_NODE: "1" };
    delete env.NODE_OPTIONS;
    const versions = await new Promise<string>((resolve, reject) => {
      let output = "";
      const child = spawn(electron, ["-p", "`Node ${process.versions.node}, V8 ${process.versions.v8}, Electron ${process.versions.electron}`"], { env, stdio: ["ignore", "pipe", "ignore"] });
      child.stdout.on("data", (data: Buffer) => { output += data.toString(); });
      child.once("error", reject);
      child.once("close", code => code === 0 ? resolve(output.trim()) : reject(new Error(`Electron as Node exited ${code}`)));
    });
    return { runtime: versions, samples: await sampleProcesses(electron, [bundle], env, count) };
  } finally { fs.rmSync(temp, { recursive: true, force: true }); }
}

export function summarizeRender(samples: RenderSample[]) {
  return Object.fromEntries(RENDER_LINES.map(({ key, name }) => {
    const values = samples.map((sample) => sample[key]).sort((a, b) => a - b);
    return [key, { name, median: values[Math.floor(values.length / 2)]!, min: values[0]!, max: values.at(-1)!, samples: values }];
  }));
}

/** Both runtimes for the performance receipt. Nothing here is a gate, and a failure is recorded, not thrown. */
export async function renderReceipt(entry: string): Promise<object> {
  const receipt: Record<string, unknown> = { note: "Fresh process per sample, process startup excluded. No gate reads these lines." };
  try { receipt.bun = { runtime: `Bun ${Bun.version}`, lines: summarizeRender(await bunRenderSamples(entry)) }; }
  catch (error) { receipt.bun = { error: String(error) }; }
  try { const node = await nodeRenderSamples(); receipt.node = { runtime: node.runtime, lines: summarizeRender(node.samples) }; }
  catch (error) { receipt.node = { error: String(error) }; }
  return receipt;
}
