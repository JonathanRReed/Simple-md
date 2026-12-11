import { getSearchQuery, type SearchQuery } from "@codemirror/search";
import type { Text } from "@codemirror/state";
import type { EditorView } from "@codemirror/view";

const limit = 1_000;
type Match = { from: number; to: number };

export function editorFindCount() {
  let frame = 0, timer = 0, idle = 0;
  let doc: Text | undefined, query: SearchQuery | undefined;
  let panel: Element | null = null;
  let matches: Match[] | undefined;
  let tail: { from: number; index: number } | undefined;

  function stop() {
    cancelAnimationFrame(frame);
    window.clearTimeout(timer);
    window.cancelIdleCallback(idle);
  }
  function update(view: EditorView): void {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      const nextPanel = view.dom.querySelector(".cm-search");
      if (!nextPanel) { stop(); doc = undefined; panel = null; tail = undefined; return; }
      let output = nextPanel.querySelector<HTMLOutputElement>(".search-count");
      if (!output) {
        output = document.createElement("output");
        output.className = "search-count";
        output.setAttribute("role", "status");
        nextPanel.querySelector('[name="search"]')?.after(output);
      }
      const next = getSearchQuery(view.state);
      const show = () => {
        if (!next.search) { output.textContent = ""; return; }
        if (!matches) return;
        const { from, to } = view.state.selection.main;
        let selected = matches.findIndex(match => match.from === from && match.to === to);
        const overflow = matches.length > limit;
        if (selected < 0 && overflow && from < to && from >= matches[limit]!.from) {
          const startFrom = tail && tail.from <= from ? tail.from : matches[limit]!.from;
          let idx = tail && tail.from <= from ? tail.index : limit;
          const cursor = next.getCursor(view.state, startFrom, to);
          const deadline = performance.now() + 12;
          for (;;) {
            const step = cursor.next();
            if (step.done) break;
            if (step.value.from === from && step.value.to === to) {
              selected = idx;
              tail = { from, index: idx };
              break;
            }
            if (step.value.from > from) break;
            idx++;
            if (idx % 128 === 0 && performance.now() > deadline) break;
          }
        }
        const total = overflow ? `${limit}+` : String(matches.length);
        output.textContent = selected < 0 ? `${total} ${total === "1" ? "match" : "matches"}` : `${selected + 1} of ${total}`;
      };
      if (panel === nextPanel && doc === view.state.doc && query?.eq(next)) { show(); return; }
      const edited = doc !== undefined && doc !== view.state.doc;
      stop();
      panel = nextPanel;
      doc = view.state.doc;
      query = next;
      tail = undefined;
      matches = next.valid ? undefined : [];
      if (!next.valid) { show(); return; }
      const state = view.state;
      const found: Match[] = [];
      const cursor = next.getCursor(state);
      const step: IdleRequestCallback = deadline => {
        if (!nextPanel.isConnected || state.doc !== view.state.doc || !next.eq(getSearchQuery(view.state))) return;
        for (let i = 0; i === 0 || i < 200 && deadline.timeRemaining() > 0; i++) {
          const match = cursor.next();
          if (!match.done) found.push(match.value);
          if (match.done || found.length > limit) { matches = found; show(); return; }
        }
        idle = window.requestIdleCallback(step, { timeout: 100 });
      };
      output.textContent = "";
      const start = () => { idle = window.requestIdleCallback(step, { timeout: 100 }); };
      if (edited) timer = window.setTimeout(start, 150);
      else start();
    });
  }
  return { update, destroy: stop };
}
