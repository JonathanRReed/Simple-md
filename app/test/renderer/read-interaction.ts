import { createPane } from "../../src/renderer/pane";
import { applyDocumentStyle } from "../../src/renderer/document-style";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId } from "../../src/shared/types";
import type { RenderedBlocks } from "../../src/shared/render-core";

const pause = (ms = 100) => new Promise(resolve => setTimeout(resolve, ms));

export async function runBatch(input: { text: string; rendered: RenderedBlocks; html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style"); style.textContent = input.css + "\n#stage .prose > .block { content-visibility: visible; }"; document.head.append(style);
  const template = document.querySelector<HTMLTemplateElement>("#pane-template")!;
  const stage = document.querySelector<HTMLElement>("#stage")!;
  stage.dataset.panes = "1";
  const root = template.content.firstElementChild!.cloneNode(true) as HTMLElement;
  for (const element of root.querySelectorAll<HTMLElement>("[id]")) element.dataset.element = element.id;
  stage.append(root);
  const settings = { ...DEFAULT_SETTINGS, outlineRail: false };
  applyDocumentStyle(settings);
  const writes: string[] = [];
  let deny = false;
  Object.defineProperty(navigator, "clipboard", { value: { writeText: async () => {} } });
  Object.assign(window, { simplemd: {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }),
    perfMarker() {}, documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {},
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    readFindText: async () => "needle",
    writeClipboard: async (text: string) => { if (deny) throw new Error("Clipboard denied"); writes.push(text); },
  } });
  const pane = createPane(root, makePaneId(0), { active: () => true, changed() {}, tabs: () => [] });
  pane.settings(settings);
  await pane.load({ ...input.rendered, documentId: makeDocumentId(1), paneId: makePaneId(0), revisionId: makeRevisionId(0),
    path: "/read-interaction.md", name: "read-interaction.md", baseUrl: "file:///", text: input.text, intent: "read" });
  const $ = <T extends HTMLElement = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
  const scroller = $<HTMLElement>("#read-scroll");
  scroller.style.overflowAnchor = "none";
  const toast = $("#toast");
  const missingLink = $("#doc a[href$='not-a-heading']");
  const destination = $("#doc a[href$='destination']");
  const start = scroller.scrollTop;
  missingLink.click();
  const missing = $("#nav-back").hidden && !!toast.textContent && scroller.scrollTop === start;
  destination.click();
  await pause();
  const jumped = scroller.scrollTop;
  pane.command("nav-back");
  missingLink.click();
  pane.command("nav-forward");
  await pause();
  const forward = jumped > start + 30 && Math.abs(scroller.scrollTop - jumped) < 24;
  destination.focus();
  pane.command("find");
  await pause();
  pane.command("find-next");
  await pause();
  const matchTop = scroller.scrollTop;
  const earlier = document.createElement("p"); earlier.textContent = "needle inserted";
  $("#doc .block")!.prepend(earlier);
  $("#doc .copy-code").textContent = "Copy code";
  await pause();
  const match = $("#find-count").textContent;
  const scrollChanges = scroller.scrollTop === matchTop ? 0 : 1;
  $("#find-input").dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  const focus = document.activeElement === destination;
  const copy = $("#doc .copy-code");
  copy.click();
  await pause();
  const copied = writes.length === 1 && writes[0] === "const value = 42;\n" && /copied/i.test(toast.textContent ?? "");
  deny = true;
  copy.click();
  await pause();
  const denied = writes.length === 1 && /couldn.t copy/i.test(toast.textContent ?? "");
  return { missing, forward, match, scrollChanges, focus, copied, denied };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
