import { documentThemes } from "../shared/themes.js";

interface ThemeEvents {
  on(event: "updated", listener: () => void): unknown;
  removeListener(event: "updated", listener: () => void): unknown;
}
interface ThemeWindow {
  once(event: "closed", listener: () => void): unknown;
  isDestroyed(): boolean;
}
/** The document theme on screen. The window frame takes its colors, so a window never shows a second paper. */
export function windowTheme(settings: { themeLight: string; themeDark: string }, dark: boolean) {
  const id = dark ? settings.themeDark : settings.themeLight;
  return documentThemes.find(theme => theme.id === id)!;
}
export function watchWindowTheme(theme: ThemeEvents, win: ThemeWindow, paint: () => void): void {
  const update = () => { if (!win.isDestroyed()) paint(); };
  theme.on("updated", update);
  win.once("closed", () => theme.removeListener("updated", update));
}
