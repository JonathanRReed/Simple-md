export type RegexFindRequest = { query: string; caseSensitive: boolean; text: string[] };
export type RegexFindReply = { matches: [group: number, from: number, length: number][] } | { error: string };

self.addEventListener("message", ({ data }: MessageEvent<RegexFindRequest>) => {
  let expression: RegExp;
  try { expression = new RegExp(data.query, data.caseSensitive ? "gu" : "giu"); }
  catch { self.postMessage({ error: "Invalid regular expression." } satisfies RegexFindReply); return; }
  const matches: Extract<RegexFindReply, { matches: unknown }>["matches"] = [];
  for (const [group, text] of data.text.entries()) {
    for (const match of text.matchAll(expression)) {
      if (!match[0].length) continue;
      if (matches.length === 5000) {
        self.postMessage({ error: "More than 5,000 matches. Narrow the pattern." } satisfies RegexFindReply);
        return;
      }
      matches.push([group, match.index, match[0].length]);
    }
  }
  self.postMessage({ matches } satisfies RegexFindReply);
});
