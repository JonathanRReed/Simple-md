import type { GitChangesStatus } from "../shared/change-highlights.js";
import type { Settings, ViewMode } from "../shared/types.js";
export function changesMenuState(hasDocumentPath: boolean, status?: GitChangesStatus) {
  return {
    enabled: hasDocumentPath,
    checked: hasDocumentPath && status?.available === true && status.active,
    toolTip: status?.available === false ? status.reason : "Compare this file with Git HEAD",
  };
}
export function menuState(settings: Settings, mode: ViewMode, hasDocumentPath: boolean, gitStatus?: GitChangesStatus, pinned = false) {
  const { recents, autosave, spellcheck, vim, sourceWrap, sourceLineNumbers, theme, readingStyle, launchAtLogin, tabStyle, sidebarCollapsed, zenMode, folderFiles } = settings;
  return {
    application: JSON.stringify({ recents, mode, autosave, spellcheck, vim, sourceWrap, sourceLineNumbers, theme, readingStyle, tabStyle, sidebarCollapsed, zenMode, folderFiles, pinned, hasDocumentPath, changes: changesMenuState(hasDocumentPath, gitStatus) }),
    tray: JSON.stringify({ mode: settings.mode, theme, launchAtLogin }),
    recents: JSON.stringify(recents),
  };
}
