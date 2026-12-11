import { randomUUID } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

// A link that an earlier SimpleMD made points into a SimpleMD.app, so a newer one may move it.
const OUR_LINK = /\/SimpleMD(?:[ -][^/]*)?\.app\/Contents\/Resources\/native\/simplemd$/;
// A disk image or a quarantine copy goes away, and a link into it would break.
const TEMPORARY = /^\/Volumes\/SimpleMD[^/]*\/|\/AppTranslocation\//;

/** Links `directory/simplemd` to the bundled command. Returns why it did not, if it did not. */
export async function linkCli(binary: string, directory: string): Promise<string | undefined> {
  if (TEMPORARY.test(binary)) return "Move SimpleMD to the Applications folder first, then install the command line tool.";
  await fs.promises.mkdir(directory, { recursive: true });
  const target = path.join(directory, "simplemd");
  const stat = await fs.promises.lstat(target).catch((error: unknown) => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") return null;
    throw error;
  });
  if (stat) {
    const current = stat.isSymbolicLink() ? await fs.promises.readlink(target) : undefined;
    if (current === binary) return undefined;
    if (current === undefined || !OUR_LINK.test(current)) return `Another simplemd already exists at ${target}. Remove it, then install again.`;
    const temporary = path.join(directory, `.simplemd.${randomUUID()}.tmp`);
    await fs.promises.symlink(binary, temporary);
    try {
      await fs.promises.rename(temporary, target);
    } catch (error) {
      await fs.promises.rm(temporary, { force: true }).catch(() => {});
      throw error;
    }
    return undefined;
  }
  await fs.promises.symlink(binary, target);
  return undefined;
}
