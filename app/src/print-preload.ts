import { contextBridge, ipcRenderer } from "electron";
import type { DocPayload, Settings } from "./shared/types.js";

contextBridge.exposeInMainWorld("simplemd", {
  onPrintDoc: (callback: (doc: DocPayload, settings: Settings) => void) => {
    ipcRenderer.once("smd:print-doc", (_event, doc: DocPayload, settings: Settings) => callback(doc, settings));
  },
  printReady: (error?: string) => ipcRenderer.send("smd:print-ready", error),
});
