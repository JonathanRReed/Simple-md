#!/usr/bin/env python3
"""Create a disposable local Git repo with committed and locally edited AGENTS.md."""
import shutil
import subprocess
import sys
from pathlib import Path

COMMITTED = """# Latch Agent Rules

Run `npm test` before every commit.

Run `npx tsc --noEmit` and `npm run lint` on `src/`.

Keep CLI flags documented in `README.md`.
"""

MODIFIED = """# Latch Agent Rules

Run `npm test` and `npm run build` before every commit.

Run `npx tsc --noEmit` on `src/`.

Keep CLI flags documented in `README.md`.

Record breaking changes in `CHANGELOG.md`.
"""


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        env={
            "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
            "GIT_AUTHOR_NAME": "Latch Maintainer",
            "GIT_AUTHOR_EMAIL": "dev@example.invalid",
            "GIT_COMMITTER_NAME": "Latch Maintainer",
            "GIT_COMMITTER_EMAIL": "dev@example.invalid",
            "GIT_AUTHOR_DATE": "2026-06-15T09:00:00Z",
            "GIT_COMMITTER_DATE": "2026-06-15T09:00:00Z",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        },
    )


def build(repo: Path) -> None:
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-b", "main")
    note = repo / "AGENTS.md"
    note.write_text(COMMITTED, encoding="utf-8")
    git(repo, "add", "AGENTS.md")
    git(repo, "commit", "-m", "Add initial agent rules")
    note.write_text(MODIFIED, encoding="utf-8")


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "git-demo"
    build(dest)
    print(f"Created git demo repo at {dest}")
