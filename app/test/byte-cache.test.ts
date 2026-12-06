import { expect, test } from "bun:test";
import { CacheBudget, ByteCache } from "../src/shared/byte-cache";

test('cache namespaces share one budget and evict their least recently used values', () => {
  const budget = new CacheBudget(1000);
  const render = new ByteCache<string>(budget);
  const highlight = new ByteCache<string>(budget);
  const mdx = new ByteCache<string>(budget);
  render.set('a', 'render', 100);
  highlight.set('b', 'highlight', 100);
  expect(render.get('a')).toBe('render');
  mdx.set('c', 'mdx', 100);
  expect(highlight.get('b')).toBeUndefined();
  expect(render.get('a')).toBe('render');
  expect(mdx.get('c')).toBe('mdx');
  expect(budget.bytes).toBe(712);
  render.set('large', 'too large', 1001);
  expect(render.get('large')).toBeUndefined();
  render.clear(); mdx.clear();
  expect(budget.bytes).toBe(0);
});

test('thread owners reserve against the same cap and shutdown releases their reservations', () => {
  const parent = new CacheBudget(1000);
  const owner = parent.claimOwner();
  const worker = new CacheBudget(1000, owner.data.buffer, owner.data.owner);
  const mainCache = new ByteCache<string>(parent);
  const workerCache = new ByteCache<string>(worker);
  mainCache.set('main', 'main', 400);
  workerCache.set('worker', 'worker', 400);
  expect(workerCache.get('worker')).toBeUndefined();
  mainCache.clear();
  workerCache.set('worker', 'worker', 400);
  expect(parent.bytes).toBe(656);
  owner.release(); owner.release();
  expect(parent.bytes).toBe(0);
});

test('a reservation that can never fit fails without evicting the owner that asked', () => {
  const parent = new CacheBudget(2000);
  const owner = parent.claimOwner();
  const worker = new CacheBudget(2000, owner.data.buffer, owner.data.owner);
  const mainCache = new ByteCache<string>(parent);
  const workerCache = new ByteCache<string>(worker);
  mainCache.set('main', 'main', 1000);
  workerCache.set('kept', 'kept', 200);
  // The parent holds 1256 of 2000, so 856 more can never fit by evicting worker entries.
  workerCache.set('large', 'large', 600);
  expect(workerCache.get('large')).toBeUndefined();
  expect(workerCache.get('kept')).toBe('kept');
  expect(mainCache.get('main')).toBe('main');
  expect(parent.bytes).toBe(1712);
  // A value that fits once this owner's own entry is evicted still evicts it.
  workerCache.set('fits', 'fits', 400);
  expect(workerCache.get('fits')).toBe('fits');
  expect(workerCache.get('kept')).toBeUndefined();
  owner.release();
});

test('retained bytes are counted beside the evictable total and released with their owner', () => {
  const parent = new CacheBudget(1000);
  const owner = parent.claimOwner();
  const worker = new CacheBudget(1000, owner.data.buffer, owner.data.owner);
  worker.retain(5000);
  expect(parent.retainedBytes).toBe(5000);
  expect(parent.bytes).toBe(0);
  const cache = new ByteCache<string>(parent);
  cache.set('a', 'a', 100);
  expect(cache.get('a')).toBe('a');
  worker.retain(-2000);
  expect(worker.retainedBytes).toBe(3000);
  owner.release();
  expect(parent.retainedBytes).toBe(0);
});

test('eviction follows use order through repeated hits, replacements and releases', () => {
  const budget = new CacheBudget(500);
  const evicted: string[] = [];
  const tokens = new Map(['a', 'b', 'c', 'd', 'e'].map(name => [name, {}]));
  const reserve = (name: string) => budget.reserve(tokens.get(name) ?? tokens.set(name, {}).get(name)!, 100, () => evicted.push(name));
  for (const name of tokens.keys()) expect(reserve(name)).toBe(true);
  // Oldest to newest: a b c d e. Hits and a replaced reservation reorder it to d a c b.
  for (const name of ['a', 'c', 'e', 'a', 'c']) budget.touch(tokens.get(name)!);
  expect(reserve('b')).toBe(true);
  budget.release(tokens.get('e')!);
  budget.touch(tokens.get('e')!);
  expect(evicted).toEqual([]);
  expect(budget.bytes).toBe(400);
  for (const name of ['f', 'g', 'h', 'i', 'j']) expect(reserve(name)).toBe(true);
  expect(evicted).toEqual(['d', 'a', 'c', 'b']);
  // A touch of the newest entry and of an evicted token changes nothing.
  budget.touch(tokens.get('j')!);
  budget.touch(tokens.get('a')!);
  expect(reserve('k')).toBe(true);
  expect(evicted).toEqual(['d', 'a', 'c', 'b', 'f']);
  expect(budget.bytes).toBe(500);
});
