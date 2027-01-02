#!/usr/bin/env python3
"""Take definitions, plain captions, session-tap driver plans, and c/g fallback steps.

All 8 takes launch SimpleMD Blood normally and drive it with real session-tap mouse and
keyboard events (`video/reel/drive`), with the real macOS cursor recorded by
`video/reel/window` (`showsCursor = YES`). `--window-drive` fallback steps are kept
ONLY for takes `c` and `g`.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

REEL = Path(__file__).resolve().parent
NOTES = REEL / "notes"
STILLS = REEL / "stills"
STEPS_DIR = REEL / "steps"
TITLE = float(os.environ.get("REEL_TITLE", "32"))
SPACE = "\u2005"

TAKES_ORDER = ["a", "b", "c", "d", "e", "f", "g", "h"]

# macOS virtual keycodes and CGEventFlags for session-tap driver (`video/reel/drive`)
KEY_RETURN = 36
KEY_TAB = 48
KEY_DELETE = 51
KEY_ESCAPE = 53
KEY_RIGHT = 124
KEY_DOWN = 125
KEY_UP = 126
KEY_0 = 29
KEY_1 = 18
KEY_2 = 19
KEY_G = 5
KEY_P = 35
KEY_S = 1
KEY_Z = 6

FLAG_SHIFT = 1 << 17
FLAG_CTRL = 1 << 18
FLAG_OPT = 1 << 19
FLAG_CMD = 1 << 20

TAKE_META = {
    "a": {
        "slug": "agent-restore",
        "window": (780, 480),
        "theme": "light",
        "mode": "live",
        "read_size": 26,
        "write_size": 26,
        "code_size": 20,
        "autosave": False,
        "target_sec": 10.0,
        "limit_sec": 60,
        "note": "AGENTS.md",
        "caption_agent": "An agent edits your open AGENTS.md. Click a mark to restore.",
        "caption_fallback": "External edits marked in AGENTS.md. Click a mark to restore.",
    },
    "b": {
        "slug": "same-line-conflict",
        "window": (780, 480),
        "theme": "light",
        "mode": "live",
        "read_size": 24,
        "write_size": 24,
        "code_size": 20,
        "autosave": False,
        "target_sec": 9.0,
        "limit_sec": 45,
        "note": "SKILL.md",
        "caption_agent": "You and the agent edit the same line. Compare and pick one.",
        "caption_fallback": "Two edits to the same line. Compare and pick one.",
    },
    "c": {
        "slug": "five-mb-jump",
        "window": (780, 480),
        "theme": "light",
        "mode": "live",
        "read_size": 24,
        "write_size": 24,
        "code_size": 20,
        "autosave": False,
        "target_sec": 8.0,
        "limit_sec": 45,
        "note": "AGENT-LOG-5mb.md",
        "caption_agent": "Open a 5 MB agent log, jump to the middle, and type.",
        "caption_fallback": "Open a 5 MB agent log, jump to the middle, and type.",
    },
    "d": {
        "slug": "live-preview",
        "window": (800, 520),
        "theme": "light",
        "mode": "live",
        "read_size": 19,
        "write_size": 19,
        "code_size": 16,
        "autosave": False,
        "target_sec": 10.0,
        "limit_sec": 45,
        "note": "retries.mdx",
        "caption_agent": "Live Preview formats tables, math, and code as you type.",
        "caption_fallback": "Live Preview formats tables, math, and code as you type.",
    },
    "e": {
        "slug": "side-by-side-mermaid",
        "window": (860, 460),
        "theme": "light",
        "mode": "source",
        "read_size": 22,
        "write_size": 20,
        "code_size": 18,
        "autosave": False,
        "target_sec": 9.0,
        "limit_sec": 45,
        "note": "ARCHITECTURE.md",
        "caption_agent": "Type a Mermaid diagram on the left. It draws on the right.",
        "caption_fallback": "Type a Mermaid diagram on the left. It draws on the right.",
    },
    "f": {
        "slug": "crash-recovery",
        "window": (780, 480),
        "theme": "light",
        "mode": "live",
        "read_size": 26,
        "write_size": 26,
        "code_size": 20,
        "autosave": False,
        "target_sec": 8.0,
        "limit_sec": 45,
        "note": "PLAN.md",
        "caption_agent": "Force quit mid-sentence. Reopen, and your words are still there.",
        "caption_fallback": "Force quit mid-sentence. Reopen, and your words are still there.",
    },
    "g": {
        "slug": "git-compare",
        "window": (780, 480),
        "theme": "light",
        "mode": "live",
        "read_size": 24,
        "write_size": 24,
        "code_size": 20,
        "autosave": False,
        "target_sec": 7.0,
        "limit_sec": 40,
        "note": "git-demo/AGENTS.md",
        "caption_agent": "Compare AGENTS.md against the last Git commit.",
        "caption_fallback": "Compare AGENTS.md against the last Git commit.",
    },
    "h": {
        "slug": "dark-pdf",
        "window": (780, 480),
        "theme": "light",
        "mode": "live",
        "read_size": 20,
        "write_size": 20,
        "code_size": 18,
        "autosave": False,
        "target_sec": 8.0,
        "limit_sec": 45,
        "note": "RUNBOOK.md",
        "caption_agent": "Switch to dark mode and export a PDF.",
        "caption_fallback": "Switch to dark mode and export a PDF.",
    },
}


def load_coords() -> dict:
    p = STILLS / "coords.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "a": {"window": [780, 480], "dot_headless": [59.5, 269.0], "restore_headless": [133.0, 296.8]},
        "c": {"bytes": 5000000, "middle_line": 120351, "middle_byte": 2500185},
        "g": {"window": [780, 480], "dot_headless": [289.0, 211.5]},
    }


def type_chars_window_drive(text: str, delay_ms: int = 50) -> list[str]:
    """Fallback character-by-character typing lines for `--window-drive` (c only)."""
    out: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\n":
            out.append("key 13 0")
            out.append(f"stay {delay_ms + 30}")
            i += 1
        elif ch == " ":
            if i + 1 < len(text) and text[i + 1] not in (" ", "\n"):
                out.append(f"type  {text[i + 1]}")
                out.append(f"stay {delay_ms * 2}")
                i += 2
            else:
                out.append(f"type {SPACE}")
                out.append(f"stay {delay_ms}")
                i += 1
        else:
            out.append(f"type {ch}")
            out.append(f"stay {delay_ms}")
            i += 1
    return out


def build_window_drive_fallback(take: str, *, title_offset: float = TITLE) -> list[str]:
    """Written `--window-drive` fallback steps ONLY for takes c and g."""
    coords = load_coords()
    if take == "c":
        mid_line = coords["c"]["middle_line"]
        return [
            "stay 1000",
            "menu 59",
            "reader-idle",
            "say-status",
            f"panel {mid_line}",
            "invoke 70",
            "reader-idle",
            "stay 800",
            "key 124 1",
            "stay 200",
            "say-status",
            *type_chars_window_drive(" Backoff check passed.", delay_ms=52),
            "stay 1400",
            "say-status",
        ]
    if take == "g":
        dx, dy = coords["g"]["dot_headless"]
        y = round(dy + title_offset, 1)
        return [
            "stay 1000",
            "say-status",
            "menu 317",
            "stay 1000",
            "say-status",
            f"to {dx:g} {y:g}",
            "stay 250",
            "say-status",
            "click 1",
            "stay 2200",
            "removal-state true true false",
            "say-status",
        ]
    raise ValueError(f"--window-drive fallback is defined only for c and g, not {take}")


def write_fallback_step_files() -> None:
    STEPS_DIR.mkdir(parents=True, exist_ok=True)
    for key in ("c", "g"):
        slug = TAKE_META[key]["slug"]
        lines = build_window_drive_fallback(key)
        (STEPS_DIR / f"{key}-{slug}-fallback.steps").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_fallback_step_files()
    print(f"Wrote c and g fallback step files to {STEPS_DIR}")
