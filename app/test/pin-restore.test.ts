import { expect, test } from "bun:test";
import { PinRestore } from "../src/main/pin-restore";
import { TabLayout } from "../src/shared/tab-layout";
import { makeDocumentId } from "../src/shared/types";

function deferred<T>() {
  let resolve!: (value: T) => void, reject!: (error: unknown) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
const turn = () => new Promise<void>(resolve => setTimeout(resolve, 0));

test("a slow pin holds up neither the launch document nor the other pins, and order follows the pin list", async () => {
  const loads = { "/a.md": deferred<string | undefined>(), "/slow.md": deferred<string | undefined>(), "/c.md": deferred<string | undefined>() };
  const started: string[] = [];
  const pins = new PinRestore(Object.keys(loads), file => { started.push(file); return loads[file as keyof typeof loads].promise; });
  // Every pin starts loading at once. None waits for the one before it.
  expect(started).toEqual(["/a.md", "/slow.md", "/c.md"]);
  const events: string[] = [];
  void pins.settled.then(() => events.push("settled"));
  // Nothing has loaded yet. The launch document goes out with no pin and without waiting.
  expect(pins.takeReady()).toEqual([]);
  events.push("launch document sent");
  loads["/c.md"].resolve("C"); loads["/a.md"].resolve("A");
  await turn();
  // The two fast pins are ready in pin order, whatever order they finished in. The slow one is still loading.
  expect(pins.takeReady()).toEqual([{ file: "/a.md", value: "A" }, { file: "/c.md", value: "C" }]);
  expect(pins.takeReady()).toEqual([]);
  expect(events).toEqual(["launch document sent"]);
  loads["/slow.md"].resolve("S");
  await pins.settled;
  expect(pins.takeReady()).toEqual([{ file: "/slow.md", value: "S" }]);
  expect(pins.takeReady()).toEqual([]);
});

test("a missing or unreadable pin is skipped and never rejects the launch", async () => {
  const pins = new PinRestore(["/gone.md", "/broken.md", "/throws.md", "/ok.md"], async file => {
    if (file === "/gone.md") return undefined;
    if (file === "/broken.md") throw new Error("EIO");
    if (file === "/throws.md") return Promise.reject(new Error("EACCES"));
    return "ok";
  });
  await pins.settled;
  expect(pins.last()).toBe("/ok.md");
  expect(pins.takeReady()).toEqual([{ file: "/ok.md", value: "ok" }]);
  const none = new PinRestore<string>([], async () => "never");
  await none.settled;
  expect(none.last()).toBeUndefined();
  expect(none.takeReady()).toEqual([]);
});

test("a launch with no document shows the last pin itself and leaves the others for the tab strip", async () => {
  const pins = new PinRestore(["/a.md", "/b.md", "/missing.md"], async file => file === "/missing.md" ? undefined : file.toUpperCase());
  await pins.settled;
  const shown = pins.last();
  expect(shown).toBe("/b.md");
  pins.skip(shown!);
  expect(pins.takeReady()).toEqual([{ file: "/a.md", value: "/A.MD" }]);
  expect(pins.last()).toBeUndefined();
  // A pin skipped while it is still loading is not handed out when it finishes.
  const late = deferred<string | undefined>();
  const pending = new PinRestore(["/late.md"], () => late.promise);
  pending.skip("/late.md");
  late.resolve("late");
  await pending.settled;
  expect(pending.takeReady()).toEqual([]);
});

test("a restored tab joins the strip without taking the pane from the document on screen", () => {
  const layout = new TabLayout(), shown = makeDocumentId(1), pin = makeDocumentId(2), other = makeDocumentId(3);
  layout.add(shown);
  layout.addBackground(pin); layout.addBackground(pin);
  expect(layout.state.tabs).toEqual([shown, pin]);
  expect(layout.state.panes).toEqual([{ paneId: layout.state.activePane, documentId: shown }]);
  expect(layout.active?.documentId).toBe(shown);
  // Before any document is shown the strip can already hold restored tabs. The first shown document gets the pane.
  const empty = new TabLayout();
  empty.addBackground(pin);
  expect(empty.state.panes).toEqual([]);
  expect(empty.active).toBeUndefined();
  empty.add(other);
  expect(empty.state.tabs).toEqual([pin, other]);
  expect(empty.active?.documentId).toBe(other);
  empty.activate(pin);
  expect(empty.active?.documentId).toBe(pin);
  expect(empty.state.panes).toHaveLength(1);
});
