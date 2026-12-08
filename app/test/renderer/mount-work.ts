import { createPane } from "../../src/renderer/pane";
import { applyDocumentStyle } from "../../src/renderer/document-style";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId } from "../../src/shared/types";
import type { RenderedBlock } from "../../src/shared/render-core";
import type { BlockUpdate } from "../../src/shared/block-update";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const frame = () => new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
async function until(check: () => boolean, message: string) {
  for (let i = 0; i < 3000; i++) { if (check()) return; await new Promise(resolve => setTimeout(resolve, 5)); }
  throw new Error(message);
}
// What crosses the bridge is a copy, so no block object is ever the one the pane saw before.
const copy = <T,>(value: T): T => JSON.parse(JSON.stringify(value));

interface Input { html: string; css: string; text: string; blocks: RenderedBlock[]; editedText: string; edited: RenderedBlock[]; insertedText: string; inserted: RenderedBlock[]; batches: RenderedBlock[][]; links: RenderedBlock[]; diagrams: RenderedBlock[]; timing?: boolean }

export async function runBatch(input: Input) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  document.body.dataset.platform = "darwin";
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  applyDocumentStyle({ ...DEFAULT_SETTINGS, uiMotion: "off" });
  const stage = document.querySelector<HTMLElement>("#stage")!; stage.dataset.panes = "1";
  const root = document.querySelector<HTMLTemplateElement>("#pane-template")!.content.firstElementChild!.cloneNode(true) as HTMLElement;
  for (const el of root.querySelectorAll<HTMLElement>("[id]")) el.dataset.element = el.id;
  stage.append(root);

  let next: RenderedBlock[] = input.blocks;
  let renders = 0;
  let updates: (BlockUpdate | Error)[] = [];
  let beforeNext: (() => void) | undefined;
  Object.assign(window, { simplemd: {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }), menuCommands: async () => [], invokeMenu: async () => {},
    perfMarker() {}, documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {},
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }), headChanges: async () => ({ available: false, active: false }),
    renderBlocks: async () => { renders++; return { title: "Work", blocks: next }; },
    nextBlocks: async () => {
      beforeNext?.();
      const update = updates.shift();
      if (update instanceof Error) throw update;
      return copy(update ?? { kind: "done", complete: true });
    },
    relativePath: async () => null, readFindText: async () => "", writeFindText: async () => {}, acceptDisk: async () => true,
  } });

  // Work is counted in what the page was asked to do, not in time.
  const count = { mutations: 0, queries: 0, observers: 0 };
  const elementQuery = Element.prototype.querySelectorAll, fragmentQuery = DocumentFragment.prototype.querySelectorAll;
  Element.prototype.querySelectorAll = function (this: Element, selector: string) { count.queries++; return elementQuery.call(this, selector); } as typeof elementQuery;
  DocumentFragment.prototype.querySelectorAll = function (this: DocumentFragment, selector: string) { count.queries++; return fragmentQuery.call(this, selector); } as typeof fragmentQuery;
  const Observer = window.IntersectionObserver;
  window.IntersectionObserver = class extends Observer { constructor(callback: IntersectionObserverCallback, init?: IntersectionObserverInit) { super(callback, init); count.observers++; } };

  const pane = createPane(root, makePaneId(0), { active: () => true, changed() {}, tabs: () => [] });
  pane.settings({ ...DEFAULT_SETTINGS, autosave: false, outlineRail: false });
  const docEl = root.querySelector<HTMLElement>('[data-element="doc"]')!;
  const mutations = new MutationObserver(records => { count.mutations += records.length; });
  mutations.observe(docEl, { subtree: true, childList: true, attributes: true, characterData: true });
  const measure = async (run: () => Promise<void>) => {
    await frame(); await frame();
    count.mutations += mutations.takeRecords().length;
    const before = { ...count }, start = performance.now();
    await run();
    const ms = performance.now() - start;
    await frame(); await frame();
    count.mutations += mutations.takeRecords().length;
    return { mutations: count.mutations - before.mutations, queries: count.queries - before.queries, observers: count.observers - before.observers, ...(input.timing ? { ms: Math.round(ms) } : {}) };
  };
  const id = makeDocumentId(1);
  const payload = { title: "Work", documentId: id, paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/mount-work.md", name: "mount-work.md", baseUrl: "file:///tmp/", intent: "read" as const };
  const html = () => [...docEl.querySelectorAll(":scope > .block")].map(block => block.outerHTML).join("");

  const open = await measure(async () => {
    await pane.load({ ...payload, text: input.text, blocks: copy(input.blocks) });
    await until(() => docEl.querySelectorAll(":scope > .block").length === input.blocks.length, "The document did not mount");
  });
  const mounted = html();
  const kept = [...docEl.querySelectorAll(":scope > .block")];

  // One paragraph edited on disk. Every other block is the same and on the same lines.
  const before = renders;
  next = copy(input.edited);
  const edit = await measure(async () => {
    pane.diskChanged({ kind: "text", text: input.editedText }, id);
    await until(() => renders > before && docEl.textContent!.includes("EDITED PARAGRAPH"), "The edit did not mount");
  });
  const afterEdit = [...docEl.querySelectorAll(":scope > .block")];
  const keptNodes = afterEdit.length === kept.length && afterEdit.every((node, index) => node === kept[index]);

  // A paragraph inserted near the top. Every later block moves down two lines.
  const beforeInsert = renders;
  next = copy(input.inserted);
  const insert = await measure(async () => {
    pane.diskChanged({ kind: "text", text: input.insertedText }, id);
    await until(() => renders > beforeInsert && docEl.textContent!.includes("INSERTED PARAGRAPH"), "The insertion did not mount");
  });
  const lines = [...docEl.querySelectorAll<HTMLElement>(":scope > .block")].map(block => `${block.dataset.sourceStart}:${block.dataset.sourceEnd}`).join(",");
  const items = [...docEl.querySelectorAll<HTMLElement>("li[data-source-start]")].map(item => `${item.dataset.sourceStart}:${item.dataset.sourceEnd}`).join(",");
  const insertedHtml = html();

  // The same document arriving as a stream: a first screen, then batches, then the end.
  let documents = 1;
  const show = async (blocks: RenderedBlock[], streamed?: RenderedBlock[][]) => {
    updates = streamed ? [{ kind: "replace", blocks: streamed[0]! }, ...streamed.slice(1).map((batch): BlockUpdate => ({ kind: "append", blocks: batch })), { kind: "done", complete: true }] : [];
    const total = streamed ? streamed.reduce((sum, batch) => sum + batch.length, 0) : blocks.length;
    delete root.dataset.renderComplete;
    await pane.load({ ...payload, documentId: makeDocumentId(++documents), text: input.text, blocks: copy(blocks), ...(streamed ? { stream: 1 } : {}) });
    await until(() => root.dataset.renderComplete === payload.path && docEl.querySelectorAll(":scope > .block").length === total, "The document did not finish mounting");
  };
  const stream = async (batches: RenderedBlock[][]) => {
    // The blocks of the document before are removed outside the count.
    await show([]);
    const prepared = copy(batches);
    return measure(() => show(prepared[0]!.slice(0, 8), prepared));
  };
  const streamHalf = await stream(input.batches.slice(0, Math.ceil(input.batches.length / 2)));
  const streamFull = await stream(input.batches);
  const streamed = html();
  const ids = [...docEl.querySelectorAll("[id]")].map(node => node.id);
  const boxes = [...docEl.querySelectorAll<HTMLInputElement>("input.task-list-item-checkbox")];
  const labelled = boxes.every((box, index) => box.getAttribute("aria-label") === `${index % 2 ? "done" : "open"} task ${Math.floor(index / 2)}` && !box.disabled);
  const focusable = [...docEl.querySelectorAll<HTMLElement>(".task-list-item")].every(task => task.tabIndex === -1 && task.querySelector("input")?.tabIndex === 0);

  // Links, labels and table headers that name elements arriving in later batches, mounted at once and one block at a time.
  await show(input.links);
  const linksAtOnce = html();
  await show([]);
  await show(input.links.slice(0, 1), input.links.map(block => [block]));
  const linksStreamed = html();
  const linkIds = [...docEl.querySelectorAll("[id], [name]")].flatMap(node => [node.id, node.getAttribute("name") ?? ""]).filter(Boolean);

  // Only a block that holds a diagram gets an observer.
  await show([]);
  const diagrams = await measure(() => show(input.diagrams));

  // A reading tab that is left and returned to shows the same place, to the pixel.
  await show(input.blocks);
  const readScroll = root.querySelector<HTMLElement>('[data-element="read-scroll"]')!;
  const heading = () => [...docEl.querySelectorAll("h2")][Math.floor(input.blocks.length / 8)]!;
  const top = () => heading().getBoundingClientRect().top - readScroll.getBoundingClientRect().top;
  heading().scrollIntoView({ block: "start" });
  await new Promise(resolve => setTimeout(resolve, 150));
  const savedTop = top();
  const dormant = pane.suspend();
  next = copy(input.blocks);
  const returned = createPane(root, makePaneId(0), { active: () => true, changed() {}, tabs: () => [] });
  returned.settings({ ...DEFAULT_SETTINGS, autosave: false, outlineRail: false });
  delete root.dataset.renderComplete;
  await returned.load({ ...payload, documentId: makeDocumentId(documents), text: input.text, blocks: [] }, dormant);
  await until(() => root.dataset.renderComplete === payload.path && docEl.querySelectorAll(":scope > .block").length === input.blocks.length, "The returning tab did not render");
  let restoredTop = top();
  for (let i = 0; i < 100 && Math.abs(restoredTop - savedTop) >= 4; i++) { await new Promise(resolve => setTimeout(resolve, 20)); restoredTop = top(); }
  const anchor = { scrolled: readScroll.scrollTop > 1000, drift: Math.round(Math.abs(restoredTop - savedTop)), forcedVisible: [...docEl.querySelectorAll<HTMLElement>(":scope > .block")].filter(block => block.style.contentVisibility).length };

  // A reopened document can receive a full cached render and restore deep into it.
  let visibilityChecks = 0;
  const checkVisibility = Element.prototype.checkVisibility;
  Element.prototype.checkVisibility = function (options) {
    visibilityChecks++;
    return checkVisibility.call(this, options);
  };
  try {
    const target = input.blocks[Math.floor(input.blocks.length / 2)]!;
    await returned.load({ ...payload, documentId: makeDocumentId(++documents), text: input.text, blocks: copy(input.blocks) }, undefined,
      { kind: "line", line: target.sourceRange[0], offset: 0, block: { key: target.key, fraction: 0 } });
    await until(() => root.dataset.firstReadable === payload.path, "The restored viewport never became readable");
  } finally { Element.prototype.checkVisibility = checkVisibility; }
  const reopenedDeep = readScroll.scrollTop > 1000;

  const prefixMarkers: (string | undefined)[] = [];
  beforeNext = () => prefixMarkers.push(root.dataset.firstReadable);
  updates = [{ kind: "replace", blocks: input.links }];
  const empty = { key: "rule", html: "<hr>", urls: {}, sourceRange: [0, 1] } satisfies RenderedBlock;
  await returned.load({ ...payload, documentId: makeDocumentId(++documents), text: input.text, blocks: [empty], stream: 1 });
  await until(() => root.dataset.renderComplete === payload.path, "A stream with a textless prefix did not finish");
  beforeNext = undefined;

  // A replacement stream or a stopped worker leaves only the readable prefix.
  const recovered: boolean[] = [];
  next = input.links;
  for (const lost of [{ kind: "done" } as const, new Error("Render worker exited")]) {
    updates = [lost];
    const beforeRecovery = renders;
    await returned.load({ ...payload, documentId: makeDocumentId(++documents), text: input.text, blocks: input.links.slice(0, 1), stream: 1 });
    for (let i = 0; i < 8; i++) await frame();
    recovered.push(renders === beforeRecovery + 1 && root.dataset.renderComplete === payload.path && html() === linksAtOnce);
  }

  mutations.disconnect();
  Element.prototype.querySelectorAll = elementQuery; DocumentFragment.prototype.querySelectorAll = fragmentQuery; window.IntersectionObserver = Observer;
  return {
    blocks: input.blocks.length, batches: input.batches.length, open, edit, insert, streamHalf, streamFull, diagrams, keptNodes,
    mounted, insertedHtml, streamed, lines, items, uniqueIds: ids.length === new Set(ids).size, ids: ids.length,
    boxes: boxes.length, labelled, focusable, linksAtOnce, linksStreamed, linkIds, anchor, reopenedDeep, visibilityChecks, prefixMarkers, recovered,
  };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
