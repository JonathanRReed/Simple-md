import { commandDefinition, commandAccelerator } from "../shared/commands.js";
import type { Command } from "../shared/types.js";

const windowCommands = ["toggle-zen", "toggle-tab-sidebar", "open-quickly", "outline", "last-active-tab", "preferences", "new-tab", "close-tab", "previous-tab", "next-tab", "mark-seen"] as const;
type KeyEvent = Pick<KeyboardEvent, "key" | "code" | "metaKey" | "ctrlKey" | "altKey" | "shiftKey" | "isComposing">;

export function acceleratorChord(accelerator: string, mac: boolean): string {
  const parts = accelerator.toLowerCase().split("+").map(part => {
    if (part === "mod" || part === "commandorcontrol") return mac ? "cmd" : "ctrl";
    if (part === "command" || part === "meta") return "cmd";
    if (part === "control") return "ctrl";
    return part.replace(/^arrow/, "");
  });
  return parts.sort().join("+");
}

const shortcuts = [false, true].map(mac => new Map(windowCommands.map(command => [
  acceleratorChord(commandAccelerator(commandDefinition(command)!, mac)!, mac), command,
])));
function eventChord(event: KeyEvent): string {
  let key = event.key;
  if (event.shiftKey && (event.code === "BracketLeft" || event.code === "BracketRight")) key = event.code === "BracketLeft" ? "[" : "]";
  if (event.altKey && /^Key[A-Z]$/.test(event.code) && !/^[a-z]$/i.test(key)) key = event.code.slice(3);
  return acceleratorChord([event.ctrlKey && "ctrl", event.metaKey && "cmd", event.shiftKey && "shift", event.altKey && "alt", key].filter(Boolean).join("+"), false);
}

export function matchesAccelerator(event: KeyEvent, command: Command, mac: boolean): boolean {
  if (event.isComposing || !event.ctrlKey && !event.metaKey) return false;
  const accelerator = commandAccelerator(commandDefinition(command)!, mac);
  return !!accelerator && eventChord(event) === acceleratorChord(accelerator, mac);
}

export function windowKeyCommand(event: KeyEvent, mac: boolean): Command | "new-tab" | undefined {
  if (event.isComposing || !event.ctrlKey && !event.metaKey) return;
  const chord = eventChord(event);
  if (chord === "ctrl+tab" || chord === "ctrl+shift+tab") return event.shiftKey ? "previous-tab" : "next-tab";
  return shortcuts[Number(mac)]!.get(chord);
}
