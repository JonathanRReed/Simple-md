import type { Text } from "@codemirror/state";
import type { SyntaxNode } from "@lezer/common";

export function headingLabel(doc: Text, node: SyntaxNode): string {
  let at = node.from, label = "";
  const omit = (from: number, to: number) => {
    label += doc.sliceString(at, from);
    at = to;
  };
  const visit = (child: SyntaxNode) => {
    const { name, from, to } = child;
    if (/^(?:Header|Emphasis|Strikethrough|Code|Quote)Mark$/.test(name) || name === "HTMLTag") {
      const start = name === "HeaderMark" && node.name.startsWith("Setext") ? Math.max(at, doc.lineAt(from).from) : from;
      omit(start, to);
      return;
    }
    if (name === "Link" || name === "Image") {
      const marks = child.getChildren("LinkMark");
      if (marks.length >= 2) {
        omit(marks[0]!.from, marks[0]!.to);
        for (let part = marks[0]!.nextSibling; part && part.from < marks[1]!.from; part = part.nextSibling) visit(part);
        omit(marks[1]!.from, to);
        return;
      }
    }
    if (name === "Escape") { omit(from, from + 1); return; }
    for (let part = child.firstChild; part; part = part.nextSibling) visit(part);
  };
  visit(node);
  return (label + doc.sliceString(at, node.to)).replace(/\s+/g, " ").trim();
}
