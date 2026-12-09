import { waitForGuiLoad } from "./host-load";
import { typingProbe, typingInput, typingLetters, typingRecord, calibratedTyping } from "./perf-typing";
import { summarizeEventTiming } from "./perf-gate";
import { assertDocument as assertPerfDocument } from "./perf-gate";
import assert from "node:assert/strict";
import type { KeyboardInputEvent } from "electron";
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { cliRuntime } from "../src/main/cli-runtime";
import { configEntries } from "../src/shared/config-schema";
import type { DriverStep } from "../src/main/driver";

type Step = DriverStep;
type Result = { name: string; status: "passed" } | { name: string; status: "failed"; error: string };
type DiskChange = { marker: string; file: string; text: string; preserveTimes?: boolean };

const appRoot = path.resolve(import.meta.dir, "..");
const dist = path.join(appRoot, "dist");
const executable = path.join(appRoot, "node_modules/electron/dist", fs.readFileSync(path.join(appRoot, "node_modules/electron/path.txt"), "utf8").trim());
const bundled = fs.readdirSync(dist, { recursive: true, encoding: "utf8" }).filter((file) => file.endsWith(".mjs"));
assert(bundled.some((file) => fs.readFileSync(path.join(dist, file), "utf8").includes("SMD_USER_DATA")), "Build the app with the isolated SMD_USER_DATA contract before running smoke tests.");
assert(fs.existsSync(executable), "Local Electron executable is missing.");

const root = fs.mkdtempSync(path.join(os.tmpdir(), "simple-md-smoke-"));
const results: Result[] = [];
const filter = process.argv[2];
const quote = JSON.stringify;
const mod = process.platform === "darwin" ? "meta" : "control";

function evaluate(code: string): Step {
  return { eval: `(async () => {
    const assert = (value, message) => { if (!value) throw new Error(message); };
    const waitFor = async (predicate, message, timeoutMs = 10000) => {
      const deadline = performance.now() + timeoutMs;
      while (!predicate()) {
        if (performance.now() > deadline) throw new Error(message);
        await new Promise(resolve => setTimeout(resolve, 25));
      }
    };
    const editorText = () => [...document.querySelectorAll('.cm-content .cm-line')].map(line => line.textContent).join('\\n');
    ${code}
  })()` };
}

function appendCharacter(char: string): Step[] {
  return [
    evaluate("await waitFor(() => document.querySelector('.cm-content')?.getAttribute('contenteditable') === 'true', 'Editor stayed frozen.'); document.querySelector('.cm-content').focus();"),
    { input: { type: "keyDown", keyCode: "A", modifiers: [mod] } },
    { input: { type: "keyUp", keyCode: "A", modifiers: [mod] } },
    { input: { type: "keyDown", keyCode: "Right" } },
    { input: { type: "keyUp", keyCode: "Right" } },
    { input: { type: "char", keyCode: char } },
    evaluate(`await waitFor(() => editorText().endsWith(${quote(char)}), 'Typed character did not reach CodeMirror.');
      await waitFor(() => !document.querySelector('#dirty').hidden, 'Typing did not mark the note dirty.');`),
  ];
}

function fixture(name: string, text: string): string {
  const file = path.join(root, name);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text);
  return file;
}

async function launch(name: string, file: string, steps: Step[], intent: "read" | "edit" | "default" = "read", change?: DiskChange, expectedExit: 0 | 1 = 0, initialMode: "source" | "split" | "live" = "source", options: { env?: NodeJS.ProcessEnv; prepare?: (profile: string) => void } = {}): Promise<void> {
  await waitForGuiLoad();
  const output = path.join(root, name);
  const profile = path.join(output, "profile");
  fs.mkdirSync(profile, { recursive: true });
  fs.writeFileSync(path.join(profile, "settings.json"), JSON.stringify({
    mode: initialMode, autosave: false, launchAtLogin: false,
  }));
  options.prepare?.(profile);
  const done = path.join(output, "done.png");
  const drive = path.join(output, "drive.json");
  const last = steps.at(-1);
  const sequence = last && "menuQuit" in last ? [...steps.slice(0, -1), { shot: done }, last] : [...steps, { shot: done }];
  fs.writeFileSync(drive, JSON.stringify(sequence, null, 2));
  const env: NodeJS.ProcessEnv = { ...process.env, ...options.env, SMD_USER_DATA: profile, SMD_DRIVE: drive, SMD_INTENT: intent === "default" ? undefined : intent, SMD_TRACE: "1" };
  delete env.ELECTRON_RUN_AS_NODE;
  let logs = "";
  let injected = false;
  let mutationError: unknown;
  const poll = change && setInterval(() => {
    if (!fs.existsSync(change.marker)) return;
    clearInterval(poll);
    try {
      const temporary = `${change.file}.external`;
      const stat = fs.statSync(change.file);
      fs.writeFileSync(temporary, change.text);
      if (change.preserveTimes) fs.utimesSync(temporary, stat.atime, stat.mtime);
      fs.renameSync(temporary, change.file);
      if (change.preserveTimes) {
        const replaced = fs.statSync(change.file);
        assert.equal(replaced.mtimeMs, stat.mtimeMs, "Cache fixture did not preserve mtime.");
        assert.equal(replaced.size, stat.size, "Cache fixture did not preserve size.");
      }
      injected = true;
    } catch (error) {
      mutationError = error;
    }
  }, 20);
  try {
    const child = spawn(executable, [appRoot, file], { cwd: appRoot, env, stdio: ["ignore", "pipe", "pipe"] });
    child.stdout.on("data", (data: Buffer) => { logs = (logs + String(data)).slice(-1_000_000); });
    child.stderr.on("data", (data: Buffer) => { logs = (logs + String(data)).slice(-1_000_000); });
    const timeout = setTimeout(() => child.kill("SIGTERM"), 90_000);
    const forceTimeout = setTimeout(() => child.kill("SIGKILL"), 93_000);
    let exit: { code: number | null; signal: NodeJS.Signals | null };
    try {
      exit = await new Promise((resolve, reject) => {
        child.once("error", reject);
        child.once("close", (code, signal) => resolve({ code, signal }));
      });
    } finally {
      clearTimeout(timeout);
      clearTimeout(forceTimeout);
      fs.writeFileSync(path.join(output, "electron.log"), logs);
    }
    fs.writeFileSync(path.join(output, "exit.json"), JSON.stringify({ ...exit, expectedExit }, null, 2));
    assert.equal(exit.code, expectedExit, `Electron exited with code ${exit.code}, signal ${exit.signal}; expected ${expectedExit}.\n${logs}`);
    if (expectedExit !== 0) {
      assert(!fs.existsSync(done), "Driver continued after the deliberate assertion failure.");
      assert(logs.includes("SMOKE_EXPECTED_DRIVER_FAILURE"), "Electron failed for an unrelated reason.");
      return;
    }
    assert(fs.existsSync(done), `Driver did not finish all assertions.\n${logs}`);
    assert(fs.statSync(done).size > 100, "Completion screenshot is empty.");
    if (mutationError) throw mutationError;
    if (change) assert(injected, "External-change fixture was not written.");
  } finally {
    if (poll) clearInterval(poll);
    const runtime = cliRuntime(profile);
    for (const name of ["state.json", "ipc.sock"]) fs.rmSync(path.join(runtime, name), { force: true });
    try { fs.rmdirSync(runtime); } catch (error) { if (!(error instanceof Error && "code" in error && error.code === "ENOENT")) console.warn(`could not remove ${runtime}`, error); }
  }
}

async function test(name: string, run: () => Promise<void>): Promise<void> {
  if (filter && !name.includes(filter)) return;
  try {
    await run();
    results.push({ name, status: "passed" });
    console.log(`PASS ${name}`);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    results.push({ name, status: "failed", error: message });
    console.error(`FAIL ${name}\n${message}`);
  }
}

const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII=", "base64");
const note = "# Smoke edit note\n\nOriginal text.\n";

if (process.platform !== "win32") await test("m6-security-git-is-lazy", async () => {
  const file = fixture("m6-security-git-lazy/note.md", note);
  const marker = path.join(root, "git-invoked");
  const bin = path.join(root, "git-probe-bin"); fs.mkdirSync(bin);
  fs.writeFileSync(path.join(bin, "git"), `#!${process.execPath}\nimport fs from 'node:fs'; fs.writeFileSync(${quote(marker)}, 'invoked'); process.exit(1);`, { mode: 0o700 });
  const options = { env: { PATH: bin + path.delimiter + process.env.PATH } };
  await launch("m6-security-git-mount", file, [
    { nativeMenuState: { path: ["View", "Show Changes Since Last Commit"], enabled: true, checked: false } },
  ], "read", undefined, 0, "source", options);
  assert(!fs.existsSync(marker), "Mount or menu inspection invoked Git.");
  await launch("m6-security-git-explicit", file, [
    { nativeMenu: ["View", "Show Changes Since Last Commit"] },
    evaluate(`const id = Number(document.querySelector('.document-pane').dataset.documentId); for (let i = 0; (await window.simplemd.gitStatus(id)).available; i++) { assert(i < 200, 'Explicit Git failure was not reported.'); await new Promise(resolve => setTimeout(resolve, 25)); }`),
  ], "read", undefined, 0, "source", options);
  assert(fs.existsSync(marker), "Explicit Git action did not invoke Git.");
});

if (process.platform !== "win32") await test("m6-security-cli-unavailable", async () => {
  const file = fixture("m6-security-cli-unavailable/note.md", note);
  await launch("m6-security-cli-unavailable", file, [
    evaluate(`assert(document.querySelector('#doc h1')?.textContent === 'Smoke edit note', 'CLI failure blocked the document.');`),
  ], "read", undefined, 0, "source", { prepare(profile) { fs.mkdirSync(cliRuntime(profile), { mode: 0o755 }); } });
  assert(fs.readFileSync(path.join(root, "m6-security-cli-unavailable/electron.log"), "utf8").includes("CLI unavailable"));
});

await test("m6-security-change-size", async () => {
  const file = fixture("m6-security-change-size/note.md", "# Large\n\n" + "x".repeat(2 * 1024 * 1024));
  const git = (...args: string[]) => execFileSync("git", args, { cwd: path.dirname(file), stdio: "pipe" });
  git("init"); git("config", "user.name", "Smoke"); git("config", "user.email", "smoke@example.invalid");
  git("add", "note.md"); git("commit", "-m", "baseline"); fs.appendFileSync(file, "\nEdited.");
  await launch("m6-security-change-size", file, [
    { nativeMenu: ["View", "Show Changes Since Last Commit"] },
    evaluate(`await waitFor(() => document.querySelector('#change-count').textContent === 'Change highlights are off above 2 MB.', 'Size note did not appear.'); assert(!document.querySelector('.change-highlight'), 'Large document was highlighted.');`),
  ]);
});

await test("m6b-watch-highlights", async () => {
  const before = "# Delivery plan\n\n## Ready\n\nThe foundation is complete.\n\n## Next\n\nReview the export path.\n";
  const after = before.replace("Review the export path.", "Review the export path and verify image containment.");
  const file = fixture("m6b-watch/note.md", before);
  const other = fixture("m6b-watch/other.md", "# Other\n");
  const marker = path.join(root, "m6b-watch-highlights", "armed.png");
  const audit = path.resolve(appRoot, "../.audit/m6b"); fs.mkdirSync(audit, { recursive: true });
  await launch("m6b-watch-highlights", file, [
    evaluate(`await waitFor(() => document.querySelector('#doc > .block'), 'The note did not render.');
      window.watchFocus = document.activeElement; window.watchPassage = document.querySelector('#doc > .block'); window.watchTop = window.watchPassage.getBoundingClientRect().top;`),
    { shot: marker },
    evaluate(`await waitFor(() => document.querySelector('#doc .change-word')?.textContent.includes('image containment'), 'Clean rewrite did not show the changed words.').catch(async error => {
        const { documentId, revisionId } = document.documentElement.dataset;
        const state = await window.simplemd.changes(Number(documentId), Number(revisionId)).catch(error => String(error));
        throw new Error(error.message + ' ' + JSON.stringify({ revisionId, state, rendered: document.querySelector('#doc').innerHTML, banner: document.querySelector('#banner').textContent }));
      });
      assert(document.activeElement === window.watchFocus, 'Watch reload stole focus.');
      assert(window.watchPassage.isConnected && Math.abs(window.watchPassage.getBoundingClientRect().top - window.watchTop) <= 1, 'Watch reload moved the passage being read.');
      assert([...document.querySelectorAll('#doc .change-word')].map(mark => mark.textContent).join(' ').trim() === 'and verify image containment', 'Wrong words highlighted.');
      assert(!document.querySelector('#doc .change-highlight'), 'Unchanged blocks highlighted.');
      assert(document.querySelector('#change-count').textContent === '1 change', 'Wrong change count.');
      assert(document.querySelector('#banner').hidden, 'Clean rewrite entered conflict flow.');`),
    { shot: path.join(audit, "watch-highlights.png") },
    evaluate(`window.simplemd.command('toggle-edit'); await waitFor(() => [...document.querySelectorAll('.cm-line .change-word')].some(mark => mark.textContent.includes('image containment')), 'Editor did not highlight the changed words.');`),
    { shot: path.join(audit, "watch-editor.png") },
    evaluate(`window.simplemd.command('mark-seen'); await waitFor(() => document.querySelector('#changes').hidden, 'Mark Seen did not clear marks.');
      assert(!document.querySelector('.cm-line.change-highlight, .cm-line .change-word'), 'Editor marks survived Mark Seen.');`),
    evaluate(`const id = Number(document.querySelector('.document-pane').dataset.documentId);
      assert((await window.simplemd.gitStatus(id)).available, 'Saved file lacks an optimistic Git action.');
      assert(!(await window.simplemd.headChanges(id, true)).available, 'Outside-repo HEAD read succeeded.');
      await window.simplemd.openPath(${quote(other)}, 'read');
      await window.simplemd.openPath(${quote(file)}, 'read');`),
    { nativeMenuState: { path: ['View', 'Show Changes Since Last Commit'], enabled: true, checked: false, tooltip: true } },
    { nativeMenu: ['View', 'Show Changes Since Last Commit'] },
    evaluate(`await waitFor(() => document.querySelector('#toast').textContent.includes('not in a Git repository'), 'Outside-repo Git action did not explain the failure.');`),
    { nativeMenuState: { path: ['View', 'Show Changes Since Last Commit'], enabled: true, checked: false } },
  ], "read", { marker, file, text: after });
  assert.equal(fs.readFileSync(file, "utf8"), after, "Watch or Mark Seen changed source bytes.");
});

for (const away of [false, true]) await test(`m6b-watch-tab-${away ? "unread" : "seen"}`, async () => {
  const file = fixture(`m6b-tab-${away}/plan.md`, "# Plan\n\nBefore\n");
  const other = fixture(`m6b-tab-${away}/other.md`, "# Other\n");
  const name = `m6b-watch-tab-${away ? "unread" : "seen"}`;
  const marker = path.join(root, name, "armed.png");
  const activeNote = (name: string) => `document.querySelector('.document-pane[data-active="true"] [data-element="doc"] h1')?.textContent === ${quote(name)}`;
  await launch(name, file, [
    // Keep host app switches from changing whether Chromium regards the note as being read.
    { debug: { method: "Emulation.setFocusEmulationEnabled", params: { enabled: true } } },
    evaluate(`await waitFor(() => ${activeNote("Plan")}, 'Plan did not open.');`),
    ...(away ? [evaluate(`await window.simplemd.openPath(${quote(other)}, 'read');
      await waitFor(() => ${activeNote("Other")}, 'Companion did not open.');`)] : []),
    { shot: marker },
    evaluate(away ? `await new Promise(resolve => setTimeout(resolve, 300));
      await window.simplemd.openPath(${quote(file)}, 'read');
      await waitFor(() => ${activeNote("Plan")} && document.querySelector('#doc .change-highlight'), 'An update received while away was marked seen.');`
      : `await waitFor(() => document.hasFocus() && !document.hidden && document.querySelector('#doc .change-highlight'), 'Watch marks did not appear in the focused note.');
      await new Promise(resolve => setTimeout(resolve, 1200));
      await window.simplemd.openPath(${quote(other)}, 'read');
      await waitFor(() => ${activeNote("Other")}, 'Companion did not open.');
      await window.simplemd.openPath(${quote(file)}, 'read');
      await waitFor(() => ${activeNote("Plan")} && document.querySelector('#changes').hidden && !document.querySelector('#doc .change-highlight'), 'Returning after reading did not mark seen.');`),
  ], "read", { marker, file, text: "# Plan\n\nAfter\n" });
});

await test("m6b-watch-tab-background-dwell", async () => {
  const name = "m6b-watch-tab-background-dwell";
  const file = fixture(name + "/plan.md", "# Plan\n\nBefore\n");
  const other = fixture(name + "/other.md", "# Other\n");
  const marker = path.join(root, name, "armed.png");
  await launch(name, file, [
    { debug: { method: "Emulation.setFocusEmulationEnabled", params: { enabled: true } } },
    evaluate(`await window.simplemd.openPath(${quote(other)}, 'read');
      await window.simplemd.openPath(${quote(file)}, 'read');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Plan', 'Plan did not reopen.');
      const hasFocus = document.hasFocus.bind(document);
      window.setWatchFocus = focused => {
        document.hasFocus = () => focused && hasFocus();
        window.dispatchEvent(new Event(focused ? 'focus' : 'blur'));
      };
      window.setWatchFocus(false);
      assert(!document.hasFocus() && !document.hidden, 'Plan did not stay visible in the background.');`),
    { shot: marker },
    evaluate(`const plan = Number(document.querySelector('.document-pane').dataset.documentId);
      const other = Number([...document.querySelectorAll('[role=tab]')].find(tab => tab.textContent.includes('other.md')).dataset.documentId);
      await waitFor(() => document.querySelector('#doc .change-highlight'), 'Watch marks did not appear in the background.');
      await new Promise(resolve => setTimeout(resolve, 1200));
      window.setWatchFocus(true);
      assert(document.hasFocus(), 'Plan did not regain focus.');
      await window.simplemd.activateTab(other);
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Other', 'Companion did not open.');
      await window.simplemd.activateTab(plan);
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Plan' && document.querySelector('#doc .change-highlight'),
        'Time spent in the background marked the change seen.');`),
  ], "read", { marker, file, text: "# Plan\n\nAfter\n" });
});

await test("m6b-git-head-highlights", async () => {
  const committed = "# Delivery plan\n\n## Ready\n\nThe foundation is complete.\n\nAn obsolete step.\n\n## Next\n\nReview the export path.\n";
  const current = committed.replace("An obsolete step.\n\n", "").replace("Review the export path.", "Review the export path and verify image containment.");
  const file = fixture("m6b-git/plan.md", committed);
  const dir = path.dirname(file);
  const git = (...args: string[]) => execFileSync("git", args, { cwd: dir, stdio: "pipe" });
  git("init"); git("config", "user.name", "Smoke"); git("config", "user.email", "smoke@example.invalid");
  git("add", "--", file); git("commit", "-m", "fixture"); fs.writeFileSync(file, current);
  const audit = path.resolve(appRoot, "../.audit/m6b"); fs.mkdirSync(audit, { recursive: true });
  await launch("m6b-git-head-highlights", file, [
    evaluate(`const id = Number(document.querySelector('.document-pane').dataset.documentId);
      assert((await window.simplemd.gitStatus(id)).available, 'Git HEAD toggle is unavailable.');`),
    { nativeMenuState: { path: ["View", "Show Changes Since Last Commit"], enabled: true, checked: false } },
    { nativeMenu: ["View", "Show Changes Since Last Commit"] },
    evaluate(`await waitFor(() => document.querySelector('#doc .change-word') && document.querySelector('#doc .change-deleted'), 'Git HEAD changes did not render.');
      assert([...document.querySelectorAll('#doc .change-word')].map(mark => mark.textContent).join(' ').trim() === 'and verify image containment', 'HEAD marked the wrong words.');
      assert(document.querySelector('#change-count').title === 'Since last commit', 'Wrong baseline source.');
      document.querySelector('#next-change').click(); document.querySelector('#previous-change').click();`),
    { shot: path.join(audit, "git-head-highlights.png") },
    evaluate(`window.simplemd.command('toggle-edit'); await waitFor(() => [...document.querySelectorAll('.cm-line .change-word')].some(mark => mark.textContent.includes('image containment')) && document.querySelector('.cm-line.change-deleted-before'), 'Git editor marks did not render.');`),
    { nativeMenu: ["View", "Show Changes Since Last Commit"] },
    evaluate(`await waitFor(() => document.querySelector('#changes').hidden, 'Turning HEAD off kept highlights.');`),
  ]);
  assert.equal(fs.readFileSync(file, "utf8"), current);
});

await test("m6b-drag-export", async () => {
  const source = '# Finished export\n\n![Local](image.png)\n\n<strong>Safe text</strong>\n\n<script>window.bad = true</script>\n';
  const file = fixture("m6b-drag/note.md", source);
  fs.writeFileSync(path.join(path.dirname(file), "image.png"), png);
  const html = path.join(root, "drag-result.html"), pdf = path.join(root, "drag-result.pdf");
  const htmlReceipt = path.join(root, "html-drag.json"), pdfReceipt = path.join(root, "pdf-drag.json");
  await launch("m6b-drag-export", file, [
    { dragExport: { format: "html", target: html, receipt: htmlReceipt } },
    evaluate(`assert(document.querySelector('#drag-export').draggable, 'Finished HTML did not enable dragging.');
      window.simplemd.command('toggle-edit'); await waitFor(() => document.querySelector('.cm-content'), 'Editor did not open.');
      const view = document.querySelector('.cm-content').cmTile.root.view;
      view.dispatch({changes: {from: view.state.doc.length, insert: '\\nEdited export.\\n'}});
      assert(!document.querySelector('#drag-export').draggable, 'An edit left a stale export draggable.');`),
    { dragExport: { format: "pdf", target: pdf, receipt: pdfReceipt } },
  ]);
  const exported = fs.readFileSync(html, "utf8");
  assert(exported.includes('data:image/png;base64,') && exported.includes('<strong>Safe text</strong>'), "HTML drag lost images or safe markup.");
  assert(!/<script\b|src=["']file:/i.test(exported), "Drag HTML retained executable markup or local resource paths.");
  assert.equal(fs.readFileSync(pdf).subarray(0, 5).toString(), "%PDF-");
  for (const receipt of [htmlReceipt, pdfReceipt]) assert(!fs.existsSync(JSON.parse(fs.readFileSync(receipt, "utf8")).file), "Temporary drag export survived normal exit.");
  assert.equal(fs.readFileSync(file, "utf8"), source, "Drag export changed source bytes.");
});

for (const paneCount of [1, 2]) await test(`m6b-highlighted-typing-${paneCount}`, async () => {
  const before = ("# Highlighted plan\n\n" + Array.from({length: 300}, (_, i) => `Paragraph ${i} ` + "Read and verify this change. ".repeat(20)).join("\n\n")).slice(0, 100000);
  const text = before.replace("Paragraph 75 ", "Paragraph XX ");
  const at = text.indexOf("Paragraph XX"); assert(at > 0);
  const file = fixture(`m6b-typing-${paneCount}/plan.md`, before);
  const companion = fixture(`m6b-typing-${paneCount}/companion.md`, text);
  const dir = path.dirname(file);
  const git = (...args: string[]) => execFileSync("git", args, {cwd: dir, stdio: "pipe"});
  git("init"); git("config", "user.name", "Smoke"); git("config", "user.email", "smoke@example.invalid");
  git("add", "--", file); git("commit", "-m", "fixture"); fs.writeFileSync(file, text);
  const steps: Step[] = [{diagnostics: "environment"}, evaluate(`
    await waitFor(() => document.querySelector('.document-pane[data-active="true"] .cm-content'), 'Typing editor did not open.');
    const typingId = Number(document.querySelector('.document-pane[data-active="true"]').dataset.documentId);
    const typingPane = () => document.querySelector('.document-pane[data-document-id="' + typingId + '"]');
    if (${paneCount} === 2) {
      await window.simplemd.openPath(${quote(companion)}, 'edit');
      await waitFor(() => document.querySelector('.document-pane[data-active="true"]')?.dataset.documentPath === ${quote(companion)}, 'Companion tab did not open.');
      await window.simplemd.activateTab(typingId);
      await waitFor(() => typingPane()?.dataset.active === 'true' && typingPane().querySelector('.cm-content'), 'Typing tab did not return.');
      window.simplemd.command('split-panes');
      await waitFor(() => typingPane()?.querySelector('.cm-content')
        && [...document.querySelectorAll('.document-pane')].some(p => p.dataset.documentPath === ${quote(companion)} && p.querySelector('.cm-content')), 'Both document editors did not open.');
    }
    const pane = typingPane();
    const content = pane.querySelector('.cm-content'), view = content.cmTile.root.view;
    window.typingView = view;
    assert(view.state.doc.length === 100000, 'Typing fixture is not 100k.');
    await window.simplemd.focusPane(Number(pane.dataset.paneId));
    await window.simplemd.gitStatus(typingId); window.simplemd.command('toggle-head-changes', typingId);
    view.dispatch({selection: {anchor: ${at}}, scrollIntoView: true}); view.focus();
    await waitFor(() => [...pane.querySelectorAll('.cm-line .change-word')].some(mark => mark.textContent === 'XX'), 'Active editor marks did not render.');
    ${typingProbe}
  `)];
  for (const letter of typingLetters) steps.push(...typingInput(letter, "native"), {wait: 25});
  steps.push({wait: 250}, evaluate(`assert(window.perfCounts.keydown === ${typingLetters.length} && window.perfCounts.beforeinput === ${typingLetters.length}, 'Trusted key count differs.');
    assert(window.typingView.state.doc.toString() === ${quote(text.slice(0, at) + typingLetters + text.slice(at))}, 'Highlighted typing lost text.');`),
    {record: {name: "highlighted", eval: typingRecord}}, evaluate(`window.perfObserver.disconnect();
      const content = document.createElement('textarea'); content.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:1000'; document.body.append(content); content.focus();
      ${typingProbe}`));
  for (const letter of typingLetters) steps.push(...typingInput(letter, "native"), {wait: 25});
  steps.push({wait: 250}, evaluate(`assert(document.querySelector('textarea').value === ${quote(typingLetters)}, 'Control typing lost text.');`), {record: {name: "control", eval: typingRecord}});
  const name = `m6b-highlighted-typing-${paneCount}`;
  await launch(name, file, steps, "edit");
  const records = fs.readFileSync(path.join(root, name, "electron.log"), "utf8").split("\n").filter(line => line.startsWith("smd-perf ")).map(line => JSON.parse(line.slice(9))).filter(record => record.kind === "record");
  const value = (name: string) => records.find(record => record.name === name)?.value;
  const editor = summarizeEventTiming(value("highlighted")), control = summarizeEventTiming(value("control"));
  const frame = 1000 / value("environment").display.displayFrequency;
  const gate = calibratedTyping(editor.keydown.p95, control.keydown.p95, frame, editor.keydown.total);
  const receipt = { paneCount, chars: text.length, trustedKeys: editor.keydown.total, gate, editor, control, records };
  const audit = path.resolve(appRoot, "../.audit/m6b"); fs.mkdirSync(audit, {recursive: true});
  fs.writeFileSync(path.join(audit, `highlighted-typing-${paneCount}.json`), JSON.stringify(receipt, null, 2));
  assert.equal(gate.status, "pass", "Active highlights exceeded the calibrated typing budget.");
  assert.equal(fs.readFileSync(file, "utf8"), text, "Unsaved highlighted typing changed disk bytes.");
});

await test("normal-read-window", async () => {
  const file = fixture("normal-read-window/note.md", note);
  await launch("normal-read-window", file, [
    evaluate(`assert(document.querySelector('#edit').hidden, 'Read intent opened the editor.');
      const settings = (await window.simplemd.ready()).settings;
      for (const key of ['shortcut', 'spacePreview', 'peekPrompted']) assert(!(key in settings), 'Obsolete setting remains: ' + key);
      let rejected = false;
      try { await window.simplemd.openPath(${quote(file)}, 'peek'); } catch { rejected = true; }
      assert(rejected, 'Removed peek intent was accepted.');`),
    { input: { type: "keyDown", keyCode: "Space" } },
    { input: { type: "keyUp", keyCode: "Space" } },
    { wait: 100 },
    { visibility: true },
    { input: { type: "keyDown", keyCode: "Escape" } },
    { input: { type: "keyUp", keyCode: "Escape" } },
    { wait: 100 },
    { visibility: true },
    evaluate(`assert(document.querySelector('#edit').hidden, 'Dismiss keys changed the reading view.');`),
  ]);
});

await test("live-open-defers-read-render", async () => {
  const file = fixture("live-open/note.md", note);
  const previous = process.env.SMD_PERF;
  process.env.SMD_PERF = "1";
  try {
    await launch("live-open-defers-read-render", file, [
      evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)}, 'Live document did not paint.');
        assert(document.querySelector('#edit').dataset.mode === 'live', 'Live mode did not initialize.');
        assert(document.querySelector('.cm-content').cmTile.root.view.state.doc.toString() === ${quote(note)}, 'Live source differs.');`),
      { record: { name: "live-ready", eval: "true" } },
      evaluate(`window.simplemd.command('toggle-edit');
        await waitFor(() => !document.querySelector('#read').hidden && document.querySelector('#doc h1')?.textContent === 'Smoke edit note', 'Read view did not render after Live.');`),
    ], "edit", undefined, 0, "live");
  } finally {
    if (previous === undefined) delete process.env.SMD_PERF;
    else process.env.SMD_PERF = previous;
  }
  const logs = fs.readFileSync(path.join(root, "live-open-defers-read-render/electron.log"), "utf8");
  const ready = logs.indexOf('"name":"live-ready"');
  assert(ready >= 0, "Missing Live readiness record.");
  const firstReadable = logs.indexOf('"marker":"first-readable"');
  assert(firstReadable >= 0 && logs.indexOf('"marker":"tray-ready"') > firstReadable, "Native tray setup delayed the first document paint.");
  assert(!logs.slice(0, ready).includes('"marker":"parse-start"'), "Live initialized an unused full-document render.");
  assert(!logs.slice(0, ready).includes('"marker":"worker-queue"'), "Live started an unused render worker.");
  assert(logs.slice(ready).includes('"marker":"parse-start"'), "Read did not request its render.");
  assert.equal(fs.readFileSync(file, "utf8"), note, "Live-to-read changed the source bytes.");
});

await test("quit-with-late-renderer-markers", async () => {
  const file = fixture("late-markers/first.md", "# First\n");
  const target = fixture("late-markers/second.md", "# Second\n\nA complete read view.\n");
  const previous = process.env.SMD_PERF;
  process.env.SMD_PERF = "1";
  try {
    await launch("quit-with-late-renderer-markers", file, [
      evaluate(`window.simplemd.onDoc(payload => { window.smokeQuitDocumentId = payload.documentId; });
        assert(await window.simplemd.openPath(${quote(target)}, 'read'), 'Second document did not open.');
        await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(target)}, 'Second document did not paint.');
        window.setInterval(() => window.simplemd.perfMarker(window.smokeQuitDocumentId, 'diagrams-ready'), 1);`),
      { menuQuit: true },
    ]);
  } finally {
    if (previous === undefined) delete process.env.SMD_PERF;
    else process.env.SMD_PERF = previous;
  }
  const logs = fs.readFileSync(path.join(root, "quit-with-late-renderer-markers/electron.log"), "utf8");
  assert(logs.includes("quit-worker-stopped"), "Quit did not finish worker cleanup.");
  assert(!logs.includes("TypeError"), "Late markers reached the disposed document registry.");
});

await test("tabs-last-close-late-notifications", async () => {
  const name = "tabs-last-close-late-notifications";
  const file = fixture(`${name}/note.md`, note);
  await launch(name, file, [
    evaluate(`window.closedDocumentId = Number(document.documentElement.dataset.documentId);
      assert(await window.simplemd.closeTab(window.closedDocumentId), 'Last tab did not close.');
      await waitFor(() => !document.querySelector('.document-pane'), 'Closed pane survived.');
      window.simplemd.perfMarker(window.closedDocumentId, 'diagrams-ready');
      window.simplemd.documentReady(window.closedDocumentId);
      window.simplemd.editing(window.closedDocumentId);`),
    { wait: 100 }, { windowCount: 1 }, { visibility: false },
    { nativeMenuState: { path: ['View', 'Show Changes Since Last Commit'], enabled: false, checked: false } },
    evaluate(`await window.simplemd.openPath(${quote(file)}, 'read');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)}, 'Resident window did not reopen after late notifications.');`),
    { windowCount: 1 }, { visibility: true },
  ], "read", undefined, 0, "source", { env: { SMD_PERF: "1" } });
  assert.deepEqual(fs.readFileSync(file), Buffer.from(note));
  assert(!fs.readFileSync(path.join(root, name, 'electron.log'), 'utf8').includes('TypeError'), 'Late notification reached the closed session.');
});

await test("driver-assertion-failure", async () => {
  const file = fixture("driver-check/note.md", note);
  await launch("driver-assertion-failure", file, [
    { assert: "false /* SMOKE_EXPECTED_DRIVER_FAILURE */" },
  ], "read", undefined, 1);
  assert.equal(fs.readFileSync(file, "utf8"), note, "Failed driver changed its source note.");
});

await test("security-links", async () => {
  const file = fixture("security-links/project/note.md", '# Contained links\n\n[Outside](../../outside.md)\n\n![Outside](../../outside.png)\n');
  fs.mkdirSync(path.join(path.dirname(file), ".git"));
  const outside = fixture("security-links/outside.md", "# PRIVATE");
  const escape = path.join(path.dirname(file), "escape.md");
  fs.symlinkSync(outside, escape);
  await launch("security-links", file, [evaluate(`
    await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Contained links', 'Security note did not render.');
    assert(!document.querySelector('#doc a[href]'), 'Climbing link is active.');
    assert(!document.querySelector('#doc img').hasAttribute('src'), 'Climbing image has a URL.');
    assert(await window.simplemd.openLink(${quote('file://' + outside)}) === false, 'Cmd-click file link escaped the root.');
    assert(await window.simplemd.openLink(${quote('file://' + escape)}) === false, 'Symlink link escaped the root.');
    assert(document.querySelector('#doc h1').textContent === 'Contained links', 'Refused link changed the document.');
  `)]);
});

await test("streamed-large-export", async () => {
  const source = '# Full streamed export\n\n' + 'A paragraph with **bold** text. '.repeat(20).concat('\n\n').repeat(600) + '## Final export sentinel\n';
  const file = fixture('streamed-large-export/note.md', source);
  const html = path.join(root, 'streamed-large-export/output.html');
  await launch('streamed-large-export', file, [
    evaluate(`await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Full streamed export', 'Readable prefix did not arrive.');`),
    { html },
  ]);
  assert(fs.readFileSync(html, 'utf8').includes('Final export sentinel'), 'Export stopped at the readable prefix.');
  assert.equal(fs.readFileSync(file, 'utf8'), source, 'Streaming export changed the source.');
});

await test("document-resource-modes", async () => {
  const name = "document-resource-modes";
  const source = '# Resource modes\n\n![Local](assets/pixel.png)\n\n![Public](/images/pixel.png)\n\n![Reference][ref]\n\n[ref]: assets/pixel.png\n\n<picture><source srcset="assets/pixel.png 1x"><img alt="Picture"></picture>\n\n![Climb](../../outside.png)\n\n' +
    (process.platform === "win32" ? "" : "![Escape](escape.png)\n");
  const file = fixture(`${name}/project/docs/note.md`, source);
  fixture(`${name}/project/astro.config.mjs`, "");
  const local = fixture(`${name}/project/docs/assets/pixel.png`, "");
  const publicImage = fixture(`${name}/project/public/images/pixel.png`, "");
  const outside = fixture(`${name}/outside.png`, "");
  for (const image of [local, publicImage, outside]) fs.writeFileSync(image, png);
  if (process.platform !== "win32") fs.symlinkSync(outside, path.join(path.dirname(file), "escape.png"));
  const pdf = path.join(root, name, "output.pdf");
  const html = path.join(root, name, "output.html");
  const loaded = (scope: string, alts: string[]) => alts.map(alt =>
    `document.querySelector('${scope} img[alt="${alt}"]')?.naturalWidth === 1`).join(" && ");
  const blocked = (scope: string) => process.platform === "win32" ? "" :
    `const escape = document.querySelector('${scope} img[alt="Escape"]'); await escape.decode().catch(() => {}); assert(escape.naturalWidth === 0, 'Symlink image loaded');`;
  await launch(name, file, [
    evaluate(`await waitFor(() => ${loaded("#doc", ["Local", "Public", "Reference", "Picture"])}, 'Read images did not load');
      ${blocked("#doc")}
      assert(!document.querySelector('#doc img[alt="Climb"]').hasAttribute('src'), 'A climbing image kept its URL');
      assert((await navigator.permissions.query({ name: 'geolocation' })).state === 'denied', 'Geolocation permission was not denied');
      assert(typeof window.require === 'undefined' && !window.simplemd.onPrintDoc, 'Document renderer exposes extra capabilities');
      window.simplemd.command('mode-live');`),
    evaluate(`await waitFor(() => ${loaded("#edit", ["Local", "Public", "Reference"])}, 'Live widgets did not load');
      ${process.platform === "win32" ? "" : "await waitFor(() => [...document.querySelectorAll('#edit .cm-image-missing')].some(node => node.textContent === 'Escape'), 'Live widget did not refuse the symlink');"}
      window.simplemd.command('mode-split');`),
    evaluate(`await waitFor(() => ${loaded("#preview", ["Local", "Public", "Reference", "Picture"])}, 'Side by side images did not load');
      ${blocked("#preview")}`),
    { pdf }, { html },
    evaluate(`window.simplemd.command('new');
      await waitFor(() => document.documentElement.dataset.documentPainted === '', 'Untitled editor did not open');
      window.simplemd.command('mode-source');
      await waitFor(() => document.querySelector('#edit').dataset.mode === 'source' && document.querySelector('#edit .cm-content')?.getAttribute('contenteditable') === 'true', 'Untitled editor is not ready');
      document.querySelector('#edit .cm-content').focus();`),
    { paste: "![Untitled](assets/pixel.png)" },
    evaluate(`await waitFor(() => editorText().includes('assets/pixel.png'), 'Untitled image source was not entered');
      window.simplemd.command('mode-read');
      await waitFor(() => document.querySelector('#doc img[alt="Untitled"]'), 'Untitled image was not displayed');
      assert(!document.querySelector('#doc img[alt="Untitled"]').hasAttribute('src'), 'Untitled image resolves against the app');`),
    { noSavePrompt: true },
  ]);
  assert(fs.readFileSync(pdf).includes("/Subtype /Image"), "PDF did not contain a local image.");
  const exported = fs.readFileSync(html, "utf8");
  assert(exported.includes("data:image/png;base64," + png.toString("base64")), "HTML did not embed the local images.");
  assert(!exported.includes("file:"), "HTML export retained a local file URL.");
  assert.equal(fs.readFileSync(file, "utf8"), source);
});

if (process.platform !== "win32") await test("document-resource-document-alias", async () => {
  const name = "document-resource-document-alias";
  const file = fixture(name + "/project/docs/note.md", "# Alias target\n\nLiteral { brace.\n\n![Pixel](/images/pixel.png)\n");
  fixture(name + "/project/astro.config.mjs", "");
  fs.writeFileSync(fixture(name + "/project/public/images/pixel.png", ""), png);
  const alias = fixture(name + "/aliases/alias.mdx", "");
  fs.unlinkSync(alias);
  fs.symlinkSync(path.dirname(file), path.join(path.dirname(alias), "docs"));
  fs.symlinkSync("docs/note.md", alias);
  const check = evaluate(`await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Alias target', 'Alias content did not mount');
    assert(!document.querySelector('#doc .mdx-error'), 'Alias used the wrong parser');
    assert(document.documentElement.dataset.documentPath === ${quote(alias)}, 'Alias opening changed the display path');
    await waitFor(() => document.querySelector('#doc img[alt="Pixel"]')?.naturalWidth === 1, 'Alias lost its project image');`);
  await launch(name, alias, [
    check,
    evaluate(`assert(await window.simplemd.openPath(${quote(file)}), 'Opening the target failed');
      assert(document.querySelectorAll('[role=tab]').length === 1, 'Target opened a second tab');
      assert(document.documentElement.dataset.documentPath === ${quote(alias)}, 'Target open changed the display path');`),
  ]);
  const requested = fixture(name + "/requested.md", "# Requested\n");
  await launch(name + "-pin", requested, [
    evaluate(`await waitFor(() => [...document.querySelectorAll('[role=tab]')].some(tab => tab.title === ${quote(alias)}), 'Alias pin did not restore');
      [...document.querySelectorAll('[role=tab]')].find(tab => tab.title === ${quote(alias)}).click();`),
    check,
  ], "read", undefined, 0, "source", { prepare: profile => fs.writeFileSync(path.join(profile, "settings.json"), JSON.stringify({ pinnedPaths: [alias] })) });
});

await test("document-resource-remote", async () => {
  const name = "document-resource-remote";
  const hits = new Set<string>();
  const server = Bun.serve({
    hostname: "127.0.0.1", port: 0,
    fetch(request) {
      hits.add(new URL(request.url).pathname);
      return new Response(new Uint8Array(png), { headers: { "Content-Type": "image/png", "Cache-Control": "no-store" } });
    },
  });
  try {
    const roots = ["http://", "Http://", "HTTP://", "hTtP://", "http:/", "HTTP:/", "http:", "HTTP:", "http:///", "http:////"];
    const text = roots.map((scheme, i) => {
      const url = `${scheme}127.0.0.1:${server.port}/${i}.png`;
      return i % 3 === 0 ? `![Remote ${i}](${url})`
        : i % 3 === 1 ? `<img alt="Remote ${i}" src="${url}">`
        : `<picture><source srcset="${url} 1x"><img alt="Remote ${i}"></picture>`;
    }).join("\n\n");
    const file = fixture(`${name}/note.md`, text);
    const html = path.join(root, name, "offline.html");
    const pdf = path.join(root, name, "offline.pdf");
    await launch(name + "-off", file, [evaluate(`
      await waitFor(() => document.querySelectorAll('#doc img').length === ${roots.length}, 'Remote fixtures did not render');
      assert(!document.querySelector('#doc img[src], #doc source[srcset]'), 'A disabled remote resource retained a URL');
    `), { pdf }, { html }], "read", undefined, 0, "source", {
      prepare: profile => fs.writeFileSync(path.join(profile, "config"), "remote-images = false\n"),
    });
    assert.equal(hits.size, 0, "A remote request reached the server with remote images off.");
    assert(!fs.readFileSync(html, "utf8").includes("127.0.0.1"), "Offline HTML export retained a remote resource.");
    await launch(name + "-on", file, [evaluate(`
      await waitFor(() => {
        const images = [...document.querySelectorAll('#doc img')];
        return images.length === ${roots.length} && images.every(image => image.naturalWidth === 1);
      }, 'One or more enabled remote spellings did not load');
    `)]);
    assert.equal(hits.size, roots.length, "One or more remote URLs never reached the server.");
  } finally { server.stop(true); }
});

await test("pdf-image-timeout", async () => {
  const name = "pdf-image-timeout";
  let requests = 0;
  let respond!: () => void;
  const held = new Promise<void>(resolve => { respond = resolve; });
  const server = Bun.serve({
    hostname: "127.0.0.1", port: 0, idleTimeout: 0,
    async fetch() {
      requests++;
      await held;
      return new Response(new Uint8Array(png), { headers: { "Content-Type": "image/png", "Cache-Control": "no-store" } });
    },
  });
  const text = `# PDF image timeout\n\n![Remote](http://127.0.0.1:${server.port}/slow.png)\n`;
  const file = fixture(`${name}/note.md`, text);
  const pdf = path.join(root, name, "output.pdf");
  try {
    await launch(name, file, [
      { savePath: pdf },
      evaluate(`const id = Number(document.documentElement.dataset.documentId);
        await window.simplemd.exportPdf(${quote(text)}, id);`),
    ], "edit");
    assert(requests > 0, "Print preview never requested the remote image.");
    const pdftotext = Bun.which("pdftotext");
    assert(pdftotext, "Install pdftotext to verify the PDF and missing-image notice.");
    const printed = execFileSync(pdftotext, [pdf, "-"], { encoding: "utf8" });
    assert(printed.includes("PDF image timeout") && printed.includes("Image unavailable: Remote"), "PDF lost text or omitted the missing-image notice.");
  } finally {
    respond();
    server.stop(true);
  }
});

await test("security-export", async () => {
  const file = fixture("security-export/project/note.md", '# Export containment\n\n[Local](next.md)\n\n<picture><source srcset="pixel.png 1x"><img src="pixel.png"></picture>\n\n![Missing](missing.png)\n\n![Unsupported](image.tiff)\n\n![Escape](escape.png)\n');
  const dir = path.dirname(file);
  fs.mkdirSync(path.join(dir, ".git"));
  fs.writeFileSync(path.join(dir, "pixel.png"), png);
  fs.writeFileSync(path.join(dir, "image.tiff"), "unsupported");
  const secret = fixture("security-export/private.png", "PRIVATE_IMAGE_BYTES");
  fs.symlinkSync(secret, path.join(dir, "escape.png"));
  const html = path.join(root, "security-export/output.html");
  await launch("security-export", file, [evaluate(`
    await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Export containment', 'Export note did not render.');
    await waitFor(() => document.querySelector('#doc picture img')?.naturalWidth > 0, 'Local srcset image did not load.');
  `), { html }]);
  const exported = fs.readFileSync(html, "utf8");
  assert(!exported.includes('file:'), 'Export leaked absolute local URLs.');
  assert(exported.includes('data:image/png;base64,' + png.toString('base64')), 'Local srcset candidate was not embedded.');
  assert(!exported.includes(Buffer.from('PRIVATE_IMAGE_BYTES').toString('base64')), 'Export read a symlink outside the root.');
  const logs = fs.readFileSync(path.join(root, 'security-export/electron.log'), 'utf8');
  assert(logs.includes('skipped export image'), 'Skipped images did not produce warnings.');
});

await test("split-prepared-blocks", async () => {
  const file = fixture("split-prepared-blocks/note.md", "# Prepared split\n\nReadable preview.\n");
  await launch("split-prepared-blocks", file, [
    evaluate(`assert(document.querySelector('#edit').dataset.mode === 'split', 'Side by side did not initialize.');
      assert(document.querySelector('#preview h1')?.textContent === 'Prepared split', 'Prepared blocks did not mount.');
      assert(document.querySelector('.cm-content'), 'The source editor did not mount.');`),
  ], "edit", undefined, 0, "split");
  const logs = fs.readFileSync(path.join(root, "split-prepared-blocks/electron.log"), "utf8");
  assert(!logs.includes("render-done"), "Side by side initialization requested a second full render.");
});

await test("mdx-ranges-only", async () => {
  const file = fixture("mdx-ranges-only/note.mdx", '# Ranges only\n\n<Widget value={1} />\n');
  await launch("mdx-ranges-only", file, [
    evaluate(`await waitFor(() => document.querySelector('.cm-content'), 'Source MDX did not open.');
      await window.simplemd.setSettings({ mode: 'live' });
      assert(await window.simplemd.openPath(${quote(file)}, 'edit'), 'Live MDX did not reopen.');
      window.simplemd.command('mode-source');`),
    ...appendCharacter('!'),
    { wait: 500 },
    evaluate("window.simplemd.command('mode-live');"),
    ...appendCharacter('?'),
    { wait: 500 },
  ], "edit");
  const logs = fs.readFileSync(path.join(root, 'mdx-ranges-only/electron.log'), 'utf8');
  assert((logs.match(/doc-sent name=note.mdx blocks=0 intent=edit/g) ?? [] ).length === 1, 'Focusing existing MDX reopened or fully rendered it.');
  assert(logs.split('mdx-ranges-done').length >= 3, 'Source and Live did not request ranges.');
  assert(!logs.includes('render-done'), 'Source or Live requested a full MDX render.');
});

await test("render-links-pdf", async () => {
  fs.mkdirSync(path.join(root, ".git"), { recursive: true });
  const source = "# Smoke render alpha\n\n## [Introduction](https://example.com)\n\n[Jump](#introduction)\n\n![image](image%20%231.png)\n\n[Next](../beta/note%20%231.md#target-section)\n\n```ts\nconst smoke = 42;\n```\n\nInline $E=mc^2$.\n\n```mermaid\ngraph LR\nStart-->Finish\n```\n\n<script>window.smokeInjected = true</script>\n\n[unsafe](javascript:alert(1))\n";
  const alpha = fixture("alpha/note.md", source);
  const beta = fs.realpathSync.native(fixture("beta/note #1.md", "# Smoke render beta\n\n![image](image%20%231.png)\n\n" + "Before the target.\n\n".repeat(40) + "## Target section\n\n" + "After the target.\n\n".repeat(30)));
  fs.writeFileSync(path.join(root, "alpha/image #1.png"), png);
  fs.writeFileSync(path.join(root, "beta/image #1.png"), png);
  const pdf = path.join(root, "render-links-pdf/output.pdf");
  const html = path.join(root, "render-links-pdf/output.html");
  await launch("render-links-pdf", alpha, [
    evaluate(`await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Smoke render alpha', 'Initial note did not render.');
      assert(document.documentElement.dataset.firstReadable === ${quote(alpha)}, 'First-readable marker is missing.');
      assert(document.querySelector('#edit').hidden, 'Reading view opened an editor.');
      await waitFor(() => document.querySelector('#doc .shiki'), 'Shiki code did not render.');
      assert(document.querySelector('#doc .katex'), 'KaTeX did not render.');
      assert(document.querySelector('#doc #user-content-introduction'), 'Linked heading has no matching fragment target.');
      await waitFor(() => document.querySelector('#doc .diagram svg'), 'Pele diagram did not render.');
      await waitFor(() => document.querySelector('#doc img')?.naturalWidth > 0, 'Relative image with a hash in its filename did not load.');
      assert(!document.querySelector('#doc script, #doc [onerror]'), 'Raw HTML became active DOM.');
      assert(!window.smokeInjected, 'Raw Markdown script executed.');
      assert(!document.querySelector('#doc a[href^="javascript:"]'), 'Unsafe link became clickable.');
      assert(typeof window.require === 'undefined', 'Renderer has Node require.');
      await waitFor(() => !document.querySelector('#read').inert && !document.querySelector('#edit').inert && document.documentElement.dataset.documentPainted === ${quote(alpha)}, 'Initial note transition did not finish.', 30000);
      document.querySelector('#doc a[href*="note%20%231.md"]').click();
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Smoke render beta' && document.documentElement.dataset.documentPainted === ${quote(beta)} && !document.querySelector('#read').inert && !document.querySelector('#edit').inert, 'Encoded Markdown link did not commit.', 30000);
      await waitFor(() => document.querySelector('#read-scroll').scrollTop > 500, 'Cross-file fragment did not scroll.');
      const targetTop = document.querySelector('#doc #user-content-target-section').getBoundingClientRect().top;
      const viewport = document.querySelector('#read-scroll').getBoundingClientRect();
      assert(targetTop >= viewport.top && targetTop < viewport.top + 100, 'Cross-file heading is not at the viewport start.');
      await waitFor(() => document.querySelector('#doc img')?.naturalWidth > 0, 'Image did not resolve after navigation.');
      assert(document.querySelector('#doc img').src.includes('/beta/'), 'Navigation kept the previous image base path.');
      window.simplemd.command('nav-back');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Smoke render alpha' && !document.querySelector('#edit').inert, 'Back navigation failed.');
      window.simplemd.command('nav-forward');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Smoke render beta' && !document.querySelector('#edit').inert, 'Forward navigation failed.');
      window.simplemd.command('nav-back');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Smoke render alpha' && !document.querySelector('#edit').inert, 'Return to export note failed.');`),
    { pdf },
    { html },
  ]);
  assert.equal(fs.readFileSync(alpha, "utf8"), source, "Reading or navigation changed the source note.");
  assert.equal(fs.readFileSync(pdf).subarray(0, 5).toString(), "%PDF-", "PDF output is invalid.");
  const pdftotext = Bun.which("pdftotext");
  assert(pdftotext, "Install pdftotext to verify PDF content. The smoke does not treat a PDF header as rendering proof.");
  const extracted = Bun.spawnSync([pdftotext, pdf, "-"]);
  assert.equal(extracted.exitCode, 0, "PDF text extraction failed.");
  const text = extracted.stdout.toString();
  assert(text.includes("Smoke render alpha") && text.includes("smoke") && text.includes("Start") && text.includes("Finish"), "PDF is missing note, code or diagram content.");
  const pdfimages = Bun.which("pdfimages");
  assert(pdfimages, "pdfimages is required to verify the exported local image.");
  const images = Bun.spawnSync([pdfimages, "-list", pdf]);
  assert.equal(images.exitCode, 0, "PDF image inspection failed.");
  assert(/^\s*\d+\s+\d+\s+image\s+/m.test(images.stdout.toString()), "PDF omitted the local image.");
  const exported = fs.readFileSync(html, "utf8");
  assert(exported.includes("Smoke render alpha") && exported.includes("shiki") && exported.includes("katex"), "HTML omitted rendered note content.");
  assert(/<svg\b/.test(exported) && !/<pre class="mermaid"/.test(exported), "HTML retained Mermaid source instead of its SVG.");
  assert(exported.includes(`data:image/png;base64,${png.toString("base64")}`), "HTML did not embed the exact local image bytes.");
  assert(!/\bsrc=["']file:/i.test(exported), "HTML still depends on local image paths.");
  assert(!exported.includes("url(fonts/") && /url\(data:font\/woff2;base64,[A-Za-z0-9+/=]+\)/.test(exported), "HTML font embedding is incomplete.");
  assert(!/<script\b/i.test(exported), "Static HTML export contains an active script.");
});

await test("print-pagination", async () => {
  const name = "print-pagination";
  const rows = Array.from({ length: 80 }, (_, i) => `ROW${String(i).padStart(3, "0")}`);
  const lines = Array.from({ length: 120 }, (_, i) => `CODE${String(i).padStart(3, "0")}`);
  const source = [
    "# Pagination fixture", ...Array.from({ length: 15 }, (_, i) => `Before heading ${i}.`),
    "## Keep this heading", "The following paragraph. [Reference link](https://example.org/print-target)",
    ["| Table heading | Detail |", "| --- | --- |", ...rows.map((row, i) => `| ${row} | ${i === 20 ? "long".repeat(100) + "CELLEND" : "Entry"} |`)].join("\n"),
    "```text\n" + lines.join("\n") + "\n" + "wide".repeat(130) + "CODEEND\n```", "End of the note.",
  ].join("\n\n");
  const pdfText = (file: string) => {
    const pdftotext = Bun.which("pdftotext");
    if (pdftotext) return execFileSync(pdftotext, [file, "-"], { encoding: "utf8" }).split("\f").filter(Boolean);
    assert(process.platform === "darwin" && Bun.which("swift"), "Install pdftotext or use macOS PDFKit to verify pagination.");
    const reader = fixture(`${name}/read-pdf.swift`, `
import Foundation
import PDFKit
let document = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
let pages = (0..<document.pageCount).map { document.page(at: $0)?.string ?? "" }
FileHandle.standardOutput.write(try JSONEncoder().encode(pages))
`);
    return JSON.parse(execFileSync("swift", [reader, file], { encoding: "utf8" })) as string[];
  };
  for (const size of ["letter", "a4"]) {
    const run = `${name}-${size}`;
    const file = fixture(`${run}/note.md`, source);
    const pdf = path.join(root, run, "output.pdf");
    await launch(run, file, [{ pdf }], "read", undefined, 0, "source", {
      prepare: profile => fs.writeFileSync(path.join(profile, "config"), `paper-size = ${size}\ncontent-width = 40\n`),
    });
    const pages = pdfText(pdf).map(page => page.replaceAll(/\s+/g, " "));
    const heading = pages.find(page => page.includes("Keep this heading"));
    assert(heading?.includes("The following paragraph."), `${size}: orphan heading.`);
    assert(pages.filter(page => page.includes("Table heading")).length >= 2, `${size}: table headers did not repeat.`);
    const text = pages.join(" ");
    for (const marker of [...rows, ...lines, "CELLEND", "CODEEND", "End of the note."]) {
      assert(text.includes(marker), `${size}: missing or clipped ${marker}.`);
    }
    assert(pages.every(page => page.trim()), `${size}: empty page.`);
    assert(pages.length <= 10, `${size}: narrow table columns caused excessive pagination.`);
    assert(fs.readFileSync(pdf).includes("https://example.org/print-target"), `${size}: link annotation missing.`);
  }
});

await test("github-theme-images", async () => {
  const name = "github-theme-images";
  fixture(`${name}/dark.svg`, '<svg xmlns="http://www.w3.org/2000/svg" width="13" height="13"><rect width="13" height="13" fill="black"/></svg>');
  fixture(`${name}/light.svg`, '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17"><rect width="17" height="17" fill="white"/></svg>');
  const source = '# Theme images\n\n<picture><source media="(prefers-color-scheme: dark)" srcset="dark.svg"><source media="(prefers-color-scheme: light)" srcset="light.svg"><img src="light.svg" alt="picture"></picture>\n\n![dark](dark.svg#gh-dark-mode-only) ![light](light.svg#gh-light-mode-only)\n';
  const file = fixture(`${name}/note.md`, source);
  await launch(name, file, [evaluate(`
    await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)}, 'Theme fixture did not open.');
    for (const theme of ['light', 'dark', 'light']) {
      await window.simplemd.setSettings({ theme });
      await waitFor(() => document.documentElement.dataset.theme === theme, 'App theme did not update.');
      const picture = document.querySelector('#doc picture img');
      await waitFor(() => picture.currentSrc && new URL(picture.currentSrc).pathname.endsWith('/' + theme + '.svg') && picture.naturalWidth === (theme === 'dark' ? 13 : 17), 'Picture did not load the app theme source.');
      assert((getComputedStyle(document.querySelector('#doc img[alt="dark"]')).display !== 'none') === (theme === 'dark'), 'Dark fragment visibility disagrees with app theme.');
      assert((getComputedStyle(document.querySelector('#doc img[alt="light"]')).display !== 'none') === (theme === 'light'), 'Light fragment visibility disagrees with app theme.');
    }
  `)]);
  assert.equal(fs.readFileSync(file, "utf8"), source, "Theme changes changed the source note.");
});

await test("author-html", async () => {
  fixture("author/site/astro.config.mjs", "");
  const publicImage = path.join(root, "author/site/public/images/pixel.png");
  fs.mkdirSync(path.dirname(publicImage), { recursive: true });
  fs.writeFileSync(publicImage, png);
  const file = fixture("author/site/docs/note.md", `# Author HTML

<details id="more" open class="mermaid" style="display:none" data-evil="yes">
<summary>More</summary>

**Inside**

- [x] Safe task

~~~ts
const safe = 1
~~~

$x^2$

</details>

[More](#more)

![Local](/images/pixel.png)

<img alt="raw" src="/images/pixel.png" onerror="window.authorExecuted=true">
<img alt="blocked" src="file:///tmp/secret.png">
<img alt="remote" src="https://example.invalid/remote.png">
<pre class="mermaid" data-evil="yes">fake</pre>
<script>window.authorExecuted = true</script>
`);
  const pdf = path.join(root, "author-html/output.pdf");
  const html = path.join(root, "author-html/output.html");
  await launch("author-html", file, [
    evaluate(`await waitFor(() => document.querySelector('#doc details:not(.frontmatter) strong')?.textContent === 'Inside', 'Raw wrapper lost its Markdown children.');
      const doc = document.querySelector('#doc');
      await waitFor(() => doc.querySelector('details .shiki'), 'Nested Shiki code did not render.');
      assert(doc.querySelector('details .shiki') && doc.querySelector('details .katex') && doc.querySelector('details input[type="checkbox"]:enabled'), 'Author policy removed generated nodes.');
      assert(!doc.querySelector('script, style, [data-evil], [onerror], .mermaid') && !window.authorExecuted, 'Author content gained generated privileges.');
      assert(doc.querySelector('details').id === 'user-content-more' && doc.querySelector('a[href="#user-content-more"]'), 'Author IDs and fragments disagree.');
      assert(!doc.querySelector('img[alt="blocked"]').hasAttribute('src'), 'Author file URL survived.');
      await waitFor(() => [...doc.querySelectorAll('img[alt="Local"], img[alt="raw"]')].every(image => image.naturalWidth > 0), 'Astro root images did not load.');
      assert(doc.querySelector('img[alt="Local"]').src.includes('/site/public/images/'), 'Root image used the wrong ancestor.');
      assert(doc.querySelector('img[alt="remote"]').getAttribute('src') === 'https://example.invalid/remote.png', 'Remote images are not enabled by default.');
      window.simplemd.command('preferences');`),
    { settings: [evaluate(`await waitFor(() => document.querySelector('#remote-images') && !document.querySelector('#remote-images').disabled, 'Settings did not open.');
      assert((await window.simplemdSettings.get()).settings.remoteImages, 'Remote images are not on by default.');
      await window.simplemdSettings.set({ remoteImages: false });`)] },
    evaluate(`await waitFor(() => { const image = document.querySelector('#doc img[alt="remote"]'); return image && !image.hasAttribute('src'); }, 'Remote image remains enabled.');
      assert(!(await window.simplemd.ready()).settings.remoteImages, 'Remote image preference did not persist.');`),
    { pdf },
    { html },
  ]);
  assert.equal(fs.readFileSync(pdf).subarray(0, 5).toString(), "%PDF-");
  const exported = fs.readFileSync(html, "utf8");
  assert(/<details\b(?=[^>]*\bid="user-content-more")(?=[^>]*\bopen="")/.test(exported) && exported.includes("<strong>Inside</strong>"), "HTML export lost the sanitized author wrapper.");
  assert(exported.includes('href="#user-content-more"') && exported.includes('type="checkbox"') && exported.includes('class="shiki') && exported.includes('class="katex"'), "HTML export lost fragments or generated markup.");
  assert(!/<script\b|\bonerror=|data-evil=|src=["'](?:file:|https?:)/i.test(exported), "HTML export retained blocked author markup or resource URLs.");
  const pdftotext = Bun.which("pdftotext");
  assert(pdftotext, "pdftotext is required to verify the sanitized PDF content.");
  const extracted = Bun.spawnSync([pdftotext, pdf, "-"]);
  assert.equal(extracted.exitCode, 0);
  assert(extracted.stdout.toString().includes("Inside") && extracted.stdout.toString().includes("Safe task"), "PDF export lost the sanitized author wrapper content.");
});

await test("edit-modes-undo-save", async () => {
  const file = fixture("edit/note.md", note);
  await launch("edit-modes-undo-save", file, [
    evaluate(`await waitFor(() => document.querySelector('.cm-content'), 'CLI edit did not open CodeMirror.');
      for (const mode of ['live', 'split', 'source']) {
        document.querySelector('[data-mode="' + mode + '"][aria-pressed]').click();
        await waitFor(() => document.querySelector('#edit').dataset.mode === mode, 'Mode did not switch to ' + mode);
        if (mode === 'split') await waitFor(() => document.querySelector('#preview h1')?.textContent === 'Smoke edit note', 'Split preview did not render the current note.');
      }
      assert(document.querySelector('#dirty').hidden, 'Changing modes dirtied the source.');`),
    ...appendCharacter("!"),
    evaluate(`window.simplemd.command('undo');
      await waitFor(() => !editorText().includes('!'), 'Undo did not remove the edit.');
      window.simplemd.command('redo');
      await waitFor(() => editorText().endsWith('!'), 'Redo did not restore the edit.');
      window.simplemd.command('save');
      await waitFor(() => document.querySelector('#dirty').hidden, 'Save did not acknowledge the current text.');`),
  ], "edit");
  assert.equal(fs.readFileSync(file, "utf8"), `${note}!`, "Saved bytes differ from the edited note.");
});

await test("autosave-persist", async () => {
  const file = fixture("autosave/note.md", note);
  await launch("autosave-persist", file, [
    evaluate(`await waitFor(() => document.querySelector('.cm-content'), 'Editor did not open.');
      await window.simplemd.setSettings({ autosave: true });`),
    ...appendCharacter("!"),
    evaluate("await waitFor(() => document.querySelector('#dirty').hidden, 'Autosave did not acknowledge the edit.');"),
  ], "edit");
  assert.equal(fs.readFileSync(file, "utf8"), `${note}!`, "Autosave did not persist the edited bytes.");
});

await test("settings-menu-quit", async () => {
  const name = "settings-menu-quit";
  const file = fixture(`${name}/note.md`, note);
  await launch(name, file, [
    evaluate(`window.simplemd.command('preferences');`),
    { settings: [evaluate(`await window.simplemdSettings.set({ theme: 'light' });
      await waitFor(() => !matchMedia('(prefers-color-scheme: dark)').matches, 'Light setting did not change appearance.');
      await window.simplemdSettings.set({ theme: 'dark', mode: 'split', readingFontFamily: 'Charter', contentWidth: 100, autosave: true, spellcheck: false });
      await waitFor(() => matchMedia('(prefers-color-scheme: dark)').matches, 'Dark setting did not change appearance.');`),
      { shot: path.join(root, name, "settings.png") },
    ] },
    evaluate(`await waitFor(() => document.querySelector('[data-mode="split"]').getAttribute('aria-pressed') === 'true', 'Editing default did not apply.');
      await waitFor(() => document.querySelector('#preview h1')?.textContent === 'Smoke edit note', 'Side by side did not render after Settings.');`),
    { menuQuit: true },
  ], "edit");
  const { parseConfig } = await import("../src/shared/config");
  const saved = parseConfig(fs.readFileSync(path.join(root, name, "profile/config"), "utf8")).settings;
  assert.equal(saved.theme, "dark");
  assert.equal(saved.mode, "split");
  assert.equal(saved.readingFontFamily, "Charter");
  assert.equal(saved.contentWidth, 100);
  assert.equal(saved.autosave, true);
  assert.equal(saved.spellcheck, false);
  const state = JSON.parse(fs.readFileSync(path.join(root, name, "profile/settings.json"), "utf8"));
  assert(!('theme' in state) && !('mode' in state), 'User settings remain in settings.json.');
  assert.equal(fs.readFileSync(file, "utf8"), note, "Settings or menu quit changed the note.");
});

await test("cache-same-stat", async () => {
  const before = "# Cache BEFORE\n";
  const after = "# Cache AFTER!\n";
  assert.equal(before.length, after.length);
  const alpha = fixture("cache/alpha.md", before);
  const timestamp = new Date("2020-01-02T03:04:05.000Z");
  fs.utimesSync(alpha, timestamp, timestamp);
  const beta = fixture("cache/beta.md", "# Cache other note\n");
  const marker = path.join(root, "cache-same-stat", "armed.png");
  await launch("cache-same-stat", alpha, [
    evaluate(`assert(document.querySelector('#doc h1')?.textContent === 'Cache BEFORE', 'Cache fixture did not open.');
      await window.simplemd.openPath(${quote(beta)}, 'read');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Cache other note', 'Second cache fixture did not open.');`),
    { shot: marker },
    evaluate(`await new Promise(resolve => setTimeout(resolve, 250));
      await window.simplemd.openPath(${quote(alpha)}, 'read');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Cache AFTER!', 'Same-size, same-mtime replacement returned cached content.');`),
  ], "read", { marker, file: alpha, text: after, preserveTimes: true });
  assert.equal(fs.readFileSync(alpha, "utf8"), after);
});

await test("mdx-editing", async () => {
  const source = '\uFEFFimport Widget from "./widget"\r\n\r\n# Smoke MDX\r\n\r\n<Card value={1}>\r\n\r\n**inside** and $x$\r\n\r\n![inside](missing.png)\r\n\r\n</Card>\r\n\r\nOutside.\n';
  const file = fixture("mdx-editing/note.mdx", source);
  await launch("mdx-editing", file, [
    evaluate(`await waitFor(() => document.querySelector('.cm-content[contenteditable="true"]'), 'MDX did not enter editing.');
      const v = document.querySelector('.cm-content').cmTile.root.view;
      window.mdxView = v;
      assert(document.querySelector('.cm-mdx-esm'), 'ESM syntax is not highlighted.');
      assert(document.querySelector('.cm-mdx-tag-name'), 'JSX syntax is not highlighted.');
      for (const mode of ['live', 'source', 'split']) {
        window.simplemd.command('mode-' + mode);
        await waitFor(() => document.querySelector('#edit').dataset.mode === mode, 'MDX mode did not switch.');
        if (mode === 'live') {
          assert(document.querySelector('.cm-content').textContent.includes('**inside** and $x$'), 'Live hid markers inside JSX.');
          assert(!document.querySelector('.cm-rendered, .cm-image, .cm-math-inline'), 'Live made a widget inside JSX.');
        }
      }
      await waitFor(() => document.querySelector('#preview .mdx-component'), 'Component box did not render.');
      const at = v.state.doc.toString().indexOf('value={1}') + 8;
      v.dispatch({ changes: { from: at, insert: '0' }, userEvent: 'input.type' });
      assert(v.state.doc.toString().includes('value={10}'), 'Edit inside MDX failed.');
      window.simplemd.command('mode-live');
      await waitFor(() => document.querySelector('#edit').dataset.mode === 'live', 'Live did not return after editing.');
      await new Promise(resolve => setTimeout(resolve, 300));
      assert(document.querySelector('.cm-content').textContent.includes('**inside** and $x$'), 'Reparse hid markers inside edited JSX.');
      assert(!document.querySelector('.cm-rendered, .cm-image, .cm-math-inline'), 'Reparse made a widget inside JSX.');`),
    { save: true },
    ...appendCharacter("!"),
    { save: true },
    evaluate(`window.simplemd.command('toggle-edit');
      await waitFor(() => !document.querySelector('#read').hidden, 'MDX did not enter read view.');
      await waitFor(() => document.querySelector('#doc .mdx-label')?.textContent === 'Card', 'Read component label is missing.');
      assert(!document.querySelector('#doc').textContent.includes('import Widget'), 'ESM is visible in read view.');`),
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(source.replace('value={1}', 'value={10}') + '!'), 'MDX edits changed untouched bytes.');
});

await test("mdx-invalid-recovery", async () => {
  const source = '# Stable MDX\n\n<Widget />\n\nOutside.\n';
  const file = fixture("mdx-invalid-recovery/note.mdx", source);
  await launch("mdx-invalid-recovery", file, [
    evaluate(`await waitFor(() => document.querySelector('.cm-content'), 'MDX editor did not open.');
      window.simplemd.command('mode-split');
      await waitFor(() => document.querySelector('#preview .mdx-component'), 'Good preview is missing.');
      const v = document.querySelector('.cm-content').cmTile.root.view;
      window.mdxView = v;
      v.dispatch({ changes: { from: v.state.doc.length, insert: '\\n\\n<Broken value={' }, userEvent: 'input.paste' });
      await waitFor(() => document.querySelector('#preview .mdx-error'), 'Incomplete MDX error is missing.');
      assert(document.querySelector('#preview .mdx-component .mdx-label').textContent === 'Widget', 'Last good component disappeared.');
      assert(document.querySelector('#preview .mdx-error pre').textContent.includes('<Broken value={'), 'Failing source was not escaped.');
      assert(!document.querySelector('#preview broken'), 'Invalid source became HTML.');`),
    { save: true },
    evaluate(`const v = window.mdxView;
      v.dispatch({ changes: { from: v.state.doc.length, insert: '1} />' }, userEvent: 'input.paste' });
      await waitFor(() => !document.querySelector('#preview .mdx-error') && [...document.querySelectorAll('#preview .mdx-label')].some(el => el.textContent === 'Broken'), 'Preview did not recover.');
      window.simplemd.command('undo');
      await waitFor(() => document.querySelector('#preview .mdx-error'), 'Undo did not restore the incomplete preview.');
      window.simplemd.command('undo');
      await waitFor(() => !document.querySelector('#preview .mdx-error') && v.state.doc.toString() === ${quote(source)}, 'Undo did not restore the original source.');`),
    { save: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(source), 'Recovery and undo changed the original bytes.');
});

await test("tasks-source-mapping", async () => {
  const source = "# Smoke task mapping\n\n```md\n- [ ] code example\n```\n\n> - [ ] quoted task\n\n1) [ ] ordered task\n\n- [ ] last task\n";
  const file = fixture("tasks/note.md", source);
  await launch("tasks-source-mapping", file, [
    evaluate(`assert(document.querySelectorAll('#doc .task-list-item-checkbox').length === 3, 'Task fixture did not render three real checkboxes.');
      document.querySelector('#doc .task-list-item').click();
      await new Promise(resolve => setTimeout(resolve, 180));
      assert(!document.querySelector('#doc .task-list-item-checkbox').checked, 'Clicking task text toggled the checkbox');
      const checkbox = document.querySelector('#doc .task-list-item-checkbox');
      checkbox.focus();
      checkbox.click();
      await waitFor(() => document.querySelector('#doc .task-list-item-checkbox')?.checked, 'Quoted task did not toggle.');
      window.simplemd.command('save');
      await waitFor(() => document.querySelector('#dirty').hidden, 'Task edit did not save.');`),
  ]);
  assert.equal(fs.readFileSync(file, "utf8"), source.replace("> - [ ] quoted", "> - [x] quoted"), "Clicking the quoted task changed the wrong source text.");
});

for (const choice of ["Use disk version", "Keep mine"] as const) {
  const name = choice === "Use disk version" ? "conflict-reload" : "conflict-keep-mine";
  await test(name, async () => {
    const file = fixture(`${name}/note.md`, note);
    const marker = path.join(root, name, "dirty.png");
    const external = "# External atomic replacement\n\nWritten outside the editor.\n";
    await launch(name, file, [
      evaluate("await waitFor(() => document.querySelector('.cm-content'), 'Editor did not open.');"),
      ...appendCharacter("!"),
      { shot: marker },
      evaluate(`await waitFor(() => !document.querySelector('#banner').hidden, 'External atomic replacement did not show a conflict.');
        assert(!document.querySelector('.change-highlight'), 'Dirty conflict created watch highlights.');
        const button = [...document.querySelectorAll('#banner button')].find(button => button.textContent === ${quote(choice)});
        assert(button, 'Conflict choice is missing.');
        button.click();
        await waitFor(() => document.querySelector('#banner').hidden, 'Conflict choice did not dismiss the banner.');
        ${choice === "Use disk version"
          ? "await waitFor(() => editorText().includes('External atomic replacement'), 'Reload did not adopt disk text.'); assert(document.querySelector('#dirty').hidden, 'Reload left the document dirty.');"
          : "assert(editorText().endsWith('!'), 'Keep mine discarded local text.'); window.simplemd.command('save'); await waitFor(() => document.querySelector('#dirty').hidden, 'Keep mine did not authorize saving local text.');"}`),
    ], "edit", { marker, file, text: external });
    assert.equal(fs.readFileSync(file, "utf8"), choice === "Use disk version" ? external : `${note}!`, "Conflict resolution saved the wrong content.");
  });
}

const byteFixtures = path.join(appRoot, "test/fixtures/bytes");
for (const name of ["lf", "crlf", "cr", "mixed", "bom-crlf", "no-final-newline", "astral", "binary-looking"]) {
  await test(`bytes-roundtrip-${name}`, async () => {
    const original = fs.readFileSync(path.join(byteFixtures, `${name}.md`));
    const file = fixture(`bytes-roundtrip-${name}/note.md`, original.toString());
    await launch(`bytes-roundtrip-${name}`, file, [
      evaluate(`assert(document.querySelector('.cm-content'), 'UTF-8 fixture did not enter the editor.');
        assert(!document.querySelector('.cm-content').textContent.includes('\\uFEFF'), 'BOM is visible in the editor.');
        assert(document.querySelector('#dirty').hidden, 'Opening changed the source.');`),
      { save: true },
      ...appendCharacter("!"),
      { save: true },
      evaluate(`window.simplemd.command('undo');
        await waitFor(() => !editorText().endsWith('!'), 'Undo failed.');`),
      { save: true },
    ], "edit");
    assert.deepEqual(fs.readFileSync(file), original, "Open, save, edit, save, undo, save changed the original bytes.");
  });
}

for (const name of ["invalid-utf8", "utf16le-bom", "utf16be-bom", "utf16le", "utf16be"]) {
  await test(`bytes-readonly-${name}`, async () => {
    const original = fs.readFileSync(path.join(byteFixtures, `${name}.md`));
    const file = fixture(`bytes-readonly-${name}/note.md`, "");
    fs.writeFileSync(file, original);
    await launch(`bytes-readonly-${name}`, file, [
      evaluate(`assert(!document.querySelector('#banner').hidden && document.querySelector('#banner').textContent.includes('Not a UTF-8 text file. Read only.'), 'Encoding notice is missing.');
        window.simplemd.command('toggle-edit');
        await new Promise(resolve => setTimeout(resolve, 100));
        assert(!document.querySelector('.cm-content[contenteditable="true"]'), 'Unsupported encoding is editable.');
        const id = Number(document.documentElement.dataset.documentId);
        assert(await window.simplemd.save('overwrite', false, id) === null, 'Main process allowed an overwrite.');
        assert(await window.simplemd.save('overwrite', true, id) === null, 'Main process allowed Save As from a read-only document.');`),
    ], "edit");
    assert.deepEqual(fs.readFileSync(file), original, "Read-only source bytes changed.");
  });
}

for (const [name, ending] of [["crlf", "\r\n"], ["cr", "\r"], ["mixed", "\r\n"]] as const) {
  await test(`bytes-paste-${name}`, async () => {
    const original = fs.readFileSync(path.join(byteFixtures, `${name}.md`), "utf8");
    const file = fixture(`bytes-paste-${name}/note.md`, original);
    await launch(`bytes-paste-${name}`, file, [
      ...appendCharacter("!"),
      { paste: "first\nsecond\r\nthird\rfourth" },
      evaluate(`await waitFor(() => editorText().endsWith('fourth'), 'Paste did not reach the editor.');`),
      { save: true },
      evaluate(`window.simplemd.command('undo');
        await waitFor(() => editorText().endsWith('!'), 'Undo did not remove the paste.');
        window.simplemd.command('redo');
        await waitFor(() => editorText().endsWith('fourth'), 'Redo did not restore the paste.');`),
      { save: true },
    ], "edit");
    assert.deepEqual(fs.readFileSync(file), Buffer.from(`${original}!first${ending}second${ending}third${ending}fourth`));
  });
}

await test("bytes-table", async () => {
  const original = fs.readFileSync(path.join(byteFixtures, "irregular-table.md"), "utf8");
  const file = fixture("bytes-table/note.md", original);
  const key = (keyCode: string, modifiers: NonNullable<KeyboardInputEvent["modifiers"]> = []): Step[] => [
    { input: { type: "keyDown", keyCode, modifiers } },
    { input: { type: "keyUp", keyCode, modifiers } },
  ];
  await launch("bytes-table", file, [
    evaluate(`document.querySelector('.cm-content').focus();`),
    ...key("A", [mod]), ...key("Left"), ...key("Down"), ...key("Down"), ...key("Right"), ...key("Right"),
    ...key("Tab"), ...key("Tab", ["shift"]),
    evaluate(`assert(document.querySelector('#dirty').hidden, 'Table navigation changed the source.');`),
    { input: { type: "char", keyCode: "X" } },
    ...key("Tab"),
    { input: { type: "char", keyCode: "Y" } },
    ...key("Tab", ["shift"]), ...key("Tab"),
    { save: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(original.replace("one", "Xone").replace("two", "Ytwo")), "Table cell editing or navigation reformatted other cells or rows.");
});

await test("bytes-table-new-row", async () => {
  const original = fs.readFileSync(path.join(byteFixtures, "irregular-table.md"), "utf8");
  const file = fixture("bytes-table-new-row/note.md", original);
  const key = (keyCode: string, modifiers: NonNullable<KeyboardInputEvent["modifiers"]> = []): Step[] => [
    { input: { type: "keyDown", keyCode, modifiers } },
    { input: { type: "keyUp", keyCode, modifiers } },
  ];
  await launch("bytes-table-new-row", file, [
    evaluate(`document.querySelector('.cm-content').focus();`),
    ...key("A", [mod]), ...key("Left"), ...key("Down"), ...key("Down"), ...key("Down"),
    ...key("Tab"), ...key("Tab"),
    { save: true },
    evaluate(`window.simplemd.command('undo');
      await waitFor(() => editorText().split('\\n').length === 5, 'Table row undo failed.');
      window.simplemd.command('redo');
      await waitFor(() => editorText().split('\\n').length === 6, 'Table row redo failed.');`),
    { save: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(original.slice(0, -2) + "\r\n| | |\r\n"), "Adding a table row rewrote existing rows.");
});

await test("bytes-external-encoding", async () => {
  const file = fixture("bytes-external-encoding/note.md", note);
  const other = fixture("bytes-external-encoding/other.md", "# Other\n");
  const marker = path.join(root, "bytes-external-encoding", "dirty.png");
  const external = "# External\u0000text\n";
  await launch("bytes-external-encoding", file, [
    ...appendCharacter("!"),
    { shot: marker },
    evaluate(`await waitFor(() => document.querySelector('#banner').textContent.includes('Not a UTF-8 text file.'), 'Invalid external revision was not reported.');
      assert(!document.querySelector('.cm-content[contenteditable="true"]'), 'External invalid revision left the editor writable.');
      const id = Number(document.documentElement.dataset.documentId);
      assert(await window.simplemd.save('overwrite', false, id) === null, 'Invalid external bytes could be overwritten.');
      [...document.querySelectorAll('#banner button')].find(button => button.textContent === 'Use disk version').click();
      await waitFor(() => document.querySelector('#dirty').hidden, 'Explicit read-only reload did not settle local edits.');
      await window.simplemd.openPath(${quote(other)}, 'edit');
      await waitFor(() => document.documentElement.dataset.documentPath === ${quote(other)}, 'Read-only reload trapped navigation.');`),
  ], "edit", { marker, file, text: external });
  assert.deepEqual(fs.readFileSync(file), Buffer.from(external), "Recovery overwrote invalid external bytes.");
});

await test("bytes-task", async () => {
  const original = "\uFEFF# Tasks\r\n\r\n- [ ] first\r- [X] second\n- [ ] third";
  const file = fixture("bytes-task/note.md", original);
  await launch("bytes-task", file, [
    evaluate(`document.querySelectorAll('#doc .task-list-item-checkbox')[1].click();
      await waitFor(() => !document.querySelector('#dirty').hidden, 'Task did not toggle.');`),
    { save: true },
    evaluate(`window.simplemd.command('undo');
      await waitFor(() => document.querySelectorAll('#doc .task-list-item-checkbox')[1]?.checked, 'Task undo failed.');
      window.simplemd.command('redo');
      await waitFor(() => !document.querySelectorAll('#doc .task-list-item-checkbox')[1]?.checked, 'Task redo failed.');`),
    { save: true },
  ]);
  assert.deepEqual(fs.readFileSync(file), Buffer.from(original.replace("[X] second", "[ ] second")), "Task toggle changed bytes outside its marker.");
});

await test("bytes-in-flight-renders", async () => {
  const original = "\uFEFF# In-flight renders\r\n\r\n" + "```typescript\r\nconst value = 42;\r\n```\r\n\r\n".repeat(800) + "Tail";
  const file = fixture("bytes-in-flight-renders/note.md", original);
  await launch("bytes-in-flight-renders", file, [
    evaluate(`await window.simplemd.setSettings({ mode: 'split' });
      await waitFor(() => document.querySelector('#preview h1'), 'Initial preview did not render.');`),
    { renderReply: "hold" },
    evaluate(`const id = Number(document.documentElement.dataset.documentId);
      const revision = Number(document.documentElement.dataset.revisionId);
      window.pendingRender = window.simplemd.renderBlocks(${quote(original)}, id, revision)
        .then(() => 'rendered', error => String(error));
      document.querySelector('.cm-content').focus();`),
    { renderReply: "held" },
    { input: { type: "keyDown", keyCode: "A", modifiers: [mod] } },
    { input: { type: "keyUp", keyCode: "A", modifiers: [mod] } },
    { input: { type: "keyDown", keyCode: "Right" } },
    { input: { type: "keyUp", keyCode: "Right" } },
    ...[..."123456789"].map((keyCode): Step => ({ input: { type: "char", keyCode } })),
    evaluate(`await waitFor(() => editorText().endsWith('Tail123456789'), 'Rapid edits did not reach the editor.');
      await waitFor(() => document.querySelector('#preview').textContent.includes('Tail123456789'), 'Latest preview did not replace the old revision.');
      assert(Number(document.documentElement.dataset.revisionId) >= 9, 'Rapid edits did not advance the document revision.');`),
    { renderReply: "release" },
    evaluate(`const outcome = await window.pendingRender;
      assert(outcome.includes('Stale document revision'), 'Main accepted the old render after the newer revision: ' + outcome);
      const id = Number(document.documentElement.dataset.documentId);
      const revision = Number(document.documentElement.dataset.revisionId);
      const stale = await window.simplemd.renderBlocks(${quote(original)}, id, revision - 1).then(() => false, () => true);
      assert(stale, 'Main accepted a stale render revision.');`),
    { save: true },
    evaluate(`assert(document.querySelector('#dirty').hidden, 'Rapid edits did not settle after save.');`),
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(original + "123456789"), "An in-flight render changed the saved source bytes.");
});

await test("bytes-metadata", async () => {
  if (process.platform !== "darwin") return;
  const original = fs.readFileSync(path.join(byteFixtures, "metadata.md"));
  const file = fixture("bytes-metadata/note.md", original.toString());
  const run = (...args: string[]) => {
    const result = Bun.spawnSync(args);
    assert.equal(result.exitCode, 0, result.stderr.toString());
    return result.stdout.toString();
  };
  const tag = '<?xml version="1.0"?><plist version="1.0"><array><string>SimpleMD\n6</string></array></plist>';
  run("xattr", "-w", "com.simplemd.test", "preserved", file);
  run("xattr", "-w", "com.apple.metadata:_kMDItemUserTags", tag, file);
  run("chmod", "640", file);
  run("chmod", "+a", "everyone allow read", file);
  const attributes = run("xattr", "-lx", file);
  const acl = run("ls", "-le", file).split("\n").slice(1).join("\n");
  await launch("bytes-metadata", file, [
    { save: true },
    ...appendCharacter("!"),
    { save: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.concat([original, Buffer.from("!")]));
  assert.equal(run("xattr", "-lx", file), attributes, "Save dropped or changed an extended attribute or Finder tag.");
  assert.equal(run("ls", "-le", file).split("\n").slice(1).join("\n"), acl, "Save changed the ACL.");
  assert.equal(fs.statSync(file).mode & 0o777, 0o640, "Save changed permissions.");
});

await test("settings-config-themes", async () => {
  const artifactDir = path.resolve(appRoot, "../.audit/m5c");
  fs.mkdirSync(artifactDir, { recursive: true });
  const file = fixture("settings-config-themes/note.md", '# A quieter page\n\nA document should give its words room. SimpleMD uses the same semantic renderer for an essay, a project README and a working draft.\n\n## Read with focus\n\nThe default is warm paper and clear ink. A [useful link](https://example.com) stays underlined, and **important words** carry their own weight.\n\n> Keep the file safe, and let the reader choose the page.\n\n```typescript\nconst page = { title: "A quieter page", ready: true };\n// The source stays exactly as you wrote it.\n```\n\n| Role | Choice |\n| --- | --- |\n| Reading | Editorial |\n| Writing | System UI |\n');
  const marker = path.join(root, "settings-config-themes", "external-ready.png");
  const config = path.join(root, "settings-config-themes", "profile", "config");
  await launch("settings-config-themes", file, [
    evaluate(`await waitFor(() => document.querySelector('#doc pre.shiki span'), 'Syntax did not render.');
      await window.simplemd.setSettings({ theme: 'light' });
      window.originalHeading = document.querySelector('#doc h1');
      window.originalCode = document.querySelector('#doc pre');
      window.originalChrome = getComputedStyle(document.querySelector('.titlebar')).color;
      assert(!document.querySelector('#preferences') && !document.querySelector('#preferences-btn'), 'In-document Preferences remains.');
      await waitFor(() => getComputedStyle(document.querySelector('#stage')).backgroundColor === 'rgb(251, 247, 238)', 'Editorial Light did not apply.');`),
    { shot: path.join(artifactDir, "editorial-light.png") },
    evaluate(`document.dispatchEvent(new KeyboardEvent('keydown', { key: ',', ${process.platform === "darwin" ? "metaKey" : "ctrlKey"}: true, bubbles: true }));`),
    { settings: [evaluate(`assert(document.querySelector('#reading-font-family option')?.textContent, 'Settings waited for the font listing before filling its controls.');
      // The built-in families are offered at once. The installed ones follow when the system has listed them.
      await waitFor(() => document.querySelectorAll('#reading-font-family option').length > ${process.platform === "darwin" ? 8 : 0}, 'Settings did not list the installed fonts.', 20000);
      assert(typeof window.simplemd === 'undefined' && typeof require === 'undefined', 'Settings has document or Node access.');
      assert(Object.keys(window.simplemdSettings).sort().join(',') === 'action,get,isDefaultApp,set,subscribe', 'Settings preload exposes extra APIs.');
      assert([null, false, true].includes(await window.simplemdSettings.isDefaultApp()), 'Default app status did not return a tri-state value.');
      const snapshot = await window.simplemdSettings.get();
      assert(snapshot.fonts.length > ${process.platform === "darwin" ? 8 : 4} && !snapshot.fontError, 'Installed system fonts were not listed.');
      const keys = ${quote(configEntries.map(([key]) => key))};
      assert(document.querySelectorAll('select,input').length === keys.length && keys.every(key => document.getElementById(key)?.matches('select,input')), 'Schema controls are missing.');
      const motion = document.querySelector('#ui-motion');
      assert(motion.type === 'checkbox' && motion.checked, 'Motion switch is missing or off by default');
      motion.click();
      await waitFor(() => !motion.disabled, 'Motion switch did not save');
      assert((await window.simplemdSettings.get()).settings.uiMotion === 'off', 'Motion switch did not disable motion');
      motion.click();
      await waitFor(() => !motion.disabled, 'Motion switch did not restore');
      assert((await window.simplemdSettings.get()).settings.uiMotion === 'subtle', 'Motion switch did not enable motion');
      const choose = async (key, value) => {
        const input = document.getElementById(key); input.value = value; input.dispatchEvent(new Event('change', {bubbles:true}));
        await waitFor(() => !input.disabled, 'Settings did not save.');
        assert(document.querySelector('#save-error').hidden, 'Settings write failed.');
      };
      await choose('appearance', 'dark');
      await choose('theme-dark', 'solarized-dark');`),
      { shot: path.join(artifactDir, "settings.png") },
    ] },
    evaluate(`await waitFor(() => getComputedStyle(document.querySelector('#stage')).backgroundColor === 'rgb(0, 43, 54)', 'Settings theme did not reach the document.');
      assert(document.querySelector('#doc h1') === window.originalHeading && document.querySelector('#doc pre') === window.originalCode, 'Theme change reparsed the document.');
      assert(getComputedStyle(document.querySelector('.titlebar')).color !== getComputedStyle(document.querySelector('#doc')).color, 'Document theme leaked into chrome.');
      assert(getComputedStyle(document.querySelector('#doc pre span')).color !== 'rgb(0, 0, 0)', 'Syntax did not receive theme colors.');`),
    { shot: path.join(artifactDir, "solarized-dark.png") },
    { settings: [evaluate(`document.querySelector('#reading-style').click();
      await waitFor(() => !document.querySelector('#reading-style').disabled, 'GitHub style did not save.');`)] },
    evaluate(`await waitFor(() => document.documentElement.dataset.readingStyle === 'github', 'GitHub style did not reach the document.');
      const prose = getComputedStyle(document.querySelector('#doc'));
      assert(prose.fontSize === '16px' && prose.maxWidth === '980px', 'GitHub typography differs.');
      assert(getComputedStyle(document.querySelector('#doc h1')).borderBottomStyle === 'solid', 'GitHub heading has no rule.');
      assert(document.querySelector('#doc h1') === window.originalHeading, 'Reading style replaced semantic content.');`),
    { shot: marker },
    evaluate(`await waitFor(() => getComputedStyle(document.querySelector('#stage')).backgroundColor === 'rgb(255, 255, 255)' && getComputedStyle(document.querySelector('#doc')).fontSize === '21px', 'External config did not reload.');
      assert(document.documentElement.dataset.readingStyle === 'editorial', 'External reading style did not reload.');`),
    { shot: path.join(artifactDir, "github-light.png") },
    { settings: [evaluate(`await waitFor(() => document.querySelector('#config-errors').textContent.includes('future-setting'), 'Unknown config key was not reported.');
      assert(document.querySelector('#appearance').value === 'light', 'Settings did not follow external appearance.');
      assert(document.querySelector('#reading-font-size').value === '21', 'Settings did not follow external typography.');
      const snapshot = await window.simplemdSettings.get();
      assert(snapshot.issues.some(issue => issue.key === 'autosave'), 'Invalid config value was not reported.');
      await window.simplemdSettings.set({ vim: true });`)] },
  ], "read", { marker, file: config, text: '# External edit\nappearance = light\ntheme-light = github-light\nreading-style = editorial\nreading-font-size = 21\nfuture-setting = keep\nautosave = maybe\n' });
  const stored = fs.readFileSync(config, "utf8");
  assert(stored.includes('future-setting = keep') && stored.includes('autosave = maybe'), 'Settings dropped unknown or invalid lines.');
});

await test("settings-tabs-panes", async () => {
  const shots = path.resolve(appRoot, "../.audit/m5-merge");
  fs.mkdirSync(shots, { recursive: true });
  const text = '# A quieter page\n\nSimpleMD keeps the file safe while each pane keeps its own view.\n\n## Read and write\n\nA [useful link](https://example.com) and **clear words**.\n\n```typescript\nconst page = { ready: true };\n```\n';
  const a = fixture("settings-tabs-panes/reading.md", text);
  const b = fixture("settings-tabs-panes/writing.md", text.replace('A quieter page', 'Working draft'));
  const c = fixture("settings-tabs-panes/later.md", text.replace('A quieter page', 'Another page'));
  await launch("settings-tabs-panes", a, [
    evaluate(`await window.simplemd.openPath(${quote(b)}, 'edit');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Writing tab did not mount.');
      window.writingId = Number(document.documentElement.dataset.documentId);
      window.simplemd.command('split-panes');
      await waitFor(() => document.querySelectorAll('.document-pane').length === 2, 'Two panes did not mount.');
      window.simplemd.command('mode-split');
      await waitFor(() => document.querySelector('[data-element="preview"] pre'), 'Preview did not render.');
      await window.simplemd.setSettings({ theme: 'light', themeLight: 'editorial-light' });
      await waitFor(() => [...document.querySelectorAll('.document-pane')].every(p => getComputedStyle(p).backgroundColor === 'rgb(251, 247, 238)'), 'Light theme missed a pane.');
      window.semanticHeadings = [...document.querySelectorAll('.document-pane .prose h1')];
      assert(!document.body.textContent.includes('Preferences'), 'Old Preferences text returned.');`),
    { shot: path.join(shots, "editorial-light.png") },
    evaluate(`await window.simplemd.setSettings({ theme: 'dark', themeDark: 'editorial-dark' });
      await waitFor(() => [...document.querySelectorAll('.document-pane')].every(p => getComputedStyle(p).backgroundColor === 'rgb(10, 18, 25)'), 'Dark theme missed a pane.');
      assert(window.semanticHeadings.every(h => h.isConnected), 'Theme replaced document nodes.');`),
    { shot: path.join(shots, "editorial-dark.png") },
    evaluate(`await window.simplemd.setSettings({ readingStyle: 'github', writingFontFamily: 'Georgia', writingFontSize: 20, codeFontFamily: 'Menlo', codeFontSize: 15 });
      await waitFor(() => [...document.querySelectorAll('.document-pane .prose')].every(p => getComputedStyle(p).fontSize === '16px'), 'GitHub style missed a pane.');
      assert(window.semanticHeadings.every(h => h.isConnected), 'Reading style replaced document nodes.');
      const editor = document.querySelector('.cm-content');
      assert(getComputedStyle(editor).fontSize === '17px' && getComputedStyle(editor).fontFamily.includes('Menlo'), 'Side by side did not use the code font.');
      assert([...document.querySelectorAll('.prose pre code')].every(c => getComputedStyle(c).fontSize === '15px' && getComputedStyle(c).fontFamily.includes('Menlo')), 'Code typography missed a pane.');
      const reading = [...document.querySelectorAll('.document-pane')].find(p => p.querySelector('[data-element="read"]').hidden === false);
      assert(reading, 'Reading pane disappeared.');
      await window.simplemd.focusPane(Number(reading.dataset.paneId));
      reading.querySelector('[data-element="edit-btn"]').click();
      await waitFor(() => document.querySelectorAll('.cm-editor').length === 2, 'Reading pane did not enter edit mode.');
      window.simplemd.command('mode-live');
      await waitFor(() => { const live = document.querySelector('.cm-editor[data-mode="live"] .cm-content'); return live && getComputedStyle(live).fontSize === '20px' && getComputedStyle(live).fontFamily.includes('Georgia'); }, 'Writing typography did not apply to Live.');
      await window.simplemd.setSettings({ readingStyle: 'editorial', readingFontFamily: 'Georgia', readingFontSize: 22 });
      await waitFor(() => [...document.querySelectorAll('.prose')].every(p => getComputedStyle(p).fontSize === '22px'), 'Reading typography missed a pane.');
      const modes = [...document.querySelectorAll('[data-element="edit"]')].map(p => p.dataset.mode);
      assert(modes.includes('live') && modes.includes('split'), 'Reading style changed independent modes.');
      await window.simplemd.openPath(${quote(c)}, 'edit');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(c)}, 'Third tab did not mount.');
      window.simplemd.command('split-panes');
      await waitFor(() => document.querySelectorAll('.document-pane').length === 1, 'Panes did not collapse.');
      await window.simplemd.setSettings({ writingFontSize: 23, themeDark: 'solarized-dark' });
      await window.simplemd.activateTab(window.writingId);
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Dormant tab did not remount.');
      assert(getComputedStyle(document.querySelector('.document-pane')).backgroundColor === 'rgb(0, 43, 54)', 'Remounted tab missed the theme.');
      assert(getComputedStyle(document.querySelector('.cm-content')).fontSize === '19.55px', 'Remounted tab missed typography.');
      assert(document.querySelectorAll('.cm-editor').length === 1, 'Inactive editor remained mounted.');`),
  ]);
  for (const file of [a, b, c]) assert.equal(fs.readFileSync(file, "utf8"), file === b ? text.replace('A quieter page', 'Working draft') : file === c ? text.replace('A quieter page', 'Another page') : text);
});

await test("tabs-clean-payload", async () => {
  const a = fixture("tabs-payload/a.md", note), b = fixture("tabs-payload/b.md", "# Clean payload\n");
  await launch("tabs-clean-payload", a, [evaluate(`window.simplemd.onDoc(payload => { window.lastPayload = payload; });
    await window.simplemd.openPath(${quote(b)}, 'edit');
    assert(window.lastPayload.text === ${quote("# Clean payload\n")}, 'Wrong payload text');
    assert(window.lastPayload.savedText === undefined, 'Clean document sent its source twice');`)], "edit");
});

await test("file-actions-duplicate-rename-move", async () => {
  const name = "file-actions-duplicate-rename-move";
  const original = "\uFEFF# File actions\r\n\r\nKeep these bytes.";
  const source = fixture(`${name}/original.md`, original);
  const copy = path.join(path.dirname(source), "copy.md");
  const destination = path.join(path.dirname(source), "renamed.md");
  await launch(name, source, [
    { savePath: copy },
    evaluate(`window.simplemd.command('duplicate-file');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(copy)}, 'Duplicate did not open.');
      window.copyId = document.documentElement.dataset.documentId;
      assert(document.querySelectorAll('[role=tab]').length === 2, 'Duplicate did not keep the original tab.');`),
    { savePath: destination },
    evaluate(`window.simplemd.command('rename-move');
      await waitFor(() => document.querySelector('#name').textContent === 'renamed.md', 'Rename did not update the tab.');
      assert(document.documentElement.dataset.documentId === window.copyId, 'Rename changed the document identity.');
      assert(document.querySelectorAll('[role=tab]').length === 2, 'Rename changed the number of tabs.');`),
  ]);
  const bytes = Buffer.from(original);
  assert.deepEqual(fs.readFileSync(source), bytes, "Duplicate changed the original file.");
  assert.deepEqual(fs.readFileSync(destination), bytes, "Duplicate or rename changed the file bytes.");
  assert(!fs.existsSync(copy), "Rename left the old path behind.");
});

await test("tabs-panes", async () => {
  const aText = "\uFEFF# Tab A\r\n\r\n[Sibling](b.md)\r\nTail";
  const bText = "# Tab B\n\nSecond document.\n";
  const a = fixture("tabs-panes/a.md", aText), b = fixture("tabs-panes/b.md", bText);
  const shots = path.resolve(appRoot, "../.audit/m5a");
  fs.mkdirSync(shots, { recursive: true });
  await launch("tabs-panes", a, [
    ...appendCharacter("!"),
    evaluate(`window.tabA = Number(document.documentElement.dataset.documentId);
      await window.simplemd.openPath(${quote(b)}, 'edit');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Second tab did not mount.');
      window.tabB = Number(document.documentElement.dataset.documentId);
      assert(document.querySelectorAll('[role="tab"]').length === 2, 'Missing tabs.');
      assert(document.querySelectorAll('.cm-editor').length === 1, 'Inactive editor stayed mounted.');
      await window.simplemd.openPath(${quote(a)}, 'edit');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Existing tab did not focus.');
      assert(document.querySelectorAll('[role="tab"]').length === 2, 'Existing open duplicated a tab.');
      assert(document.querySelector('.cm-content').cmTile.root.view.state.doc.toString().endsWith('Tail!'), 'Unsaved text lost.');
      window.simplemd.command('undo');
      await waitFor(() => !document.querySelector('.cm-content').cmTile.root.view.state.doc.toString().endsWith('!'), 'Undo lost across remount.');
      window.simplemd.command('redo');
      await waitFor(() => document.querySelector('.cm-content').cmTile.root.view.state.doc.toString().endsWith('!'), 'Redo lost across remount.');`),
    { shot: path.join(shots, "one-pane.png") },
    { save: true },
    evaluate(`window.simplemd.command('split-panes');
      await waitFor(() => document.querySelectorAll('.cm-editor').length === 2, 'Two panes did not mount.');
      const all = [...document.querySelectorAll('.document-pane')];
      assert(all.every(p => p.getBoundingClientRect().width > 200), 'Pane has no visible width.');
      window.simplemd.command('mode-live');
      await window.simplemd.focusPane(Number(all[1].dataset.paneId));
      window.simplemd.command('mode-split');
      await waitFor(() => all[1].querySelector('[data-element="edit"]').dataset.mode === 'split', 'Second mode did not change.').catch(error => { throw new Error(error.message + JSON.stringify(all.map(p => ({ active: p.dataset.active, pane: p.dataset.paneId, id: p.dataset.documentId, mode: p.querySelector('[data-element=edit]').dataset.mode })))); });
      assert(all[0].querySelector('[data-element="edit"]').dataset.mode === 'live', 'Mode leaked between panes.');
      all[0].querySelector('[data-element="editor-host"]').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }));
      await waitFor(() => all[0].dataset.active === 'true', 'Click did not focus first pane.');`),
    { windowCount: 1 },
    { shot: path.join(shots, "two-panes.png") },
    evaluate(`window.simplemd.command('stack-panes');
      await waitFor(() => document.querySelector('#stage').dataset.axis === 'vertical', 'Stack layout did not apply.');
      const all = [...document.querySelectorAll('.document-pane')];
      assert(all[1].getBoundingClientRect().top > all[0].getBoundingClientRect().top, 'Panes did not stack.');`),
  ], "edit");
  assert.deepEqual(fs.readFileSync(a), Buffer.from(aText + "!"), "Tab remount or undo changed untouched bytes.");
  assert.deepEqual(fs.readFileSync(b), Buffer.from(bText), "Other pane changed saved bytes.");
});

for (const response of [0, 1] as const) await test(`tabs-dirty-close-${response === 0 ? "save" : "discard"}`, async () => {
  const a = fixture(`tabs-close-${response}/a.md`, note), b = fixture(`tabs-close-${response}/b.md`, "# Other\n");
  await launch(`tabs-close-${response}`, a, [
    ...appendCharacter("!"),
    evaluate(`window.closeId = Number(document.documentElement.dataset.documentId); await window.simplemd.openPath(${quote(b)}, 'edit');`),
    { dialog: { response } },
    evaluate(`assert(await window.simplemd.closeTab(window.closeId), 'Dirty close failed.');
      await waitFor(() => document.querySelectorAll('[role="tab"]').length === 1, 'Closed tab remains.');
      assert(document.querySelector('#tabs').hidden, 'Single tab strip stayed visible.');`),
  ], "edit");
  assert.deepEqual(fs.readFileSync(a), Buffer.from(note + (response === 0 ? "!" : "")));
});

await test("tabs-autosave-dormant", async () => {
  const a = fixture("tabs-autosave/a.md", note), b = fixture("tabs-autosave/b.md", "# Other\n");
  await launch("tabs-autosave-dormant", a, [
    evaluate(`await window.simplemd.setSettings({ autosave: true }); window.autosaveId = Number(document.documentElement.dataset.documentId);`),
    ...appendCharacter("!"),
    evaluate(`await window.simplemd.openPath(${quote(b)}, 'edit');`),
    { wait: 1100 },
    evaluate(`await window.simplemd.activateTab(window.autosaveId); await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Autosaved tab did not mount');
      assert(document.querySelector('#dirty').hidden, 'Dormant tab did not autosave');`),
  ], "edit");
  assert.equal(fs.readFileSync(a, "utf8"), note + "!");
});
await test("tabs-autosave-close", async () => {
  const a = fixture("tabs-autosave-close/a.md", note);
  await launch("tabs-autosave-close", a, [
    { noSavePrompt: true }, evaluate(`await window.simplemd.setSettings({ autosave: true });`),
    ...appendCharacter("!"),
    evaluate(`assert(await window.simplemd.closeTab(Number(document.documentElement.dataset.documentId)), 'Autosave close refused');`),
    { visibility: false },
  ], "edit");
  assert.equal(fs.readFileSync(a, "utf8"), note + "!");
});

await test("tabs-render-in-flight", async () => {
  const source = "\uFEFF# Render A\r\n\r\n" + "```ts\r\nconst n = 1;\r\n```\r\n".repeat(200);
  const a = fixture("tabs-render/a.md", source), b = fixture("tabs-render/b.md", "# Render B\n");
  await launch("tabs-render", a, [
    ...appendCharacter("!"),
    evaluate(`window.renderA = Number(document.documentElement.dataset.documentId);
      const revision = Number(document.documentElement.dataset.revisionId);
      window.lateRender = window.simplemd.renderBlocks(${quote(source + "!")}, window.renderA, revision).then(result => result, error => String(error));
      await window.simplemd.openPath(${quote(b)}, 'edit');
      await window.lateRender;
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'B did not mount.');
      assert(document.querySelector('.cm-content').cmTile.root.view.state.doc.toString() === '# Render B\\n', 'Late A render replaced B.');
      await window.simplemd.activateTab(window.renderA);
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'A did not remount.');`),
    { save: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(a), Buffer.from(source + "!"));
  assert.deepEqual(fs.readFileSync(b), Buffer.from("# Render B\n"));
});

await test("tabs-inactive-pane-link", async () => {
  const a = fixture("tabs-inactive-link/a.md", "# A\n\n[Sibling](c.md)\n");
  const b = fixture("tabs-inactive-link/b.md", "# B\n");
  const c = fixture("tabs-inactive-link/c.md", "# C\n");
  await launch("tabs-inactive-pane-link", a, [evaluate(`
    window.linkA = Number(document.documentElement.dataset.documentId);
    await window.simplemd.openPath(${quote(b)}, 'read');
    await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Second tab did not become readable');
    window.linkB = Number(document.documentElement.dataset.documentId);
    window.simplemd.command('split-panes');
    await waitFor(() => document.querySelectorAll('.document-pane').length === 2, 'Split did not mount');
    await window.simplemd.activateTab(window.linkB);
    await waitFor(() => [...document.querySelectorAll('.document-pane')].some(p => Number(p.dataset.documentId) === window.linkA && p.querySelector('a')), 'Sibling pane did not become readable');
    const clicked = [...document.querySelectorAll('.document-pane')].find(p => Number(p.dataset.documentId) === window.linkA);
    clicked.querySelector('a').click();
    await waitFor(() => [...document.querySelectorAll('.document-pane')].some(p => p.dataset.documentPath === ${quote(c)}), 'Clicked pane did not navigate');
    assert([...document.querySelectorAll('.document-pane')].some(p => p.dataset.documentPath === ${quote(b)}), 'Link replaced the active pane');
    assert(![...document.querySelectorAll('.document-pane')].some(p => p.dataset.documentPath === ${quote(a)}), 'Clicked pane was not replaced');
  `)], "read");
});

await test("tabs-diagram-revisit", async () => {
  const source = "# Diagrams\n\n" + Array.from({ length: 8 }, (_, i) => `\`\`\`mermaid\ngraph LR\nA${i}[Start]-->B${i}[Finish]\n\`\`\`\n\n`).join("");
  const a = fixture("diagram-revisit/a.md", source), b = fixture("diagram-revisit/b.md", "# Other\n");
  await launch("tabs-diagram-revisit", a, [
    assertPerfDocument(a, source),
    ...Array.from({ length: 4 }, () => [
      evaluate(`await window.simplemd.openPath(${quote(b)}, 'read');`),
      assertPerfDocument(b, "# Other\n"),
      evaluate(`await window.simplemd.openPath(${quote(a)}, 'read');`),
      assertPerfDocument(a, source),
    ]).flat(),
  ]);
});

await test("tab-design-polish-search-layout", async () => {
  const shots = path.resolve(appRoot, "../.audit/m6-stabilize/screenshots");
  fs.mkdirSync(shots, { recursive: true });
  const file = fixture("tab-polish/README.md", "# A quiet place to read\n\nKeep the document at the center.\n\n## Room for the work\n\nOpen a few notes and keep your place.\n");
  const draft = fixture("tab-polish/Working draft.md", "# Working draft\n\nA small set of familiar controls and room for the work.\n");
  await launch("tab-design-polish-search-layout", file, [
    { nativeMenu: ["View", "Pin Tab"] },
    evaluate(`await window.simplemd.openPath(${quote(draft)}, 'edit');`),
    ...appendCharacter("!"),
    evaluate(`window.simplemd.command('mode-read');
      await waitFor(() => document.querySelector('.document-pane').dataset.view === 'read' && document.querySelector('#doc h1'), 'Read did not mount');
      await window.simplemd.setSettings({ theme: 'light' });
      await waitFor(() => document.documentElement.style.colorScheme === 'light', 'Light theme did not apply');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const toolbar = document.querySelector('.document-pane[data-active=true] .pane-controls');
      assert(toolbar.getBoundingClientRect().top === 3, 'Toolbar is not in the title row');
      assert(document.querySelector('#tabs').getBoundingClientRect().right + 27 <= toolbar.getBoundingClientRect().left, 'Tabs overlap the toolbar or grab space');
      assert(getComputedStyle(document.querySelector('[data-element=name]')).display === 'none', 'Single pane repeats the filename');
      assert([...toolbar.querySelectorAll('[data-mode]')].every(button => button.querySelector('svg') && button.getAttribute('aria-label') && button.title), 'Mode icons lack names or tooltips');
      assert(toolbar.querySelector('[data-mode=read]').getAttribute('aria-pressed') === 'true', 'Read icon is not pressed');
      const pin = document.querySelector('.tab[data-pinned=true]');
      const short = pin.querySelector('.tab-short');
      assert(short.textContent.length >= 3 && 'README'.startsWith(short.textContent) && pin.getBoundingClientRect().width <= 62 && short.getBoundingClientRect().width <= pin.getBoundingClientRect().width, 'Pinned tab is not compact and readable');
      const name = document.querySelector('.tab[data-dirty=true] .tab-name').getBoundingClientRect();
      const slot = document.querySelector('.tab[data-dirty=true] .tab-action').getBoundingClientRect();
      assert(slot.left - name.right <= 6.1, 'Dirty slot is detached from its label');`),
    { input: { type: "mouseMove", x: 500, y: 300 } },
    { shot: path.join(shots, "after-top-light.png") },
    evaluate(`document.querySelector('#tab-search-button').click();
      await waitFor(() => !document.querySelector('#picker').hidden, 'Search button did not open Open Quickly');`),
    { input: { type: "keyDown", keyCode: "Escape" } }, { input: { type: "keyUp", keyCode: "Escape" } },
    evaluate(`await waitFor(() => document.querySelector('#picker').hidden, 'Search picker did not close');
      await window.simplemd.setSettings({ theme: 'dark' });
      await waitFor(() => document.documentElement.style.colorScheme === 'dark', 'Dark theme did not apply');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));`),
    { shot: path.join(shots, "after-top-dark.png") },
    evaluate(`await window.simplemd.setSettings({ tabStyle: 'sidebar' });
      await waitFor(() => document.querySelector('#tabs').getBoundingClientRect().width === 180, 'Sidebar did not use its slim default');
      assert(document.querySelector('#tabs').getBoundingClientRect().top === 0, 'Sidebar does not reach the window top');
      assert(document.querySelector('#sidebar-search').getBoundingClientRect().top >= 34, 'Search overlaps traffic lights');
      assert(document.querySelector('.document-pane[data-active=true] .pane-controls').getBoundingClientRect().top === 3, 'Sidebar moved controls to a second row');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));`),
    { shot: path.join(shots, "after-sidebar-dark.png") },
    evaluate(`const search = document.querySelector('#sidebar-search-input');
      search.value = 'Working'; search.dispatchEvent(new Event('input', { bubbles: true }));
      await waitFor(() => !document.querySelector('#picker').hidden && document.querySelector('#picker-input').value === 'Working', 'Sidebar search lost the query');`),
    { input: { type: "keyDown", keyCode: "Escape" } }, { input: { type: "keyUp", keyCode: "Escape" } },
    evaluate(`await waitFor(() => document.querySelector('#picker').hidden, 'Sidebar search picker did not close');
      await window.simplemd.setSettings({ theme: 'light' });
      await waitFor(() => document.documentElement.style.colorScheme === 'light', 'Sidebar light theme did not apply');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));`),
    { shot: path.join(shots, "after-sidebar-light.png") },
    evaluate(`document.querySelector('.document-pane[data-active=true] [data-command=split-panes]').click();
      await waitFor(() => document.querySelectorAll('.document-pane').length === 2, 'Split icon did not open another pane');
      assert(document.querySelectorAll('.pane-name [data-element=name]').length === 2, 'Split headers lost filenames');
      assert(document.querySelector('.document-pane[data-active=true] [data-command=split-panes]').getAttribute('aria-pressed') === 'true', 'Split icon is not pressed');
      document.querySelector('.document-pane[data-active=true] [data-command=stack-panes]').click();
      await waitFor(() => document.querySelector('#stage').dataset.axis === 'vertical', 'Stacked icon did not change the layout');
      await window.simplemd.setSettings({ zenMode: true });
      assert(getComputedStyle(document.querySelector('#tab-search')).display === 'none', 'Zen retained search');`),
  ]);
});

await test("tab-design-titlebar-grab-regions", async () => {
  const file = fixture("tab-design-titlebar/README.md", note), other = fixture("tab-design-titlebar/other.md", "# Other\n");
  await launch("tab-design-titlebar-grab-regions", file, [
    evaluate(`await window.simplemd.openPath(${quote(other)}); await waitFor(() => document.querySelectorAll('[role=tab]').length === 2, 'Second tab did not appear');
      const tabs = document.querySelector('#tabs'), titlebar = document.querySelector('.titlebar');
      assert(getComputedStyle(tabs).getPropertyValue('-webkit-app-region') === 'drag', 'Empty strip does not drag');
      assert(getComputedStyle(titlebar).getPropertyValue('-webkit-app-region') === 'drag', 'Titlebar does not drag');
      assert(getComputedStyle(tabs.querySelector('[role=tab]')).getPropertyValue('-webkit-app-region') === 'no-drag', 'Tabs cannot receive clicks');
      assert(innerWidth - tabs.getBoundingClientRect().right >= 27, 'Overflow removed the frame grab space');`),
    { nativeChrome: true },
    { nativeIdentity: { file: other, edited: false } },
    evaluate(`await window.simplemd.setSettings({ tabStyle: 'sidebar' });`),
    { nativeChrome: true },
  ]);
});

await test("tab-design-zen-native-toggle", async () => {
  const file = fixture("tab-design-zen/README.md", note);
  await launch("tab-design-zen-native-toggle", file, [
    { nativeMenu: ["View", "Zen Mode"] },
    evaluate(`await waitFor(() => document.body.dataset.zen === 'true', 'Zen menu did not apply');
      assert(getComputedStyle(document.querySelector('.pane-status')).display === 'none', 'Zen retained footer');
      assert(document.querySelector('#stage').getBoundingClientRect().top === 0, 'Zen retained titlebar space');`),
    { nativeIdentity: { file, edited: false } },
    { input: { type: "mouseMove", x: 200, y: 2 } },
    evaluate(`await waitFor(() => document.body.dataset.chromeRevealed === 'true', 'Top edge did not reveal controls');`),
    { input: { type: "keyDown", keyCode: "J", modifiers: [mod, "shift"] } },
    { input: { type: "keyUp", keyCode: "J", modifiers: [mod, "shift"] } },
    evaluate(`await waitFor(() => document.body.dataset.zen === 'false', 'Zen shortcut did not exit');`),
    { nativeMenuState: { path: ["View", "Zen Mode"], enabled: true, checked: false } },
  ]);
});

// Round-two native cases are added here for the GUI worker. Do not run in the chrome lane.
await test("r2-chrome-zen-session", async () => {
  const name = "r2-chrome-zen-session", file = fixture(name + "/note.md", note);
  await launch(name, file, [
    evaluate(`assert(document.body.dataset.zen !== 'true', 'Legacy config restored zen');`),
    { nativeMenu: ["View", "Zen Mode"] },
    { input: { type: "mouseMove", x: 200, y: 2 } },
    evaluate(`await waitFor(() => document.body.dataset.chromeRevealed === 'true', 'Zen reveal failed');
      assert(!document.querySelector('#zen-hint').hidden, 'No zen exit hint');
      for (const button of document.querySelectorAll('.pane-controls [data-mode], .reader-options summary')) {
        const r = button.getBoundingClientRect(), hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        assert(hit === button || button.contains(hit), 'Zen toolbar is blocked');
      }`),
    { input: { type: "keyDown", keyCode: "Escape" } },
    { input: { type: "keyUp", keyCode: "Escape" } },
    evaluate(`await waitFor(() => document.body.dataset.zen === 'false', 'Escape did not exit zen');`),
    { nativeMenu: ["View", "Zen Mode"] }, { menuQuit: true },
  ], "read", undefined, 0, "source", { prepare: profile => fs.writeFileSync(path.join(profile, "config"), "zen-mode = true\n") });
  await launch(name, file, [evaluate(`assert(document.body.dataset.zen !== 'true', 'Zen survived relaunch');`)]);
});

await test("r2-chrome-tab-focus-and-Aa", async () => {
  const name = "r2-chrome-tab-focus-and-Aa", a = fixture(name + "/PLAN.md", note), b = fixture(name + "/PLAN_ARCHIVE.md", note);
  await launch(name, a, [
    { nativeMenu: ["View", "Pin Tab"] },
    evaluate(`await window.simplemd.openPath(${quote(b)});`),
    { nativeMenu: ["View", "Pin Tab"] },
    evaluate(`await waitFor(() => document.querySelectorAll('.tab[data-pinned=true]').length === 2, 'Pins missing');
      const labels = [...document.querySelectorAll('.tab-short')].map(node => node.textContent);
      assert(new Set(labels).size === labels.length, 'Pinned labels collide');
      document.querySelector('[role=tab]').click();`),
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPath === ${quote(a)}, 'Pinned tab did not activate'); const mode = document.querySelector('[data-mode=live]'); mode.click();
      await waitFor(() => document.activeElement?.classList.contains('cm-content'), 'Live lacks typing focus');
      window.r2ModeX = mode.getBoundingClientRect().x;`),
    ...appendCharacter("!"),
    evaluate(`document.querySelector('[data-mode=source]').click();
      await waitFor(() => document.activeElement?.classList.contains('cm-content'), 'Source lacks typing focus');
      assert(document.querySelector('[data-mode=live]').getBoundingClientRect().x === window.r2ModeX, 'Toolbar shifted');
      const options = document.querySelector('.reader-options'); options.open = true; options.querySelector('button').focus();`),
    { input: { type: "keyDown", keyCode: "Escape" } },
    { input: { type: "keyUp", keyCode: "Escape" } },
    evaluate(`assert(!document.querySelector('.reader-options').open && document.activeElement.matches('.reader-options summary'), 'Aa did not dismiss and restore focus');`),
    { dialog: { response: 1 } }, { menuQuit: true },
  ]);
});

await test("r2-chrome-first-autosave-close", async () => {
  const name = "r2-chrome-first-autosave-close", file = fixture(name + "/note.md", note);
  await launch(name, file, [
    evaluate(`await window.simplemd.setSettings({ autosave: true }); document.querySelector('[data-mode=live]').click();`),
    ...appendCharacter("!"),
    evaluate(`await new Promise(resolve => setTimeout(resolve, 1400)); assert(!document.querySelector('#dirty').hidden, 'Tiny first burst autosaved');`),
    { dialog: { response: 2 } },
    evaluate(`assert(await window.simplemd.closeTab(Number(document.documentElement.dataset.documentId)) === false, 'Cancel closed the guarded tab');
      assert(editorText().endsWith('!') && !document.querySelector('#dirty').hidden, 'Cancel lost the guarded edit');`),
    { dialog: { response: 1 } }, { menuQuit: true },
  ]);
  assert.equal(fs.readFileSync(file, "utf8"), note, "Guarded first edit overwrote the file");
});

if (process.platform !== "win32") await test("tabs-pinned-alias-relaunch", async () => {
  const name = "tabs-pinned-alias-relaunch";
  const file = fixture(name + "/target.md", "# Pin target\n");
  const alias = path.join(path.dirname(file), "my-pin.md");
  fs.symlinkSync(file, alias);
  await launch(name, alias, [{ nativeMenu: ["View", "Pin Tab"] }, { menuQuit: true }]);
  const state = fs.readFileSync(path.join(root, name, "profile/settings.json"), "utf8");
  assert.deepEqual(JSON.parse(state).pinnedPaths, [alias], "Pin saved the target spelling.");
  const prepare = (profile: string) => fs.writeFileSync(path.join(profile, "settings.json"), state);
  await launch(name, "", [
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(alias)}, 'Pin did not restore its alias');
      assert(document.querySelector('[role=tab]').dataset.pinned === 'true', 'Alias restored as an ordinary tab');`),
  ], "read", undefined, 0, "source", { prepare });
  await launch(name, file, [
    evaluate(`await waitFor(() => document.querySelector('[role=tab]').dataset.pinned === 'true', 'Canonical open did not inherit the pin');
      assert(document.querySelectorAll('[role=tab]').length === 1, 'Alias and target restored as two tabs');
      assert(document.documentElement.dataset.documentPath === ${quote(file)}, 'Pinned alias replaced the requested spelling');`),
    { nativeMenu: ["View", "Unpin Tab"] },
    evaluate(`await waitFor(() => document.querySelector('[role=tab]').dataset.pinned === 'false', 'Unpin left the canonical alias pinned');`),
    { menuQuit: true },
  ], "read", undefined, 0, "source", { prepare });
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(root, name, "profile/settings.json"), "utf8")).pinnedPaths, []);
});

await test("tabs-pinned-relaunch", async () => {
  const name = "tabs-pinned-relaunch", a = fixture(name + "/a.md", note), b = fixture(name + "/b.md", "# B\n"), c = fixture(name + "/missing.md", "# Missing\n");
  await launch(name, a, [
    { nativeMenu: ["View", "Pin Tab"] },
    evaluate(`await window.simplemd.openPath(${quote(b)});`),
    { nativeMenu: ["View", "Pin Tab"] },
    evaluate(`await window.simplemd.openPath(${quote(c)});`),
    { nativeMenu: ["View", "Pin Tab"] },
    { input: { type: "keyDown", keyCode: "W", modifiers: [mod] } },
    { input: { type: "keyUp", keyCode: "W", modifiers: [mod] } },
    evaluate(`assert(document.querySelectorAll('[role=tab]').length === 3, 'Normal close removed a pin');`),
    { menuQuit: true },
  ]);
  const state = fs.readFileSync(path.join(root, name, "profile/settings.json"), "utf8");
  assert.deepEqual(JSON.parse(state).pinnedPaths, [a, b, c]);
  fs.unlinkSync(c);
  await launch(name, "", [
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 2, 'Existing pins did not restore');
      assert([...document.querySelectorAll('[role=tab]')].every(tab => tab.dataset.pinned === 'true'), 'Restored an ordinary tab');
      assert([...document.querySelectorAll('[role=tab]')].map(tab => tab.title).join('|') === ${quote(a + "|" + b)}, 'Pin order changed');`),
    { nativeMenu: ["View", "Close Pinned Tab"] },
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 1, 'Explicit close retained the pin');`),
  ], "read", undefined, 0, "source", { prepare: profile => fs.writeFileSync(path.join(profile, "settings.json"), state) });
  // A launch that names a document shows it first. The pins wait in the tab strip, unrendered, until each is shown.
  const requested = fixture(name + "/requested.md", "# Requested\n\nAsked for at launch.\n");
  fs.rmSync(path.join(root, name, "electron.log"));
  await launch(name, requested, [
    evaluate(`assert(document.documentElement.dataset.documentPath === ${quote(requested)}, 'A pin took the place of the requested document');
      assert(document.querySelector('.document-pane[data-active="true"] [data-element="doc"] h1')?.textContent === 'Requested', 'The requested document is not on screen');
      await waitFor(() => document.querySelectorAll('[role=tab]').length === 3, 'Pins did not join the requested document');
      const tabs = [...document.querySelectorAll('[role=tab]')];
      assert(tabs.map(tab => tab.title).join('|') === ${quote(a + "|" + b + "|" + requested)}, 'Tab order changed: ' + tabs.map(tab => tab.title).join('|'));
      assert(tabs.map(tab => tab.dataset.pinned).join('|') === 'true|true|false', 'Pin state changed');
      assert(tabs[2].getAttribute('aria-selected') === 'true', 'The requested document is not the selected tab');
      assert(document.querySelectorAll('.document-pane').length === 1, 'A pin opened a pane');
      tabs[0].click();
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'A pin did not open when shown');
      assert(document.querySelector('.document-pane[data-active="true"] [data-element="doc"] h1')?.textContent === 'Smoke edit note', 'The pin shows the wrong document');`),
    { menuQuit: true },
  ], "read", undefined, 0, "source", { prepare: profile => fs.writeFileSync(path.join(profile, "settings.json"), state) });
  const launchLog = fs.readFileSync(path.join(root, name, "electron.log"), "utf8");
  assert(launchLog.includes("doc-sent name=requested.md"), "The requested document was not sent.");
  // Neither pin was rendered and sent at launch. The one that was shown came through the wake request, the other never left main.
  assert(!launchLog.includes("doc-sent name=a.md") && !launchLog.includes("doc-sent name=b.md"), "A pin was rendered at launch.");
});

await test("tab-sidebar-menu-resize-relaunch", async () => {
  const name = "tab-sidebar-menu-resize-relaunch";
  const file = fixture(`${name}/README.md`, note);
  const modifiers: ("control" | "meta" | "alt")[] = process.platform === "darwin" ? ["control", "meta"] : ["control", "alt"];
  await launch(name, file, [
    { nativeMenuState: { path: ["View", "Show Tab Sidebar"], enabled: true } },
    { nativeMenu: ["View", "Show Tab Sidebar"] },
    evaluate(`await waitFor(() => document.body.dataset.tabStyle === 'sidebar' && !document.querySelector('#tabs').hidden, 'View did not show the sidebar');
      assert(document.querySelectorAll('[role=tab]').length === 1, 'Sidebar omitted its only document');
      assert(document.querySelector('#tabs').getAttribute('aria-orientation') === 'vertical', 'Sidebar is not vertical');`),
    { nativeIdentity: { file, edited: false } },
    { input: { type: "keyDown", keyCode: "S", modifiers } },
    { input: { type: "keyUp", keyCode: "S", modifiers } },
    evaluate(`await waitFor(() => document.querySelector('#tabs').hidden, 'Sidebar shortcut did not collapse');
      assert(Math.abs(document.querySelector('#stage').getBoundingClientRect().width - innerWidth) < 1, 'Collapsed sidebar retains width');
      assert(document.querySelector('.tb-title').getBoundingClientRect().width > 30, 'Collapsed sidebar lost the visible filename');`),
    { nativeMenuState: { path: ["View", "Show Tab Sidebar"], enabled: true } },
    { nativeMenu: ["View", "Show Tab Sidebar"] },
    evaluate(`await waitFor(() => !document.querySelector('#sidebar-divider').hidden, 'Sidebar did not reopen');
      window.resizeEvents = [];
      for (const type of ['pointerdown','pointermove','pointerup','pointercancel','lostpointercapture','dblclick']) document.querySelector('#sidebar-divider').addEventListener(type, event => window.resizeEvents.push([type, event.clientX, event.pointerId, event.buttons, document.querySelector('#sidebar-divider').getAttribute('aria-valuenow')]));`),
    { input: { type: "mouseDown", x: 182, y: 110, button: "left", clickCount: 1 } },
    { input: { type: "mouseMove", x: 302, y: 110, button: "left", modifiers: ["leftbuttondown"] } },
    evaluate(`assert((await window.simplemd.ready()).settings.sidebarWidth === 180, 'Drag wrote config before release');`),
    { input: { type: "mouseUp", x: 302, y: 110, button: "left", clickCount: 1 } },
    evaluate(`await waitFor(() => document.querySelector('#sidebar-divider').getAttribute('aria-valuenow') === '300', 'Native divider drag failed');
      const deadline = performance.now() + 10000;
      while ((await window.simplemd.ready()).settings.sidebarWidth !== 300) {
        assert(performance.now() < deadline, 'Drag width did not persist: ' + JSON.stringify({ settings: (await window.simplemd.ready()).settings.sidebarWidth, events: window.resizeEvents }));
        await new Promise(resolve => setTimeout(resolve, 25));
      }`),
    { input: { type: "mouseDown", x: 302, y: 110, button: "left", clickCount: 2 } },
    { input: { type: "mouseUp", x: 302, y: 110, button: "left", clickCount: 2 } },
    evaluate(`await waitFor(() => document.querySelector('#sidebar-divider').getAttribute('aria-valuenow') === '180', 'Double click did not reset divider');`),
    { input: { type: "mouseDown", x: 182, y: 110, button: "left", clickCount: 1 } },
    { input: { type: "mouseMove", x: 302, y: 110, button: "left", modifiers: ["leftbuttondown"] } },
    { input: { type: "mouseUp", x: 302, y: 110, button: "left", clickCount: 1 } },
    evaluate(`await waitFor(() => document.querySelector('#sidebar-divider').getAttribute('aria-valuenow') === '300', 'Final width did not apply');`),
    { debug: { method: "Emulation.setEmulatedMedia", params: { features: [{ name: "forced-colors", value: "active" }] } } },
    evaluate(`const selected = getComputedStyle(document.querySelector('[role=tab][aria-selected=true]'));
      assert(selected.outlineWidth === '2px' && selected.outlineStyle === 'solid', 'Sidebar selection has no forced-colors cue');`),
    { nativeMenu: ["View", "Hide Tab Sidebar"] },
    evaluate(`await waitFor(() => document.querySelector('#tabs').hidden, 'Menu did not hide sidebar');`),
    { menuQuit: true },
  ]);
  const config = path.join(root, name, "profile", "config");
  assert(/sidebar-width = 300/.test(fs.readFileSync(config, "utf8")), "Sidebar width was not written to config.");
  assert(/sidebar-collapsed = true/.test(fs.readFileSync(config, "utf8")), "Sidebar collapse was not written to config.");
  await launch(name, file, [
    evaluate(`const settings = (await window.simplemd.ready()).settings;
      assert(settings.tabStyle === 'sidebar' && settings.sidebarWidth === 300 && settings.sidebarCollapsed, 'Sidebar settings did not survive relaunch');
      assert(document.querySelector('#tabs').hidden && document.querySelector('#sidebar-divider').hidden, 'Relaunch lost collapsed state');`),
    { input: { type: "keyDown", keyCode: "S", modifiers } },
    { input: { type: "keyUp", keyCode: "S", modifiers } },
    evaluate(`await waitFor(() => !document.querySelector('#tabs').hidden, 'Shortcut did not reopen after relaunch');
      assert(document.querySelector('#sidebar-divider').getAttribute('aria-valuenow') === '300', 'Reopened sidebar lost width');`),
    { nativeIdentity: { file, edited: false } },
  ]);
});

await test("tab-sidebar-edited-identity", async () => {
  const file = fixture("tab-sidebar-edited/README.md", note);
  await launch("tab-sidebar-edited-identity", file, [
    evaluate(`await window.simplemd.setSettings({ tabStyle: 'sidebar' });`),
    ...appendCharacter("!"),
    { nativeIdentity: { file, edited: true } },
    evaluate(`await waitFor(() => document.querySelector('[role=tab]').dataset.dirty === 'true', 'Sidebar did not show dirty state');
      await window.simplemd.setSettings({ tabStyle: 'top' });
      await window.simplemd.setSettings({ tabStyle: 'sidebar' });
      assert(!document.querySelector('#dirty').hidden && document.title === 'README.md', 'Tab style changed Edited or title state');`),
    { nativeIdentity: { file, edited: true } },
    { dialog: { response: 1 } }, { menuQuit: true },
  ], "edit");
  assert.equal(fs.readFileSync(file, "utf8"), note, "Changing tab style saved the unsaved edit.");
});

await test("tab-sidebar-native-actions-and-live-windows", async () => {
  const a = fixture("tab-sidebar-actions/one/README.md", note), b = fixture("tab-sidebar-actions/two/README.md", "# Other\n");
  const c = fixture("tab-sidebar-actions/third.md", "# Third\n");
  const context = { selectionPresent: false, editable: false, linkURL: "", imageURL: "", misspelledWord: "", suggestions: [] };
  await launch("tab-sidebar-native-actions-and-live-windows", a, [
    evaluate(`await window.simplemd.openPath(${quote(b)}); window.simplemd.command('move-tab-window');`),
    { windowCount: 2 }, { selectWindow: a },
    evaluate(`await window.simplemd.setSettings({ tabStyle: 'sidebar', sidebarWidth: 280 });
      await waitFor(() => !document.querySelector('#tabs').hidden, 'First window missed sidebar style');`),
    { selectWindow: b },
    evaluate(`await waitFor(() => !document.querySelector('#tabs').hidden, 'Second window missed live sidebar style');
      assert(document.querySelector('#sidebar-divider').getAttribute('aria-valuenow') === '280', 'Second window missed live width');
      await window.simplemd.openPath(${quote(c)});
      await waitFor(() => document.querySelectorAll('[role=tab]').length === 2, 'Second tab did not appear');`),
    { nativeContext: { selector: "#tabs .tab:first-child", context, labels: ["Close Tab", "Move Tab to New Window", process.platform === "darwin" ? "Reveal in Finder" : "Show in File Manager"], choose: "Close Tab" } },
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 1, 'Sidebar context Close Tab failed');
      assert(document.documentElement.dataset.documentPath === ${quote(c)}, 'Context close changed the active document');
      await window.simplemd.setSettings({ sidebarCollapsed: true });`),
    { selectWindow: a },
    evaluate(`await waitFor(() => document.querySelector('#tabs').hidden, 'Collapse did not apply to every window');
      await window.simplemd.setSettings({ tabStyle: 'top' });`),
    { selectWindow: c },
    evaluate(`await waitFor(() => document.querySelector('#tabs').getAttribute('aria-orientation') === 'horizontal', 'Top style did not apply to every window');
      await window.simplemd.setSettings({ tabStyle: 'sidebar', sidebarCollapsed: false });
      assert(await window.simplemd.openPath(${quote(b)}), 'Middle click fixture did not open');
      await waitFor(() => {
        const tabs = document.querySelector('#tabs');
        return !tabs.hidden && tabs.getAttribute('aria-orientation') === 'vertical'
          && tabs.querySelector('[aria-selected=true]')?.title === ${quote(b)}
          && !tabs.getAnimations({ subtree: true }).some(animation => animation.playState === 'running' || animation.pending);
      }, 'Sidebar did not settle on the intended row');
      document.querySelector('#tabs').addEventListener('auxclick', event => {
        window.middleClickTarget = event.isTrusted && event.button === 1 ? event.target.closest('[role=tab]')?.title : null;
      }, { once: true });`),
    { middleClick: '#tabs [role=tab][aria-selected=true]' },
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 1, 'Native middle click did not close sidebar row');
      assert(window.middleClickTarget === ${quote(b)}, 'Native input did not reach the intended row');
      assert(document.querySelector('[role=tab]').title === ${quote(c)}, 'Middle click removed the wrong row');`),
  ]);
});

await test("tabs-keyboard-focus", async () => {
  const a = fixture("tabs-focus/a.md", note), b = fixture("tabs-focus/b.md", "# B\n"), c = fixture("tabs-focus/c.md", "# C\n");
  await launch("tabs-keyboard-focus", a, [
    evaluate(`await window.simplemd.openPath(${quote(b)}, 'edit'); await window.simplemd.openPath(${quote(c)}, 'edit');
      window.originalTabNodes = [...document.querySelectorAll('[role=tab]')];
      document.querySelector('[role=tab][aria-selected=true]').focus();`),
    { input: { type: "keyDown", keyCode: "Left" } }, { input: { type: "keyUp", keyCode: "Left" } },
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Arrow did not switch tab');
      await new Promise(r => setTimeout(r, 100));
      assert(document.activeElement.matches('[role=tab][aria-selected=true]'), 'Arrow moved focus out of the tablist');
      assert(window.originalTabNodes.every(tab => tab.isConnected), 'Tab update replaced nodes');`),
    { input: { type: "keyDown", keyCode: "Home" } }, { input: { type: "keyUp", keyCode: "Home" } },
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Home did not select first tab'); assert(document.activeElement.matches('[role=tab]'), 'Home lost focus');`),
    { input: { type: "keyDown", keyCode: "End" } }, { input: { type: "keyUp", keyCode: "End" } },
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(c)}, 'End did not select last tab'); assert(document.activeElement.matches('[role=tab]'), 'End lost focus');`),
    evaluate(`assert([...document.querySelectorAll('[role=tab] button')].every(button => button.tabIndex === -1), 'Nested close buttons are focusable');`),
    { debug: { method: "Emulation.setEmulatedMedia", params: { features: [{ name: "forced-colors", value: "active" }] } } },
    evaluate(`const style = getComputedStyle(document.querySelector('[role=tab][aria-selected=true]')); assert(style.outlineWidth === '2px' && style.outlineStyle === 'solid', 'Selected tab has no forced-colors outline');`),
    { input: { type: "keyDown", keyCode: "Delete" } }, { input: { type: "keyUp", keyCode: "Delete" } },
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 2, 'Delete did not close the focused tab');`),
  ], "edit");
});

await test("tabs-last-active-switch", async () => {
  const a = fixture("tabs-last-active/a.md", "# A\n");
  const b = fixture("tabs-last-active/b.md", "# B\n");
  const c = fixture("tabs-last-active/c.md", "# C\n");
  const active = (file: string) => evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)}, 'Wrong tab was activated');`);
  await launch("tabs-last-active-switch", a, [
    evaluate(`await window.simplemd.openPath(${quote(b)}); await window.simplemd.openPath(${quote(c)}); await window.simplemd.openPath(${quote(a)});`),
    { input: { type: "keyDown", keyCode: "F6", modifiers: [mod, "shift"] } },
    { input: { type: "keyUp", keyCode: "F6", modifiers: [mod, "shift"] } },
    active(c),
    { nativeMenu: ["View", "Switch to Last Active Tab"] },
    active(a),
    { nativeMenu: ["View", "Next Tab"] },
    active(b),
    { input: { type: "keyDown", keyCode: "Tab", modifiers: ["control"] } },
    { input: { type: "keyUp", keyCode: "Tab", modifiers: ["control"] } },
    active(c),
  ]);
});

await test("tabs-sibling-command-click", async () => {
  const a = fixture("tabs-links/a.md", "# Link A\n\n[Sibling](b.md)\n"), b = fixture("tabs-links/b.md", "# Link B\n");
  await launch("tabs-links", a, [
    evaluate(`document.querySelector('#doc a').dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, ${process.platform === "darwin" ? "metaKey" : "ctrlKey"}: true }));
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Modified click did not open sibling.');
      assert(document.querySelectorAll('[role="tab"]').length === 2, 'Modified click replaced current tab.');
      await window.simplemd.closeTab(Number(document.documentElement.dataset.documentId));
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Link origin did not return.');
      document.querySelector('#doc a').click();
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Plain click did not navigate.');
      assert(document.querySelectorAll('[role="tab"]').length === 1, 'Plain click created another tab.');
      window.simplemd.command('nav-back');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Back did not navigate.');
      window.simplemd.command('nav-forward');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Forward did not navigate.');`),
  ]);
});

await test("tabs-windows", async () => {
  const a = fixture("tabs-windows/a.md", note), b = fixture("tabs-windows/b.md", "# Separate window\n");
  const c = fixture("tabs-windows/c.md", "# New tab in remaining window\n");
  await launch("tabs-windows", a, [
    ...appendCharacter("!"),
    evaluate(`window.simplemd.command('move-tab-window');`),
    { wait: 300 },
    { windowCount: 1 },
    { selectWindow: 0 },
    { save: true },
    evaluate(`await window.simplemd.openPath(${quote(a)}, 'edit');`),
    { windowCount: 1 },
    evaluate(`await window.simplemd.setSettings({ openIn: 'window' }); await window.simplemd.openPath(${quote(b)}, 'edit');`),
    { windowCount: 2 },
    { selectWindow: b },
    evaluate(`await window.simplemd.setSettings({ openIn: 'tab' }); window.simplemd.command('close-tab');`),
    { wait: 200 },
    { windowCount: 1 },
    { selectWindow: a },
    evaluate(`await window.simplemd.openPath(${quote(c)}, 'edit');`),
    { windowCount: 1 },
  ], "edit");
  assert.deepEqual(fs.readFileSync(a), Buffer.from(note + "!"), "Moving a dirty tab lost unsaved bytes.");
});

await test("open-quickly-shortcut-scope-tab-pane", async () => {
  const a = fs.realpathSync.native(fixture("open-quickly/active.md", "# Active\n"));
  const b = fs.realpathSync.native(fixture("open-quickly/unique-quickly-guide.mdx", "# Guide\n"));
  const c = fs.realpathSync.native(fixture("open-quickly/unique-quickly-other.markdown", "# Other\n"));
  const key = (keyCode: string, modifiers: NonNullable<KeyboardInputEvent["modifiers"]> = []): Step[] => [
    { input: { type: "keyDown", keyCode, modifiers } }, { input: { type: "keyUp", keyCode, modifiers } },
  ];
  await launch("open-quickly", a, [
    ...key("O", [mod, "shift"]),
    evaluate(`await waitFor(() => !document.querySelector('#picker').hidden && document.querySelector('#picker .picker-scope') && document.activeElement.id === 'picker-input', 'Open Quickly shortcut failed.');
      assert(document.querySelector('#picker .picker-scope').textContent === 'This repo', 'Initial scope differs.');`),
    ...key("Tab"),
    evaluate(`assert(document.activeElement.matches('#picker .picker-scope') && document.activeElement.textContent === 'This repo', 'Tab did not focus the scope switch.');`),
    ...key("Enter"),
    evaluate(`assert(document.querySelector('#picker .picker-scope').textContent === 'Everywhere', 'Enter on the scope button did not change scope.');`),
    ...key("Space"),
    evaluate(`assert(document.querySelector('#picker .picker-scope').textContent === 'This repo', 'Space on the scope button did not change scope.');`),
    ...key("Tab", ["shift"]),
    evaluate(`const input = document.querySelector('#picker-input'); input.value = 'unique-quickly-guide'; input.dispatchEvent(new Event('input'));
      const rows = () => [...document.querySelectorAll('#picker-list [role=option]')].map(row => row.title);
      await waitFor(() => rows().includes(${quote(b)}), 'Folder result missing.').catch(error => { throw new Error(error.message + ' Expected ' + ${quote(b)} + '; found ' + JSON.stringify(rows())); });`),
    ...key("Enter"),
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Result did not open.');
      assert(document.querySelectorAll('[role=tab]').length === 2, 'Result did not open a tab.');`),
    { nativeMenu: ["File", "Open Quickly…"] },
    evaluate(`await waitFor(() => !document.querySelector('#picker').hidden && document.querySelector('#picker .picker-scope'), 'Native Open Quickly menu failed.');
      const input = document.querySelector('#picker-input'); input.value = 'unique-quickly-other'; input.dispatchEvent(new Event('input'));
      await waitFor(() => [...document.querySelectorAll('#picker-list [role=option]')].some(row => row.title === ${quote(c)}), 'Other result missing.');`),
    ...key("Enter", [mod]),
    evaluate(`await waitFor(() => document.querySelectorAll('.document-pane').length === 2 && document.documentElement.dataset.documentPainted === ${quote(c)}, 'Other pane did not open.');
      assert([...document.querySelectorAll('.document-pane')].some(p => p.dataset.documentPath === ${quote(b)}), 'Opening beside replaced the original pane.');`),
    ...key("O", [mod, "shift"]),
    evaluate(`await waitFor(() => !document.querySelector('#picker').hidden && document.querySelector('#picker .picker-scope'), 'Finder did not reopen.');
      assert(document.querySelector('#picker .picker-scope').textContent === 'This repo', 'Scope was not remembered.');
      const input = document.querySelector('#picker-input'); input.value = 'unique-quickly-guide'; input.dispatchEvent(new Event('input'));`),
    ...key("Enter"),
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Existing result did not focus.');
      assert(document.querySelectorAll('[role=tab]').length === 3, 'Existing result duplicated a tab.');`),
    { windowCount: 1 },
  ], "read", undefined, 0, "source", { prepare: profile => fs.writeFileSync(path.join(profile, "config"), "open-in = window\nopen-quickly-scope = repo\n") });
});

await test("tabs-scroll-selection-shortcuts", async () => {
  const source = ("# Scroll\n\nA paragraph with enough text to fill the editor.\n\n").repeat(1800).slice(0, 100000);
  const a = fixture("tabs-scroll/a.md", source), b = fixture("tabs-scroll/b.md", "# Next\n");
  const key = (keyCode: string, modifiers: NonNullable<KeyboardInputEvent["modifiers"]> = []): Step[] => [
    { input: { type: "keyDown", keyCode, modifiers } }, { input: { type: "keyUp", keyCode, modifiers } },
  ];
  await launch("tabs-scroll", a, [
    evaluate(`window.scrollId = Number(document.documentElement.dataset.documentId);
      const view = document.querySelector('.cm-content').cmTile.root.view;
      view.dispatch({ selection: { anchor: 50000 }, scrollIntoView: true });
      await waitFor(() => view.scrollDOM.scrollTop > 1000, 'Scroll did not move.');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      window.savedScroll = view.scrollSnapshot().value;
      await window.simplemd.openPath(${quote(b)}, 'edit');
      await window.simplemd.activateTab(window.scrollId);
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Scrolled tab did not return.');
      const restored = document.querySelector('.cm-content').cmTile.root.view;
      assert(restored.state.selection.main.head === 50000, 'Selection lost across switch.');
      await waitFor(() => { const scroll = restored.scrollSnapshot().value; return scroll.range.head === window.savedScroll.range.head && Math.abs(scroll.yMargin - window.savedScroll.yMargin) < 3; }, 'Visible source position lost across switch.');
      const otherId = [...document.querySelectorAll('[role=tab]')].map(tab => Number(tab.dataset.documentId)).find(id => id !== window.scrollId);
      await Promise.all([window.simplemd.activateTab(otherId), window.simplemd.activateTab(window.scrollId), window.simplemd.activateTab(otherId), window.simplemd.activateTab(window.scrollId)]);
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)} && document.querySelectorAll('.cm-editor').length === 1, 'Rapid activations did not converge.');
      assert(document.querySelector('[role=tab][aria-selected=true]').dataset.documentId === document.querySelector('.document-pane[data-active=true]').dataset.documentId, 'Rapid activation selected the wrong tab.');`),
    ...key("Tab", ["control"]),
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(b)}, 'Control-Tab did not cycle.');
      window.simplemd.command('mode-read');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Next', 'Selected tab showed a different document.');
      assert(document.querySelector('[role=tab][aria-selected=true]').dataset.documentId === document.querySelector('.document-pane[data-active=true]').dataset.documentId, 'Read selected the wrong tab.');`),
    ...key("1", [mod]),
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)}, 'Tab number did not jump.');`),
    ...key("T", [mod]),
    evaluate(`await waitFor(() => document.querySelectorAll('[role="tab"]').length === 3, 'New tab shortcut failed.');`),
    ...key("W", [mod]),
    evaluate(`await waitFor(() => document.querySelectorAll('[role="tab"]').length === 2, 'Close tab shortcut failed.');`),
    { windowCount: 1 },
  ], "edit");
  assert.deepEqual(fs.readFileSync(a), Buffer.from(source));
});

await test("read-reopen-position", async () => {
  const text = "# Plan\n\n## Explicit\n\n" + Array.from({length: 140}, (_, i) => `Paragraph ${i}.\n\n`).join("");
  const file = fixture("read-reopen/note.md", text);
  const other = fixture("read-reopen/other.md", "# Other\n\n[Explicit heading](note.md#explicit)\n");
  await launch("read-reopen-position", file, [
    evaluate(`const scroller = document.querySelector('[data-element=read-scroll]');
      const paragraph = () => [...document.querySelectorAll('[data-element=doc] p')].find(p => p.textContent === 'Paragraph 90.');
      window.reopenPosition = () => paragraph()?.getBoundingClientRect().top - document.querySelector('[data-element=read-scroll]')?.getBoundingClientRect().top;
      paragraph().scrollIntoView({block:'start'}); scroller.scrollTop += 7;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      window.reopenOffset = window.reopenPosition();
      assert(scroller.scrollTop > 1000, 'Fixture has no reading position to restore');
      await window.simplemd.closeTab(Number(document.querySelector('.document-pane').dataset.documentId));`),
    evaluate(`window.simplemd.command('reopen-closed-tab');
      await waitFor(() => Math.abs(window.reopenPosition() - window.reopenOffset) <= 2, 'Reopen Closed Tab lost the reading position');
      await window.simplemd.closeTab(Number(document.querySelector('.document-pane').dataset.documentId));`),
    evaluate(`await window.simplemd.openPath(${quote(file)}, 'read');
      await waitFor(() => Math.abs(window.reopenPosition() - window.reopenOffset) <= 2, 'Opening a recently closed file lost the reading position');
      await window.simplemd.closeTab(Number(document.querySelector('.document-pane').dataset.documentId));`),
    evaluate(`await window.simplemd.openPath(${quote(other)}, 'read');
      await waitFor(() => document.querySelector('[data-element=doc] a'), 'Companion link did not open');
      const link = document.querySelector('[data-element=doc] a'); link.focus(); link.click();
      await waitFor(() => document.activeElement.id === 'user-content-explicit' && document.querySelector('[data-element=read-scroll]').scrollTop < 250, 'Saved reading position overrode the explicit heading');`),
  ]);
  assert.equal(fs.readFileSync(file, "utf8"), text);
});

await test("tabs-resident-closed-read-checker", async () => {
  const text = "# Resident reopen\n\nReadable text.\n";
  const file = fixture("tabs-resident-checker/note.md", text);
  await launch("tabs-resident-closed-read-checker", file, [
    evaluate(`window.simplemd.command('close-tab');`), { wait: 200 }, { visibility: false },
    evaluate(`await window.simplemd.openPath(${quote(file)}, 'read');`),
    assertPerfDocument(file, text),
  ], "read");
});

for (const native of [false, true]) await test(`tabs-last-close-${native ? "native" : "command"}`, async () => {
  const name = `tabs-last-close-${native ? "native" : "command"}`;
  const file = fixture(`${name}/note.md`, note);
  await launch(name, file, [
    evaluate(`window.residentToken = 'same renderer';`),
    native ? { closeWindow: true } : evaluate(`window.simplemd.command('close-tab');`),
    { wait: 200 }, { windowCount: 1 }, { visibility: false },
    evaluate(`assert(document.querySelectorAll('.cm-editor').length === 0 && document.querySelectorAll('[role="tab"]').length === 0, 'Closed layout was retained'); assert(document.documentElement.dataset.documentPath === undefined, 'Closed window retained document identity');
      await window.simplemd.openPath(${quote(file)}, 'edit');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(file)}, 'Resident window did not reopen');
      assert(window.residentToken === 'same renderer', 'Reopen replaced resident renderer');`),
    { visibility: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(note));
});


const contextBase = { selectionPresent: false, editable: false, linkURL: "", imageURL: "", misspelledWord: "", suggestions: [] };
await test("native-menu-rebuilds", async () => {
  const a = fixture("native-menu-rebuilds/a.md", note), b = fixture("native-menu-rebuilds/b.md", "# Recent\n");
  await launch("native-menu-rebuilds", a, [
    evaluate(`await waitFor(() => document.querySelector('.document-pane[data-active=true]')?.dataset.documentId, 'No active document');
      await window.simplemd.gitStatus(Number(document.querySelector('.document-pane[data-active=true]').dataset.documentId));`),
    { nativeMenus: "capture" },
    evaluate(`window.simplemd.command('zoom-in');`),
    { nativeMenus: "unchanged" },
    evaluate(`const current = document.querySelector('.document-pane[data-active=true] [data-element=modes] button[aria-pressed=true]')?.dataset.mode;
      window.nextMenuMode = current === 'live' ? 'source' : 'live';
      window.simplemd.command('mode-' + window.nextMenuMode);
      await waitFor(() => document.querySelector('.document-pane[data-active=true] [data-element=modes] button[aria-pressed=true]')?.dataset.mode === window.nextMenuMode, 'Mode did not update');`),
    { nativeMenus: "app-only" },
    evaluate(`await window.simplemd.openPath(${quote(b)}, 'edit');`),
    { nativeMenus: "recents" },
  ], "edit");
});

await test("native-context-link-image", async () => {
  const sibling = fixture("native-context/sibling.md", "# Sibling\n");
  const image = fixture("native-context/image.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20"/></svg>');
  const file = fixture("native-context/note.md", "[Sibling](sibling.md)\n\n![Image](image.svg)\n\n[Bottom](#bottom)\n\n" + "Paragraph.\n\n".repeat(80) + "# Bottom\n");
  await launch("native-context-link-image", file, [
    evaluate(`await waitFor(() => document.querySelector('.prose a') && document.querySelector('.prose img'), 'Context fixtures did not render');`),
    { nativeContext: { selector: ".prose img", context: { ...contextBase, imageURL: new URL("file://" + image).href }, labels: ["Copy Image Address", process.platform === "darwin" ? "Reveal in Finder" : process.platform === "win32" ? "Reveal in Explorer" : "Show in File Manager"] } },
    { nativeContext: { selector: '.prose a[href="#user-content-bottom"]', context: { ...contextBase, linkURL: "#user-content-bottom" }, labels: ["Open Link", "Copy Link"], choose: "Open Link" } },
    evaluate(`await waitFor(() => document.querySelector('.document-pane [data-element=read] .scroller')?.scrollTop > 0, 'Context fragment did not scroll');`),
    { nativeContext: { selector: ".prose a", context: { ...contextBase, linkURL: new URL("file://" + sibling).href }, labels: ["Open Link", "Copy Link", "Open in New Tab"], choose: "Open in New Tab" } },
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 2 && document.documentElement.dataset.documentPath === ${quote(sibling)}, 'Context action did not open sibling tab');`),
  ]);
});
await test("native-context-table-tsv", async () => {
  const file = fixture("native-context-tsv/note.md", "| Name | Notes |\n| --- | --- |\n| **Abby** | First<br>Second |\n");
  await launch("native-context-table-tsv", file, [
    evaluate(`await waitFor(() => document.querySelector('#doc td'), 'Table did not render');`),
    { nativeContext: { selector: "#doc td", context: contextBase, labels: ["Copy Table as TSV"], choose: "Copy Table as TSV" } },
    evaluate(`await waitFor(() => document.querySelector('#toast').textContent === 'Copied table as TSV.', 'Table copy was not announced');`),
  ]);
});
await test("native-context-spelling", async () => {
  const text = "\ufeffwrod 😀\r\nnext  \rlast\n";
  const file = fixture("native-spelling/note.md", text);
  await launch("native-context-spelling", file, [
    evaluate(`await waitFor(() => document.querySelector('.cm-line'), 'Missing editor');`),
    { nativeContext: { selector: ".cm-line", context: { ...contextBase, editable: true, misspelledWord: "wrod", suggestions: ["word"] }, labels: ["word", "Add to Dictionary", "Cut", "Copy", "Paste", "Paste as Plain Text", "Select All"], choose: "word" } },
    evaluate(`await waitFor(() => editorText().startsWith('word'), 'Spelling action did not replace through CodeMirror');`),
    { save: true },
    evaluate(`window.simplemd.command('undo'); await waitFor(() => editorText().startsWith('wrod'), 'Spelling undo did not restore source');`),
    { save: true },
  ], "edit");
  assert.deepEqual(fs.readFileSync(file), Buffer.from(text));
});
await test("native-recents-identity-accent", async () => {
  const file = fixture("native-recents/note.md", "# Native\n");
  await launch("native-recents-identity-accent", file, [
    evaluate(`const ready = await window.simplemd.ready(); assert(ready.settings.recents.includes(${quote(file)}), 'Opened file missing from recents');`),
    { nativeIdentity: { file, edited: false } },
    ...appendCharacter("x"),
    { nativeIdentity: { file, edited: true } },
    evaluate(`window.simplemd.command('undo'); await waitFor(() => document.querySelector('#dirty').hidden, 'Undo retained edited state');`),
    { nativeIdentity: { file, edited: false } },
    evaluate(`document.documentElement.style.setProperty('--tab-accent', '#000000');`),
    { nativeAccent: true },
    evaluate(`if (document.body.dataset.platform !== 'linux') await waitFor(() => document.documentElement.style.getPropertyValue('--tab-accent') === document.documentElement.style.getPropertyValue('--system-accent'), 'Accent event did not update tabs');`),
    { nativeMenu: ["File", "Open Recent", "Clear Menu"] },
    evaluate(`assert((await window.simplemd.ready()).settings.recents.length === 0, 'Clear Menu retained recents'); window.simplemd.command('new'); await waitFor(() => document.documentElement.dataset.documentPath === '', 'Untitled tab did not open');`),
    { nativeIdentity: { file: "", edited: false } },
  ], "edit");
});
if (process.platform === "darwin") await test("native-find-pasteboard", async () => {
  const file = fixture("native-find/note.md", "find this word\n");
  await launch("native-find-pasteboard", file, [
    { nativeFind: null },
    evaluate(`const line = document.querySelector('.prose p'); const range = document.createRange(); range.selectNodeContents(line); window.getSelection().removeAllRanges(); window.getSelection().addRange(range);`),
    { nativeMenu: ["Edit", "Use Selection for Find"] },
    { wait: 100 },
    { nativeFind: "find this word" },
    { nativeMenu: ["Edit", "Find…"] },
    evaluate(`await waitFor(() => document.querySelector('#find-input').value === 'find this word', 'Read find did not read system pasteboard'); document.querySelector('#find-input').dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true})); window.simplemd.command('toggle-edit'); await waitFor(() => document.querySelector('.cm-content'), 'Editor did not open');`),
    { nativeMenu: ["Edit", "Find…"] },
    evaluate(`await waitFor(() => document.querySelector('.cm-search input[name=search]')?.value === 'find this word', 'Editor find did not read system pasteboard');`),
  ]);
});

await test("read-interaction-keyboard", async () => {
  const columns = Array.from({ length: 12 }, (_, i) => `HeadingColumn${i + 1}`);
  const table = [columns, columns.map(() => "---"), columns].map(row => `| ${row.join(" | ")} |`).join("\n");
  const file = fixture("read-interaction/note.md", "# Read\n\n[Missing](#missing)\n\n" + table + "\n\n```js\nconst value = 42;\n```\n");
  const other = fixture("read-interaction/other.md", "# Other\n");
  await launch("read-interaction-keyboard", file, [
    { debug: { method: "Emulation.setFocusEmulationEnabled", params: { enabled: true } } },
    evaluate(`const scroller = document.querySelector('[data-element=read-scroll]');
      document.querySelector('a[href$="missing"]').click();
      assert(document.querySelector('[data-element=nav-back]').hidden && document.querySelector('#toast').classList.contains('show'), 'Missing fragment changed history or gave no notice');
      await waitFor(() => document.querySelector('smd-table-scroll')?.tabIndex === 0, 'The table did not offer a keyboard scroll region');
      assert(scroller.scrollWidth <= scroller.clientWidth, 'The table widened the reader');
      document.querySelector('smd-table-scroll').focus();`),
    { input: { type: "keyDown", keyCode: "Right" } },
    { input: { type: "keyUp", keyCode: "Right" } },
    evaluate(`await waitFor(() => document.querySelector('smd-table-scroll').scrollLeft > 0, 'Arrow key did not scroll the table');
      const copy = document.querySelector('.copy-code');
      copy.click();
      await waitFor(() => document.querySelector('#toast').textContent === 'Copied code.', 'Clipboard success was not announced');
      window.simplemd.command('mode-source');
      await waitFor(() => document.activeElement?.matches('.cm-content'), 'Source mode did not take focus');
      window.simplemd.command('mode-read');
      await waitFor(() => document.activeElement?.matches('[data-element=read-scroll]') && getComputedStyle(document.activeElement).outlineStyle === 'solid', 'Read mode focus is not visible');
      document.querySelector('[data-mode=read]').focus();`),
    { input: { type: "keyDown", keyCode: "Right" } },
    { input: { type: "keyUp", keyCode: "Right" } },
    evaluate(`await waitFor(() => document.querySelector('[data-element=edit]').dataset.mode === 'live', 'Arrow navigation did not open Live');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      assert(document.activeElement?.matches('[data-mode=live]') && getComputedStyle(document.activeElement).outlineStyle === 'solid', 'Arrow navigation did not visibly focus the mode control');
      await window.simplemd.openPath(${quote(other)}, 'read');
      await window.simplemd.openPath(${quote(file)}, 'read');
      await waitFor(() => document.querySelector('#doc a[href$="missing"]'), 'Read tab did not return');
      document.querySelector('#doc a[href$="missing"]').focus();
      window.simplemd.command('next-tab');
      await waitFor(() => document.querySelector('#doc h1')?.textContent === 'Other', 'Next Tab did not open the companion');
      assert(document.activeElement?.matches('[data-element=read-scroll]') && getComputedStyle(document.activeElement).outlineStyle === 'solid', 'Next Tab lost visible reader focus');
      document.querySelector('[role=tab][aria-selected=true]').focus();`),
    { input: { type: "keyDown", keyCode: "Left" } },
    { input: { type: "keyUp", keyCode: "Left" } },
    evaluate(`await waitFor(() => document.activeElement?.matches('[role=tab][aria-selected=true]') && document.activeElement.textContent.includes('note.md'), 'Tab arrow did not move focus');
      assert(getComputedStyle(document.activeElement).outlineStyle === 'solid', 'Tab arrow moved focus without a visible indicator');`),
  ]);
});

await test("read-view-image", async () => {
  const file = fixture("read-view-image/note.md", "# Start\n\n" + "Keep reading. ".repeat(1000)
    + "\n\n![Big](large.svg)\n\n[![Linked](large.svg)](#end)\n\n## End\n");
  const image = fixture("read-view-image/large.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800"><rect width="1200" height="800" fill="#4060a0"/></svg>');
  await launch("read-view-image", file, [
    { debug: { method: "Emulation.setFocusEmulationEnabled", params: { enabled: true } } },
    { debug: { method: "Emulation.setDeviceMetricsOverride", params: { width: 860, height: 700, deviceScaleFactor: 1, mobile: false } } },
    evaluate(`const image = document.querySelector('img[alt=Big]');
      await waitFor(() => image?.naturalWidth === 1200 && image.tabIndex === 0, 'The loaded image has no keyboard action');
      image.scrollIntoView({block:'center'}); image.focus({preventScroll:true});
      window.imageScroll = document.querySelector('#read-scroll').scrollTop;
      window.imageRequests = performance.getEntriesByName(image.currentSrc).length;
      assert(window.imageScroll > 0 && document.activeElement === image, 'The loaded image did not take focus below the fold');`),
    { debug: { method: "Input.dispatchKeyEvent", params: { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 } } },
    { debug: { method: "Input.dispatchKeyEvent", params: { type: "keyUp", key: "Enter", code: "Enter" } } },
    evaluate(`const dialog = document.querySelector('dialog[open]'); const canvas = dialog?.querySelector('canvas');
      assert(canvas?.width === 1200 && canvas.getBoundingClientRect().width < 1200,
        'Loaded image did not fit in the viewer: ' + JSON.stringify({focus:document.activeElement.outerHTML.slice(0,250), dialog:dialog?.getBoundingClientRect(), actual:canvas?.width, fit:canvas?.getBoundingClientRect().width}));
      dialog.querySelector('[aria-pressed]').click();
      assert(canvas.getBoundingClientRect().width === 1200, 'Native-size image was scaled');`),
    { debug: { method: "Input.dispatchKeyEvent", params: { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 } } },
    { debug: { method: "Input.dispatchKeyEvent", params: { type: "keyUp", key: "Escape", code: "Escape" } } },
    evaluate(`const image = document.querySelector('img[alt=Big]');
      assert(!document.querySelector('dialog[open]') && document.activeElement === image && document.querySelector('#read-scroll').scrollTop === window.imageScroll, 'Escape did not restore focus and scroll');
      assert(performance.getEntriesByName(image.currentSrc).length === window.imageRequests, 'Viewer requested the image again');
      const link = document.querySelector('img[alt=Linked]').closest('a');
      link.scrollIntoView(); link.focus({preventScroll:true});`),
    { nativeContext: { selector: "img[alt=Linked]", context: { ...contextBase, imageURL: new URL("file://" + image).href, linkURL: "#user-content-end" }, labels: ["View Image", "Open Link"], choose: "View Image" } },
    evaluate(`await waitFor(() => document.querySelector('dialog[open]'), 'Native View Image action did not open the viewer');
      document.querySelector('dialog[open] button:last-child').click();
      document.querySelector('img[alt=Linked]').closest('a').click();`),
    evaluate(`assert(document.activeElement.id === 'user-content-end' && !document.querySelector('dialog[open]'), 'Linked image lost its link action');`),
  ]);
});

await test("read-sticky-table", async () => {
  const short = "| Short | Value |\n| --- | --- |\n| Row | Short data |\n";
  const tall = "| Tall | Value |\n| --- | --- |\n" + Array.from({length: 80}, (_, i) => `| Row ${i} | Data ${i} |\n`).join("");
  const file = fixture("read-sticky-table/note.md", "# Tables\n\n" + short + "\n" + tall);
  await launch("read-sticky-table", file, [
    { debug: { method: "Emulation.setFocusEmulationEnabled", params: { enabled: true } } },
    { debug: { method: "Emulation.setDeviceMetricsOverride", params: { width: 860, height: 700, deviceScaleFactor: 1, mobile: false } } },
    evaluate(`const [short, tall] = document.querySelectorAll('#doc table');
      const region = tall?.parentElement;
      await waitFor(() => region?.tabIndex === 0 && region.scrollHeight > region.clientHeight, 'Tall table did not expose a keyboard scroll region');
      assert(short.parentElement.scrollHeight === short.parentElement.clientHeight
        && getComputedStyle(short.tHead).position === 'static', 'Short table became sticky or scrollable');
      region.scrollIntoView({block:'start'});
      region.focus({preventScroll:true});
      window.tallTableTop = tall.tHead.getBoundingClientRect().top;
      window.tableReaderTop = document.querySelector('#read-scroll').scrollTop;`),
    { input: { type: "keyDown", keyCode: "PageDown" } },
    { input: { type: "keyUp", keyCode: "PageDown" } },
    evaluate(`const tall = document.querySelectorAll('#doc table')[1];
      const region = tall.parentElement;
      await waitFor(() => region.scrollTop > 30, 'Page Down did not scroll the table');
      const headerShift = tall.tHead.getBoundingClientRect().top - window.tallTableTop;
      assert(Math.abs(headerShift) <= 1 && document.querySelector('#read-scroll').scrollTop === window.tableReaderTop, 'The tall table header did not stay in place');
      window.tableGeometry = { view: region.clientHeight, full: region.scrollHeight, scrolled: region.scrollTop, headerShift };`),
    { record: { name: "sticky-table", eval: "window.tableGeometry" } },
    { debug: { method: "Emulation.setEmulatedMedia", params: { media: "print" } } },
    evaluate(`const tall = document.querySelectorAll('#doc table')[1];
      assert(getComputedStyle(tall.tHead).position === 'static' && getComputedStyle(tall.tHead).display === 'table-header-group'
        && tall.parentElement.scrollHeight === tall.parentElement.clientHeight && tall.rows.length === 81, 'Print clipped the tall table or lost its repeating header');`),
  ]);
});
await test("read-find-options", async () => {
  const file = fixture("read-find-options/note.md", "# Search\n\nNeedle needle nEEdle.\n\n" + "a".repeat(12000) + "!");
  await launch("read-find-options", file, [
    evaluate(`window.simplemd.command('find');
      await waitFor(() => !document.querySelector('#findbar').hidden, 'Read Find did not open');
      const input = document.querySelector('#find-input');
      window.findQuery = value => { input.value = value; input.dispatchEvent(new Event('input')); };
      const count = () => document.querySelector('#find-count').textContent;
      window.findQuery('needle'); assert(count() === '1 of 3', 'Default Find is not case insensitive');
      const matchCase = document.querySelector('#find-case'), regex = document.querySelector('#find-regex');
      assert(matchCase && regex, 'Find has no keyboard-accessible search options');
      matchCase.click();
      assert(count() === '1 of 1' && matchCase.getAttribute('aria-pressed') === 'true', 'Case-sensitive Find matched different case');
      regex.click(); window.findQuery('[');
      await waitFor(() => input.getAttribute('aria-invalid') === 'true' && /invalid/i.test(count()), 'Invalid regex was not explained');
      window.findQuery('N[eE]+dle');
      await waitFor(() => count() === '1 of 1' && !input.hasAttribute('aria-invalid'), 'Valid regex did not recover');
      const started = performance.now();
      window.findQuery('(a+)+$');
      await new Promise(resolve => requestAnimationFrame(() => resolve()));
      const frameMs = performance.now() - started;
      await waitFor(() => /too long|0 of 0/i.test(count()), 'Expensive regex did not finish or time out', 3500);
      window.findBudget = { frameMs, elapsedMs: performance.now() - started, status: count() };
      matchCase.click(); window.findQuery('n[eE]+dle');
      await waitFor(() => count() === '1 of 3', 'Find could not recover after an expensive regex');
      regex.focus(); regex.dispatchEvent(new KeyboardEvent('keydown', { key:'Escape', bubbles:true, cancelable:true }));
      assert(document.querySelector('#findbar').hidden, 'Escape from a Find toggle did not dismiss the bar');
      window.simplemd.command('find-next');
      await waitFor(() => [...(CSS.highlights.get('read-current') || [])][0]?.toString() === 'needle', 'Find Next lost regex options when the bar closed');`),
    { record: { name: "regex-find-budget", eval: "window.findBudget" } },
  ]);
});

await test("read-find-render-budget", async () => {
  const name = "read-find-render-budget";
  const file = fixture(name + "/note.md", "# Search\n");
  await launch(name, file, [
    evaluate(`const article = document.querySelector('#doc');
      const fragment = document.createDocumentFragment();
      for (let i = 0; i < 5000; i++) {
        const paragraph = document.createElement('p');
        paragraph.textContent = 'needle ' + 'plain text '.repeat(31);
        fragment.append(paragraph);
      }
      article.replaceChildren(fragment);
      window.simplemd.command('find');
      await waitFor(() => !document.querySelector('#findbar').hidden, 'Read Find did not open');
      document.querySelector('#find-regex').click();
      const input = document.querySelector('#find-input');
      window.startBudgetFind = () => { input.value = 'needle'; input.dispatchEvent(new Event('input')); };
      const counted = () => document.querySelector('#find-count').textContent;
      const start = performance.now();
      const frame = new Promise(resolve => requestAnimationFrame(() => resolve(performance.now() - start)));
      window.startBudgetFind();
      const frameMs = await frame;
      await waitFor(() => counted() === '1 of 5000', 'Find did not report 5,000 matches: ' + counted());
      assert(CSS.highlights.get('read-matches').size === 5000, 'Find dropped highlight ranges');
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      window.regexFindRender = { frameMs, elapsedMs: performance.now() - start, matches: CSS.highlights.get('read-matches').size };`),
    { record: { name: "regex-find-render", eval: "window.regexFindRender" } },
    evaluate(`const realNow = performance.now.bind(performance);
      const count = () => document.querySelector('#find-count').textContent;
      for (const method of ['createTreeWalker', 'createRange']) {
        let advanced = false;
        const original = document[method];
        performance.now = () => realNow() + (advanced ? 1000 : 0);
        document[method] = function (...args) { advanced = true; return original.apply(this, args); };
        try {
          window.startBudgetFind();
          await waitFor(() => count() !== 'Searching…', 'Find did not finish after ' + method);
          assert(advanced && /too long/.test(count()), method + ' fell outside the regex deadline: ' + count());
          assert(!CSS.highlights.get('read-matches')?.size, 'An over-budget result painted highlights');
        } finally { document[method] = original; delete performance.now; }
      }
      const excluded = document.createDocumentFragment();
      for (let i = 0; i < 6500; i++) {
        const node = document.createElement('span'); node.hidden = true;
        excluded.append(node);
      }
      document.querySelector('#doc').prepend(excluded);
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      window.startBudgetFind();
      await waitFor(() => count() !== 'Searching…', 'Find did not finish after visiting hidden nodes');
      assert(/too large/.test(count()), 'Hidden elements did not count toward the input budget: ' + count());`),
  ]);
});

await test("read-find-closed-render", async () => {
  const name = "read-find-closed-render";
  const file = fixture(name + "/note.md", "# Search\n\nA needle.\n");
  await launch(name, file, [
    evaluate(`window.simplemd.command('find');
      await waitFor(() => !document.querySelector('#findbar').hidden, 'Read Find did not open');
      const input = document.querySelector('#find-input');
      input.value = 'needle'; input.dispatchEvent(new Event('input'));
      document.querySelector('#find-regex').click();
      await waitFor(() => document.querySelector('#find-count').textContent === '1 of 1', 'Regex fixture did not match');
      document.querySelector('#find-close').click();
      const OriginalWorker = window.Worker;
      let reply;
      window.Worker = class {
        postMessage({ text }) {
          const group = text.findIndex(line => line.includes('needle'));
          reply = () => this.onmessage({ data: { matches: [[group, text[group].indexOf('needle'), 6]] } });
        }
        terminate() {}
      };
      try {
        window.simplemd.command('find-next');
        await waitFor(() => reply, 'Find Next did not start its worker');
        document.querySelector('#doc').replaceChildren(document.createTextNode('Updated document'));
        reply();
        await new Promise(resolve => requestAnimationFrame(resolve));
        assert(!CSS.highlights.get('read-current')?.size, 'Closed Find highlighted a detached range');
      } finally { window.Worker = OriginalWorker; }`),
  ]);
});

await test("read-cross-note-keyboard-heading", async () => {
  const file = fixture("read-heading/origin.md", "# Origin\n\n[Jump](target.md#destination)\n");
  fixture("read-heading/target.md", "# Target\n\n## Destination\n\nTarget text.\n");
  await launch("read-cross-note-keyboard-heading", file, [
    evaluate(`document.querySelector('#doc a').focus();`),
    { input: { type: "keyDown", keyCode: "Enter" } },
    { input: { type: "keyUp", keyCode: "Enter" } },
    evaluate(`await waitFor(() => document.querySelector('#doc #user-content-destination'), 'Cross-note heading did not mount');
      await waitFor(() => document.activeElement.id === 'user-content-destination', 'Keyboard navigation did not focus the cross-note heading');`),
  ]);
});

// ux-app: native opening policy, active title and edited state. Run only by the owner.
await test("ux-reader-policy-chrome", async () => {
  const file = fixture("ux-reader/note.md", "# Reader\n\nKeep these bytes.\n");
  const second = fixture("ux-reader/other.md", "# Other\n");
  await launch("ux-reader-policy-chrome", file, [
    evaluate(`assert(document.querySelector('.document-pane').dataset.view === 'read', 'Normal open did not use Read');
      const modes = document.querySelector('[data-element=modes]');
      assert(!modes.hidden && modes.querySelector('[data-mode=read]'), 'Read mode is not visible');
      const before = (await window.simplemd.ready()).settings.theme;
      document.querySelector('[data-element=read-scroll]').focus();
      for (const key of 'hello t') document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key, bubbles:true}));
      assert(document.querySelector('.document-pane').dataset.view === 'read', 'Bare letter opened the editor');
      assert((await window.simplemd.ready()).settings.theme === before, 'Bare letter changed appearance'); const zoom = (await window.simplemd.ready()).settings.zoom; window.simplemd.command('zoom-in'); assert(Math.abs((await window.simplemd.ready()).settings.zoom - zoom - 0.2) < 0.001, 'Zoom step is too small');`),
    { nativeMenu: ["View", "Read / Edit"] },
    ...appendCharacter("x"),
    { nativeIdentity: { file, edited: true } },
    evaluate(`const edited = document.querySelector('.window-edited'); const r = edited.getBoundingClientRect(); assert(edited.textContent === 'Edited' && r.width > 0 && r.right <= innerWidth, 'Edited is offscreen');
      assert(edited.parentElement.matches('.tb-title'), 'Edited is detached from the active filename');
      const muted = document.createElement('span'); muted.style.color = 'var(--muted)'; edited.after(muted);
      assert(getComputedStyle(edited).color === getComputedStyle(muted).color && getComputedStyle(edited).color !== getComputedStyle(edited.parentElement).color, 'Edited is not secondary text');
      muted.remove();`),
    { nativeMenu: ["View", "Read"] },
    evaluate(`await waitFor(() => document.querySelector('.document-pane').dataset.view === 'read', 'Read menu did not work'); await window.simplemd.openPath(${quote(second)});`),
    { nativeIdentity: { file: second, edited: false } },
    evaluate(`await waitFor(() => document.querySelector('.tb-title').textContent === 'other.md', 'Active title vanished with two tabs'); assert(document.title === 'other.md', 'Native title differs');`),
  ], "default");
});

await test("ux-footer-save", async () => {
  const file = fixture("ux-footer/note.md", "# Footer save\n\nKeep this text.\n");
  const html = path.join(root, "footer-saved.html"), pdf = path.join(root, "footer-saved.pdf");
  await launch("ux-footer-save", file, [
    { savePath: html },
    evaluate(`const format = document.querySelector('#export-format'); format.value = 'html'; format.dispatchEvent(new Event('change')); document.querySelector('#drag-export').click(); await waitFor(() => !document.querySelector('#drag-export').disabled, 'HTML Save did not finish'); assert(document.querySelector('#drag-export').textContent === 'Export', 'Export changed to a drag instruction');`),
    { savePath: pdf },
    evaluate(`const format = document.querySelector('#export-format'); format.value = 'pdf'; format.dispatchEvent(new Event('change')); document.querySelector('#drag-export').click(); await waitFor(() => !document.querySelector('#drag-export').disabled, 'PDF Save did not finish');`),
  ]);
  assert(fs.readFileSync(html, "utf8").includes("Footer save"), "Footer HTML Save did not write the selected path");
  assert.equal(fs.readFileSync(pdf).subarray(0, 5).toString(), "%PDF-", "Footer PDF Save did not write the selected path");
});
await test("ux-conflict-save-copy", async () => {
  const source = "# Local note\n\nKeep local bytes.\n", incoming = "# Incoming version\n";
  const file = fixture("ux-conflict-copy/note.md", source), copy = path.join(root, "mine-copy.md");
  const marker = path.join(root, "copy-dirty.png");
  await launch("ux-conflict-save-copy", file, [
    ...appendCharacter("!"), { shot: marker }, { savePath: copy },
    evaluate(`await waitFor(() => !document.querySelector('#banner').hidden, 'Conflict banner missing'); const button = [...document.querySelectorAll('#banner button')].find(button => button.textContent === 'Save mine as…'); assert(button, 'Save mine as is missing');
      const view = [...document.querySelectorAll('#banner button')].find(button => button.textContent === 'View incoming changes');
      assert(view, 'Incoming comparison missing'); view.click();
      await waitFor(() => document.querySelector('.conflict-comparison')?.open, 'Comparison did not open');
      const versions = document.querySelectorAll('.conflict-comparison pre');
      assert(versions[0].textContent.endsWith('!') && versions[1].textContent === ${quote(incoming)}, 'Comparison lost a version');
      document.querySelector('.conflict-comparison button').click();
      assert(!document.querySelector('#banner').hidden, 'Comparison resolved the conflict'); button.click(); await waitFor(() => !button.disabled, 'Conflict Save dialog did not finish'); assert(!document.querySelector('#banner').hidden && editorText().endsWith('!'), 'Saving a copy lost the local version or conflict choices');`),
  ], "edit", { marker, file, text: incoming });
  assert.equal(fs.readFileSync(file, "utf8"), incoming, "Saving a copy replaced the incoming version");
  assert.equal(fs.readFileSync(copy, "utf8"), source + "!", "Saving a copy lost local bytes");
});

await test("outline-rail-click-jump", async () => {
  const file = fixture("outline-click.md", Array.from({ length: 40 }, (_, i) => `## Chapter ${i + 1}\n\n${"Paragraph. ".repeat(100)}\n\n`).join(""));
  await launch("outline-rail-click-jump", file, [
    evaluate(`await waitFor(() => document.querySelectorAll('.outline-strip').length === 40, 'Outline did not build');
      const button = document.querySelectorAll('.outline-strip')[20]; button.click();
      await waitFor(() => button.dataset.inView === 'true', 'Jump did not reveal heading');
      const scroll = document.querySelector('[data-element="read-scroll"]');
      assert(scroll.scrollTop > 0 && getComputedStyle(scroll).scrollbarWidth === 'none', 'Rail did not replace the scrollbar');`),
  ]);
});
await test("outline-rail-pointer-scrub", async () => {
  const file = fixture("outline-scrub.md", Array.from({ length: 40 }, (_, i) => `## Chapter ${i + 1}\n\n${"Paragraph. ".repeat(100)}\n\n`).join(""));
  await launch("outline-rail-pointer-scrub", file, [
    evaluate(`await waitFor(() => document.querySelectorAll('.outline-strip').length === 40, 'Outline did not build');
      const rail = document.querySelector('.outline-rail');
      rail.style.position = 'fixed'; rail.style.inset = '100px auto auto 400px'; rail.style.width = '28px'; rail.style.height = '400px';`),
    { input: { type: "mouseMove", x: 420, y: 110 } },
    { input: { type: "mouseDown", x: 420, y: 110, button: "left", clickCount: 1 } },
    { input: { type: "mouseMove", x: 420, y: 496, button: "left", modifiers: ["leftbuttondown"] } },
    { input: { type: "mouseUp", x: 420, y: 496, button: "left", clickCount: 1 } },
    evaluate(`const scroll = document.querySelector('[data-element="read-scroll"]');
      await waitFor(() => scroll.scrollTop / (scroll.scrollHeight - scroll.clientHeight) > 0.95, 'Pointer scrub did not reach the end');
      await waitFor(() => document.querySelector('.outline-strip:last-child')?.dataset.inView === 'true', 'Scrub did not reveal the final heading');`),
  ]);
});

await test("r2-reading-tab-anchors", async () => {
  const text = Array.from({ length: 130 }, (_, i) => `## Section ${i}\n\n${"Reading text and source positions. ".repeat(26)}\n\n`).join("");
  assert(text.length >= 100000, "Anchor fixture is smaller than 100k.");
  const a = fixture("r2-reading-tabs/a.md", text), b = fixture("r2-reading-tabs/b.md", "# Other\n");
  await launch("r2-reading-tab-anchors", a, [evaluate(`
    window.anchorId = Number(document.documentElement.dataset.documentId);
    const section = [...document.querySelectorAll('#doc h2')].find(h => h.textContent === 'Section 65');
    section.scrollIntoView({ block: 'start' });
    await new Promise(resolve => setTimeout(resolve, 150));
    const read = document.querySelector('[data-element="read-scroll"]');
    const savedTop = section.getBoundingClientRect().top - read.getBoundingClientRect().top;
    await window.simplemd.openPath(${quote(b)}, 'read');
    await window.simplemd.activateTab(window.anchorId);
    await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)} && document.documentElement.dataset.renderComplete === ${quote(a)}, 'Reading tab did not finish restoring');
    const restoredHeading = [...document.querySelectorAll('#doc h2')].find(h => h.textContent === 'Section 65');
    await waitFor(() => Math.abs(restoredHeading.getBoundingClientRect().top - read.getBoundingClientRect().top - savedTop) < 4, 'Read lost its source block anchor');
    window.simplemd.command('mode-live');
    await waitFor(() => document.querySelector('.cm-editor[data-mode="live"]'));
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const view = document.querySelector('.cm-content').cmTile.root.view;
    view.dispatch({ selection: { anchor: 60000 }, scrollIntoView: true });
    await new Promise(resolve => setTimeout(resolve, 150));
    const snapshot = view.scrollSnapshot().value;
    await window.simplemd.openPath(${quote(b)}, 'read');
    await window.simplemd.activateTab(window.anchorId);
    await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(a)} && document.querySelector('.cm-editor[data-mode="live"]'));
    const restored = document.querySelector('.cm-content').cmTile.root.view;
    await waitFor(() => { const next = restored.scrollSnapshot().value; return next.range.head === snapshot.range.head && Math.abs(next.yMargin - snapshot.yMargin) < 4; }, 'Live lost its source anchor');
  `)]);
});

await test("r2-astro-source-routes", async () => {
  const start = fixture("r2-astro/src/content/blog/start.mdx", "# Start\n\n[Prompts](/blog/prompts/)\n");
  const target = fs.realpathSync.native(fixture("r2-astro/src/content/blog/prompts.mdx", "# Prompts\n\n[Missing](/blog/missing/)\n"));
  fixture("r2-astro/astro.config.mjs", 'throw new Error("Configuration must not execute");');
  fs.mkdirSync(path.join(root, "r2-astro/public"));
  await launch("r2-astro-source-routes", start, [
    evaluate(`document.querySelector('#doc a').click();
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(target)}, 'Astro route did not open its collection source.').catch(error => { throw new Error(error.message + ' Expected ' + ${quote(target)} + '; painted ' + document.documentElement.dataset.documentPainted); });
      assert(document.querySelectorAll('[role=tab]').length === 1, 'A plain click on an Astro route opened another tab.');
      await waitFor(() => !document.querySelector('.document-pane[data-active="true"] [data-element="read"]').inert, 'Route document stayed busy.');
      document.querySelector('.document-pane[data-active="true"] [data-element="doc"] a').click();
      await waitFor(() => document.querySelector('#toast').textContent.includes('No local document found'), 'Unresolved route failed silently.');`),
  ]);
});

await test("daily-driver-writing-commands", async () => {
  const source = "# Notes\n\nalpha\nbeta\n\n- [ ] task\n\ntail\n";
  const file = fixture("daily-driver-writing/note.md", source);
  const select = (from: string, to = from) => evaluate(`const view = document.querySelector('.cm-content').cmTile.root.view, text = view.state.doc.toString();
    view.dispatch({ selection: { anchor: text.indexOf(${quote(from)}), head: text.indexOf(${quote(to)}) + ${to.length} } }); view.focus();`);
  const expectText = (text: string, message: string) => evaluate(`await waitFor(() => document.querySelector('.cm-content').cmTile.root.view.state.doc.toString().includes(${quote(text)}), ${quote(message)});`);
  await launch("daily-driver-writing-commands", file, [
    select("alpha", "beta"), { nativeMenu: ["Format", "Bulleted List"] }, expectText("- alpha\n- beta\n", "Bulleted List did not mark both lines."),
    select("Notes"), { nativeMenu: ["Format", "Heading 2"] }, expectText("## Notes\n", "Heading 2 did not replace the heading level."),
    select("task"), { nativeMenu: ["Format", "Toggle Task"] }, expectText("- [x] task\n", "Toggle Task did not check the task."),
    evaluate(`await waitFor(() => /\\d+ words? · \\d+ characters?/.test(document.querySelector('.document-pane[data-active="true"] [data-element="hint"]')?.textContent ?? ''), 'The footer does not show word and character counts while editing.');`),
    { nativeMenu: ["View", "Fold All Sections"] },
    evaluate(`await waitFor(() => !!document.querySelector('.cm-foldPlaceholder'), 'Fold All Sections folded nothing.');`),
    { nativeMenu: ["View", "Unfold All"] },
    evaluate(`await waitFor(() => !document.querySelector('.cm-foldPlaceholder'), 'Unfold All left a folded section.');`),
    select("tail"), { nativeMenu: ["Format", "Table", "Insert Table"] },
    evaluate(`const view = document.querySelector('.cm-content').cmTile.root.view;
      await waitFor(() => /\\|[ :-]*-[ :|-]*\\|/.test(view.state.doc.toString()), 'Insert Table added no table.');`),
    { save: true },
  ], "edit");
  const saved = fs.readFileSync(file, "utf8");
  assert(saved.startsWith("## Notes\n\n- alpha\n- beta\n\n- [x] task\n\n"), `Writing commands changed lines they should not have: ${JSON.stringify(saved.slice(0, 80))}`);
  assert(saved.endsWith("tail\n\n| Header | Header |\n| --- | --- |\n|  |  |\n|  |  |\n"), `Insert Table replaced the selection or the file's ending: ${JSON.stringify(saved.slice(-70))}`);
});

await test("daily-driver-tabs-and-palette", async () => {
  const first = fs.realpathSync(fixture("daily-driver-tabs/first.md", "# First\n"));
  const second = fs.realpathSync(fixture("daily-driver-tabs/second.md", "# Second\n"));
  const key = (keyCode: string, modifiers: NonNullable<KeyboardInputEvent["modifiers"]> = []): Step[] => [
    { input: { type: "keyDown", keyCode, modifiers } }, { input: { type: "keyUp", keyCode, modifiers } },
  ];
  await launch("daily-driver-tabs-and-palette", first, [
    { nativeMenuState: { path: ["File", "Reopen Closed Tab"], enabled: false } },
    evaluate(`await window.simplemd.openPath(${quote(second)}, 'read');
      await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(second)} && document.querySelectorAll('[role=tab]').length === 2, 'The second file did not open in a tab.');`),
    { nativeMenu: ["File", "Close Tab"] },
    evaluate(`await waitFor(() => document.querySelectorAll('[role=tab]').length === 1, 'Close Tab left the tab open.');`),
    { nativeMenuState: { path: ["File", "Reopen Closed Tab"], enabled: true } },
    { nativeMenu: ["File", "Reopen Closed Tab"] },
    evaluate(`await waitFor(() => document.documentElement.dataset.documentPainted === ${quote(second)} && document.querySelectorAll('[role=tab]').length === 2, 'Reopen Closed Tab did not bring the document back.');`),
    { nativeMenuState: { path: ["File", "Rename or Move…"], enabled: true } },
    { nativeMenuState: { path: ["File", "Copy Path"], enabled: true } },
    { nativeMenu: ["View", "Command Palette…"] },
    evaluate(`await waitFor(() => !document.querySelector('#picker').hidden && document.activeElement.id === 'picker-input', 'The command palette did not open.');
      const input = document.querySelector('#picker-input');
      const rows = () => [...document.querySelectorAll('#picker-list [role=option]')];
      const search = async (text, message) => { input.value = text; input.dispatchEvent(new Event('input')); await waitFor(() => rows().some(row => row.textContent.includes(text)), message); return rows().find(row => row.textContent.includes(text)); };
      await search('Rename or Move', 'The palette does not list Rename or Move.');
      const save = await search('Save As', 'The palette does not list Save As.');
      assert(${process.platform === "darwin" ? "save.textContent.includes('⌘⇧S')" : "/Ctrl\\+Shift\\+S/.test(save.textContent)"}, 'The palette does not show the Save As shortcut: ' + save.textContent);
      // Nothing is closed now, so the disabled Reopen Closed Tab command must not be offered.
      input.value = 'Reopen Closed'; input.dispatchEvent(new Event('input'));
      await new Promise(resolve => setTimeout(resolve, 150));
      assert(!rows().some(row => row.textContent.includes('Reopen Closed Tab')), 'The palette offers a command the menu has disabled.');`),
    ...key("Escape"),
  ]);
});

const blog = process.env.SMD_BYTE_BLOG_DIR;
if (blog) for (const name of fs.readdirSync(blog).filter((name) => name.endsWith(".mdx")).sort()) {
  await test(`bytes-blog-${name}`, async () => {
    const source = path.join(blog, name);
    const original = fs.readFileSync(source);
    const file = fixture(`bytes-blog-${name}/${name}`, "");
    fs.copyFileSync(source, file);
    await launch(`bytes-blog-${name}`, file, [{ save: true }], "edit");
    assert.deepEqual(fs.readFileSync(file), original, "Blog copy did not round-trip byte-for-byte.");
    assert.deepEqual(fs.readFileSync(source), original, "Original blog file changed during the check.");
  });
}

assert(results.length, `No smoke cases match ${quote(filter)}.`);
fs.writeFileSync(path.join(root, "results.json"), JSON.stringify(results, null, 2));
console.log(`Artifacts: ${root}`);
console.log(`${results.filter(result => result.status === "passed").length}/${results.length} smoke cases passed.`);
process.exitCode = results.some(result => result.status === "failed") ? 1 : 0;
