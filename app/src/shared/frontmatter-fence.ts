const fence = /^---[^\S\r\n]*$/;

export function isFrontmatterFence(line: string): boolean { return fence.test(line); }

// The opening fence must be on line 1 and the closing fence must follow a YAML line.
export function frontmatterClose(lines: Iterable<string>): number | "unclosed" | null {
  let index = 0;
  for (const line of lines) {
    if (index === 0 && !isFrontmatterFence(line)) return null;
    if (index >= 2 && isFrontmatterFence(line)) return index;
    index++;
  }
  return index ? "unclosed" : null;
}

export function frontmatterBounds(source: string): { from: number; to: number; end: number } | undefined {
  let from = 0, to = 0, end = source.startsWith("\uFEFF") ? 1 : 0;
  function* lines() {
    const line = /[^\r\n]*(?:\r\n|[\r\n]|$)/g;
    line.lastIndex = end;
    while (end < source.length) {
      const match = line.exec(source)![0];
      to = end;
      end += match.length;
      yield match.replace(/[\r\n]+$/, "");
      if (!from) from = end;
    }
  }
  if (typeof frontmatterClose(lines()) !== "number") return undefined;
  return { from, to: to - (source.slice(to - 2, to) === "\r\n" ? 2 : 1), end };
}
