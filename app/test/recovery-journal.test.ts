import { expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { RecoveryJournal } from "../src/main/recovery-journal";

test("an unclean exit offers the latest exact text and clean saves remove it", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  try {
    const first = new RecoveryJournal(root, error => { throw error; }, 10);
    first.update(1, { name: "Draft", text: "old" });
    first.update(1, { name: "Draft", text: "\uFEFFTyped\r\nlast\n" });
    await Bun.sleep(30);
    await first.flush();
    const afterCrash = new RecoveryJournal(root, error => { throw error; }, 10);
    const recovered = await afterCrash.readPrevious();
    expect(recovered.map(({ name, text }) => ({ name, text }))).toEqual([{ name: "Draft", text: "\uFEFFTyped\r\nlast\n" }]);
    if (process.platform !== "win32") expect((await fs.stat(recovered[0]!.file)).mode & 0o777).toBe(0o600);
    await afterCrash.consume(recovered);
    expect(await afterCrash.readPrevious()).toEqual([]);
    afterCrash.update(2, { name: "Saved", text: "dirty" });
    await afterCrash.flush();
    afterCrash.update(2, undefined);
    await afterCrash.flush();
    expect(await new RecoveryJournal(root, () => {}).readPrevious()).toEqual([]);
    afterCrash.update(3, { name: "Leaving", text: "dirty" });
    await afterCrash.flush();
    await afterCrash.close();
    expect(await new RecoveryJournal(root, () => {}).readPrevious()).toEqual([]);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
