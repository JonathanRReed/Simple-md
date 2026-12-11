// Defined on first use so modules that import this file still load where there is no DOM.
function tableScrollElement(): CustomElementConstructor {
  return class TableScroll extends HTMLElement {
    private observer?: ResizeObserver;

    connectedCallback(): void {
      const table = this.firstElementChild;
      if (!(table instanceof HTMLTableElement) || this.observer) return;
      this.observer = new ResizeObserver(() => {
        const tall = table.hasAttribute("data-copy-table") && this.scrollHeight > this.clientHeight;
        this.toggleAttribute("data-sticky-header", tall);
        const overflows = tall || this.scrollWidth > this.clientWidth;
        if (table.hasAttribute("data-copy-table")) {
          if (overflows) table.removeAttribute("tabindex");
          else if (table.tabIndex !== 0) table.tabIndex = 0;
        }
        if (overflows === this.hasAttribute("tabindex")) return;
        if (overflows) {
          this.tabIndex = 0;
          this.setAttribute("role", "region");
          this.setAttribute("aria-label", table.caption?.textContent?.trim() || "Scrollable table");
        } else {
          this.removeAttribute("tabindex");
          this.removeAttribute("role");
          this.removeAttribute("aria-label");
        }
      });
      this.observer.observe(this);
      this.observer.observe(table);
    }

    disconnectedCallback(): void {
      this.observer?.disconnect();
      this.observer = undefined;
    }
  };
}

type SortDirection = "none" | "ascending" | "descending";

type ParsedCell =
  | { empty: true }
  | { empty: false; kind: "number" | "percent" | "duration" | "bytes"; value: number; raw: string }
  | { empty: false; kind: "text"; raw: string };

const NUMBER_PATTERN = /^([+-]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+))$/;
const PERCENT_PATTERN = /^([+-]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+))\s*%$/;
const DURATION_PATTERN = /^([+-]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+))\s*(ns|us|µs|μs|ms|s|sec|secs|min|mins|h|hr|hrs|d|day|days)$/i;
const BYTES_PATTERN = /^([+-]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+))\s*(b|byte|bytes|kb|mb|gb|tb|pb|kib|mib|gib|tib|pib)$/i;

const DURATION_TO_MS: Record<string, number> = {
  ns: 1e-6,
  us: 1e-3,
  "µs": 1e-3,
  "μs": 1e-3,
  ms: 1,
  s: 1_000,
  sec: 1_000,
  secs: 1_000,
  min: 60_000,
  mins: 60_000,
  h: 3_600_000,
  hr: 3_600_000,
  hrs: 3_600_000,
  d: 86_400_000,
  day: 86_400_000,
  days: 86_400_000,
};

const UNIT_TO_BYTES: Record<string, number> = {
  b: 1,
  byte: 1,
  bytes: 1,
  kb: 1e3,
  mb: 1e6,
  gb: 1e9,
  tb: 1e12,
  pb: 1e15,
  kib: 1024,
  mib: 1024 ** 2,
  gib: 1024 ** 3,
  tib: 1024 ** 4,
  pib: 1024 ** 5,
};

const textCollator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });

function parseNumericToken(token: string): number {
  return Number(token.replace(/,/g, ""));
}

function parseSortableCell(rawText: string): ParsedCell {
  const trimmed = rawText.trim();
  if (!trimmed) return { empty: true };
  const normalized = trimmed.replace(/^\u2212/, "-");

  const num = NUMBER_PATTERN.exec(normalized);
  if (num) {
    const value = parseNumericToken(num[1]!);
    if (Number.isFinite(value)) return { empty: false, kind: "number", value, raw: trimmed };
  }

  const pct = PERCENT_PATTERN.exec(normalized);
  if (pct) {
    const value = parseNumericToken(pct[1]!);
    if (Number.isFinite(value)) return { empty: false, kind: "percent", value, raw: trimmed };
  }

  const dur = DURATION_PATTERN.exec(normalized);
  if (dur) {
    const value = parseNumericToken(dur[1]!) * DURATION_TO_MS[dur[2]!.toLowerCase()]!;
    if (Number.isFinite(value)) return { empty: false, kind: "duration", value, raw: trimmed };
  }

  const bytes = BYTES_PATTERN.exec(normalized);
  if (bytes) {
    const value = parseNumericToken(bytes[1]!) * UNIT_TO_BYTES[bytes[2]!.toLowerCase()]!;
    if (Number.isFinite(value)) return { empty: false, kind: "bytes", value, raw: trimmed };
  }

  return { empty: false, kind: "text", raw: trimmed };
}

/** View-only comparator: numbers, percentages, durations, byte sizes, and numeric-aware text. Empty cells always sink to the bottom. */
export function compareTableCells(aText: string, bText: string, direction: "ascending" | "descending"): number {
  const a = parseSortableCell(aText);
  const b = parseSortableCell(bText);
  if (a.empty && b.empty) return 0;
  if (a.empty) return 1;
  if (b.empty) return -1;

  const sign = direction === "ascending" ? 1 : -1;
  if (a.kind !== "text" && b.kind !== "text") {
    if (a.kind === b.kind) {
      if (a.value !== b.value) return (a.value - b.value) * sign;
      return 0;
    }
    if (a.kind === "number" && a.value === 0) return -b.value * sign;
    if (b.kind === "number" && b.value === 0) return a.value * sign;
  }

  return textCollator.compare(a.raw, b.raw) * sign;
}

function nextSortDirection(current: string | null): SortDirection {
  if (current === "ascending") return "descending";
  if (current === "descending") return "none";
  return "ascending";
}

function enhanceSortableTable(table: HTMLTableElement): void {
  const thead = table.tHead;
  if (!thead || !thead.rows.length || table.tBodies.length !== 1) return;
  const tbody = table.tBodies[0]!;
  if (tbody.rows.length < 2) return;
  for (const row of tbody.rows) {
    for (const cell of row.cells) {
      if (cell.rowSpan !== 1) return;
    }
  }

  const headerRow = thead.rows[thead.rows.length - 1]!;
  const sortableHeaders: { th: HTMLTableCellElement; colIndex: number }[] = [];
  let colIndex = 0;
  for (const cell of headerRow.cells) {
    const span = Math.max(1, cell.colSpan || 1);
    if (cell.tagName === "TH" && span === 1) {
      sortableHeaders.push({ th: cell, colIndex });
    }
    colIndex += span;
  }
  if (!sortableHeaders.length) return;

  Array.from(tbody.rows).forEach((row, index) => {
    if (!row.hasAttribute("data-row-index")) row.dataset.rowIndex = String(index);
  });

  const applySort = (activeTh: HTMLTableCellElement, column: number) => {
    const next = nextSortDirection(activeTh.getAttribute("aria-sort"));
    for (const { th } of sortableHeaders) {
      th.setAttribute("aria-sort", th === activeTh ? next : "none");
    }
    const rows = Array.from(tbody.rows);
    if (next === "none") {
      rows.sort((a, b) => Number(a.dataset.rowIndex ?? 0) - Number(b.dataset.rowIndex ?? 0));
    } else {
      rows.sort((a, b) => {
        const cmp = compareTableCells(
          a.cells[column]?.textContent ?? "",
          b.cells[column]?.textContent ?? "",
          next,
        );
        if (cmp !== 0) return cmp;
        return Number(a.dataset.rowIndex ?? 0) - Number(b.dataset.rowIndex ?? 0);
      });
    }
    tbody.append(...rows);
  };

  for (const { th, colIndex: column } of sortableHeaders) {
    th.dataset.sortable = "true";
    th.tabIndex = 0;
    th.setAttribute("aria-sort", "none");
    const label = th.textContent?.trim() || "column";
    th.title = `Click to sort by ${label}`;
    th.addEventListener("click", event => {
      const target = event.target instanceof Element ? event.target : null;
      if (target?.closest("a, button, input, select, textarea, label")) return;
      applySort(th, column);
    });
    th.addEventListener("keydown", event => {
      if (event.key !== "Enter" && event.key !== " ") return;
      const target = event.target instanceof Element ? event.target : null;
      if (target && target !== th && target.closest("a, button, input, select, textarea, label")) return;
      event.preventDefault();
      applySort(th, column);
    });
  }
}

/** Add a sizing container. Only an overflowing table becomes a named scroll region. */
export function containRenderedTables(root: HTMLElement, copyable = false): void {
  const tables = root.querySelectorAll<HTMLTableElement>("table");
  if (!tables.length) return;
  if (!customElements.get("smd-table-scroll")) customElements.define("smd-table-scroll", tableScrollElement());
  for (const table of tables) {
    if (table.parentElement?.tagName.toLowerCase() === "smd-table-scroll") continue;
    if (copyable) {
      table.dataset.copyTable = "";
      enhanceSortableTable(table);
    }
    const region = document.createElement("smd-table-scroll");
    const parent = table.parentNode!;
    const next = table.nextSibling;
    region.append(table);
    if (copyable) {
      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "table-copy-btn";
      copyBtn.title = "Copy table as TSV";
      copyBtn.setAttribute("aria-label", "Copy table as TSV");
      copyBtn.textContent = "Copy TSV";
      region.append(copyBtn);
    }
    parent.insertBefore(region, next);
  }
}

/** Place each cell at its table column and leave the rest of its span empty. */
export function renderedTableTSV(table: HTMLTableElement): string {
  let group: Element | null = null;
  let rowEnds: number[] = [];
  return Array.from(table.rows, (row, index) => {
    if (row.parentElement !== group) {
      group = row.parentElement;
      rowEnds = [];
    }
    while (rowEnds.length && (rowEnds.at(-1) ?? 0) <= index) rowEnds.pop();
    const fields: string[] = [];
    let column = 0;
    for (const cell of row.cells) {
      while ((rowEnds[column] ?? 0) > index) fields[column++] = "";
      fields[column] = cell.innerText.replace(/[\t\r\n]+/g, " ");
      const end = cell.rowSpan === 0 ? Infinity : index + cell.rowSpan;
      const last = column + cell.colSpan;
      for (; column < last; column++) {
        fields[column] ??= "";
        if (end > index + 1) rowEnds[column] = Math.max(rowEnds[column] ?? 0, end);
      }
    }
    for (; column < rowEnds.length; column++) if ((rowEnds[column] ?? 0) > index) fields[column] = "";
    return fields.join("\t");
  }).join("\n");
}
