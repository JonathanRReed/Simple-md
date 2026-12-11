import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { app, clipboard, dialog } from "electron";
import { linkCli } from "./cli-link.js";
import { fileErrorDetail } from "./plain-error.js";

export function bundledCli(): string {
  const executable = process.platform === "win32" ? "simplemd.exe" : "simplemd";
  return app.isPackaged ? path.join(process.resourcesPath, "native", executable) : path.join(app.getAppPath(), "native", "target", "release", executable);
}

export async function cliInstallDirectory(
  candidates = ["/opt/homebrew/bin", "/usr/local/bin"],
  fallback = path.join(os.homedir(), ".local", "bin"),
): Promise<string> {
  for (const dir of candidates) {
    const writable = await fs.promises.stat(dir).then(stat => stat.isDirectory(), () => false)
      && await fs.promises.access(dir, fs.constants.W_OK).then(() => true, () => false);
    if (writable) return dir;
  }
  return fallback;
}

export function isDirectoryOnPath(directory: string, envPath = process.env.PATH ?? ""): boolean {
  const normalized = path.resolve(directory);
  return envPath.split(path.delimiter).some(entry => entry && path.resolve(entry) === normalized);
}

export async function installCli(): Promise<void> {
  const failed = (detail: string) => dialog.showMessageBox({ type: "error", message: "Couldn’t install the command line tool.", detail });
  try {
    const binary = bundledCli(); await fs.promises.access(binary, fs.constants.X_OK);
    const localBin = path.join(os.homedir(), ".local", "bin");
    const directory = await cliInstallDirectory(["/opt/homebrew/bin", "/usr/local/bin"], localBin);
    const problem = await linkCli(binary, directory);
    if (problem) { await failed(problem); return; }
    const onPath = directory === "/opt/homebrew/bin" || directory === "/usr/local/bin" || isDirectoryOnPath(directory);
    const { response } = await dialog.showMessageBox({
      type: "info", message: `Installed ${path.join(directory, "simplemd")}`,
      detail: onPath ? "Run simplemd from your terminal." : `Add ${directory} to your PATH to run simplemd.`,
      buttons: onPath ? ["OK"] : ["OK", "Copy PATH Line"], defaultId: 0, cancelId: 0,
    });
    if (response === 1) {
      await clipboard.writeText(directory === localBin ? 'export PATH="$HOME/.local/bin:$PATH"' : `export PATH="${directory}:$PATH"`);
    }
  } catch (error) {
    await failed(fileErrorDetail(error, "write"));
  }
}
