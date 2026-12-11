interface RawLine {
  from: number;
  to: number;
  text: string;
}

interface Fence {
  char: "`" | "~";
  length: number;
}

const ATX_HEADING = /^[ ]{0,3}(#{1,6})(?:[ \t]|$)/;
const SETEXT_UNDERLINE = /^[ ]{0,3}(=+|-+)[ \t]*$/;
const BACKTICK_FENCE = /^[ ]{0,3}(`{3,})[^`]*$/;
const TILDE_FENCE = /^[ ]{0,3}(~{3,}).*$/;
const CLOSING_FENCE = /^[ ]{0,3}(`{3,}|~{3,})[ \t]*$/;
const BLANK_LINE = /^[ \t]*$/;
const INDENTED_CODE = /^(?:[ ]{4}|\t)/;
const BLOCKQUOTE = /^[ ]{0,3}>/;
const LIST_ITEM = /^[ ]{0,3}(?:[-+*]|[0-9]{1,9}[.)])(?:[ \t]|$)/;
const THEMATIC_BREAK = /^[ ]{0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$/;

function splitLines(source: string): RawLine[] {
  const lines: RawLine[] = [];
  let from = source.startsWith("\uFEFF") ? 1 : 0;
  for (const match of source.matchAll(/\r\n|\r|\n/g)) {
    const to = match.index;
    lines.push({ from, to, text: source.slice(from, to) });
    from = to + match[0].length;
  }
  lines.push({ from, to: source.length, text: source.slice(from) });
  return lines;
}

function atxHeadingLevel(line: string): number | null {
  const match = ATX_HEADING.exec(line);
  return match ? match[1]!.length : null;
}

function setextUnderlineLevel(line: string): number | null {
  const match = SETEXT_UNDERLINE.exec(line);
  if (!match) return null;
  return match[1]![0] === "=" ? 1 : 2;
}

function openFence(line: string): Fence | null {
  const backtick = BACKTICK_FENCE.exec(line);
  if (backtick) return { char: "`", length: backtick[1]!.length };
  const tilde = TILDE_FENCE.exec(line);
  if (tilde) return { char: "~", length: tilde[1]!.length };
  return null;
}

function closesFence(line: string, fence: Fence): boolean {
  const match = CLOSING_FENCE.exec(line);
  return !!match && match[1]![0] === fence.char && match[1]!.length >= fence.length;
}

function isBlockInterrupt(line: string): boolean {
  return (
    BLANK_LINE.test(line)
    || ATX_HEADING.test(line)
    || openFence(line) !== null
    || BLOCKQUOTE.test(line)
    || LIST_ITEM.test(line)
    || THEMATIC_BREAK.test(line)
  );
}

function headingAtLine(lines: readonly RawLine[], startLine: number): { level: number; endLine: number } | null {
  const first = lines[startLine]!.text;
  const atx = atxHeadingLevel(first);
  if (atx !== null) return { level: atx, endLine: startLine };

  if (isBlockInterrupt(first) || INDENTED_CODE.test(first)) return null;
  for (let i = startLine + 1; i < lines.length; i++) {
    const line = lines[i]!.text;
    const underline = setextUnderlineLevel(line);
    if (underline !== null) return { level: underline, endLine: i };
    if (isBlockInterrupt(line)) return null;
  }
  return null;
}

/**
 * Extract the exact Markdown slice for the section beginning at a 0-based heading line
 * (matching `dataset.sourceStart`). Includes nested subheadings and stops before the next
 * heading of equal or higher level (outside fenced code blocks), trimming trailing blank lines
 * while preserving original internal text and line endings.
 */
export function extractSectionMarkdown(source: string, headingStartLine: number): string | null {
  if (!Number.isInteger(headingStartLine) || headingStartLine < 0) return null;
  const lines = splitLines(source);
  if (headingStartLine >= lines.length) return null;

  const heading = headingAtLine(lines, headingStartLine);
  if (!heading) return null;

  let fence: Fence | null = null;
  let paragraphStart: number | null = null;
  let endLine = lines.length;

  for (let i = heading.endLine + 1; i < lines.length; i++) {
    const line = lines[i]!.text;
    if (fence) {
      if (closesFence(line, fence)) fence = null;
      continue;
    }

    if (paragraphStart !== null) {
      const setextLevel = setextUnderlineLevel(line);
      if (setextLevel !== null) {
        if (setextLevel <= heading.level) {
          endLine = paragraphStart;
          break;
        }
        paragraphStart = null;
        continue;
      }
    }

    const opened = openFence(line);
    if (opened) {
      fence = opened;
      paragraphStart = null;
      continue;
    }

    const atxLevel = atxHeadingLevel(line);
    if (atxLevel !== null) {
      if (atxLevel <= heading.level) {
        endLine = i;
        break;
      }
      paragraphStart = null;
      continue;
    }

    if (isBlockInterrupt(line) || (paragraphStart === null && INDENTED_CODE.test(line))) {
      paragraphStart = null;
      continue;
    }

    if (paragraphStart === null) paragraphStart = i;
  }

  let lastLine = endLine - 1;
  while (lastLine > heading.endLine && BLANK_LINE.test(lines[lastLine]!.text)) {
    lastLine--;
  }

  return source.slice(lines[headingStartLine]!.from, lines[lastLine]!.to);
}
