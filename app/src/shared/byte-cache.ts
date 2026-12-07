// Ledger slots: 0 is the evictable total, 1 to 15 are evictable bytes per owner,
// 16 is the retained total, and 17 to 31 are retained bytes per owner.
const RETAINED = 16;

interface Link { older: Link; newer: Link }
interface Entry extends Link { token: object; bytes: number; evict: () => void }

/** Retained cache bytes, shared by all cache namespaces and optionally worker threads. */
export class CacheBudget {
  private readonly ledger: Int32Array<SharedArrayBuffer> | undefined;
  private localBytes = 0;
  private localRetained = 0;
  private readonly owners = new Set<number>();
  private readonly entries = new Map<object, Entry>();
  // Recency is a linked list, oldest first. Moving an entry relinks it and leaves the map alone:
  // deleting and re-adding a map key on every cache hit was a quarter of a warm large render.
  private readonly recency: Link = { older: undefined!, newer: undefined! };

  constructor(readonly maxBytes = 16 * 1024 * 1024, buffer?: SharedArrayBuffer, private readonly owner = 1) {
    this.recency.older = this.recency.newer = this.recency;
    this.ledger = typeof SharedArrayBuffer === "function" ? new Int32Array(buffer ?? new SharedArrayBuffer(128)) : undefined;
  }

  get buffer(): SharedArrayBuffer {
    if (!this.ledger) throw new Error("Shared cache memory is unavailable");
    return this.ledger.buffer;
  }
  get bytes(): number { return this.ledger ? Atomics.load(this.ledger, 0) : this.localBytes; }
  /** Bytes pinned by open documents. They are counted here, outside the evictable cap. */
  get retainedBytes(): number { return this.ledger ? Atomics.load(this.ledger, RETAINED) : this.localRetained; }

  /** Adds or, with a negative value, removes bytes that eviction cannot reclaim. */
  retain(bytes: number): void {
    if (this.ledger) {
      Atomics.add(this.ledger, RETAINED + this.owner, bytes);
      Atomics.add(this.ledger, RETAINED, bytes);
    } else this.localRetained += bytes;
  }

  claimOwner(): { data: { buffer: SharedArrayBuffer; owner: number }; release: () => void } {
    const ledger = this.ledger;
    if (!ledger) throw new Error("Shared cache memory is unavailable");
    let owner = 2;
    while (this.owners.has(owner) && owner < RETAINED) owner++;
    if (owner >= RETAINED) throw new Error("Too many cache owners");
    this.owners.add(owner);
    let released = false;
    return { data: { buffer: this.buffer, owner }, release: () => {
      if (released) return;
      released = true;
      const bytes = Atomics.exchange(ledger, owner, 0);
      Atomics.sub(ledger, 0, bytes);
      Atomics.sub(ledger, RETAINED, Atomics.exchange(ledger, RETAINED + owner, 0));
      this.owners.delete(owner);
    } };
  }

  private unlink(entry: Entry): void {
    entry.older.newer = entry.newer;
    entry.newer.older = entry.older;
  }

  private newest(entry: Entry): void {
    entry.older = this.recency.older;
    entry.newer = this.recency;
    this.recency.older.newer = entry;
    this.recency.older = entry;
  }

  touch(token: object): void {
    const entry = this.entries.get(token);
    if (entry && entry.newer !== this.recency) { this.unlink(entry); this.newest(entry); }
  }

  release(token: object): void {
    const entry = this.entries.get(token);
    if (!entry) return;
    this.entries.delete(token);
    this.unlink(entry);
    if (this.ledger) {
      Atomics.sub(this.ledger, this.owner, entry.bytes);
      Atomics.sub(this.ledger, 0, entry.bytes);
    } else this.localBytes -= entry.bytes;
  }

  reserve(token: object, bytes: number, evict: () => void): boolean {
    this.release(token);
    if (!Number.isSafeInteger(bytes) || bytes < 0 || bytes > this.maxBytes) return false;
    for (;;) {
      const used = this.bytes;
      // Only this owner's entries can be evicted here. When the other owners hold too much
      // for the value to ever fit, fail before evicting everything this owner has.
      const own = this.ledger ? Atomics.load(this.ledger, this.owner) : used;
      if (used - own + bytes > this.maxBytes) return false;
      if (used + bytes <= this.maxBytes) {
        if (this.ledger) {
          if (Atomics.compareExchange(this.ledger, 0, used, used + bytes) !== used) continue;
          Atomics.add(this.ledger, this.owner, bytes);
        } else this.localBytes += bytes;
        const entry: Entry = { token, bytes, evict, older: this.recency, newer: this.recency };
        this.entries.set(token, entry);
        this.newest(entry);
        return true;
      }
      const oldest = this.recency.newer;
      if (oldest === this.recency) return false;
      this.release((oldest as Entry).token);
      (oldest as Entry).evict();
    }
  }
}

export class ByteCache<T> {
  private readonly entries = new Map<string, { value: T; token: object }>();
  constructor(private readonly budget: CacheBudget) {}
  get size(): number { return this.entries.size; }
  get(key: string): T | undefined {
    const entry = this.entries.get(key);
    if (entry) this.budget.touch(entry.token);
    return entry?.value;
  }
  set(key: string, value: T, bytes: number): void {
    this.delete(key);
    bytes += 256;
    const token = {};
    if (this.budget.reserve(token, bytes, () => this.entries.delete(key))) this.entries.set(key, { value, token });
  }
  delete(key: string): void {
    const entry = this.entries.get(key);
    if (entry) this.budget.release(entry.token);
    this.entries.delete(key);
  }
  clear(): void { for (const key of this.entries.keys()) this.delete(key); }
}
