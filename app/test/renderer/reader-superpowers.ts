import { containRenderedTables, compareTableCells, renderedTableTSV } from "../../src/renderer/table-scroll";
import { showReadSvg } from "../../src/renderer/read-image-view";
import { destroyDiagrams, renderDiagrams } from "../../src/renderer/diagrams";
import { openRemovalPopover, paintReadWords, removalMark } from "../../src/renderer/read-change-marks";

function assert(value: unknown, message: string): asserts value {
  if (!value) throw new Error(message);
}

const pause = (ms = 20) => new Promise(resolve => setTimeout(resolve, ms));

export async function runBatch() {
  // 1. Smart Table Column Sorting + Copy TSV button
  let tableSort = false;
  {
    const host = document.createElement("div");
    host.innerHTML = `
      <table id="metrics">
        <thead>
          <tr>
            <th>Name <a href="#info" class="hdr-link">?</a></th>
            <th>Score</th>
            <th>Rate</th>
            <th>Latency</th>
            <th>Size</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>item 10</td><td>1,234</td><td>82.4%</td><td>1.2s</td><td>15.0 MB</td></tr>
          <tr><td>Alpha</td><td>-42.5</td><td>5%</td><td>3.47 ms</td><td>476 KB</td></tr>
          <tr><td>beta</td><td></td><td>100%</td><td>500 µs</td><td>2.5 GB</td></tr>
          <tr><td>item 2</td><td>10</td><td>-12%</td><td>2 min</td><td>512 B</td></tr>
        </tbody>
      </table>
      <table id="single-row">
        <thead><tr><th>Only</th></tr></thead>
        <tbody><tr><td>One</td></tr></tbody>
      </table>
    `;
    document.body.append(host);
    containRenderedTables(host, true);

    const metrics = host.querySelector<HTMLTableElement>("#metrics")!;
    const single = host.querySelector<HTMLTableElement>("#single-row")!;
    const scroll = metrics.parentElement!;
    assert(scroll.tagName.toLowerCase() === "smd-table-scroll", "Table not wrapped in smd-table-scroll");
    assert(scroll.firstElementChild === metrics, "Table should remain firstElementChild");
    const copyBtn = scroll.querySelector<HTMLButtonElement>("button.table-copy-btn");
    assert(copyBtn?.textContent === "Copy TSV" && copyBtn.getAttribute("aria-label") === "Copy table as TSV", "Copy TSV button missing");

    assert(!single.querySelector("th[data-sortable]"), "Single-row table should not be sortable");

    const headers = [...metrics.querySelectorAll<HTMLTableCellElement>("thead th")];
    assert(headers.length === 5 && headers.every(th => th.dataset.sortable === "true" && th.tabIndex === 0 && th.getAttribute("aria-sort") === "none"), "Headers not marked sortable");
    assert(headers[1]!.title === "Click to sort by Score", `Unexpected title: ${headers[1]!.title}`);

    const colValues = (col: number) => [...metrics.tBodies[0]!.rows].map(row => row.cells[col]!.textContent!.trim());
    const originalNames = colValues(0);

    // Click link inside header should NOT sort
    headers[0]!.querySelector<HTMLAnchorElement>(".hdr-link")!.click();
    assert(headers[0]!.getAttribute("aria-sort") === "none" && colValues(0).join(",") === originalNames.join(","), "Link click inside th should not sort");

    // Numbers + empty sinks to bottom in both asc & desc + 3rd click restores original order
    headers[1]!.click();
    assert(headers[1]!.getAttribute("aria-sort") === "ascending", "Score asc aria-sort");
    assert(colValues(1).join("|") === "-42.5|10|1,234|", `Score asc wrong: ${colValues(1).join("|")}`);

    headers[1]!.click();
    assert(headers[1]!.getAttribute("aria-sort") === "descending", "Score desc aria-sort");
    assert(colValues(1).join("|") === "1,234|10|-42.5|", `Score desc wrong: ${colValues(1).join("|")}`);

    headers[1]!.click();
    assert(headers[1]!.getAttribute("aria-sort") === "none", "Score reset aria-sort");
    assert(colValues(0).join(",") === originalNames.join(","), "3rd click did not restore original row order");

    // Percentages via keyboard Enter
    headers[2]!.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true }));
    assert(headers[2]!.getAttribute("aria-sort") === "ascending", "Rate keyboard sort failed");
    assert(colValues(2).join("|") === "-12%|5%|82.4%|100%", `Rate asc wrong: ${colValues(2).join("|")}`);

    // Durations (ms, s, µs, min) resets sibling aria-sort
    headers[3]!.click();
    assert(headers[2]!.getAttribute("aria-sort") === "none" && headers[3]!.getAttribute("aria-sort") === "ascending", "Sibling aria-sort not reset");
    assert(colValues(3).join("|") === "500 µs|3.47 ms|1.2s|2 min", `Latency asc wrong: ${colValues(3).join("|")}`);

    // Byte sizes (B, KB, MB, GB)
    headers[4]!.click();
    assert(colValues(4).join("|") === "512 B|476 KB|15.0 MB|2.5 GB", `Size asc wrong: ${colValues(4).join("|")}`);

    // Text natural numeric-aware case-insensitive sort via Space
    headers[0]!.dispatchEvent(new KeyboardEvent("keydown", { key: " ", bubbles: true, cancelable: true }));
    assert(colValues(0).join("|") === "Alpha|beta|item 2|item 10", `Text asc wrong: ${colValues(0).join("|")}`);

    // TSV reflects current view order
    assert(renderedTableTSV(metrics).split("\n")[1]!.startsWith("Alpha\t"), "TSV did not reflect sorted rows");
    assert(compareTableCells("476 KB", "15.0 MB", "ascending") < 0, "Direct byte comparator failed");

    host.remove();
    tableSort = true;
  }

  // 2. Interactive SVG Lightbox (showReadSvg) + Diagram Actions
  let svgLightbox = false;
  let diagramActions = false;
  {
    const wrapper = document.createElement("div");
    wrapper.className = "diagram";
    wrapper.style.setProperty("--pele-accent", "rgb(10, 20, 30)");
    wrapper.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200" aria-label="Flowchart"><defs><marker id="arrow"><path d="M0 0 L10 5 L0 10 z"/></marker></defs><path d="M10 10 H390" marker-end="url(#arrow)"/></svg>`;
    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.textContent = "Open";
    document.body.append(wrapper, trigger);
    trigger.focus();

    let copiedMarkup = "";
    const svgEl = wrapper.querySelector<SVGSVGElement>("svg")!;
    const close = showReadSvg(svgEl, trigger, markup => { copiedMarkup = markup; });
    const dialog = document.querySelector<HTMLDialogElement>("dialog.read-image-view")!;
    assert(dialog?.open, "SVG lightbox did not open");
    const clonedSvg = dialog.querySelector<SVGSVGElement>("svg.read-image-media")!;
    assert(clonedSvg && clonedSvg.getAttribute("viewBox") === "0 0 400 200", "Cloned SVG missing viewBox");
    assert(dialog.querySelector(".read-image-dims")?.textContent === "400 × 200", "SVG dimensions wrong");
    assert(dialog.querySelector(".read-image-caption")?.textContent === "Flowchart", "SVG caption wrong");
    const allIds = [...document.querySelectorAll("[id]")].map(el => el.id);
    assert(allIds.length === new Set(allIds).size, "SVG lightbox created duplicate IDs");

    // Copy SVG button
    dialog.querySelector<HTMLButtonElement>(".read-svg-copy")!.click();
    assert(copiedMarkup.includes('xmlns="http://www.w3.org/2000/svg"') && copiedMarkup.includes("viewBox"), "Copy SVG markup missing");

    // Click toggles Fit <-> 100%, +, -, 0 keyboard zoom
    clonedSvg.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    assert(dialog.classList.contains("actual-size") && dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "100%", "SVG click did not toggle 100%");
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "+", bubbles: true, cancelable: true }));
    assert(dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "125%", "SVG zoom in failed");
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "-", bubbles: true, cancelable: true }));
    assert(dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "100%", "SVG zoom out failed");
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "0", bubbles: true, cancelable: true }));
    assert(!dialog.classList.contains("actual-size") && dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "Fit", "SVG zoom reset failed");

    // Escape closes and restores focus
    dialog.dispatchEvent(new Event("cancel", { cancelable: true }));
    assert(!dialog.isConnected && document.activeElement === trigger, "SVG lightbox Escape close / focus restore failed");
    close();
    wrapper.remove();
    trigger.remove();
    svgLightbox = true;

    // Rendered Mermaid diagram gets .diagram-actions (and skips in print mode)
    const writes: string[] = [];
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: async (text: string) => { writes.push(text); } },
    });
    const diagramRoot = document.createElement("div");
    const pre = document.createElement("pre");
    pre.className = "mermaid";
    pre.textContent = "graph LR\n  A[Start]-->B[End]";
    diagramRoot.append(pre);
    document.body.append(diagramRoot);
    await renderDiagrams(diagramRoot, { eager: true });
    const expandBtn = diagramRoot.querySelector<HTMLButtonElement>(".diagram-actions .diagram-expand");
    const copySvgBtn = diagramRoot.querySelector<HTMLButtonElement>(".diagram-actions .diagram-copy");
    assert(!!expandBtn && !!copySvgBtn, "Diagram actions buttons missing");
    expandBtn.click();
    const expandedDialog = document.querySelector<HTMLDialogElement>("dialog.read-image-view");
    assert(!!expandedDialog?.open && !!expandedDialog.querySelector("svg"), "Expand button did not open SVG lightbox");
    expandedDialog!.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    assert(!expandedDialog!.isConnected, "Backdrop click did not close expanded diagram");
    copySvgBtn.click();
    await pause();
    assert(writes.length === 1 && writes[0]!.includes("<svg"), "Diagram Copy SVG button did not copy SVG");
    destroyDiagrams(diagramRoot);

    // Print mode omits .diagram-actions
    document.body.classList.add("print");
    const printRoot = document.createElement("div");
    const printPre = document.createElement("pre");
    printPre.className = "mermaid";
    printPre.textContent = "graph LR\n  A[Start]-->B[End]";
    printRoot.append(printPre);
    document.body.append(printRoot);
    await renderDiagrams(printRoot, { eager: true });
    assert(!!printRoot.querySelector(".diagram svg") && !printRoot.querySelector(".diagram-actions"), "Print mode should omit .diagram-actions");
    destroyDiagrams(printRoot);
    document.body.classList.remove("print");
    diagramRoot.remove();
    printRoot.remove();
    diagramActions = true;
  }

  // 3. Interactive Deletion Marks (inline <del> + openRemovalPopover)
  let deletionMarks = false;
  {
    const longDeleted = "word ".repeat(80).trim();
    const mark = removalMark(longDeleted, { block: true });
    assert(mark.classList.contains("change-removal") && mark.classList.contains("change-removal-block"), "removalMark classes wrong");
    const btn = mark.querySelector<HTMLButtonElement>("button[data-deleted]")!;
    const del = mark.querySelector<HTMLElement>("del.change-inline-del")!;
    assert(btn.dataset.deleted === longDeleted && btn.getAttribute("aria-label") === `Deleted: ${longDeleted}`, "Button metadata wrong");
    assert(del.getAttribute("aria-hidden") === "true" && del.textContent!.length <= 240 && del.textContent!.endsWith("…"), "Inline del excerpt wrong");

    // Backward-compatible boolean signature still works
    const prevMark = removalMark("old text", true);
    assert(prevMark.querySelector("button")?.getAttribute("aria-label") === "Previous text: old text", "Boolean previous arg broken");

    // paintReadWords still paints word marks + removal mark with inline <del>
    const p = document.createElement("p");
    p.textContent = "Keep the weekly build.";
    document.body.append(p, mark);
    const precise = paintReadWords(p, "Keep the weekly build.", [{ from: 9, to: 15, removed: "nightly" }]);
    assert(precise && p.querySelector(".change-word")?.textContent === "weekly", "paintReadWords word mark broken");
    assert(p.querySelector(".change-removal del.change-inline-del")?.textContent === "nightly", "paintReadWords inline del missing");

    // Popover with Copy + Restore
    const copied: string[] = [];
    const restored: string[] = [];
    const close1 = openRemovalPopover(btn, {
      copy: async text => { copied.push(text); return true; },
      restore: text => restored.push(text),
    });
    const pop1 = document.querySelector<HTMLElement>(".change-popover")!;
    assert(pop1 && pop1.getAttribute("role") === "dialog", "Popover not opened");
    assert(pop1.querySelector(".change-popover-text")?.textContent === longDeleted, "Popover text wrong");
    pop1.querySelector<HTMLButtonElement>(".change-popover-copy")!.click();
    await Promise.resolve();
    assert(pop1.querySelector(".change-popover-copy")?.textContent === "Copied", "Missing copy confirmation");
    assert(copied[0] === longDeleted, "Popover Copy failed");
    pop1.querySelector<HTMLButtonElement>(".change-popover-restore")!.click();
    assert(restored[0] === longDeleted && !pop1.isConnected, "Popover Restore failed");
    close1();

    // Popover without Restore omits Restore button and closes on Escape
    openRemovalPopover(btn, { copy: async () => false });
    const pop2 = document.querySelector<HTMLElement>(".change-popover")!;
    const failedCopy = pop2.querySelector<HTMLButtonElement>(".change-popover-copy")!;
    failedCopy.click();
    await Promise.resolve();
    assert(failedCopy.textContent === "Copy", "Failed copy showed a confirmation");
    assert(!pop2.querySelector(".change-popover-restore"), "Read-only popover should omit Restore");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    assert(!pop2.isConnected && document.activeElement === btn, "Escape did not close popover & restore focus");

    // Outside click dismisses popover
    openRemovalPopover(btn, { copy: async text => { copied.push(text); return true; } });
    const pop3 = document.querySelector<HTMLElement>(".change-popover")!;
    assert(pop3.isConnected, "Third popover did not open");
    document.body.click();
    assert(!pop3.isConnected, "Outside click did not close popover");

    p.remove();
    mark.remove();
    deletionMarks = true;
  }

  return { tableSort, svgLightbox, diagramActions, deletionMarks };
}

Object.assign(globalThis, { CorpusBrowser: { runBatch } });
