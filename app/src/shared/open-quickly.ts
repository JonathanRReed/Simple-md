import { findMatchIndices, insertRankedSearchResult, normalizeSearchQuery, scoreQueryMatch, type RankedSearchResult } from "./search-ranking.js";

export type QuicklyScope = "repo" | "everywhere";
export const MARKDOWN_EXTENSIONS = ["md", "mdx", "markdown", "mdown", "mkd"] as const;
export const QUICKLY_LIMIT = 200;
export const QUICKLY_CANDIDATE_LIMIT = 20000;
export interface QuicklyFile { lastOpened?: number; path: string; source: "tab" | "recent" | "repo" | "machine"; matchPath?: string; displayPath?: string }
export interface QuicklyMatch extends QuicklyFile {
  name: string;
  parent: string;
  nameIndices: number[];
  parentIndices: number[];
}
export function markdownPath(file: string): boolean {
  return /\.(md|mdx|markdown|mdown|mkd)$/i.test(file) && !file.includes("\0");
}
export function mergeQuicklyFiles(groups: readonly (readonly QuicklyFile[])[], windows = false): QuicklyFile[] {
  const seen = new Set<string>();
  const merged: QuicklyFile[] = [];
  for (const group of groups) for (const file of group) {
    if (!markdownPath(file.path)) continue;
    const key = windows ? file.path.replaceAll("\\", "/").toLowerCase() : file.path;
    if (seen.has(key)) continue;
    seen.add(key); merged.push(file);
  }
  return merged;
}
export function quicklyCandidate(file: QuicklyFile, query: string, recentIndex = 0): RankedSearchResult<QuicklyFile> | null {
  const normalized = (file.matchPath ?? file.path).replaceAll("\\", "/");
  const rawName = normalized.slice(normalized.lastIndexOf("/") + 1);
  const name = rawName.toLowerCase();
  const nameScore = scoreQueryMatch({ value: name, originalValue: rawName, query, exactBase: 0, prefixBase: 100, boundaryBase: 200, includesBase: 300, fuzzyBase: 400 });
  const pathScore = nameScore === null ? scoreQueryMatch({ value: normalized.toLowerCase(), originalValue: normalized, query, exactBase: 1000, prefixBase: 1100, boundaryBase: 1200, includesBase: 1300, fuzzyBase: 1400, boundaryMarkers: ["/", "-", "_", " "] }) : null;
  const score = query ? nameScore ?? pathScore : 0;
  if (score === null) return null;
  const boost = file.source === "tab" ? 80 : file.source === "recent" ? Math.max(1, 40 - recentIndex) : 0;
  // Preserve tab/recents order for an empty query; paths break all remaining ties.
  return { item: file, score: query ? score - boost : file.source === "tab" ? -20000 + recentIndex : file.source === "recent" ? -10000 + recentIndex : file.source === "machine" ? 10000 : 0,
    tieBreaker: String(file.path.length).padStart(8, "0") + file.path };
}
export function quicklyMatches(ranked: readonly RankedSearchResult<QuicklyFile>[], query: string): QuicklyMatch[] {
  return ranked.map(({ item }) => {
    const displayPath = item.displayPath ?? item.path;
    const at = Math.max(displayPath.lastIndexOf("/"), displayPath.lastIndexOf("\\"));
    const name = displayPath.slice(at + 1), parent = displayPath.slice(0, Math.max(0, at));
    const nameIndices = findMatchIndices(name, query);
    if (nameIndices.length > 0) {
      return { ...item, name, parent, nameIndices, parentIndices: [] };
    }
    const indices = findMatchIndices(displayPath, query);
    const parentIndices: number[] = [];
    const pathNameIndices: number[] = [];
    for (let i = 0; i < indices.length; i++) {
      const idx = indices[i]!;
      if (idx < at) parentIndices.push(idx);
      else if (idx > at) pathNameIndices.push(idx - at - 1);
    }
    return { ...item, name, parent, nameIndices: pathNameIndices, parentIndices };
  });
}
export function rankQuicklyFiles(files: readonly QuicklyFile[], rawQuery: string, limit = QUICKLY_LIMIT): QuicklyMatch[] {
  const query = normalizeSearchQuery(rawQuery).replaceAll("\\", "/");
  const ranked: RankedSearchResult<QuicklyFile>[] = [];
  for (let i = 0; i < files.length; i++) {
    const candidate = quicklyCandidate(files[i]!, query, i);
    if (candidate) insertRankedSearchResult(ranked, candidate, limit);
  }
  return quicklyMatches(ranked, query);
}
