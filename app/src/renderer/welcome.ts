import type { Settings } from "../shared/types.js";
import type { Bridge } from "./api.js";

const markdown = /\.(md|mdx|markdown|mdown|mkd)$/i;

/** The window with no document: Open, New and the files opened most recently. */
export function createWelcome(api: Pick<Bridge, "openDialog" | "openPath" | "command">, platform: string) {
  const root = document.querySelector<HTMLElement>("#welcome")!;
  const list = root.querySelector<HTMLUListElement>(".welcome-recents")!;
  const makeDefault = root.querySelector<HTMLButtonElement>(".welcome-default")!;
  const open = root.querySelector<HTMLButtonElement>("#welcome-open")!;
  const create = root.querySelector<HTMLButtonElement>("#welcome-new")!;
  const mod = platform === "darwin" ? "⌘" : "Ctrl+";
  open.querySelector("kbd")!.textContent = `${mod}O`;
  create.querySelector("kbd")!.textContent = `${mod}N`;
  open.addEventListener("click", () => void api.openDialog());
  create.addEventListener("click", () => api.command("new"));
  makeDefault.addEventListener("click", () => api.command("default-markdown-app"));
  let shown = "";
  return function update(settings: Settings): void {
    const recents = settings.recents.filter(path => markdown.test(path)).slice(0, 5);
    makeDefault.hidden = recents.length > 0;
    list.hidden = !recents.length;
    // A settings change that leaves the files alone must not rebuild the rows under the pointer or focus.
    if (shown === recents.join("\n")) return;
    shown = recents.join("\n");
    list.replaceChildren(...recents.map(path => {
      const parts = path.split(/[\\/]/);
      const name = document.createElement("span"); name.textContent = parts.at(-1)!;
      const parent = document.createElement("span"); parent.className = "welcome-parent"; parent.textContent = parts.at(-2) ?? "";
      const button = document.createElement("button");
      button.type = "button"; button.title = path;
      button.append(name, parent);
      button.addEventListener("click", () => void api.openPath(path));
      const row = document.createElement("li"); row.append(button);
      return row;
    }));
  };
}
