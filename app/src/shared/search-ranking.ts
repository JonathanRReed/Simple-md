/*
 * Ported from T3 Code packages/shared/src/searchRanking.ts and
 * apps/web/src/components/files/ProjectFilePicker.logic.ts.
 * https://github.com/pingdotgg/t3code
 *
 * MIT License
 *
 * Copyright (c) 2026 T3 Tools Inc.
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
export type RankedSearchResult<T> = {
  item: T;
  score: number;
  tieBreaker: string;
};

export function normalizeSearchQuery(
  input: string,
  options?: {
    trimLeadingPattern?: RegExp;
  },
): string {
  const trimmed = input.trim();
  if (!trimmed) {
    return "";
  }
  return options?.trimLeadingPattern
    ? trimmed.replace(options.trimLeadingPattern, "").toLowerCase()
    : trimmed.toLowerCase();
}

function isUpper(code: number): boolean {
  return code >= 65 && code <= 90;
}

function isLower(code: number): boolean {
  return code >= 97 && code <= 122;
}

function isCamelCaseBoundary(original: string, index: number): boolean {
  if (index <= 0 || index >= original.length) return false;
  const curr = original.charCodeAt(index);
  if (!isUpper(curr)) return false;
  const prev = original.charCodeAt(index - 1);
  if (isLower(prev)) return true;
  return isUpper(prev) && index + 1 < original.length && isLower(original.charCodeAt(index + 1));
}

export function scoreSubsequenceMatch(
  value: string,
  query: string,
  options?: { ignorePosition?: boolean; originalValue?: string },
): number | null {
  if (!query) return 0;

  const original = options?.originalValue && options.originalValue.length === value.length ? options.originalValue : undefined;
  let queryIndex = 0;
  let firstMatchIndex = -1;
  let previousMatchIndex = -1;
  let gapPenalty = 0;
  let camelBonus = 0;

  for (let valueIndex = 0; valueIndex < value.length; valueIndex += 1) {
    if (value[valueIndex] !== query[queryIndex]) {
      continue;
    }

    if (firstMatchIndex === -1) {
      firstMatchIndex = valueIndex;
    }
    if (previousMatchIndex !== -1) {
      gapPenalty += valueIndex - previousMatchIndex - 1;
    }
    if (original && isCamelCaseBoundary(original, valueIndex)) {
      camelBonus += 4;
    }

    previousMatchIndex = valueIndex;
    queryIndex += 1;
    if (queryIndex === query.length) {
      const spanPenalty = valueIndex - firstMatchIndex + 1 - query.length;
      if (options?.ignorePosition) {
        return Math.max(0, gapPenalty * 3 + spanPenalty - camelBonus);
      }
      const lengthPenalty = Math.min(64, value.length - query.length);
      return Math.max(0, firstMatchIndex * 2 + gapPenalty * 3 + spanPenalty + lengthPenalty - camelBonus);
    }
  }

  return null;
}

function lengthPenalty(value: string, query: string): number {
  return Math.min(64, Math.max(0, value.length - query.length));
}

function findBoundaryMatchIndex(
  value: string,
  query: string,
  boundaryMarkers: readonly string[],
  originalValue?: string,
): number | null {
  let bestIndex: number | null = null;

  for (const marker of boundaryMarkers) {
    const index = value.indexOf(`${marker}${query}`);
    if (index === -1) {
      continue;
    }

    const matchIndex = index + marker.length;
    if (bestIndex === null || matchIndex < bestIndex) {
      bestIndex = matchIndex;
    }
  }

  if (originalValue && originalValue.length === value.length) {
    let from = 1;
    while (from < value.length) {
      const idx = value.indexOf(query, from);
      if (idx === -1) break;
      if (isCamelCaseBoundary(originalValue, idx)) {
        if (bestIndex === null || idx < bestIndex) bestIndex = idx;
        break;
      }
      from = idx + 1;
    }
  }

  return bestIndex;
}

function isOneEditSameLen(value: string, start: number, query: string, qStart: number, len: number): boolean {
  if (start < 0 || start + len > value.length) return false;
  let i = 0;
  while (i < len && value.charCodeAt(start + i) === query.charCodeAt(qStart + i)) i++;
  if (i === len) return true;
  if (i + 1 < len &&
      value.charCodeAt(start + i) === query.charCodeAt(qStart + i + 1) &&
      value.charCodeAt(start + i + 1) === query.charCodeAt(qStart + i)) {
    let j = i + 2;
    while (j < len && value.charCodeAt(start + j) === query.charCodeAt(qStart + j)) j++;
    if (j === len) return true;
  }
  let j = i + 1;
  while (j < len && value.charCodeAt(start + j) === query.charCodeAt(qStart + j)) j++;
  return j === len;
}

function isOneDeletionInQuery(value: string, start: number, query: string, qStart: number, qSubLen: number): boolean {
  const vLen = qSubLen - 1;
  if (start < 0 || start + vLen > value.length) return false;
  let i = 0;
  while (i < vLen && value.charCodeAt(start + i) === query.charCodeAt(qStart + i)) i++;
  while (i < vLen && value.charCodeAt(start + i) === query.charCodeAt(qStart + i + 1)) i++;
  return i === vLen;
}

function findOneEditMatch(value: string, query: string): { index: number; length: number } | null {
  const qLen = query.length;
  if (qLen < 3 || value.length < qLen - 1) return null;
  const mid = qLen >> 1;
  const left = query.slice(0, mid);
  const right = query.slice(mid);
  const straddled = query.slice(0, mid - 1) + query[mid]! + query[mid - 1]! + query.slice(mid + 1);
  const straddleIdx = value.indexOf(straddled);
  const leftIdx = value.indexOf(left);
  const rightIdx = value.indexOf(right);
  if (straddleIdx === -1 && leftIdx === -1 && rightIdx === -1) return null;

  let best: { index: number; length: number } | null = straddleIdx >= 0 ? { index: straddleIdx, length: qLen } : null;
  const consider = (index: number, length: number) => {
    if (!best || index < best.index || (index === best.index && length > best.length)) {
      best = { index, length };
    }
  };

  for (let idx = leftIdx; idx !== -1; idx = value.indexOf(left, idx + 1)) {
    if (isOneEditSameLen(value, idx + mid, query, mid, qLen - mid)) consider(idx, qLen);
    else if (qLen >= 4 && isOneDeletionInQuery(value, idx + mid, query, mid, qLen - mid)) consider(idx, qLen - 1);
  }
  for (let idx = rightIdx; idx !== -1; idx = value.indexOf(right, idx + 1)) {
    if (isOneEditSameLen(value, idx - mid, query, 0, mid)) consider(idx - mid, qLen);
    else if (qLen >= 4 && isOneDeletionInQuery(value, idx - (mid - 1), query, 0, mid)) consider(idx - (mid - 1), qLen - 1);
  }

  return best;
}

type ScoreQueryInput = {
  value: string;
  query: string;
  originalValue?: string;
  exactBase: number;
  prefixBase?: number;
  boundaryBase?: number;
  includesBase?: number;
  fuzzyBase?: number;
  boundaryMarkers?: readonly string[];
  ignorePosition?: boolean;
};

function scoreSingleQueryMatch(input: ScoreQueryInput): number | null {
  const { value, query, originalValue } = input;
  const ignorePosition = input.ignorePosition === true;
  const penalty = ignorePosition ? 0 : lengthPenalty(value, query);

  if (!value || !query) {
    return null;
  }

  if (value === query) {
    return input.exactBase;
  }

  if (input.prefixBase !== undefined && value.startsWith(query)) {
    return input.prefixBase + penalty;
  }

  if (input.boundaryBase !== undefined) {
    const boundaryIndex = findBoundaryMatchIndex(
      value,
      query,
      input.boundaryMarkers ?? [" ", "-", "_", "/"],
      originalValue,
    );
    if (boundaryIndex !== null) {
      return input.boundaryBase + (ignorePosition ? 0 : boundaryIndex * 2) + penalty;
    }
  }

  if (input.includesBase !== undefined) {
    const includesIndex = value.indexOf(query);
    if (includesIndex !== -1) {
      return input.includesBase + (ignorePosition ? 0 : includesIndex * 2) + penalty;
    }
  }

  if (input.fuzzyBase !== undefined) {
    const fuzzyScore = scoreSubsequenceMatch(value, query, { ignorePosition, originalValue });
    if (fuzzyScore !== null) {
      return input.fuzzyBase + fuzzyScore;
    }
    const typoMatch = findOneEditMatch(value, query);
    if (typoMatch !== null) {
      return input.fuzzyBase + 250 + (ignorePosition ? 0 : typoMatch.index * 2) + penalty;
    }
  }

  return null;
}

/** value and query must already be trimmed and lowercased. */
export function scoreQueryMatch(input: ScoreQueryInput): number | null {
  const literal = scoreSingleQueryMatch(input);
  if (!input.query.includes(" ")) {
    return literal;
  }
  const tokens = input.query.split(/\s+/).filter(Boolean);
  if (tokens.length <= 1) {
    return literal;
  }
  let sum = 0;
  for (let i = 0; i < tokens.length; i++) {
    const tokenScore = scoreSingleQueryMatch({ ...input, query: tokens[i]! });
    if (tokenScore === null) return literal;
    sum += tokenScore;
  }
  const multiScore = Math.round(sum / tokens.length) + 20;
  return literal !== null ? Math.min(literal, multiScore) : multiScore;
}

function compareRankedSearchResults<T>(
  left: RankedSearchResult<T>,
  right: RankedSearchResult<T>,
): number {
  const scoreDelta = left.score - right.score;
  if (scoreDelta !== 0) return scoreDelta;
  return left.tieBreaker.localeCompare(right.tieBreaker);
}

function findInsertionIndex<T>(
  rankedEntries: RankedSearchResult<T>[],
  candidate: RankedSearchResult<T>,
): number {
  let low = 0;
  let high = rankedEntries.length;

  while (low < high) {
    const middle = low + Math.floor((high - low) / 2);
    const current = rankedEntries[middle];
    if (!current) {
      break;
    }

    if (compareRankedSearchResults(candidate, current) < 0) {
      high = middle;
    } else {
      low = middle + 1;
    }
  }

  return low;
}

export function insertRankedSearchResult<T>(
  rankedEntries: RankedSearchResult<T>[],
  candidate: RankedSearchResult<T>,
  limit: number,
): void {
  if (limit <= 0) {
    return;
  }
  if (rankedEntries.length >= limit && compareRankedSearchResults(candidate, rankedEntries[limit - 1]!) >= 0) {
    return;
  }

  const insertionIndex = findInsertionIndex(rankedEntries, candidate);
  if (rankedEntries.length < limit) {
    rankedEntries.splice(insertionIndex, 0, candidate);
    return;
  }

  if (insertionIndex >= limit) {
    return;
  }

  rankedEntries.splice(insertionIndex, 0, candidate);
  rankedEntries.pop();
}

function findSingleMatchIndices(normalized: string, query: string): number[] {
  if (!query) return [];
  const direct = normalized.indexOf(query);
  if (direct >= 0) return Array.from({ length: query.length }, (_, i) => direct + i);
  const indices: number[] = [];
  let cursor = 0;
  for (let i = 0; i < normalized.length; i++) {
    if (normalized[i] !== query[cursor]) continue;
    indices.push(i);
    if (++cursor === query.length) return indices;
  }
  const typo = findOneEditMatch(normalized, query);
  if (typo) return Array.from({ length: typo.length }, (_, i) => typo.index + i);
  return [];
}

/** Indices use the same greedy subsequence as the scorer. */
export function findMatchIndices(value: string, query: string): number[] {
  if (!query) return [];
  const normalized = value.toLowerCase();
  const direct = normalized.indexOf(query);
  if (direct >= 0) return Array.from({ length: query.length }, (_, i) => direct + i);
  if (query.includes(" ")) {
    const tokens = query.split(/\s+/).filter(Boolean);
    if (tokens.length > 1) {
      const merged = new Set<number>();
      for (let i = 0; i < tokens.length; i++) {
        const tokenIndices = findSingleMatchIndices(normalized, tokens[i]!);
        if (!tokenIndices.length) return [];
        for (let j = 0; j < tokenIndices.length; j++) merged.add(tokenIndices[j]!);
      }
      return [...merged].sort((a, b) => a - b);
    }
  }
  return findSingleMatchIndices(normalized, query);
}
