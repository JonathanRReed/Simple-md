import MarkdownIt, { type MarkdownItOptions, type Token } from "markdown-it";
import { alert } from "@mdit/plugin-alert";
import { footnote } from "@mdit/plugin-footnote";
import { taskList } from "./task-list.js";
import { githubMath } from "./github-math.js";
import { FOOTNOTE_LABEL_ID, githubExtensions } from "./github-extensions.js";
import GithubSlugger from "github-slugger";
import { FRAGMENT_PREFIX } from "./sanitizer-policy.js";
import { githubAutolinks } from "./github-autolinks.js";

export function createMarkdownParser(highlight?: MarkdownItOptions["highlight"]) {
  return new MarkdownIt({ html: true, linkify: true, typographer: false, highlight })
    .use(githubMath)
    .use(githubAutolinks)
    .use(taskList)
    .use(footnote)
    .use(alert, { titleRenderer: (tokens, i) => {
      const name = String(tokens[i]!.meta?.name ?? tokens[i]!.content).toLowerCase();
      return `<p class="markdown-alert-title">${name[0]?.toUpperCase() ?? ""}${name.slice(1)}</p>\n`;
    } })
    .use(githubExtensions);
}

function inlineText(tokens: Token[]): string {
  return tokens.map(token => token.type === "image" || token.type === "html_inline" ? "" : token.children ? inlineText(token.children) :
    token.type === "softbreak" || token.type === "hardbreak" ? "\n" : token.content).join("");
}

export function markdownHeadingText(inline?: Token): string {
  return inline?.children ? inlineText(inline.children) : inline?.content ?? "";
}

export function headingId(slugger: GithubSlugger, text: string): string {
  return FRAGMENT_PREFIX + slugger.slug(text);
}

export function addHeadingIds(md: ReturnType<typeof createMarkdownParser>): void {
  md.core.ruler.push("heading_ids", (state) => {
    const slugger = new GithubSlugger();
    const footnoteLabelIds = new Set<string>();
    state.tokens.forEach((tok, i) => {
      if (tok.type !== "heading_open") return;
      const id = headingId(slugger, markdownHeadingText(state.tokens[i + 1]));
      tok.attrSet("id", id);
      if (id.startsWith(FOOTNOTE_LABEL_ID)) footnoteLabelIds.add(id);
    });
    let label = FOOTNOTE_LABEL_ID;
    for (let suffix = 1; footnoteLabelIds.has(label); suffix++) label = `${FOOTNOTE_LABEL_ID}-${suffix}`;
    state.env.footnoteLabelId = label;
  });
}
