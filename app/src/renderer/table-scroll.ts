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

/** Add a sizing container. Only an overflowing table becomes a named scroll region. */
export function containRenderedTables(root: HTMLElement, copyable = false): void {
  const tables = root.querySelectorAll<HTMLTableElement>("table");
  if (!tables.length) return;
  if (!customElements.get("smd-table-scroll")) customElements.define("smd-table-scroll", tableScrollElement());
  for (const table of tables) {
    if (copyable) table.dataset.copyTable = "";
    const region = document.createElement("smd-table-scroll");
    const parent = table.parentNode!;
    const next = table.nextSibling;
    region.append(table);
    parent.insertBefore(region, next);
  }
}

/** Use real row and cell boundaries. Flatten line breaks and tabs within each cell. */
export function renderedTableTSV(table: HTMLTableElement): string {
  return Array.from(table.rows, row => Array.from(row.cells, cell => cell.innerText.replace(/[\t\r\n]+/g, " ")).join("\t")).join("\n");
}
