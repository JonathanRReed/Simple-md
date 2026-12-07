import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { EditorState } from "@codemirror/state";
import { history } from "@codemirror/commands";
import { ensureSyntaxTree, syntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { Tree } from "@lezer/common";
import { byteText, parseByteText } from "../src/renderer/byte-text";
import { changeMarks } from "../src/renderer/change-marks";
import { editorText } from "../src/renderer/editor-text";
import { perfFixtures, typingDenseFixture } from "./perf-fixtures";

/**
 * Editor state CPU per keystroke, in microseconds. No DOM and no Electron: this is the transaction, the
 * incremental parse and the state fields, which is the part of a keystroke the app's own code decides.
 * The GUI typing gate measures input to paint and cannot resolve anything under 8 ms. This receipt can.
 */
export interface TypingCpuCase {
  fixture: string; position: "top" | "middle" | "end";
  floorUs: { median: number; p95: number }; sourceUs: { median: number; p95: number }; liveUs: { median: number; p95: number };
  liveOverFloor: number;
  /** Deterministic: syntax nodes the Live field enters per key, and whole-document tree walks per key. */
  liveTreeNodesPerKey: number; liveWholeWalksPerKey: number;
}
const quantile = (values: number[], q: number) => Math.round([...values].sort((a, b) => a - b)[Math.min(values.length - 1, Math.floor(values.length * q))]! * 1000);

export async function typingCpu(keys = 300, fixtures: Record<string, string> = { "typing-dense-100k.md": typingDenseFixture(), "typing-100k.md": perfFixtures()["typing-100k.md"]! }) {
  // The Live modules read `window` when they load. Nothing is mounted.
  const previous = Object.getOwnPropertyDescriptor(globalThis, "window");
  if (!previous) Object.defineProperty(globalThis, "window", { value: {}, configurable: true });
  const { frontmatterExtension, liveDecorationField, setLiveViewport } = await import("../src/renderer/live");
  if (!previous) Reflect.deleteProperty(globalThis, "window");
  const host = { baseUrl: () => null, openLink() {}, renderFragment: async () => ({ html: "", urls: {} }) };
  const md = () => markdown({ base: markdownLanguage });
  const cases: TypingCpuCase[] = [];
  const rounds = 6, perRound = Math.max(1, Math.round(keys / rounds));
  for (const [fixture, source] of Object.entries(fixtures)) for (const position of ["top", "middle", "end"] as const) {
    const make = (kind: "floor" | "source" | "live") => {
      const parsed = parseByteText(source);
      const field = liveDecorationField(host);
      const extensions = kind === "floor" ? [md(), history()] : [history(), byteText.init(() => parsed.format), editorText, changeMarks, md(), frontmatterExtension, ...(kind === "live" ? [field] : [])];
      let state = EditorState.create({ doc: parsed.text, extensions });
      ensureSyntaxTree(state, state.doc.length, 60_000);
      // The end case types on the last line of prose. A reference definition at the very end is a different kind of edit.
      let last = state.doc.lines;
      while (last > 1 && /^(?:\[|$)/.test(state.doc.line(last).text)) last--;
      let at = position === "top" ? state.doc.line(Math.min(3, state.doc.lines)).to : position === "middle" ? state.doc.lineAt(state.doc.length >> 1).to : state.doc.line(last).to;
      if (kind === "live") state = state.update({ effects: setLiveViewport.of({ from: Math.max(0, at - 3000), to: Math.min(state.doc.length, at + 3000) }) }).state;
      state = state.update({ selection: { anchor: at } }).state;
      return (count: number) => {
        const samples: number[] = [];
        for (let i = 0; i < count; i++) {
          const start = performance.now();
          state = state.update({ changes: { from: at, insert: "x" }, selection: { anchor: at + 1 }, userEvent: "input.type" }).state;
          syntaxTree(state);
          if (kind === "live") void state.field(field).decorations.size;
          if (kind !== "floor") void state.field(editorText).text.length;
          samples.push(performance.now() - start); at++;
        }
        return samples;
      };
    };
    const runners = { floor: make("floor"), source: make("source"), live: make("live") };
    const samples = { floor: [] as number[], source: [] as number[], live: [] as number[] };
    for (const kind of ["floor", "source", "live"] as const) runners[kind](Math.min(40, perRound));
    // Interleave the three so a busy machine slows them alike.
    for (let round = 0; round < rounds; round++) for (const kind of ["floor", "source", "live"] as const) samples[kind].push(...runners[kind](perRound));
    const iterate = Tree.prototype.iterate;
    let entered = 0, whole = 0;
    Tree.prototype.iterate = function (options) {
      if (options.from === undefined) whole++;
      const enter = options.enter;
      return iterate.call(this, { ...options, enter(node) { entered++; return enter(node); } });
    };
    try { runners.live(10); } finally { Tree.prototype.iterate = iterate; }
    const us = (values: number[]) => ({ median: quantile(values, 0.5), p95: quantile(values, 0.95) });
    const floorUs = us(samples.floor), liveUs = us(samples.live);
    cases.push({ fixture, position, floorUs, sourceUs: us(samples.source), liveUs, liveOverFloor: Math.round(100 * liveUs.median / Math.max(1, floorUs.median)) / 100, liveTreeNodesPerKey: entered / 10, liveWholeWalksPerKey: whole / 10 });
  }
  return {
    schemaVersion: 1, keysPerCase: rounds * perRound, unit: "microseconds",
    method: "EditorState.update per typed character with the app's state fields, three pipelines interleaved in one process. floor is CodeMirror with Markdown and history only. source adds the byte format, text and change fields that every mode has. live adds the Live preview field with the viewport on the caret. No DOM.",
    fixtures: Object.entries(fixtures).map(([name, text]) => ({ name, characters: text.length, sha256: createHash("sha256").update(text).digest("hex") })),
    cases,
  };
}

if (import.meta.main) {
  const loadStart = os.loadavg();
  const receipt = { revision: Bun.spawnSync(["git", "rev-parse", "HEAD"]).stdout.toString().trim(), runtime: `bun ${Bun.version}`, loadStart, ...(await typingCpu()), loadEnd: os.loadavg() };
  const output = path.join(import.meta.dir, "../../.audit/typing-cpu.json");
  fs.mkdirSync(path.dirname(output), { recursive: true });
  fs.writeFileSync(output, JSON.stringify(receipt, null, 2));
  for (const item of receipt.cases) console.log(`${item.fixture.padEnd(22)} ${item.position.padEnd(6)} floor ${String(item.floorUs.median).padStart(5)} us  source ${String(item.sourceUs.median).padStart(5)} us  live ${String(item.liveUs.median).padStart(5)} us (p95 ${item.liveUs.p95})  live/floor ${item.liveOverFloor.toFixed(2)}  nodes/key ${item.liveTreeNodesPerKey}  whole walks/key ${item.liveWholeWalksPerKey}`);
  console.log(output);
}
