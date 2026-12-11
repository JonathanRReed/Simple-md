import type { MarkdownIt, Token } from "markdown-it";
import { nameToEmoji } from "gemoji";

export const FOOTNOTE_LABEL_ID = "user-content-footnote-label";

export function githubExtensions(md: MarkdownIt): void {
  md.core.ruler.before("inline", "github_image_paragraphs", (state) => {
    let hasHtmlBlock = false;
    for (let i = 0; i < state.tokens.length; i++) {
      if (state.tokens[i]!.type === "html_block") { hasHtmlBlock = true; break; }
    }
    if (!hasHtmlBlock) return;
    const out: Token[] = [];
    for (let i = 0; i < state.tokens.length; i++) {
      const token = state.tokens[i]!;
      if (token.type !== "html_block" || !/^\s*<img\b(?:[^"'<>]|"[^"]*"|'[^']*')*>\s*$/i.test(token.content) ||
          /https:\/\/github\.com\/(?:user-attachments\/assets\/|[^/]+\/[^/]+\/assets\/)/.test(token.content)) {
        out.push(token);
        continue;
      }
      const open = new state.Token("paragraph_open", "p", 1);
      open.map = token.map;
      const inline = new state.Token("inline", "", 0);
      inline.content = token.content.trim();
      inline.map = token.map;
      inline.children = [];
      out.push(open, inline, new state.Token("paragraph_close", "p", -1));
    }
    state.tokens = out;
  });
  // The built-in table rule is first in the paragraph chain. Keep its syntax and
  // cell limits, then restore spaces while its list and quote offsets are active.
  const table = md.block.ruler.getRules("paragraph")[0]!;
  md.block.ruler.at("table", (state, line, endLine, silent) => {
    const firstToken = state.tokens.length;
    if (!table(state, line, endLine, silent)) return false;
    if (silent) return true;
    let cells: string[] = [];
    let column = 0;
    for (let i = firstToken; i < state.tokens.length; i++) {
      const token = state.tokens[i]!;
      if (token.type === "tr_open" && token.map) {
        const row = token.map[0];
        const text = state.src.slice(state.bMarks[row]! + state.tShift[row]!, state.eMarks[row]!);
        const trimmed = text.replace(/^[ \t]+|[ \t]+$/g, "");
        cells = /[^\S \t]/.test(trimmed) ? trimmed.split(/(?<!\\)\|/).map(cell => cell.replace(/\\\|/g, "|")) : [];
        if (cells[0] === "") cells.shift();
        if (cells.at(-1) === "") cells.pop();
        column = 0;
      } else if (token.type === "inline" && cells.length) {
        const cell = (cells[column++] ?? "").replace(/^[ \t]+|[ \t]+$/g, "");
        if (cell.trim() === token.content) token.content = cell;
      }
    }
    return true;
  }, { alt: ["paragraph", "reference"] });
  // Keep markdown-it's delimiter pairing, with distinct markers for one and two tildes.
  md.inline.ruler.at("strikethrough", (state, silent) => {
    if (silent || state.src[state.pos] !== "~") return false;
    const run = state.scanDelims(state.pos, true);
    if (run.length > 2) { state.pending += "~".repeat(run.length); state.pos += run.length; return true; }
    const token = state.push("text", "", 0);
    token.content = "~".repeat(run.length);
    state.delimiters.push({ marker: run.length === 1 ? 126 : 127, length: 0,
      token: state.tokens.length - 1, end: -1, open: run.can_open, close: run.can_close });
    state.pos += run.length;
    return true;
  });
  md.inline.ruler2.at("strikethrough", (state) => {
    const process = (delimiters: typeof state.delimiters) => {
      for (const start of delimiters) {
        if ((start.marker !== 126 && start.marker !== 127) || start.end < 0) continue;
        const end = delimiters[start.end]!;
        for (const [index, nesting] of [[start.token, 1], [end.token, -1]] as const) {
          const token = state.tokens[index]!;
          token.type = nesting === 1 ? "s_open" : "s_close";
          token.tag = "del";
          token.nesting = nesting;
          token.markup = "~".repeat(start.marker === 126 ? 1 : 2);
          token.content = "";
        }
      }
    };
    process(state.delimiters);
    for (const meta of state.tokens_meta) if (meta?.delimiters) process(meta.delimiters);
  });
  md.core.ruler.push("github_emoji_and_markup", (state) => {
    let codeDepth = 0;
    const visit = (tokens: Token[]) => {
      for (let i = 0; i < tokens.length; i++) {
        const token = tokens[i]!;
        if (token.type === "html_inline" && /^<\/?(?:code|pre)\b/i.test(token.content)) codeDepth += token.content.startsWith("</") ? -1 : 1;
        if (!codeDepth && token.type === "text" && token.content.includes(":")) token.content = token.content.replace(/:([+\w-]+):/g, (all, name: string) => Object.hasOwn(nameToEmoji, name) ? nameToEmoji[name]! : all);
        if (token.type === "checkbox_input") {
          token.attrs = token.attrs?.filter(([key]) => key !== "id") ?? null;
          token.attrSet("aria-label", token.attrGet("checked") === null ? "Incomplete task" : "Completed task");
        }
        if (token.children) visit(token.children);
      }
    };
    visit(state.tokens);
  });
  const image = md.renderer.rules.image!;
  md.renderer.rules.image = (tokens, i, options, env, self) => image(tokens, i, options, env, self).replace(/\n/g, " ");
  md.renderer.rules.footnote_ref = (tokens, i, _options, env) => {
    const id = Number(tokens[i]!.meta?.id);
    const subId = Number(tokens[i]!.meta?.subId ?? 0);
    const suffix = subId ? `-${subId + 1}` : "";
    return `<sup><a href="#user-content-fn-${id + 1}" id="user-content-fnref-${id + 1}${suffix}" data-footnote-ref aria-describedby="${env?.footnoteLabelId ?? FOOTNOTE_LABEL_ID}">${id + 1}</a></sup>`;
  };
  md.renderer.rules.footnote_block_open = (_tokens, _i, _options, env) => `<section class="footnotes" data-footnotes><h2 class="sr-only" id="${env?.footnoteLabelId ?? FOOTNOTE_LABEL_ID}">Footnotes</h2>\n<ol>\n`;
  md.renderer.rules.footnote_open = (tokens, i) => `<li id="user-content-fn-${Number(tokens[i]!.meta?.id) + 1}">`;
  md.renderer.rules.footnote_anchor = (tokens, i) => {
    const id = Number(tokens[i]!.meta?.id);
    const subId = Number(tokens[i]!.meta?.subId ?? 0);
    const suffix = subId ? `-${subId + 1}` : "";
    return ` <a href="#user-content-fnref-${id + 1}${suffix}" data-footnote-backref aria-label="Back to reference ${id + 1}${subId ? `-${subId + 1}` : ""}" class="footnote-backref">↩${subId ? `<sup>${subId + 1}</sup>` : ""}</a>`;
  };
}
