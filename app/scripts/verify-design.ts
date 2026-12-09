import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import type { DriverStep } from "../src/main/driver";
// Keep the Settings contract independent of the schema that generates the controls.
const settingsGroups = ["Files", "Application", "Printing", "Advanced", "Theme", "Tabs", "Outline", "Reading", "Writing", "Code", "Behavior", "Source", "Images"];
const settingsSwitches = [
  "auto-update", "autosave", "folder-files", "folder-files-collapsed", "launch-at-login", "outline-rail", "reading-style", "remote-images",
  "sidebar-collapsed", "source-line-numbers", "source-wrap", "spellcheck", "ui-motion", "vim",
];
const phase = process.argv[2] ?? "after";
assert(["before", "after"].includes(phase));
const workspace = path.resolve(import.meta.dir, "../..");
const appRoot = process.env.SMD_DESIGN_APP_ROOT ?? path.join(workspace, "app");
const output = path.join(workspace, ".audit/design", phase);
fs.mkdirSync(output, { recursive: true });
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-design-"));
const profile = path.join(temporary, "profile");
fs.mkdirSync(profile);
fs.writeFileSync(path.join(profile, "settings.json"), JSON.stringify({ autosave: false, launchAtLogin: false }));
const text = '# A quieter page\n\nSimpleMD keeps the file safe while each pane keeps its own view.\n\n## Read and write\n\nA [useful link](https://example.com) and **clear words**.\n\n```typescript\nconst page = { ready: true };\n```\n';
const reading = path.join(temporary, "reading.md");
const writing = path.join(temporary, "working-draft.md");
fs.writeFileSync(reading, text);
fs.writeFileSync(writing, text.replace("A quieter page", "Working draft"));
const evaluate = (code: string): DriverStep => ({ eval: `(async () => {
  const assert = (value, message) => { if (!value) throw new Error(message); };
  const waitFor = async predicate => { const deadline = performance.now() + 20000; while (!predicate()) { if (performance.now() > deadline) throw new Error('Design verification timed out: ' + predicate); await new Promise(r => setTimeout(r, 20)); } };
  ${code}
})()` });
const shot = (name: string): DriverStep => ({ shot: path.join(output, `${name}.png`) });
const viewport = (width: number, height = 700): DriverStep => ({ debug: { method: "Emulation.setDeviceMetricsOverride", params: { width, height, deviceScaleFactor: 1, mobile: false } } });
const steps: DriverStep[] = [
  evaluate(`await window.simplemd.setSettings({theme:'light', themeLight:'editorial-light', themeDark:'editorial-dark'}); await waitFor(() => document.querySelector('#doc h1'));`),
  shot("one-tab-light-read"),
  evaluate(`await window.simplemd.openPath(${JSON.stringify(writing)}, 'edit'); await waitFor(() => document.querySelector('.cm-content')); window.simplemd.command('split-panes'); await waitFor(() => document.querySelectorAll('.document-pane').length === 2); window.simplemd.command('mode-split'); await waitFor(() => document.querySelector('[data-element="preview"] h1')); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));`),
  shot("two-tabs-two-panes-light"),
  evaluate(`await window.simplemd.setSettings({theme:'dark'}); await waitFor(() => document.documentElement.dataset.theme === 'dark');`),
  shot("two-tabs-two-panes-dark"),
  viewport(700),
  evaluate(`await window.simplemd.setSettings({theme:'light'}); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));`),
  shot("narrow-700-two-panes"),
];
if (phase === "after") steps.push(evaluate(`
  const pane = document.querySelector('.document-pane[data-active="true"]');
  const content = pane.querySelector('.cm-content');
  assert(parseFloat(getComputedStyle(content).paddingLeft) >= 24, 'Editor lost its inset');
  assert(document.querySelector('#tabs').getAttribute('role') === 'tablist', 'Tablist role missing');
  assert([...document.querySelectorAll('.tab')].every(t => t.getBoundingClientRect().width < 240), 'Tabs stretch');
  const modes = [...document.querySelectorAll('.pane-controls [data-element="modes"]')]
    .filter(control => control.getClientRects().length);
  assert(modes.length === 1 && pane.contains(modes[0]), 'Expected one mode control owned by the active pane');
  const buttons = [...modes[0].querySelectorAll('button')];
  assert(buttons.length === 4 && buttons.every(button => {
    const rect = button.getBoundingClientRect();
    return rect.width > 0 && rect.left >= 0 && rect.right <= innerWidth;
  }), 'A document mode button is clipped at 700 px');
  assert(modes[0].querySelector('[aria-pressed="true"]')?.dataset.mode === 'split', 'Shared toolbar lost the active mode');
  assert(document.documentElement.scrollWidth === innerWidth, 'Window overflows horizontally');
  await new Promise(r => setTimeout(r, 120));
  assert(document.getAnimations().every(a => a instanceof CSSAnimation && /^(cm-blink2?|smd-initial-blink)$/.test(a.animationName)), 'Decorative motion remains: ' + JSON.stringify(document.getAnimations().map(a => ({name:a.animationName,property:a.transitionProperty,target:a.effect?.target?.className}))));
`));
steps.push(viewport(860));
if (phase === "after") {
  steps.push({ debug: { method: "Emulation.setFocusEmulationEnabled", params: { enabled: true } } }, evaluate(`
    document.querySelector('.document-pane[data-active="true"] [data-element="modes"] [aria-pressed="true"]').focus();
  `), { input: { type: "keyDown", keyCode: "Right" } }, { input: { type: "keyUp", keyCode: "Right" } }, evaluate(`
    const pane = document.querySelector('.document-pane[data-active="true"]');
    await waitFor(() => pane.querySelector('[data-element="edit"]').dataset.mode === 'source');
    assert(document.activeElement.dataset.mode === 'source', 'Mode navigation lost focus');
    const reading = [...document.querySelectorAll('.tab')].find(t => t.querySelector('.tab-name').textContent === 'reading.md');
    await window.simplemd.closeTab(Number(reading.dataset.documentId));
    await waitFor(() => document.querySelector('#stage').dataset.panes === '1');
    const viewport = pane.querySelector('.pane-viewport');
    const paneContent = pane.querySelector('.pane-content');
    // Pane motion keeps the old half-width content until the transition finishes.
    await waitFor(() => Math.abs(paneContent.offsetWidth - viewport.clientWidth) < 2
      && !paneContent.getAnimations().length && !viewport.getAnimations().length);
    assert(document.querySelector('#tabs').hidden, 'One-tab strip is visible');
    assert(document.querySelector('.pane-toolbar').getBoundingClientRect().height === 0, 'Single pane still has a header');
    assert(document.querySelector('.pane-controls').getBoundingClientRect().top < 38, 'Single-pane modes are not in the title bar');
    for (const mode of ['live','split','source']) {
      window.simplemd.command('mode-' + mode);
      await waitFor(() => document.querySelector('[data-element="edit"]').dataset.mode === mode);
      assert(parseFloat(getComputedStyle(document.querySelector('.cm-content')).paddingLeft) >= 24, mode + ' lost editor padding');
    }
    const content = document.querySelector('.cm-content');
    const view = content.cmTile.root.view;
    const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    await frame();
    view.focus();
    view.dispatch({selection: {anchor: 5}});
    const geometry = () => {
      const coords = view.coordsAtPos(view.state.selection.main.head);
      const cursor = view.dom.querySelector('.cm-cursor-primary')?.getBoundingClientRect();
      assert(document.activeElement === content && cursor?.height > 0, 'Source caret is not visible');
      assert(coords && Math.abs(cursor.left - coords.left) < 2, 'Caret is misaligned: ' + JSON.stringify({coords,cursor}));
      return { width: content.getBoundingClientRect().width, caret: cursor.left };
    };
    await window.simplemd.setSettings({writingContentWidth:66, sourceWrap:true, sourceLineNumbers:false});
    await waitFor(() => getComputedStyle(content).getPropertyValue('--writing-width').trim() === '66ch');
    await frame();
    const before = geometry();
    await window.simplemd.setSettings({writingContentWidth:40});
    await waitFor(() => getComputedStyle(content).getPropertyValue('--writing-width').trim() === '40ch');
    await frame();
    const after = geometry();
    assert(after.width < before.width && after.caret > before.caret + 2, 'Width did not move the caret: ' + JSON.stringify({before,after}));
    const viewportLeft = view.scrollDOM.getBoundingClientRect().left + view.scrollDOM.clientLeft;
    const viewportRight = viewportLeft + view.scrollDOM.clientWidth;
    const measure = content.getBoundingClientRect();
    assert(Math.abs(measure.left + measure.right - viewportLeft - viewportRight) < 2, 'Editor measure is not centered: ' + JSON.stringify({viewportLeft,viewportRight,measure}));
    window.designCaret = { before, after };
  `), { record: {name: "design-caret", eval: "window.designCaret"} }, shot("one-tab-source"));
}
steps.push(evaluate(`await window.simplemd.setSettings({writingContentWidth:66}); window.simplemd.command('preferences');`));
for (const theme of ["light", "dark"]) steps.push({ settings: [
  evaluate(`await waitFor(() => document.querySelector('#reading-font-family option')); await window.simplemdSettings.set({theme:${JSON.stringify(theme)}});`),
  { debug: { method: "Emulation.setEmulatedMedia", params: { features: [{ name: "prefers-color-scheme", value: theme }] } } },
  viewport(540, 1600),
  ...(phase === "after" ? [evaluate(`
    const sections = [...document.querySelectorAll('[role="tab"]')];
    assert(sections.map(tab => tab.textContent).join(',') === 'General,Appearance,Text,Editing', 'Settings sections differ');
    for (const tab of sections) {
      tab.click();
      const visible = [...document.querySelectorAll('[role="tabpanel"]:not([hidden])')];
      assert(visible.length === 1 && visible[0].getAttribute('aria-labelledby') === tab.id, 'Settings section did not open');
    }
    sections[0].click();
    assert([...document.querySelectorAll('legend')].map(l => l.textContent).join(',') === ${JSON.stringify(settingsGroups.join(","))}, 'Settings grouping differs');
    assert(document.querySelector('label[for="appearance"]').textContent === 'Color scheme', 'Duplicate Appearance label');
    assert([...document.querySelectorAll('input[role="switch"]')].map(input => input.id).sort().join(',') === ${JSON.stringify(settingsSwitches.join(","))}, 'Settings switches differ');
    assert([...document.querySelectorAll('input,select')].every(c => c.labels.length && c.tabIndex >= 0), 'Unlabeled or unreachable setting');
  `)] : []),
  shot(`settings-${theme}`),
] });
const drive = path.join(output, "drive.json");
function settleCaptures(sequence: DriverStep[]): DriverStep[] {
  return sequence.flatMap<DriverStep>(step => "shot" in step ? [{ wait: 200 }, step]
    : "settings" in step ? [{ settings: settleCaptures(step.settings) }] : [step]);
}
fs.writeFileSync(drive, JSON.stringify(settleCaptures(steps), null, 2));
const executable = path.join(appRoot, "node_modules/electron/dist", fs.readFileSync(path.join(appRoot, "node_modules/electron/path.txt"), "utf8").trim());
const env: NodeJS.ProcessEnv = { ...process.env, SMD_USER_DATA: profile, SMD_DRIVE: drive, SMD_INTENT: "read" };
delete env.ELECTRON_RUN_AS_NODE;
const child = spawn(executable, [appRoot, reading], { cwd: appRoot, env, stdio: ["ignore", "pipe", "pipe"] });
let logs = "";
child.stdout.on("data", data => { logs += String(data); });
child.stderr.on("data", data => { logs += String(data); });
const timeout = setTimeout(() => child.kill("SIGKILL"), 120000);
try {
  const code = await new Promise<number | null>((resolve, reject) => { child.once("error", reject); child.once("close", resolve); });
  fs.writeFileSync(path.join(output, "electron.log"), logs);
  assert.equal(code, 0, logs);
  for (const name of ["one-tab-light-read", "two-tabs-two-panes-light", "two-tabs-two-panes-dark", "narrow-700-two-panes", "settings-light", "settings-dark"]) assert(fs.statSync(path.join(output, `${name}.png`)).size > 100);
  assert.equal(fs.readFileSync(reading, "utf8"), text);
  assert.equal(fs.readFileSync(writing, "utf8"), text.replace("A quieter page", "Working draft"));
  console.log(`PASS design ${phase}: ${output}`);
} finally { clearTimeout(timeout); fs.rmSync(temporary, { recursive: true, force: true }); }
