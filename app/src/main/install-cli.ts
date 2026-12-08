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
export async function installCli(): Promise<void> {
  const failed = (detail: string) => dialog.showMessageBox({ type: "error", message: "Couldn’t install the command line tool.", detail });
  try {
    const binary = bundledCli(); await fs.promises.access(binary, fs.constants.X_OK);
    let directory = "/usr/local/bin";
    if (!(await fs.promises.access(directory, fs.constants.W_OK).then(() => true, () => false))) directory = path.join(os.homedir(), ".local", "bin");
    const problem = await linkCli(binary, directory);
    if (problem) { await failed(problem); return; }
    const onPath = directory === "/usr/local/bin";
    const { response } = await dialog.showMessageBox({
      type: "info", message: `Installed ${path.join(directory, "simplemd")}`,
      detail: onPath ? "Run simplemd from your terminal." : `Add ${directory} to your PATH to run simplemd.`,
      buttons: onPath ? ["OK"] : ["OK", "Copy PATH Line"], defaultId: 0, cancelId: 0,
    });
    if (response === 1) await clipboard.writeText('export PATH="$HOME/.local/bin:$PATH"');
  } catch (error) {
    await failed(fileErrorDetail(error, "write"));
  }
}
