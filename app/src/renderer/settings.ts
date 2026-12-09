import { configEntries, configSchema, type ConfigDefinition, type ConfigKey, type UserSettings } from "../shared/config-schema.js";
import type { SettingsBridge, SettingsSnapshot } from "../shared/settings-window.js";
import { documentThemes } from "../shared/themes.js";
declare global { interface Window { simplemdSettings: SettingsBridge } }
const bridge = window.simplemdSettings;
const form = document.querySelector<HTMLFormElement>("#settings")!;
const controls = new Map<keyof UserSettings, HTMLInputElement | HTMLSelectElement>();
let settings: UserSettings;
const labelFor = (value: string) => ({ "editorial-light": "Editorial Light", "editorial-dark": "Editorial Dark", "github-light": "GitHub Light", "github-dark": "GitHub Dark", "solarized-light": "Solarized Light", "solarized-dark": "Solarized Dark", "contrast-light": "High Contrast Light", "contrast-dark": "High Contrast Dark", system: "System", light: "Light", dark: "Dark", live: "Live Preview", split: "Side by side", source: "Source", tab: "Tabs", window: "Windows", top: "Horizontal", sidebar: "Sidebar", repo: "Repository", everywhere: "Everywhere" })[value] ?? value;
function makeControl(def: ConfigDefinition): HTMLInputElement | HTMLSelectElement {
  if (def.kind === "choice" && def.setting !== "readingStyle" && def.setting !== "uiMotion" || def.kind === "font") {
    const select = document.createElement("select");
    if (def.kind === "choice") for (const value of def.options) select.add(new Option(labelFor(value), value));
    return select;
  }
  const input = document.createElement("input");
  if (def.kind === "text") { input.type = "text"; input.maxLength = 160; }
  else if (def.kind === "number") { input.type = "number"; input.min = String(def.min); input.max = String(def.max); input.step = String(def.step < 1 ? 0.01 : def.step); }
  else { input.type = "checkbox"; input.setAttribute("role", "switch"); }
  return input;
}
function sync(snapshot: SettingsSnapshot): void {
  settings = snapshot.settings;
  document.documentElement.style.setProperty("--accent", snapshot.accent);
  document.documentElement.style.colorScheme = settings.theme === "system" ? "light dark" : settings.theme;
  for (const [, def] of configEntries) {
    const input = controls.get(def.setting)!;
    const value = settings[def.setting];
    input.disabled = def.group === "Reading" && settings.readingStyle === "github";
    input.title = input.disabled ? "GitHub style fixes reading typography. Switch it off to change these values." : "";
    if (input instanceof HTMLSelectElement && def.kind === "font") {
      const fonts = [...new Set([...snapshot.fonts, String(value)])];
      input.replaceChildren(...fonts.map(font => new Option(font, font)));
    }
    if (input instanceof HTMLInputElement && input.type === "checkbox") input.checked = def.setting === "readingStyle" ? value === "github" : def.setting === "uiMotion" ? value === "subtle" : value === true;
    else input.value = String(value);
  }
  for (const [setting, swatch] of swatches) {
    const theme = documentThemes.find(theme => theme.id === settings[setting]);
    for (const [name, value] of [["--paper", theme?.background], ["--ink", theme?.foreground], ["--ink-link", theme?.link]] as const) swatch.style.setProperty(name, value ?? "");
  }
  // The sidebar's own settings mean nothing while tabs sit along the top.
  for (const key of ["sidebarWidth", "sidebarCollapsed"] as const) controls.get(key)!.closest<HTMLElement>(".row")!.hidden = settings.tabStyle !== "sidebar";
  controls.get("folderFilesCollapsed")!.closest<HTMLElement>(".row")!.hidden = settings.tabStyle !== "sidebar" || !settings.folderFiles;
  document.querySelector<HTMLElement>("#reading-style-note")!.hidden = settings.readingStyle !== "github";
  document.querySelector("#config-path")!.textContent = snapshot.file;
  const errors = document.querySelector<HTMLElement>("#config-errors")!;
  errors.replaceChildren(...[...snapshot.issues.map(issue => issue.line ? `Line ${issue.line}: ${issue.message}` : issue.message), ...(snapshot.fontError ? [snapshot.fontError] : [])].map(message => {
    const p = document.createElement("p"); p.textContent = message; return p;
  }));
  errors.hidden = !errors.childElementCount;
}
// Where each setting shows. The schema group still decides what GitHub style locks.
const sections: [section: string, groups: [legend: string, keys: ConfigKey[]][]][] = [
  ["General", [["Files", ["open-in", "open-quickly-scope", "remote-images"]], ["Application", ["launch-at-login", "auto-update"]], ["Printing", ["paper-size"]]]],
  ["Appearance", [["Theme", ["appearance", "theme-light", "theme-dark", "reading-style", "ui-motion"]], ["Tabs", ["tab-style", "sidebar-width", "sidebar-collapsed", "folder-files", "folder-files-collapsed"]], ["Outline", ["outline-rail", "outline-rail-levels"]]]],
  ["Text", [["Reading", ["reading-font-family", "reading-font-size", "reading-line-height", "content-width"]], ["Writing", ["writing-font-family", "writing-font-size", "writing-line-height", "writing-content-width"]], ["Code", ["code-font-family", "code-font-size", "code-line-height", "code-content-width"]]]],
  ["Editing", [["Behavior", ["mode", "autosave", "spellcheck", "vim"]], ["Source", ["source-wrap", "source-line-numbers"]], ["Images", ["image-folder"]]]],
];
const placed = new Set(sections.flatMap(([, groups]) => groups.flatMap(([, keys]) => keys)));
const unplaced = configEntries.map(([key]) => key).filter(key => !placed.has(key));
if (unplaced.length) sections[0]![1].push(["Other", unplaced]);

// Errors sit above the sections and stay there while the page scrolls.
const top = document.createElement("div"); top.className = "top";
const tablist = document.createElement("div"); tablist.className = "sections"; tablist.setAttribute("role", "tablist"); tablist.setAttribute("aria-label", "Settings sections");
top.append(tablist, document.querySelector("#config-errors")!, document.querySelector("#save-error")!);
form.before(top);
const tabs: HTMLButtonElement[] = [];
const panels: HTMLElement[] = [];
function show(index: number): void {
  for (const [i, tab] of tabs.entries()) {
    tab.setAttribute("aria-selected", String(i === index)); tab.tabIndex = i === index ? 0 : -1;
    panels[i]!.hidden = i !== index;
  }
}
tablist.addEventListener("keydown", event => {
  const current = tabs.indexOf(event.target as HTMLButtonElement);
  const next = { ArrowRight: current + 1, ArrowLeft: current - 1, Home: 0, End: tabs.length - 1 }[event.key];
  if (next === undefined || current < 0) return;
  event.preventDefault();
  const index = (next + tabs.length) % tabs.length;
  show(index); tabs[index]!.focus();
});

const groups = new Map<string, HTMLElement>();
const swatches = new Map<"themeLight" | "themeDark", HTMLElement>();
for (const [index, [section, sectionGroups]] of sections.entries()) {
  const tab = document.createElement("button"); tab.type = "button"; tab.id = `section-${index}`; tab.textContent = section;
  tab.setAttribute("role", "tab"); tab.addEventListener("click", () => show(index));
  const panel = document.createElement("div"); panel.setAttribute("role", "tabpanel"); panel.setAttribute("aria-labelledby", tab.id);
  tablist.append(tab); form.append(panel); tabs.push(tab); panels.push(panel);
  for (const [title, keys] of sectionGroups) {
    const fieldset = document.createElement("fieldset");
    const legend = document.createElement("legend"); legend.textContent = title;
    const group = document.createElement("div"); group.className = "group";
    fieldset.append(legend, group); panel.append(fieldset); groups.set(title, group);
    for (const key of keys) addRow(group, key, configSchema[key]);
  }
}
show(0);

function addRow(group: HTMLElement, key: ConfigKey, def: ConfigDefinition): void {
  const row = document.createElement("div"); row.className = "row";
  const label = document.createElement("label"); label.htmlFor = key; label.textContent = def.setting === "theme" ? "Color scheme" : def.label.replace(/ \(.*\)/, "");
  const input = makeControl(def); input.id = key; controls.set(def.setting, input);
  const control = document.createElement("span"); control.className = "control";
  if (def.setting === "themeLight" || def.setting === "themeDark") {
    const swatch = document.createElement("span"); swatch.className = "swatch"; swatch.textContent = "Aa"; swatch.setAttribute("aria-hidden", "true");
    control.append(swatch); swatches.set(def.setting, swatch);
  }
  control.append(input);
  if (input instanceof HTMLSelectElement) control.classList.add("popup");
  if (def.kind === "number" && /\(.*\)/.test(def.label)) {
    const unit = document.createElement("span"); unit.className = "unit"; unit.id = `${key}-unit`;
    unit.textContent = def.label.includes("(px)") ? "px" : "characters";
    input.setAttribute("aria-describedby", unit.id); control.append(unit);
  }
  if (def.group === "Reading") input.setAttribute("aria-describedby", `${input.getAttribute("aria-describedby") ?? ""} reading-style-note`.trim());
  row.append(label, control); group.append(row);
  input.addEventListener("change", async () => {
    const error = document.querySelector<HTMLElement>("#save-error")!;
    if (def.group === "Reading" && settings.readingStyle === "github") return;
    if (!input.checkValidity()) { input.reportValidity(); return; }
    const value = def.setting === "readingStyle" && input instanceof HTMLInputElement ? (input.checked ? "github" : "editorial")
      : def.setting === "uiMotion" && input instanceof HTMLInputElement ? (input.checked ? "subtle" : "off")
      : def.kind === "boolean" && input instanceof HTMLInputElement ? input.checked
      : def.kind === "number" && input instanceof HTMLInputElement ? input.valueAsNumber : input.value;
    const restoreFocus = document.activeElement === input;
    input.disabled = true;
    try { sync(await bridge.set({ [def.setting]: value })); error.hidden = true; }
    catch (cause) {
      console.warn("simplemd: setting not saved", cause);
      const reason = cause instanceof Error ? cause.message.replace(/^Error invoking remote method '[^']+': (?:Error: )?/, "") : "";
      // The login item can fail after the setting itself was written, so say what actually failed.
      error.textContent = /^(?:Launch at Login|Config must)/.test(reason) ? reason : "Couldn’t save that setting. Check the config file’s permissions.";
      error.hidden = false; sync(await bridge.get());
    }
    finally { input.disabled = def.group === "Reading" && settings.readingStyle === "github"; if (restoreFocus && document.activeElement === document.body) input.focus(); }
  });
}
const readingNote = document.createElement("p");
readingNote.id = "reading-style-note";
readingNote.className = "note";
readingNote.textContent = "GitHub style fixes reading font, size, line height and width. Switch it off to change them. Zoom still enlarges the page.";
groups.get("Reading")!.append(readingNote);
const writingNote = document.createElement("p");
writingNote.className = "note";
writingNote.textContent = "These apply to Live Preview. Source and Side by side use the code font, a little smaller, and a width of 58 fits about 80 columns.";
groups.get("Writing")!.append(writingNote);
const advanced = document.createElement("fieldset");
const advancedTitle = document.createElement("legend"); advancedTitle.textContent = "Advanced";
const advancedGroup = document.createElement("div"); advancedGroup.className = "group advanced";
const configButton = document.createElement("button"); configButton.type = "button"; configButton.textContent = "Config file";
configButton.setAttribute("aria-expanded", "false"); configButton.setAttribute("aria-controls", "config-details");
const configDetails = document.querySelector<HTMLElement>("footer")!;
configDetails.id = "config-details"; configDetails.hidden = true;
configButton.addEventListener("click", () => { configDetails.hidden = !configDetails.hidden; configButton.setAttribute("aria-expanded", String(!configDetails.hidden)); });
const actionButton = (label: string, action: "default-app" | "open-config" | "reveal-config") => {
  const button = document.createElement("button"); button.type = "button"; button.textContent = label;
  button.addEventListener("click", async () => {
    button.disabled = true;
    const error = document.querySelector<HTMLElement>("#save-error")!;
    try { await bridge.action(action); error.hidden = true; }
    catch (cause) {
      console.warn("simplemd: settings action failed", cause);
      error.textContent = action === "default-app" ? "Couldn’t change the default app. Try again." : "Couldn’t open the config file. Try again.";
      error.hidden = false;
    }
    finally { button.disabled = false; }
    if (action === "default-app") void showDefaultApp(button);
  });
  return button;
};
async function showDefaultApp(button: HTMLButtonElement): Promise<void> {
  const already = await bridge.isDefaultApp?.().catch(() => null) === true;
  button.disabled = already;
  button.textContent = already ? "SimpleMD is the default Markdown app" : "Make SimpleMD the Default Markdown App";
}
const defaultButton = actionButton("Make SimpleMD the Default Markdown App", "default-app");
void showDefaultApp(defaultButton);
window.addEventListener("focus", () => void showDefaultApp(defaultButton));
const configActions = document.createElement("span"); configActions.className = "config-actions";
configActions.append(actionButton("Open Config File", "open-config"), actionButton("Reveal", "reveal-config"));
configDetails.append(configActions);
advancedGroup.append(defaultButton, configButton, configDetails); advanced.append(advancedTitle, advancedGroup); panels[0]!.append(advanced);
form.addEventListener("submit", event => event.preventDefault());
bridge.subscribe(sync);
void bridge.get().then(sync).catch(error => {
  console.warn("simplemd: settings unavailable", error);
  const target = document.querySelector<HTMLElement>("#save-error")!; target.hidden = false; target.textContent = "Couldn’t load settings. Close this window and open it again.";
});
