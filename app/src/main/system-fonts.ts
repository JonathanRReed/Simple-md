import { isTextFont } from "../shared/font-families.js";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
const run = promisify(execFile);
let cached: Promise<{ fonts: string[]; fontError?: string }> | undefined;
export function systemFonts(): Promise<{ fonts: string[]; fontError?: string }> {
  return cached ??= listFonts().catch(error => {
    console.error("simplemd: cannot list installed fonts", error);
    return { fonts: ["system-ui", "ui-serif", "serif", "sans-serif", "ui-monospace", ...(process.platform === "darwin" ? ["New York"] : [])], fontError: "Installed fonts could not be listed. System defaults remain available." };
  });
}
async function listFonts(): Promise<{ fonts: string[] }> {
  let names: string[];
  const options = { encoding: "utf8" as const, timeout: 15000, maxBuffer: 16 * 1024 * 1024, windowsHide: true };
  if (process.platform === "darwin") {
    const { stdout } = await run("/usr/bin/osascript", ["-l", "JavaScript", "-e", 'ObjC.import("AppKit"); ObjC.deepUnwrap($.NSFontManager.sharedFontManager.availableFontFamilies).join("\\n")'], options);
    names = stdout.split(/\r?\n/);
  } else if (process.platform === "win32") {
    const { stdout } = await run("powershell.exe", ["-NoProfile", "-NonInteractive", "-Command", "Add-Type -AssemblyName System.Drawing; (New-Object System.Drawing.Text.InstalledFontCollection).Families.Name"], options);
    names = stdout.split(/\r?\n/);
  } else {
    const { stdout } = await run("fc-list", ["--format=%{family}\\n"], options);
    names = stdout.split(/[\r\n,]/);
  }
  return { fonts: [...new Set(["system-ui", "ui-serif", "serif", "sans-serif", "ui-monospace", ...(process.platform === "darwin" ? ["New York"] : []), ...names.map(name => name.trim()).filter(isTextFont)])].sort((a, b) => a.localeCompare(b)) };
}

type FontList = { fonts: string[]; fontError?: string };
/**
 * The font families to offer right now. Listing the installed ones starts a system tool that
 * takes a moment, so the built-in families are offered until it answers. `arrived` then runs
 * once, so the caller can send the full list.
 */
export function createFontChoices(list: () => Promise<FontList> = systemFonts, platform: NodeJS.Platform = process.platform) {
  let listed: FontList | undefined;
  let listing: Promise<void> | undefined;
  return {
    now(arrived?: () => void): FontList {
      if (listed) return listed;
      const first = !listing;
      listing ??= list().then(value => { listed = value; });
      if (first && arrived) void listing.then(arrived);
      return { fonts: ["system-ui", "ui-serif", "serif", "sans-serif", "ui-monospace", ...(platform === "darwin" ? ["New York"] : [])] };
    },
  };
}
