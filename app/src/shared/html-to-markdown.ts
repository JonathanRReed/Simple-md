import { parse, type DefaultTreeAdapterMap } from "parse5";
import { resolveAuthorUrl } from "./url-resolver.js";

type Node = DefaultTreeAdapterMap["node"];
type Element = DefaultTreeAdapterMap["element"];
const element = (node: Node): node is Element => "tagName" in node;
const children = (node: Node): Node[] => "childNodes" in node ? node.childNodes : [];
const attr = (node: Element, name: string) => node.attrs.find(attribute => attribute.name === name)?.value ?? "";
const rawText = (node: Node): string => "value" in node ? node.value : children(node).map(rawText).join("");
const escape = (text: string) => text.replace(/&(?=(?:#[0-9]+|#x[0-9a-f]+|[a-z][a-z0-9]*);)/gi, "&amp;").replace(/[\\`*_[\]<~$]/g, "\\$&");
const ignored = new Set(["head", "title", "style", "script", "template"]);
// Escape punctuation at the actual line start, after joining inline nodes and breaks.
const proseLines = (text: string) => text.replace(/(^|\n)([ \t]*)(.*)/g, (_all, start: string, _space: string, line: string) => {
  if (/^\d{1,9}[.)](?:\s|$)/.test(line)) line = line.replace(/^(\d{1,9})([.)])/, "$1\\$2");
  else if (/^(?:#{1,6}(?:\s|$)|>|[-+](?:\s|$)|=+[ \t]*$|-+[ \t]*$)/.test(line)) line = "\\" + line;
  return start + line;
});
const url = (value: string) => {
  if (/[\x00-\x1f\x7f]/.test(value)) return "";
  const encoded = value.trim().replace(/[ ()<>]/g, char => "%" + char.charCodeAt(0).toString(16).toUpperCase());
  return resolveAuthorUrl(encoded, "anchor", { publicUrl: "https://clipboard.invalid/" }) ? encoded : "";
};
const blocks = new Set(["html", "body", "p", "div", "section", "article", "header", "footer", "main", "figure", "figcaption", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "ul", "ol", "blockquote", "table", "hr"]);
const trim = (text: string) => text.replace(/^\n+|\n+$/g, "");

function emphasis(node: Element) {
  const tag = node.tagName, style = attr(node, "style");
  const weight = /font-weight\s*:\s*([^;]+)/i.exec(style)?.[1]?.trim() ?? "";
  return {
    bold: tag === "strong" || tag === "b" && weight !== "normal" && weight !== "400" || weight === "bold" || Number(weight) >= 600,
    italic: tag === "em" || tag === "i" || /font-style\s*:\s*italic/i.test(style),
    strike: tag === "s" || tag === "del" || tag === "strike" || /text-decoration(?:-line)?\s*:[^;]*line-through/i.test(style),
  };
}

function surround(content: string, wrap: (text: string) => string): string {
  const text = content.trim();
  if (!text) return content;
  const start = content.indexOf(text);
  return content.slice(0, start) + wrap(text) + content.slice(start + text.length);
}

function tablePipes(text: string): string {
  return text.replace(/\|/g, (_pipe, at: number) => {
    let slashes = 0;
    for (let i = at - 1; text[i] === "\\"; i--) slashes++;
    return slashes % 2 ? "|" : "\\|";
  });
}

function markdownTable(rows: string[][], columns: number, alignment: string[] = []): string {
  const line = (values: string[], fallback = "") => "| " + Array.from({ length: columns }, (_, i) => values[i] ?? fallback).join(" | ") + " |";
  return [line(rows[0]!), line(alignment, "---"), ...rows.slice(1).map(row => line(row))].join("\n");
}

/** Two or more equally sized rows distinguish a grid from a sentence with a tab. */
function tsvTable(text: string): string {
  const rows = text.replace(/(?:\r\n|[\r\n])$/, "").split(/\r\n|[\r\n]/).map(row => row.split("\t"));
  const columns = rows[0]!.length;
  if (rows.length < 2 || columns < 2 || rows.some(row => row.length !== columns)) return "";
  return markdownTable(rows.map(row => row.map(cell => tablePipes(escape(cell)))), columns);
}

/** Deliberate HTML paste. No DOM, fetching, execution, or editor dependencies. */
export function htmlToMarkdown(html: string): string {
  return convertHtml(html).text;
}

export interface MarkdownPaste { text: string; table: boolean }
export function pasteAsMarkdown(html: string, plain: string): MarkdownPaste {
  const result = html ? convertHtml(html, true) : { text: "", table: false };
  if (result.table) return result;
  const table = tsvTable(plain);
  return table ? { text: table, table: true } : result;
}

function convertHtml(html: string, preferTable = false): MarkdownPaste {
  function adjacentText(node: Node, direction: -1 | 1): { char: string; marked?: boolean } {
    const parent = "parentNode" in node ? node.parentNode : undefined;
    if (!parent) return { char: "" };
    const siblings = children(parent);
    for (let i = siblings.indexOf(node) + direction; i >= 0 && i < siblings.length; i += direction) {
      const sibling = siblings[i]!;
      if (element(sibling) && (blocks.has(sibling.tagName) || sibling.tagName === "br")) return { char: "" };
      if (element(sibling) && ignored.has(sibling.tagName)) continue;
      const text = rawText(sibling);
      if (text) return {
        char: direction < 0 ? text.slice(-1) : text[0]!,
        marked: element(sibling) && Object.values(emphasis(sibling)).some(Boolean),
      };
    }
    return element(parent) && blocks.has(parent.tagName) ? { char: "" } : adjacentText(parent, direction);
  }
  function inline(node: Node, heading = false): string {
    if (element(node) && ignored.has(node.tagName)) return "";
    if ("value" in node) return escape(node.value.replace(/\s+/g, " "));
    if (!element(node)) return children(node).map(child => inline(child, heading)).join("");
    const tag = node.tagName;
    if (tag === "br") return heading ? " " : "  \n";
    if (tag === "input") return attr(node, "type").toLowerCase() === "checkbox" ? `[${node.attrs.some(attribute => attribute.name === "checked") ? "x" : " "}] ` : "";
    if (tag === "img") {
      const destination = url(attr(node, "src"));
      return destination ? `![${escape(attr(node, "alt"))}](${destination})` : escape(attr(node, "alt"));
    }
    if (tag === "code") {
      const text = rawText(node).replace(/\r\n?|\n/g, " ");
      if (!text) return "";
      // GFM consumes a backslash before a cell pipe even inside backticks.
      // Entity-encoded inline HTML retains code that cannot round-trip as a span.
      if ([...text.matchAll(/\\+\|/g)].some(match => (match[0].length - 1) % 2 === 1)) {
        let parent = node.parentNode;
        while (parent && element(parent)) {
          if (parent.tagName === "table") return "<code>" + [...text].map(char => `&#${char.codePointAt(0)!};`).join("") + "</code>";
          parent = parent.parentNode;
        }
      }
      const fence = "`".repeat(Math.max(1, ...[...text.matchAll(/`+/g)].map(match => match[0].length + 1)));
      const pad = text.startsWith("`") || text.endsWith("`") || text.startsWith(" ") && text.endsWith(" ") ? " " : "";
      return fence + pad + text + pad + fence;
    }
    let content = flow(children(node), { inline: true, heading });
    if (tag === "a") {
      const destination = url(attr(node, "href"));
      return destination ? surround(content, (text) => `[${text}](${destination})`) : content;
    }
    const { bold, italic, strike } = emphasis(node);
    function wrap(mark: string, tag: "strong" | "em" | "s") {
      const text = rawText(node);
      const word = (value: string) => /[^\s\p{P}\p{S}]/u.test(value);
      const punctuation = (value: string) => /[\p{P}\p{S}]/u.test(value);
      const before = adjacentText(node, -1), after = adjacentText(node, 1);
      const needsHtml = punctuation(text[0] ?? "") && word(before.char)
        || punctuation(text.slice(-1)) && word(after.char)
        || before.marked && !/\s/.test(before.char + text[0])
        || after.marked && !/\s/.test(after.char + text.slice(-1));
      content = surround(content, value => needsHtml ? `<${tag}>${value}</${tag}>` : mark + value + mark);
    }
    if (bold) wrap("**", "strong");
    if (italic) wrap("*", "em");
    if (strike) wrap("~~", "s");
    return content;
  }
  function list(node: Element): string {
    const ordered = node.tagName === "ol";
    let number = Number.parseInt(attr(node, "start")) || 1;
    return children(node).filter(element).filter(child => child.tagName === "li").map(item => {
      const explicit = Number.parseInt(attr(item, "value"));
      if (ordered && Number.isFinite(explicit)) number = explicit;
      const marker = ordered ? `${number++}. ` : "- ";
      const text = trim(flow(children(item), { listItem: true })).trimStart();
      return marker + text.split("\n").map((line, i) => i ? (line ? " ".repeat(marker.length) + line : "") : line).join("\n");
    }).join("\n");
  }
  function table(node: Element): string {
    const rows: Element[] = [];
    const visit = (parent: Node) => {
      for (const child of children(parent)) if (element(child)) {
        if (child.tagName === "tr") rows.push(child);
        else if (child.tagName !== "table") visit(child);
      }
    };
    visit(node);
    if (!rows.length) return "";
    const cells = rows.map(row => children(row).filter(element).filter(cell => cell.tagName === "th" || cell.tagName === "td"));
    const columns = cells.reduce((max, row) => Math.max(max, row.length), 0);
    if (!columns || preferTable && cells.some(row => row.length !== columns || row.some(cell =>
      ["colspan", "rowspan"].some(name => attr(cell, name) !== "" && attr(cell, name) !== "1")))) return "";
    const alignment = cells[0]!.map(cell => {
      const align = (attr(cell, "align") || /text-align\s*:\s*(left|center|right)/i.exec(attr(cell, "style"))?.[1] || "").toLowerCase();
      return align === "center" ? ":---:" : align === "right" ? "---:" : align === "left" ? ":---" : "---";
    });
    return markdownTable(cells.map(row => row.map(cell => tablePipes(trim(flow(children(cell))).trim().replace(/\n+/g, " ")))), columns, alignment);
  }
  function render(node: Element): string {
    const tag = node.tagName;
    if (tag === "ul" || tag === "ol") return list(node);
    if (tag === "table") return table(node);
    if (tag === "hr") return "---";
    if (tag === "pre") {
      const code = children(node).find(child => element(child) && child.tagName === "code");
      const text = rawText(code ?? node).replace(/\r\n?/g, "\n").replace(/\n$/, "");
      const parent = node.parentNode;
      const classes = [code && element(code) ? attr(code, "class") : "", attr(node, "class"), parent && element(parent) ? attr(parent, "class") : ""].join(" ");
      const language = /(?:^|\s)(?:language-|lang-|highlight-(?:source|text)-)([\w+-]+)/.exec(classes)?.[1] ?? "";
      const fence = "`".repeat(Math.max(3, ...[...text.matchAll(/`+/g)].map(match => match[0].length + 1)));
      return `${fence}${language}\n${text}\n${fence}`;
    }
    const heading = /^h[1-6]$/.test(tag);
    const text = trim(flow(children(node), { heading })).trim();
    if (heading) return "#".repeat(Number(tag[1])) + " " + text;
    if (tag === "blockquote") return text.split("\n").map(line => line ? "> " + line : ">").join("\n");
    return text;
  }
  function flow(nodes: Node[], options: { inline?: boolean; heading?: boolean; listItem?: boolean } = {}): string {
    let result = "", pending = "";
    const flush = () => { result += options.inline ? pending : proseLines(pending); pending = ""; };
    for (const node of nodes) {
      if (element(node) && blocks.has(node.tagName)) {
        const nested = options.listItem && !!pending.trim() && (node.tagName === "ul" || node.tagName === "ol");
        flush();
        const content = render(node);
        if (content) result = result.trimEnd() + (result.trim() ? nested ? "\n" : "\n\n" : "") + content + "\n\n";
      } else pending += inline(node, options.heading);
    }
    flush();
    return result;
  }
  const root = parse(html);
  if (preferTable) {
    const firstTable = (node: Node): string => {
      if (element(node) && (ignored.has(node.tagName) || node.tagName === "table")) return node.tagName === "table" ? table(node) : "";
      for (const child of children(node)) {
        const result = firstTable(child);
        if (result) return result;
      }
      return "";
    };
    const result = firstTable(root);
    if (result) return { text: result, table: true };
  }
  return { text: trim(flow(children(root))).trim(), table: false };
}
