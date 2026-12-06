import { expect, test } from "bun:test";
import fs from "node:fs";
import path from "node:path";
import MarkdownIt from "markdown-it";
import type { Token } from "markdown-it";
import { tasklist } from "@mdit/plugin-tasklist";
import { createMarkdownParser } from "../src/shared/markdown-parser";
import { taskListRule } from "../src/shared/task-list";

type Rule = (state: { tokens: Token[]; env: object; Token: unknown }) => void;
// The rule the app used before, taken from the plugin as the app configured it.
const pluginRule = (new MarkdownIt().use(tasklist, { disabled: true, label: false }).core.ruler as unknown as { __rules__: { name: string; fn: Rule }[] })
  .__rules__.find(rule => rule.name === "task_list")!.fn;
const local = createMarkdownParser();
const oracle = createMarkdownParser();
oracle.core.ruler.at("task_list", pluginRule as never);

function outcome(md: MarkdownIt, source: string, inline: boolean): string {
  try {
    const env = {};
    const tokens = inline ? md.parseInline(source, env) : md.parse(source, env);
    return JSON.stringify(tokens) + "\n" + md.renderer.render(tokens, md.options, env);
  } catch (error) { return `threw ${String(error)}`; }
}

test("the local task list rule gives the tokens and HTML of the plugin it replaced", () => {
  const sources: string[] = [];
  const add = (directory: string) => { for (const name of fs.readdirSync(directory)) if (/\.mdx?$/.test(name)) sources.push(fs.readFileSync(path.join(directory, name), "utf8")); };
  add(path.join(import.meta.dir, "corpus/snapshots"));
  add(path.join(import.meta.dir, "fixtures/bytes"));
  add(path.join(import.meta.dir, "fixtures"));
  expect(sources.length).toBeGreaterThan(45);
  // Lists of every shape, with task marks in and out of the places the rule accepts.
  let seed = 20261206;
  const rand = (n: number) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % n; };
  const pick = <T,>(items: T[]) => items[rand(items.length)]!;
  const marks = ["[ ] ", "[x] ", "[X] ", "[ ] ", "[ ] ", "[x]", "[ ]", "[y] ", "[  ] ", "\\[ ] ", "[x] [x] ", "", "", "[ ] **bold**", "[x] `code`", "[ ] [link](u)", "[ ]  two", "[x]\tx"];
  const bullets = ["- ", "* ", "+ ", "1. ", "7) ", "- ", "- "];
  function list(depth: number, indent: string): string {
    const bullet = pick(bullets), loose = rand(4) === 0;
    const lines: string[] = [];
    for (let i = rand(5) + 1; i > 0; i--) {
      lines.push(`${indent}${bullet}${pick(marks)}item ${rand(99)}`);
      const inner = indent + " ".repeat(bullet.length);
      if (rand(5) === 0) lines.push("", `${inner}Second paragraph [x] here.`);
      if (rand(6) === 0) lines.push("", `${inner}> - ${pick(marks)}quoted in item`);
      if (depth < 3 && rand(3) === 0) lines.push(list(depth + 1, inner));
      if (loose) lines.push("");
    }
    return lines.join("\n");
  }
  for (let i = 0; i < 2500; i++) {
    const parts: string[] = [];
    for (let j = rand(4) + 1; j > 0; j--) parts.push(pick([
      () => list(0, ""), () => `> ${list(0, "").split("\n").join("\n> ")}`, () => `Paragraph [x] not a task ${rand(9)}.`, () => `## ${pick(marks)}heading`,
      () => `Note[^n${j}].\n\n[^n${j}]: Footnote.\n\n    - ${pick(marks)}task in a footnote\n    - ${pick(marks)}another`, () => `<div>\n\n- ${pick(marks)}in html\n\n</div>`,
      () => `| a |\n| - |\n| ${pick(marks)}cell |`, () => "```\n- [ ] in code\n```", () => `- ${pick(marks)}`, () => `-\n  ${pick(marks)}lazy`,
    ])());
    sources.push(parts.join("\n\n"));
  }
  let tasks = 0;
  for (const source of sources) {
    const expected = outcome(oracle, source, false);
    expect(outcome(local, source, false)).toBe(expected);
    tasks += expected.split('"checkbox_input"').length - 1;
  }
  for (const source of ["[x] inline", "[ ] ", "plain", ...marks]) expect(outcome(local, source, true)).toBe(outcome(oracle, source, true));
  // The comparison is of real task lists, not of documents without any.
  expect(tasks).toBeGreaterThan(5000);
});

test("one long task list costs work in proportion to its length", () => {
  const plain = new MarkdownIt();
  const work = (items: number, rule: Rule) => {
    const tokens = plain.parse("- [ ] open\n- [x] done\n".repeat(items / 2), {});
    let reads = 0;
    const counted = new Proxy(tokens, { get(target, key, receiver) { if (typeof key === "string" && /^\d+$/.test(key)) reads++; return Reflect.get(target, key, receiver); } });
    rule({ tokens: counted, env: {}, Token: tokens[0]!.constructor });
    expect(tokens.filter(token => token.attrGet("class") === "task-list-item")).toHaveLength(items);
    return { reads, tokens: JSON.stringify(tokens) };
  };
  const rule = taskListRule as unknown as Rule;
  const [one, two, four] = [work(500, rule), work(1000, rule), work(2000, rule)];
  expect(two.reads / one.reads).toBeLessThan(2.2);
  expect(four.reads / two.reads).toBeLessThan(2.2);
  // Five tokens an item, and each is looked at a few times. The plugin read 10 million at this size.
  expect(four.reads).toBeLessThan(2000 * 5 * 8);
  const before = work(2000, pluginRule);
  expect(four.tokens).toBe(before.tokens);
  console.log(`task list token reads for 2000 items: plugin ${before.reads}, local ${four.reads}`);
});
