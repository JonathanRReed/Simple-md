import { expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { DocumentRegistry } from "../src/main/document-registry";
import { DocumentQueue, settleAllWindows as settleWindows, releaseQuitWindows as releaseWindows } from "../src/main/lifecycle";
import { RecoveryJournal } from "../src/main/recovery-journal";
import { TabLayout } from "../src/shared/tab-layout";
import { makePaneId, type DiskChange, type DocumentId } from "../src/shared/types";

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

test("a second crash after editing a recovered note only offers its latest checkpoint", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  try {
    const first = new RecoveryJournal(root, () => {});
    first.update(1, { name: "Draft", text: "First" });
    expect(await first.flush()).toBe(true);
    const [file] = await fs.readdir(path.join(root, "recovery"));
    await fs.writeFile(path.join(root, "recovery", file! + ".tmp"), "Interrupted");
    const second = new RecoveryJournal(root, () => {});
    const [draft] = await second.readPrevious();
    second.restore(3, draft!);
    second.update(3, { name: "Draft", text: "Second" });
    expect(await second.flush()).toBe(true);
    expect((await new RecoveryJournal(root, () => {}).readPrevious()).map(draft => draft.text)).toEqual(["Second"]);
    expect(await fs.readdir(path.join(root, "recovery"))).toEqual([file!]);
    await second.close();
    expect(await new RecoveryJournal(root, () => {}).readPrevious()).toEqual([]);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

test("quit rejects stdin during settlement and a retry is recoverable before the first edit", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  const registry = new DocumentRegistry();
  try {
    const journal = new RecoveryJournal(root, error => { throw error; });
    const main = await Bun.file(path.resolve(import.meta.dir, "../src/main/main.ts")).text();
    const update = main.slice(main.indexOf("const updateRecovery = "), main.indexOf("const documents = "));
    const dispatch = main.slice(main.indexOf("const dispatchCli: "), main.indexOf("async function openUrl("));
    const quit = main.slice(main.indexOf("function releaseQuitWindows("), main.indexOf("\nfunction runCommand("));
    const layout = new TabLayout();
    const note = registry.create(null, "Already editing");
    layout.add(note.documentId);
    const host = { layout, win: { isDestroyed: () => false } };
    const prompt = Promise.withResolvers<boolean>();
    const settling = Promise.withResolvers<void>();
    const { dispatchCli, settleAllWindows, releaseQuitWindows } = new Function("services",
      new Bun.Transpiler({ loader: "ts" }).transformSync(`
        const { documents, settings, context, currentSession, registry, recovery, payloadFor, reveal, present,
          windows, settleWindows, windowScope, settle, sendTo, trace, releaseWindows } = services;
        let frontmost = services.frontmost;
        let quitting = false;
        ${update}${dispatch}${quit}
        return { dispatchCli, settleAllWindows, releaseQuitWindows };
      `))(
      {
        documents: new DocumentQueue(), settings: { openIn: "tab" }, frontmost: host, context: () => host,
        currentSession: () => note, registry, recovery: journal, payloadFor: (doc: { documentId: DocumentId }) => doc,
        reveal() {}, present: (doc: { documentId: DocumentId }) => layout.add(doc.documentId),
        windows: new Map([[1, host]]), settleWindows, windowScope: { run: (_host: unknown, use: () => unknown) => use() },
        settle: () => { settling.resolve(); return prompt.promise; }, sendTo() {}, trace() {}, releaseWindows,
      },
    );
    const text = "\uFEFFImported\r\ntext\n";
    const send = () => dispatchCli({ command: "stdin", length: Buffer.byteLength(text), name: "import.md" }, text, () => {}, new AbortController().signal);
    const quitting = settleAllWindows();
    await settling.promise;
    try {
      await expect(send()).rejects.toThrow(/quitting/i);
      expect(layout.state.tabs).toEqual([note.documentId]);
    } finally {
      prompt.resolve(false);
      await quitting;
      releaseQuitWindows();
    }
    await send();
    expect(layout.state.tabs).toHaveLength(2);
    expect(await journal.flush()).toBe(true);
    const [draft] = await new RecoveryJournal(root, () => {}).readPrevious();
    expect(draft).toMatchObject({ name: "import.md", text });
  } finally { registry.dispose(); await fs.rm(root, { recursive: true, force: true }); }
});

test("saving a recovered note starts watching its new file", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  const registry = new DocumentRegistry();
  try {
    const previous = new RecoveryJournal(root, error => { throw error; });
    previous.update(1, { name: "Draft", text: "Recovered text" });
    expect(await previous.flush()).toBe(true);
    const recovery = new RecoveryJournal(root, error => { throw error; });
    const main = await Bun.file(path.resolve(import.meta.dir, "../src/main/main.ts")).text();
    const update = main.slice(main.indexOf("const updateRecovery = "), main.indexOf("const documents = "));
    const offer = main.slice(main.indexOf("async function offerCrashRecovery("), main.indexOf("async function reloadDocumentWindow("));
    const watch = main.slice(main.indexOf("const firstDocumentPaint = "), main.indexOf("const documentWaiters = "));
    const host = { layout: new TabLayout(), win: { isDestroyed: () => false }, loaded: Promise.resolve(), mainPane: { paneId: makePaneId(0) } };
    const changes: DiskChange[] = [];
    const recover = new Function("services", new Bun.Transpiler({ loader: "ts" }).transformSync(`
      const { recovery, registry, documents, dialog, sendTo, syncLayout, windows, recentOS, settings, moveRecentDocument, applySettings } = services;
      const quitting = false;
      ${update}${offer}${watch}
      firstDocumentPaint.resolve();
      return offerCrashRecovery;
    `))({
      recovery, registry, documents: new DocumentQueue(), dialog: { showMessageBox: async () => ({ response: 0 }) },
      syncLayout() {}, windows: new Map([[1, host]]),
      settings: { recents: [], pinnedPaths: [] }, moveRecentDocument() {}, applySettings() {},
      sendTo: (_host: unknown, channel: string, value: DiskChange) => { if (channel === "smd:disk-changed") changes.push(value); },
    });
    await recover(host);
    const doc = registry.get(host.layout.state.tabs[0]!)!;
    const file = path.join(root, "saved.md");
    expect(await doc.save(file, doc.revisionId)).toMatchObject({ text: "Recovered text" });
    await fs.writeFile(file, "Edited outside SimpleMD");
    const settled = new Date(Date.now() - 5000);
    await fs.utimes(file, settled, settled);
    registry.revalidate();
    await doc.checked();
    expect(changes).toContainEqual(expect.objectContaining({ kind: "text", text: "Edited outside SimpleMD" }));
    const renamed = path.join(root, "renamed.md");
    await fs.rename(file, renamed);
    registry.revalidate();
    await doc.checked();
    expect(doc.path).toBe(renamed);
    await fs.unlink(renamed);
    registry.revalidate();
    await doc.checked();
    expect(changes).toContainEqual(expect.objectContaining({ kind: "unavailable" }));
    await recovery.close();
  } finally { registry.dispose(); await fs.rm(root, { recursive: true, force: true }); }
});

test("a failed recovery cleanup preserves pending text and accepts later edits", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  try {
    const journal = new RecoveryJournal(root, error => { throw error; });
    journal.update(1, { name: "Draft", text: "Before quit" });
    expect(await journal.flush()).toBe(true);
    const [draft] = await new RecoveryJournal(root, () => {}).readPrevious();
    await fs.rename(draft!.file, draft!.file + ".backup");
    await fs.mkdir(draft!.file);
    journal.update(2, { name: "Pending", text: "Typed before quit" });
    await expect(journal.close()).rejects.toThrow();
    await fs.rmdir(draft!.file);
    await fs.rename(draft!.file + ".backup", draft!.file);
    journal.update(1, { name: "Draft", text: "Edited after cancellation" });
    expect(await journal.flush()).toBe(true);
    const drafts = await new RecoveryJournal(root, () => {}).readPrevious();
    expect(drafts.map(draft => draft.text).sort()).toEqual(["Edited after cancellation", "Typed before quit"]);
    await journal.close();
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

test("recovery drops a checkpoint already saved to disk and preserves a different draft", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  try {
    const file = path.join(root, "original.md");
    const first = new RecoveryJournal(root, () => {});
    first.update(1, { name: "original.md", text: "\uFEFFSaved\r\n", path: file });
    first.update(2, { name: "original.md", text: "\uFEFFDiverged\n", path: file });
    expect(await first.flush()).toBe(true);
    await fs.writeFile(file, "\uFEFFSaved\r\n");
    const recovered = await new RecoveryJournal(root, () => {}).readPrevious();
    expect(recovered.map(draft => ({ text: draft.text, path: draft.path }))).toEqual([{ text: "\uFEFFDiverged\n", path: file }]);
    expect(await fs.readFile(file, "utf8")).toBe("\uFEFFSaved\r\n");
    expect(await fs.readdir(path.join(root, "recovery"))).toEqual([path.basename(recovered[0]!.file)]);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

test("the journal refuses another checkpoint at capacity and saves again after a draft is cleared", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-recovery-"));
  try {
    const errors: unknown[] = [];
    const journal = new RecoveryJournal(root, error => errors.push(error));
    for (let id = 1; id <= 65; id++) journal.update(id, { name: "Draft", text: String(id) });
    expect(await journal.flush()).toBe(false);
    expect(errors).toHaveLength(1);
    expect(await new RecoveryJournal(root, () => {}).readPrevious()).toHaveLength(64);
    journal.update(1, undefined);
    journal.update(65, { name: "Draft", text: "65" });
    expect(await journal.flush()).toBe(true);
    const drafts = await new RecoveryJournal(root, () => {}).readPrevious();
    expect(drafts.some(draft => draft.text === "65")).toBe(true);
    expect(drafts.some(draft => draft.text === "1")).toBe(false);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
