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

  function stop() {
    cancelAnimationFrame(frame);
    window.clearTimeout(timer);
    window.cancelIdleCallback(idle);
  }
  function update(view: EditorView): void {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      const nextPanel = view.dom.querySelector(".cm-search");
      if (!nextPanel) { stop(); doc = undefined; panel = null; return; }
      let output = nextPanel.querySelector<HTMLOutputElement>(".search-count");
      if (!output) {
        output = document.createElement("output");
        output.className = "search-count";
        output.setAttribute("role", "status");
        nextPanel.querySelector('[name="search"]')?.after(output);
      }
      const next = getSearchQuery(view.state);
      const show = () => {
        if (!matches) return;
        const { from, to } = view.state.selection.main;
        const selected = matches.findIndex(match => match.from === from && match.to === to);
        const total = matches.length > limit ? `${limit}+` : String(matches.length);
        output.textContent = selected < 0 || selected >= limit ? `${total} ${total === "1" ? "match" : "matches"}` : `${selected + 1} of ${total}`;
      };
      if (panel === nextPanel && doc === view.state.doc && query?.eq(next)) { show(); return; }
      const edited = doc !== undefined && doc !== view.state.doc;
      stop();
      panel = nextPanel;
      doc = view.state.doc;
      query = next;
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
