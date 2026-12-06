import { renderBlocks, releaseDocument } from "../src/main/markdown";
import type { RenderedBlock } from "../src/shared/render-core";

/** A document of sections with a heading, a linked paragraph, a task list and a highlighted fence, and two edits of it. */
export async function mountDocument(sections: number) {
  const file = "/tmp/mount-work.md";
  const text = Array.from({ length: sections }, (_, i) =>
    `## Mount section ${i % 50}\n\nMount paragraph ${i} with a [link](#mount-section-${(i + 1) % 50}) and *emphasis*.\n\n- [ ] open task ${i}\n- [x] done task ${i}\n\n\`\`\`ts\nconst mount${i}: number = ${i}\n\`\`\`\n`).join("\n");
  const middle = Math.floor(sections / 2);
  const editedText = text.replace(`Mount paragraph ${middle} `, `EDITED PARAGRAPH ${middle} `);
  const insertedText = editedText.replace("## Mount section 1\n", "INSERTED PARAGRAPH\n\n## Mount section 1\n");
  const render = async (source: string) => (await renderBlocks(source, file)).blocks;
  const blocks = await render(text);
  // The pane is given the keys of the first render for blocks that stayed, as the worker does.
  const keyed = (rendered: RenderedBlock[], offset: number, from: number) => rendered.map((block, index) => index < from ? { ...block, key: blocks[index]!.key } : index < from + offset ? block : { ...block, key: blocks[index - offset]!.key });
  const edited = keyed(await render(editedText), 0, 0);
  const inserted = keyed(await render(insertedText), 1, 4);
  const batches: RenderedBlock[][] = [];
  const size = Math.max(40, Math.ceil(blocks.length / 24));
  for (let i = 0; i < blocks.length; i += size) batches.push(blocks.slice(i, i + size));
  // Every kind of reference the renderer rewrites, each naming an element that comes later in the document.
  const links = await render([
    "# Alpha", "[beta](#beta) [late](#late-anchor) [dup](#dup) [prefixed](#user-content-late-anchor) [encoded](#caf%C3%A9) [malformed](#%E0%A4%A) [none](#nowhere)",
    '<label for="field late-field">Label</label>', '<a id="field">field</a>', "## Dup", '<a id="dup">author dup</a>', "## Dup",
    '<table><tr><th id="h1">H</th></tr><tr><td headers="h1 late-h nowhere">cell</td></tr></table>', '<img usemap="#late-map" alt="mapped">',
    "# Beta", '<a name="late-anchor">late name</a> <a id="late-anchor">late id</a>', '<h2 id="alpha">An author id equal to an earlier slug</h2>',
    '<a id="late-field">late field</a>', '<table><tr><th id="late-h">late header</th></tr></table>', '<map name="late-map"></map>', "## Café",
    "Text with a footnote[^n] and a link [back](#alpha).", "## user-content-late-anchor", "## Beta", "[again](#beta) [dup again](#dup-1)", "[^n]: The note.",
  ].join("\n\n"));
  const diagrams = await render(Array.from({ length: 12 }, (_, i) => i === 5 ? "```mermaid\ngraph LR\n  A-->B\n```" : `Diagram document paragraph ${i}.`).join("\n\n"));
  releaseDocument(file);
  return {
    links, diagrams,
    html: await Bun.file(new URL("../src/renderer/index.html", import.meta.url)).text(),
    css: await Bun.file(new URL("../src/renderer/style.css", import.meta.url)).text(),
    text, blocks, editedText, edited, insertedText, inserted, batches,
  };
}
