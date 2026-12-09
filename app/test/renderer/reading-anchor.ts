import { createPane } from "../../src/renderer/pane";
import { applyDocumentStyle } from "../../src/renderer/document-style";
import { cloneReadSelection } from "../../src/renderer/read-selection";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId } from "../../src/shared/types";
import type { RenderedBlocks } from "../../src/shared/render-core";
import type { BlockChanges, HighlightState } from "../../src/shared/change-highlights";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const paint = () => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));
async function until(predicate: () => boolean, message: string) {
  for (let i = 0; i < 300; i++) { if (predicate()) return; await new Promise(resolve => setTimeout(resolve, 10)); }
  throw new Error(message);
}
interface Rewrite { text: string; changed: string; rendered: RenderedBlocks; updated: RenderedBlocks }
export async function runBatch(input: { html: string; css: string; versions: Record<string, { text: string; rendered: RenderedBlocks }>; list: Rewrite & { line: number }; words: Rewrite & { changes: BlockChanges } }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  document.body.dataset.platform = "darwin";
  applyDocumentStyle(DEFAULT_SETTINGS);
  const template = document.querySelector<HTMLTemplateElement>("#pane-template")!;
  const root = template.content.firstElementChild!.cloneNode(true) as HTMLElement;
  for (const element of root.querySelectorAll<HTMLElement>("[id]")) element.dataset.element = element.id;
  document.querySelector("#stage")!.append(root);
  const rendered = new Map<string, RenderedBlocks>([...Object.values(input.versions), { text: input.list.text, rendered: input.list.rendered }, { text: input.list.changed, rendered: input.list.updated }].map(version => [version.text, version.rendered]));
  rendered.set(input.words.text, input.words.rendered);
  rendered.set(input.words.changed, input.words.updated);
  let highlights: HighlightState = { kind: null, generation: 0, changes: { changed: [], deleted: [] } };
  Object.assign(window, { simplemd: {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }), menuCommands: async () => [], invokeMenu: async () => {},
    perfMarker() {}, documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {}, markSeen: async () => true,
    changes: async () => highlights, acceptDisk: async () => true,
    renderBlocks: async (text: string) => { const blocks = rendered.get(text); assert(blocks, "Unexpected render request"); return blocks; },
  } });
  const id = makeDocumentId(1), paneId = makePaneId(0);
  const pane = createPane(root, paneId, { active: () => true, changed() {}, tabs: () => [] });
  pane.settings({ ...DEFAULT_SETTINGS, autosave: false, uiMotion: "off" });
  const scroller = root.querySelector<HTMLElement>("[data-element=read-scroll]")!, article = root.querySelector<HTMLElement>("[data-element=doc]")!;
  const load = async (text: string, blocks: RenderedBlocks) => {
    await pane.load({ ...blocks, documentId: id, paneId, revisionId: makeRevisionId(0), path: "/tmp/note.md", name: "note.md", baseUrl: "file:///tmp/", text, intent: "read" });
    await paint();
  };
  const text = () => [...article.querySelectorAll<HTMLElement>(":scope > .block")].map(block => block.textContent!.trim());
  const blockWith = (words: string) => [...article.querySelectorAll<HTMLElement>(":scope > .block")].find(block => block.textContent!.includes(words))!;
  const offset = (element: HTMLElement) => element.getBoundingClientRect().top - scroller.getBoundingClientRect().top;
  const rewrite = async (version: string, marker: string) => {
    pane.diskChanged({ kind: "text", text: input.versions[version]!.text }, id);
    await until(() => text().some(block => block.includes(marker)) && pane.flush().text === input.versions[version]!.text, `The ${version} rewrite did not render`);
    await paint();
  };

  await load(input.versions.original!.text, input.versions.original!.rendered);
  assert(scroller.clientHeight > 100 && scroller.scrollHeight > scroller.clientHeight * 3, "The reading view has no room to scroll");
  const focused = document.activeElement;
  // Read from the middle of paragraph 40.
  const reading = blockWith("Paragraph 40 ");
  scroller.scrollTop += offset(reading) + 7; await paint();
  const before = { top: scroller.scrollTop, offset: offset(reading) };
  assert(Math.abs(before.offset + 7) <= 1, "The fixture did not scroll to its passage");

  // Another program inserts 30 paragraphs above the passage.
  await rewrite("inserted", "Inserted 29 ");
  assert(blockWith("Paragraph 40 ") === reading, "An unchanged block was rebuilt");
  assert(Math.abs(offset(reading) - before.offset) <= 1, `Text inserted above moved the passage by ${offset(reading) - before.offset}px`);
  assert(scroller.scrollTop > before.top + 100, "The view did not follow the passage down the document");
  assert(document.activeElement === focused, "The reload moved focus");

  // The passage itself is rewritten and text above it is removed. The next unchanged block holds the view.
  const next = blockWith("Paragraph 41 "), nextOffset = offset(next);
  await rewrite("replaced", "Rewritten passage");
  assert(blockWith("Paragraph 41 ") === next && Math.abs(offset(next) - nextOffset) <= 1, `The nearest surviving block moved by ${offset(next) - nextOffset}px`);

  // At the top of the document the reader stays at the top.
  scroller.scrollTop = 0; await paint();
  await rewrite("inserted", "Inserted 29 ");
  assert(scroller.scrollTop === 0, "A reader at the top was moved");

  // Nothing survives: the old position is kept, as before.
  scroller.scrollTop = 300; await paint();
  await rewrite("unrelated", "Unrelated 5 ");
  assert(scroller.scrollTop === 300, "A full rewrite did not keep the old offset");

  // The incremental renderer can reuse the old block key for the paragraph now at its line.
  await load(input.versions.original!.text, input.versions.original!.rendered);
  const passage = blockWith("Paragraph 40 ");
  scroller.scrollTop += offset(passage) + 7; await paint();
  const passageOffset = offset(passage);
  const positionalKey = passage.dataset.blockKey;
  await rewrite("swapped", "Paragraph 40 ");
  await until(() => blockWith("Paragraph 41 ").dataset.blockKey === positionalKey, "The swap did not reuse the old key at its source range");
  const drift = offset(blockWith("Paragraph 40 ")) - passageOffset;
  assert(Math.abs(drift) <= 1, `Swapping the paragraphs moved the passage by ${drift}px`);

  // Next Change lands on the changed list item, not on the paragraph after the list.
  await load(input.list.text, input.list.rendered);
  highlights = { kind: "watch", generation: 1, changes: { changed: [[input.list.line, input.list.line + 1]], deleted: [] } };
  pane.diskChanged({ kind: "text", text: input.list.changed }, id);
  await until(() => !!article.querySelector("li.change-highlight"), "The changed list item was not marked");
  const shown: Element[] = [];
  const scrollIntoView = HTMLElement.prototype.scrollIntoView;
  HTMLElement.prototype.scrollIntoView = function () { shown.push(this); };
  try { pane.command("next-change"); } finally { HTMLElement.prototype.scrollIntoView = scrollIntoView; }
  assert(shown.length === 1 && shown[0]!.tagName === "LI" && shown[0]!.textContent!.includes("second, changed"), `Next Change showed ${shown[0]?.tagName}: ${shown[0]?.textContent?.trim().slice(0, 40)}`);
  assert(shown[0] === article.querySelector("li.change-highlight"), "Next Change did not show the marked item");

  highlights = { kind: null, generation: 0, changes: { changed: [], deleted: [] } };
  await load(input.words.text, input.words.rendered);
  scroller.focus();
  highlights = { kind: "watch", generation: 1, changes: input.words.changes };
  pane.diskChanged({ kind: "text", text: input.words.changed }, id);
  await until(() => article.querySelectorAll(".change-word").length === 2, "Read did not paint the two changed words");
  assert([...article.querySelectorAll(".change-word")].map(node => node.textContent).join(" ") === "weekly Monday", "Read included unchanged words");
  assert(document.activeElement === scroller && scroller.scrollTop === 0, "Marking changes moved focus or the viewport");
  assert(!article.querySelector(".change-highlight"), "Read still marked the entire paragraph");
  const deletion = article.querySelector<HTMLButtonElement>('.change-removal button[aria-label^="Deleted: Remove this step."]');
  assert(deletion?.tabIndex === 0, "The deletion marker is missing a keyboard stop");
  deletion.focus();
  assert(document.activeElement === deletion, "The deletion did not receive focus");
  const tooltip = getComputedStyle(deletion, "::after").content;
  assert(tooltip.includes("Remove this step."), `The deletion did not appear on focus: ${tooltip}, :focus ${deletion.matches(":focus")}`);
  deletion.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  assert(getComputedStyle(deletion, "::after").content === "none", "Escape did not dismiss the deleted text");
  const range = document.createRange();
  range.selectNodeContents(article);
  const copied = cloneReadSelection(article, range);
  assert(!copied.querySelector(".change-removal, .change-word"), "Copied HTML included change controls");
  assert(copied.querySelector("strong")?.textContent === "weekly" && copied.textContent?.includes("Ship on Monday."), "Copy lost changed text or its formatting");
  pane.command("mode-source");
  await until(() => !!root.querySelector(".cm-content .change-word"), "The editor did not paint the changed words");
  const editor = root.querySelector(".cm-content")!;
  assert([...editor.querySelectorAll(".change-word")].map(node => node.textContent).join(" ") === "weekly Monday", "Editor included unchanged words");
  assert(!!editor.querySelector('.change-removal button[aria-label^="Deleted: Remove this step."]'), "Editor did not expose the deleted sentence");
  assert(pane.flush().text === input.words.changed, "Painting marks changed the source bytes");
  pane.suspend();
  return { heldAboveInsert: true, heldBySurvivor: true, topStays: true, fullRewriteKeepsOffset: true, followedSwappedPassage: true, nextChangeItem: true, focusKept: true, readWords: true, editorWords: true };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
