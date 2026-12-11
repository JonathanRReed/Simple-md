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
  const defaultLabel = makeDefault.textContent ?? "Open .md files with SimpleMD";
  open.querySelector("kbd")!.textContent = `${mod}O`;
  create.querySelector("kbd")!.textContent = `${mod}N`;
  open.addEventListener("click", () => void api.openDialog());
  create.addEventListener("click", () => api.command("new"));
  let settingDefault = false;
  let defaultTimer: number | undefined;
  const clearDefaultPending = () => {
    settingDefault = false;
    clearTimeout(defaultTimer);
    defaultTimer = undefined;
    makeDefault.disabled = false;
    makeDefault.textContent = defaultLabel;
  };
  makeDefault.addEventListener("click", () => {
    if (settingDefault) return;
    settingDefault = true;
    makeDefault.disabled = true;
    makeDefault.textContent = "Setting default…";
    api.command("default-markdown-app");
    clearTimeout(defaultTimer);
    defaultTimer = window.setTimeout(() => {
      clearDefaultPending();
      ask();
    }, 2500);
  });
  // The offer shows only after the system has said that another app opens Markdown.
  let dismissed = false, isDefault: boolean | null | undefined, asked = false;
  const paint = () => { offer.hidden = dismissed || isDefault !== false; };
  const ask = () => {
    if (dismissed) return;
    void api.defaultAppStatus?.().then(next => {
      isDefault = next;
      if (settingDefault) clearDefaultPending();
      paint();
    }).catch(() => {
      if (settingDefault) clearDefaultPending();
    });
  };
  // Choosing the default happens in a dialog or in system settings. Coming back checks again.
  window.addEventListener("focus", () => { if (root.checkVisibility()) ask(); });
  root.querySelector(".welcome-dismiss")!.addEventListener("click", () => {
    dismissed = true;
    clearDefaultPending();
    paint();
    void api.setSettings({ defaultAppOfferDismissed: true });
  });
  let shown = "";
  return function update(settings: Settings): void {
    const allRecents = settings.recents.filter(path => markdown.test(path));
    const recents = allRecents.slice(0, 5);
    const hasMore = allRecents.length > 5;
    dismissed ||= settings.defaultAppOfferDismissed;
    if (!asked) { asked = true; ask(); }
    paint();
    list.hidden = !recents.length;
    // A settings change that leaves the files alone must not rebuild the rows under the pointer or focus.
    const signature = `${recents.join("\n")}|${hasMore ? 1 : 0}`;
    if (shown === signature) return;
    shown = signature;
    const items = recents.map(path => {
      const parts = path.split(/[\\/]/);
      const name = document.createElement("span"); name.textContent = parts.at(-1)!;
      const parent = document.createElement("span"); parent.className = "welcome-parent"; parent.textContent = parts.at(-2) ?? "";
      const button = document.createElement("button");
      button.type = "button"; button.title = path;
      button.append(name, parent);
      button.addEventListener("click", () => void api.openPath(path));
      const row = document.createElement("li"); row.append(button);
      return row;
    });
    if (hasMore) {
      const moreButton = document.createElement("button");
      moreButton.type = "button";
      moreButton.className = "welcome-more";
      moreButton.textContent = "Open Quickly…";
      moreButton.addEventListener("click", () => api.command("open-quickly"));
      const moreRow = document.createElement("li");
      moreRow.append(moreButton);
      items.push(moreRow);
    }
    list.replaceChildren(...items);
  };
}
