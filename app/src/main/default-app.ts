import path from "node:path";
import fs from "node:fs";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
const run = promisify(execFile);
export interface DefaultAppResult { type: string; extensions: string[]; handler: string | null; success: boolean; error: string | null }
export function parseDefaultAppResults(raw: string): DefaultAppResult[] {
  const value: unknown = JSON.parse(raw);
  if (!Array.isArray(value) || !value.length || value.length > 100) throw new Error("No Markdown types were returned by macOS.");
  return value.map((entry: unknown) => {
    if (!entry || typeof entry !== "object" || !("type" in entry) || typeof entry.type !== "string" || !entry.type ||
        !("extensions" in entry) || !Array.isArray(entry.extensions) || !entry.extensions.length || !entry.extensions.every((ext: unknown) => typeof ext === "string" && ["md", "markdown", "mdown", "mkd", "mdx"].includes(ext)) ||
        !("handler" in entry) || entry.handler !== null && typeof entry.handler !== "string" || !("success" in entry) || typeof entry.success !== "boolean" ||
        !("error" in entry) || entry.error !== null && typeof entry.error !== "string") throw new Error("Invalid default-app result.");
    return { type: entry.type, extensions: entry.extensions, handler: entry.handler, success: entry.success, error: entry.error };
  });
}
export function defaultAppMessage(results: DefaultAppResult[]): string {
  const failed = results.filter(result => !result.success);
  const set = [...new Set(results.filter(result => result.success).flatMap(result => result.extensions))];
  return [set.length ? `SimpleMD is the default for ${set.map(ext => `.${ext}`).join(", ")}.` : "",
    failed.length ? `macOS did not change: ${failed.map(result => result.type).join(", ")}.` : ""].filter(Boolean).join(" ");
}
interface Installed { platform: NodeJS.Platform; packaged: boolean; resources: string; executable: string }
type RunHelper = (file: string, args: string[], options: { timeout: number; maxBuffer: number; killSignal: "SIGKILL" }) => Promise<{ stdout: string }>;
const macHelper = (options: Installed) => ({ file: path.join(options.resources, "native/simplemd-default-app"), application: path.resolve(options.executable, "../../..") });

/** Whether Markdown files already open here. Null when this copy cannot tell, or cannot become the default. */
export async function queryDefaultMarkdownApp(options: Installed, runHelper: RunHelper = run): Promise<boolean | null> {
  if (!options.packaged) return null;
  // Windows has no supported way to read the choice, so the offer stands until someone hides it.
  if (options.platform === "win32") return false;
  const limits = { timeout: 5000, maxBuffer: 64 * 1024, killSignal: "SIGKILL" } as const;
  try {
    if (options.platform === "darwin") {
      const { file, application } = macHelper(options);
      const { stdout } = await runHelper(file, ["--query", application], limits);
      return parseDefaultAppResults(stdout).some(result => result.success && result.extensions.includes("md"));
    }
    const { stdout } = await runHelper("xdg-mime", ["query", "default", "text/markdown"], limits);
    return stdout.trim() === "simplemd.desktop";
  } catch { return null; }
}

export async function setDefaultMarkdownApp(options: Installed & { openExternal(url: string): Promise<void> }, runHelper: RunHelper = run): Promise<string> {
  if (options.platform === "win32") {
    await options.openExternal("ms-settings:defaultapps");
    return "Choose SimpleMD for .md, .markdown and .mdx in Default apps.";
  }
  if (options.platform === "darwin") {
    if (!options.packaged) throw new Error("Install SimpleMD in Applications before making it the default app.");
    const { file, application } = macHelper(options);
    const { stdout } = await runHelper(file, ["--set", application], { timeout: 10_000, killSignal: "SIGKILL", maxBuffer: 64 * 1024 });
    return defaultAppMessage(parseDefaultAppResults(stdout));
  }
  const folders = [process.env.XDG_DATA_HOME || path.join(process.env.HOME ?? "", ".local/share"), ...(process.env.XDG_DATA_DIRS || "/usr/local/share:/usr/share").split(":")];
  const desktop = "simplemd.desktop";
  const manual = "Choose SimpleMD for text/markdown and text/x-markdown in Default Applications. Check .mdx separately in Open With.";
  if (!folders.some(folder => fs.existsSync(path.join(folder, "applications", desktop)))) return manual;

  const types = ["text/markdown", "text/x-markdown"];
  const optionsForMime = { timeout: 5000, maxBuffer: 1024, killSignal: "SIGKILL" } as const;
  try { await runHelper("xdg-mime", ["default", desktop, ...types], optionsForMime); }
  catch (error) {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") return manual;
  }
  const verified: string[] = [], unconfirmed: string[] = [];
  for (const type of types) {
    const result = await runHelper("xdg-mime", ["query", "default", type], optionsForMime).catch(() => null);
    (result?.stdout.trim() === desktop ? verified : unconfirmed).push(type);
  }
  return [verified.length && `SimpleMD is the default for ${verified.join(" and ")}.`,
    unconfirmed.length && `Couldn’t confirm SimpleMD as the default for ${unconfirmed.join(" and ")}.`,
    "Check .mdx separately in Open With if your system assigns it a different file type."].filter(Boolean).join(" ");
}
