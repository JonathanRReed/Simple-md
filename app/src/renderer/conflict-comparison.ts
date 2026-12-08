import { differingLines } from "../shared/anchor-matches.js";
import { toast, type BannerAction } from "./ui.js";

/** One text node per run of lines, so textContent stays the exact text of that side. */
function fill(pre: HTMLPreElement, lines: string[], differs: Set<number>): void {
  for (let start = 0, end = 0; start < lines.length; start = end) {
    const changed = differs.has(start);
    while (end < lines.length && differs.has(end) === changed) end++;
    const text = lines.slice(start, end).join("");
    if (!changed) { pre.append(text); continue; }
    const mark = document.createElement("span"); mark.className = "differs"; mark.textContent = text; pre.append(mark);
  }
}

/** Plain text keeps incoming HTML and MDX inert, including in the comparison. */
export function showConflictComparison(local: string, incoming: string, actions: BannerAction[] = []): () => void {
  const restore = document.activeElement;
  const dialog = document.createElement("dialog");
  dialog.className = "conflict-comparison";
  dialog.setAttribute("aria-label", "Incoming changes");
  const header = document.createElement("header");
  const title = document.createElement("h2"); title.textContent = "Incoming changes";
  const done = document.createElement("button"); done.type = "button"; done.textContent = "Done";
  const close = () => { dialog.close(); dialog.remove(); if (restore instanceof HTMLElement && restore.isConnected) restore.focus({ preventScroll: true }); };
  done.addEventListener("click", close);
  dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
  header.append(title, done);
  const columns = document.createElement("div"); columns.className = "conflict-columns";
  const panes: HTMLPreElement[] = [];
  const split = (text: string) => text.split(/(?<=\n)|(?<=\r)(?!\n)/);
  const sides = [split(local), split(incoming)] as const;
  const content = (line: string) => line.replace(/^\uFEFF|\r\n$|[\r\n]$/g, "");
  const differs = differingLines(sides[0].map(content), sides[1].map(content));
  for (const [label, lines, changed] of [["Your version", sides[0], differs.before], ["On disk", sides[1], differs.after]] as const) {
    const section = document.createElement("section");
    const heading = document.createElement("h3"); heading.textContent = label;
    const pre = document.createElement("pre"); pre.tabIndex = 0; pre.setAttribute("aria-label", label);
    fill(pre, lines, changed);
    section.append(heading, pre); columns.append(section); panes.push(pre);
  }
  // Synchronize proportional positions without feeding the programmatic scroll back.
  let driver: HTMLPreElement | undefined;
  for (const pre of panes) {
    for (const event of ["wheel", "pointerdown", "keydown", "touchstart"]) pre.addEventListener(event, () => { driver = pre; }, { passive: true });
    pre.addEventListener("scroll", () => {
      if (driver !== pre) return;
      const progress = pre.scrollTop / Math.max(1, pre.scrollHeight - pre.clientHeight);
      for (const other of panes) if (other !== pre) other.scrollTop = progress * (other.scrollHeight - other.clientHeight);
    }, { passive: true });
  }
  const footer = document.createElement("footer");
  if (!differs.before.size && !differs.after.size) {
    const note = document.createElement("p");
    note.textContent = local === incoming ? "Both versions have the same text." : "Only line endings differ.";
    footer.append(note);
  }
  for (const action of actions) {
    const button = document.createElement("button"); button.type = "button"; button.textContent = action.label;
    // A toast cannot show above a modal dialog, so the dialog closes first. The banner keeps the choices if this fails.
    button.addEventListener("click", () => { close(); void Promise.resolve(action.run()).catch(() => toast("Couldn't apply this change.")); });
    footer.append(button);
  }
  dialog.append(header, columns, footer); document.body.append(dialog); dialog.showModal(); done.focus();
  // The text above the first difference is the same on both sides, so one offset lines both columns up.
  const first = panes.flatMap(pre => {
    const mark = pre.querySelector(".differs");
    return mark ? [mark.getBoundingClientRect().top - pre.getBoundingClientRect().top] : [];
  });
  const top = first.length ? Math.min(...first) : 0;
  if (top > panes[0]!.clientHeight / 2) for (const pre of panes) pre.scrollTop = top - 36;
  return close;
}
