import type { Settings } from "../shared/types.js";
import type { Bridge } from "./api.js";

const markdown = /\.(md|mdx|markdown|mdown|mkd)$/i;

/** The window with no document: Open, New and the files opened most recently. */
export function createWelcome(api: Pick<Bridge, "openDialog" | "openPath" | "command" | "setSettings" | "defaultAppStatus">, platform: string) {
  const root = document.querySelector<HTMLElement>("#welcome")!;
  const list = root.querySelector<HTMLUListElement>(".welcome-recents")!;
  const offer = root.querySelector<HTMLElement>(".welcome-offer")!;
  const makeDefault = root.querySelector<HTMLButtonElement>(".welcome-default")!;
  const open = root.querySelector<HTMLButtonElement>("#welcome-open")!;
  const create = root.querySelector<HTMLButtonElement>("#welcome-new")!;
  const mod = platform === "darwin" ? "⌘" : "Ctrl+";
  open.querySelector("kbd")!.textContent = `${mod}O`;
  create.querySelector("kbd")!.textContent = `${mod}N`;
  open.addEventListener("click", () => void api.openDialog());
  create.addEventListener("click", () => api.command("new"));
  makeDefault.addEventListener("click", () => api.command("default-markdown-app"));
  // The offer shows only after the system has said that another app opens Markdown.
  let dismissed = false, isDefault: boolean | null | undefined, asked = false;
  const paint = () => { offer.hidden = dismissed || isDefault !== false; };
  const ask = () => {
    if (dismissed) return;
    void api.defaultAppStatus?.().then(next => { isDefault = next; paint(); }).catch(() => {});
  };
  // Choosing the default happens in a dialog or in system settings. Coming back checks again.
  window.addEventListener("focus", () => { if (root.checkVisibility()) ask(); });
  root.querySelector(".welcome-dismiss")!.addEventListener("click", () => {
    dismissed = true; paint();
    void api.setSettings({ defaultAppOfferDismissed: true });
  });
  let shown = "";
  return function update(settings: Settings): void {
    const recents = settings.recents.filter(path => markdown.test(path)).slice(0, 5);
    dismissed ||= settings.defaultAppOfferDismissed;
    if (!asked) { asked = true; ask(); }
    paint();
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
