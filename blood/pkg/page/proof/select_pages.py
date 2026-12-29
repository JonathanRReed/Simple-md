"""Draw 5 pages each from the first 10 eligible project trees. Fetch metadata only."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote, unquote

assert os.environ["MAC_SLOT_HELD"]
page = Path("pkg/page")
manifest = page / "mdx-projects.tsv"
if manifest.exists():
    raise FileExistsError(manifest)
repos = """
    microsoft/playwright
    reactjs/react.dev
    facebook/jest
    openai/openai-cookbook
    denoland/docs
    railwayapp/docs
    posthog/posthog.com
    neontech/website
    typesense/typesense-website
    apollographql/apollo-client
    triggerdotdev/trigger.dev
    react-hook-form/documentation
    expressjs/expressjs.com
    huggingface/huggingface.js
    mui/material-ui
    expo/router
    strapi/documentation
    grafana/grafana
    evanw/esbuild.github.io
    redwoodjs/redwood
    biomejs/biome
    polarsource/polar
    openai/agents-sdk
    netlify/docs
    tldraw/tldraw
    motiondivision/motion
    pnpm/pnpm.io
    sequelize/website
    eslint/eslint.org
    vitest-dev/vitest
    openstatusHQ/openstatus
    electrobun-dev/electrobun
    radix-vue/radix-vue
    facebook/metro
    shopify/flash-list
    microsoft/fluentui
    tailwindlabs/headlessui
    unkeyed/docs
    asyncapi/website
    react-navigation/react-navigation.github.io
""".split()
prior = defaultdict(list)
for name in ("mdx-components", "mdx-read", "mdx-sites", "mdx-static", "../markdown/mdx"):
    for row in (page / (name + ".tsv")).read_text().splitlines():
        _, repo, sha, path = row.split("\t")
        prior[repo, sha].append(unquote(path))
used = set()
for line in (page / "mdx-pages.tsv").read_text().splitlines():
    repo, rev, path, blob = line.split("\t")
    used.add(blob)
    prior[repo, rev].append(path)


def get(repo, path):
    return json.loads(subprocess.check_output(["curl", "-gfsSL", "--max-time", "45",
                                              f"https://api.github.com/repos/{repo}/{path}"]))


def tree(repo, sha):
    data = get(repo, f"git/trees/{sha}?recursive=1")
    return {t["path"]: t for t in data["tree"] if t["type"] == "blob"}, data["truncated"]


for (repo, sha), paths in prior.items():
    if repo in {line.split("\t")[0] for line in (page / "mdx-pages.tsv").read_text().splitlines()}:
        continue
    files, _ = tree(repo, sha)
    for path in paths:
        if path in files:
            used.add(files[path]["sha"])
        else:
            used.add(get(repo, "contents/" + quote(path) + "?ref=" + sha)["sha"])
print(len(used), "distinct previous blobs", file=sys.stderr, flush=True)
rows = []
for repo in repos:
    assert repo.lower() not in {name.lower() for name, _ in prior}
    try:
        sha = subprocess.check_output(["git", "ls-remote", f"https://github.com/{repo}.git", "HEAD"],
                                      env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=25).decode().split()[0]
        files, truncated = tree(repo, sha)
    except (subprocess.CalledProcessError, IndexError):
        print(repo, "inaccessible", file=sys.stderr)
        continue
    if truncated:
        print(repo, "truncated", file=sys.stderr)
        continue
    chosen = {}
    for path in sorted(files, key=lambda p: hashlib.sha256(p.encode()).digest()):
        f = files[path]
        dirs = set(path.lower().split("/")[:-1])
        if not path.endswith(".mdx") or f["mode"] != "100644" or not 450 <= f["size"] <= 5000:
            continue
        if not (repo.endswith("docs") or dirs & {"docs", "documentation", "pages", "content", "website", "www", "guides", "learn", "reference"}):
            continue
        if dirs & {"fixture", "fixtures", "test", "tests", "__tests__", "__fixtures__", "node_modules"}:
            continue
        if f["sha"] not in used:
            chosen.setdefault(f["sha"], path)
        if len(chosen) == 5:
            break
    print(repo, len(chosen), file=sys.stderr, flush=True)
    if len(chosen) == 5:
        used.update(chosen)
        rows.extend(f"{repo}\t{sha}\t{path}\t{blob}\n" for blob, path in chosen.items())
    if len(rows) == 50:
        break
assert len(rows) == 50
with manifest.open("x") as out:
    out.writelines(rows)
