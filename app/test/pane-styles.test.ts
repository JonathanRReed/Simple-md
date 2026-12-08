import { expect, test } from "bun:test";

const read = (file: string) => Bun.file(new URL(`../src/renderer/${file}`, import.meta.url)).text();

test("styles reach every pane: only the first copy of the template keeps its ids", async () => {
  const html = await read("index.html");
  const template = html.slice(html.indexOf('<template id="pane-template">'), html.indexOf("</template>"));
  const ids = [...template.matchAll(/ id="([^"]+)"/g)].map(match => match[1]!).filter(id => id !== "pane-template");
  expect(ids.length).toBeGreaterThan(10);
  const css = (await read("style.css") + await read("motion.css")).replace(/\/\*[\s\S]*?\*\//g, "");
  expect(ids.filter(id => new RegExp(`#${id}(?![\\w-])`).test(css))).toEqual([]);
});
