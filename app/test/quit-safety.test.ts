import { expect, test } from "bun:test";
import { DocumentQueue, quitAfterSettle, settleAllWindows, releaseQuitWindows } from "../src/main/lifecycle";

interface Host { quitFrozen?: boolean; busy: boolean }
function adapters(settle: (host: Host) => Promise<boolean>) {
  const a: Host = { busy: false }, b: Host = { busy: false };
  const hosts = [a, b];
  const busy = (host: Host, value: boolean) => { host.busy = value; };
  return { a, b, api: {
    settleAllWindows: () => settleAllWindows(hosts, busy, settle),
    releaseQuitWindows: () => releaseQuitWindows(hosts, busy),
  } };
}

test("quit freezes every window before settlement and holds them through cleanup", async () => {
  let calls = 0;
  const { a, b, api } = await adapters(async () => {
    expect(a.busy).toBe(true); expect(b.busy).toBe(true); calls++;
    return true;
  });
  expect(await quitAfterSettle({ settle: api.settleAllWindows, cancel: api.releaseQuitWindows,
    cleanup: async () => { expect(a.busy).toBe(true); expect(b.busy).toBe(true); }, exit() {} })).toBe(true);
  expect(calls).toBe(2); expect(a.busy).toBe(true); expect(b.busy).toBe(true);
});
for (const failure of ["cancel", "settle error", "cleanup error"]) test(`quit releases every window after ${failure}`, async () => {
  const { a, b, api } = await adapters(async () => { expect(a.busy).toBe(true); expect(b.busy).toBe(true); if (failure === "settle error") throw new Error("settle failed"); return failure !== "cancel"; });
  const result = quitAfterSettle({ settle: api.settleAllWindows, cancel: api.releaseQuitWindows,
    cleanup: async () => { throw new Error("cleanup failed"); }, exit() { throw new Error("Unexpected exit"); } });
  if (failure === "cancel") expect(await result).toBe(false);
  else await expect(result).rejects.toThrow("failed");
  expect(a.busy).toBe(false); expect(b.busy).toBe(false);
});

test("quit waits for opens already underway and admits later opens only after cancellation", async () => {
  const documents = new DocumentQueue();
  const tabs: string[] = [];
  const loading = Promise.withResolvers<void>();
  const first = documents.run(async () => { await loading.promise; tabs.push("First"); });
  const ready = documents.pause();
  const later = documents.run(async () => { tabs.push("Later"); });
  loading.resolve();
  await ready;
  expect(tabs).toEqual(["First"]);
  documents.resume();
  await Promise.all([first, later]);
  expect(tabs).toEqual(["First", "Later"]);
});
