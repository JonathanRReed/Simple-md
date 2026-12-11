import { anchorMatches, differingLines } from "../shared/anchor-matches.js";
import { toast, type BannerAction } from "./ui.js";

export interface ConflictChoice extends BannerAction {
  variant?: "primary" | "merge" | "danger";
}

interface HunkRef {
  local?: HTMLElement;
  disk?: HTMLElement;
  localAnchor?: HTMLElement;
  diskAnchor?: HTMLElement;
  atStart: boolean;
  atEnd: boolean;
}

interface ScrollAnchor {
  local: number;
  disk: number;
}

interface DiffHunk {
  beforeStart: number;
  beforeEnd: number;
  afterStart: number;
  afterEnd: number;
}

const tokenPattern = /\s+|\w+|[^\s\w]+/g;
const tokenize = (text: string): string[] => text.match(tokenPattern) ?? [];

function collectHunks(before: readonly string[], after: readonly string[]): DiffHunk[] {
  const hunks: DiffHunk[] = [];
  let a = 0;
  let b = 0;
  for (const anchor of [...anchorMatches(before, after), { old: before.length, current: after.length }]) {
    let endA = anchor.old;
    let endB = anchor.current;
    while (a < endA && b < endB && before[a] === after[b]) { a++; b++; }
    while (a < endA && b < endB && before[endA - 1] === after[endB - 1]) { endA--; endB--; }
    if (a < endA || b < endB) hunks.push({ beforeStart: a, beforeEnd: endA, afterStart: b, afterEnd: endB });
    a = anchor.old + 1;
    b = anchor.current + 1;
  }
  return hunks;
}

function appendWordDiff(container: HTMLElement, tokens: readonly string[], changed: ReadonlySet<number>): void {
  for (let start = 0, end = 0; start < tokens.length; start = end) {
    const differs = changed.has(start);
    while (end < tokens.length && changed.has(end) === differs) end++;
    const chunk = tokens.slice(start, end).join("");
    if (!differs) { container.append(chunk); continue; }
    const span = document.createElement("span");
    span.className = "diff-word";
    span.textContent = chunk;
    container.append(span);
  }
}

/** Exact text runs on each side, preserving every byte of textContent while marking line and inline word differences. */
function fillColumns(
  localPre: HTMLPreElement,
  diskPre: HTMLPreElement,
  localLines: readonly string[],
  diskLines: readonly string[],
  hunks: readonly DiffHunk[],
): HunkRef[] {
  const refs: HunkRef[] = [];
  const makeAnchor = () => {
    const anchor = document.createElement("span");
    anchor.className = "diff-anchor";
    anchor.setAttribute("aria-hidden", "true");
    return anchor;
  };
  let a = 0;
  let b = 0;
  for (const [index, hunk] of hunks.entries()) {
    if (a < hunk.beforeStart) localPre.append(localLines.slice(a, hunk.beforeStart).join(""));
    if (b < hunk.afterStart) diskPre.append(diskLines.slice(b, hunk.afterStart).join(""));
    const localText = localLines.slice(hunk.beforeStart, hunk.beforeEnd).join("");
    const diskText = diskLines.slice(hunk.afterStart, hunk.afterEnd).join("");
    const pair: HunkRef = {
      atStart: hunk.beforeStart === 0 && hunk.afterStart === 0,
      atEnd: hunk.beforeEnd === localLines.length && hunk.afterEnd === diskLines.length,
    };
    if (localText && diskText) {
      const leftTokens = tokenize(localText);
      const rightTokens = tokenize(diskText);
      const tokenDiff = differingLines(leftTokens, rightTokens);
      const localMark = document.createElement("span");
      localMark.className = "differs differs-local";
      localMark.dataset.hunk = String(index);
      appendWordDiff(localMark, leftTokens, tokenDiff.before);
      localPre.append(localMark);
      pair.local = localMark;

      const diskMark = document.createElement("span");
      diskMark.className = "differs differs-disk";
      diskMark.dataset.hunk = String(index);
      appendWordDiff(diskMark, rightTokens, tokenDiff.after);
      diskPre.append(diskMark);
      pair.disk = diskMark;
    } else if (localText) {
      const localMark = document.createElement("span");
      localMark.className = "differs differs-local";
      localMark.dataset.hunk = String(index);
      localMark.textContent = localText;
      localPre.append(localMark);
      pair.local = localMark;

      const diskAnchor = makeAnchor();
      diskPre.append(diskAnchor);
      pair.diskAnchor = diskAnchor;
    } else if (diskText) {
      const localAnchor = makeAnchor();
      localPre.append(localAnchor);
      pair.localAnchor = localAnchor;

      const diskMark = document.createElement("span");
      diskMark.className = "differs differs-disk";
      diskMark.dataset.hunk = String(index);
      diskMark.textContent = diskText;
      diskPre.append(diskMark);
      pair.disk = diskMark;
    }
    refs.push(pair);
    a = hunk.beforeEnd;
    b = hunk.afterEnd;
  }
  if (a < localLines.length) localPre.append(localLines.slice(a).join(""));
  if (b < diskLines.length) diskPre.append(diskLines.slice(b).join(""));
  return refs;
}

function measureContentOffset(pre: HTMLPreElement, el: HTMLElement): { top: number; bottom: number } {
  const paddingTop = parseFloat(getComputedStyle(pre).paddingTop) || 0;
  const origin = pre.getBoundingClientRect().top + paddingTop - pre.scrollTop;
  const rect = el.getBoundingClientRect();
  return { top: Math.max(0, rect.top - origin), bottom: Math.max(0, rect.bottom - origin) };
}

function buildScrollAnchors(
  localPre: HTMLPreElement,
  diskPre: HTMLPreElement,
  refs: readonly HunkRef[],
): ScrollAnchor[] {
  const maxLocal = Math.max(0, localPre.scrollHeight - localPre.clientHeight);
  const maxDisk = Math.max(0, diskPre.scrollHeight - diskPre.clientHeight);
  const points: ScrollAnchor[] = [{ local: 0, disk: 0 }];
  const pushPoint = (local: number, disk: number): boolean => {
    const prev = points[points.length - 1]!;
    const rawLocal = Math.max(prev.local, local);
    const rawDisk = Math.max(prev.disk, disk);
    if (rawLocal <= maxLocal && rawDisk <= maxDisk) {
      if (rawLocal !== prev.local || rawDisk !== prev.disk) points.push({ local: rawLocal, disk: rawDisk });
      return true;
    }
    const tLocal = rawLocal > maxLocal && rawLocal > prev.local ? (maxLocal - prev.local) / (rawLocal - prev.local) : 1;
    const tDisk = rawDisk > maxDisk && rawDisk > prev.disk ? (maxDisk - prev.disk) / (rawDisk - prev.disk) : 1;
    const t = Math.max(0, Math.min(1, Math.min(tLocal, tDisk)));
    const clippedLocal = Math.min(maxLocal, prev.local + t * (rawLocal - prev.local));
    const clippedDisk = Math.min(maxDisk, prev.disk + t * (rawDisk - prev.disk));
    if (clippedLocal !== prev.local || clippedDisk !== prev.disk) {
      points.push({ local: clippedLocal, disk: clippedDisk });
    }
    return false;
  };
  for (const ref of refs) {
    const localEl = ref.local ?? ref.localAnchor;
    const diskEl = ref.disk ?? ref.diskAnchor;
    if (!localEl || !diskEl) continue;
    const localBox = measureContentOffset(localPre, localEl);
    const diskBox = measureContentOffset(diskPre, diskEl);
    if (!ref.atStart && !pushPoint(localBox.top, diskBox.top)) break;
    if (!ref.atEnd && !pushPoint(ref.local ? localBox.bottom : localBox.top, ref.disk ? diskBox.bottom : diskBox.top)) break;
  }
  const last = points[points.length - 1]!;
  if (last.local !== maxLocal || last.disk !== maxDisk) points.push({ local: maxLocal, disk: maxDisk });
  return points;
}

function interpolateScroll(
  anchors: readonly ScrollAnchor[],
  from: "local" | "disk",
  value: number,
): number {
  const to: "local" | "disk" = from === "local" ? "disk" : "local";
  if (!anchors.length) return 0;
  if (value <= anchors[0]![from]) return anchors[0]![to];
  for (let i = 1; i < anchors.length; i++) {
    const prev = anchors[i - 1]!;
    const next = anchors[i]!;
    if (value <= next[from]) {
      const span = next[from] - prev[from];
      if (span <= 0) return next[to];
      const ratio = (value - prev[from]) / span;
      return prev[to] + ratio * (next[to] - prev[to]);
    }
  }
  return anchors[anchors.length - 1]![to];
}

/** Plain text keeps incoming HTML and MDX inert, including in the comparison. */
export function showConflictComparison(local: string, incoming: string, actions: ConflictChoice[] = []): () => void {
  const restore = document.activeElement;
  const dialog = document.createElement("dialog");
  dialog.className = "conflict-comparison";
  dialog.setAttribute("aria-label", "Incoming changes");
  const header = document.createElement("header");
  const titleGroup = document.createElement("div");
  titleGroup.className = "conflict-title-group";
  const title = document.createElement("h2");
  title.textContent = "Incoming changes";
  const summary = document.createElement("span");
  summary.className = "conflict-summary";
  summary.setAttribute("role", "status");
  titleGroup.append(title, summary);

  const headerActions = document.createElement("div");
  headerActions.className = "conflict-header-actions";
  const prevDiff = document.createElement("button");
  prevDiff.type = "button";
  prevDiff.textContent = "↑";
  prevDiff.setAttribute("aria-label", "Previous difference");
  prevDiff.title = "Previous difference";
  const nextDiff = document.createElement("button");
  nextDiff.type = "button";
  nextDiff.textContent = "↓";
  nextDiff.setAttribute("aria-label", "Next difference");
  nextDiff.title = "Next difference";
  const closeButton = document.createElement("button");
  closeButton.type = "button";
  closeButton.textContent = "Close";
  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    dialog.close();
    dialog.remove();
    if (restore instanceof HTMLElement && restore.isConnected) restore.focus({ preventScroll: true });
  };
  closeButton.addEventListener("click", close);
  dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) close();
  });
  headerActions.append(prevDiff, nextDiff, closeButton);
  header.append(titleGroup, headerActions);

  const columns = document.createElement("div");
  columns.className = "conflict-columns";
  const split = (text: string) => text.split(/(?<=\n)|(?<=\r)(?!\n)/);
  const sides = [split(local), split(incoming)] as const;
  const content = (line: string) => line.replace(/^\uFEFF|\r\n$|[\r\n]$/g, "");
  const hunks = collectHunks(sides[0].map(content), sides[1].map(content));

  const makeColumn = (label: string) => {
    const section = document.createElement("section");
    const heading = document.createElement("h3");
    heading.textContent = label;
    const pre = document.createElement("pre");
    pre.tabIndex = 0;
    pre.setAttribute("aria-label", label);
    section.append(heading, pre);
    columns.append(section);
    return pre;
  };
  const localPre = makeColumn("Your version");
  const diskPre = makeColumn("On disk");
  const panes = [localPre, diskPre];
  const hunkRefs = fillColumns(localPre, diskPre, sides[0], sides[1], hunks);

  // Synchronize positions through hunk-aligned anchor interpolation without feeding programmatic scroll back.
  let driver: HTMLPreElement | undefined;
  const syncOther = (source: HTMLPreElement) => {
    const anchors = buildScrollAnchors(localPre, diskPre, hunkRefs);
    if (source === localPre) diskPre.scrollTop = interpolateScroll(anchors, "local", localPre.scrollTop);
    else localPre.scrollTop = interpolateScroll(anchors, "disk", diskPre.scrollTop);
  };
  for (const pre of panes) {
    for (const event of ["wheel", "pointerdown", "keydown", "touchstart"]) pre.addEventListener(event, () => { driver = pre; }, { passive: true });
    pre.addEventListener("scroll", () => {
      if (driver !== pre) return;
      syncOther(pre);
    }, { passive: true });
  }

  let activeHunk = 0;
  function updateSummary(): void {
    const count = hunkRefs.length;
    prevDiff.disabled = nextDiff.disabled = count <= 1;
    prevDiff.hidden = nextDiff.hidden = count === 0;
    if (!count) summary.textContent = "";
    else if (count === 1) summary.textContent = "1 difference";
    else summary.textContent = `${activeHunk + 1} of ${count} differences`;
  }
  function focusHunk(index: number, scroll: boolean): void {
    if (!hunkRefs.length) return;
    for (const ref of hunkRefs) {
      delete ref.local?.dataset.activeDiff;
      delete ref.disk?.dataset.activeDiff;
    }
    activeHunk = (index + hunkRefs.length) % hunkRefs.length;
    const current = hunkRefs[activeHunk]!;
    if (current.local) current.local.dataset.activeDiff = "true";
    if (current.disk) current.disk.dataset.activeDiff = "true";
    updateSummary();
    if (!scroll) return;
    driver = undefined;
    const scrollSide = (pre: HTMLPreElement, mark?: HTMLElement) => {
      if (!mark) return;
      const top = measureContentOffset(pre, mark).top;
      pre.scrollTop = Math.max(0, top - 36);
    };
    if (current.local && current.disk) {
      scrollSide(localPre, current.local);
      scrollSide(diskPre, current.disk);
    } else if (current.local) {
      scrollSide(localPre, current.local);
      if (current.diskAnchor) scrollSide(diskPre, current.diskAnchor);
      else syncOther(localPre);
    } else if (current.disk) {
      scrollSide(diskPre, current.disk);
      if (current.localAnchor) scrollSide(localPre, current.localAnchor);
      else syncOther(diskPre);
    }
  }
  prevDiff.addEventListener("click", () => focusHunk(activeHunk - 1, true));
  nextDiff.addEventListener("click", () => focusHunk(activeHunk + 1, true));

  const footer = document.createElement("footer");
  if (!hunkRefs.length) {
    const note = document.createElement("p");
    note.textContent = local === incoming ? "Both versions have the same text." : "Only line endings differ.";
    footer.append(note);
  }
  const actionButtons: HTMLButtonElement[] = [];
  const hasMerge = actions.some(action => action.variant === "merge");
  for (const action of actions) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = action.label;
    if (action.variant) button.dataset.variant = action.variant;
    if (action.variant === "primary") button.className = "conflict-action-primary";
    else if (action.variant === "merge") button.className = "conflict-action-merge";
    else if (action.variant === "danger") button.className = "conflict-action-danger";
    else if (action.label === "Keep mine" && !hasMerge) button.className = "conflict-action-primary";
    else if (action.label.startsWith("Save")) button.className = "conflict-action-safe";
    button.addEventListener("click", async () => {
      for (const item of actionButtons) item.disabled = true;
      try {
        const result = await Promise.resolve(action.run());
        if (result !== false) close();
      } catch {
        close();
        toast("Couldn’t apply this change.");
      } finally {
        if (!closed) for (const item of actionButtons) item.disabled = false;
      }
    });
    actionButtons.push(button);
    footer.append(button);
  }
  dialog.append(header, columns, footer);
  document.body.append(dialog);
  dialog.showModal();
  closeButton.focus();
  updateSummary();
  if (hunkRefs.length) {
    const first = panes.flatMap(pre => {
      const mark = pre.querySelector(".differs");
      return mark ? [mark.getBoundingClientRect().top - pre.getBoundingClientRect().top] : [];
    });
    const top = first.length ? Math.min(...first) : 0;
    focusHunk(0, false);
    if (top > panes[0]!.clientHeight / 2) for (const pre of panes) pre.scrollTop = top - 36;
  }
  return close;
}
