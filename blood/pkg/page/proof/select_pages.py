"""Draw 5 pages each from the first 10 eligible project trees. Inspect only tree entries and blob sizes."""
from collections import defaultdict
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote

assert os.environ["MAC_SLOT_HELD"]
page = Path("pkg/page")
another = sys.argv[1:] == ["--next"]
manifest = page / ("mdx-next.tsv" if another else "mdx-projects.tsv")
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
    huggingface/hub-docs
    deepgram/deepgram-docs
    openai/openai-agents-js
    oven-sh/bun
    withastro/astro
    astral-sh/uv
    firecrawl/firecrawl-docs
    graphql/graphql.github.io
    pnpm/pnpm
    reduxjs/redux-toolkit
    pmndrs/zustand
    vercel/next-learn
    nuxt/content
    hashicorp/terraform-docs-common
    auth0/docs
    ionic-team/capacitor-docs
""".split()
if another:
    repos = """
        langfuse/langfuse-docs
        openai/openai-agents-python
        jotai/jotai
        pmndrs/jotai
        pmndrs/zustand
        pmndrs/drei
        react-spring/react-spring
        reduxjs/redux-toolkit
        tailwindlabs/headlessui
        oven-sh/bun
        vitejs/vite
        formbricks/formbricks
        vercel/next-learn
        withastro/astro
        appwrite/website
        resend/react-email
        inngest/website
        firecrawl/firecrawl-docs
        elevenlabs/elevenlabs-docs
        planetscale/docs
        localstack/docs
        opensearch-project/documentation-website
        aws-amplify/docs
        capacitor-community/http
        ionic-team/capacitor-docs
        remix-run/remix
        remix-run/react-router
        solidjs/solid-docs
        solidjs/solid-start
        cloudflare/workers-sdk
        graphql/graphql.github.io
        auth0/docs
        nextui-org/nextui
        heroui-inc/heroui
        hashicorp/terraform-docs-common
        elastic/kibana-docs
        eslint-community/eslint-plugin-n
        vercel/platforms
        jquense/yup
        sanity-io/sanity
        prisma/prisma
        tensorchord/pgvecto.rs
        strapi/documentation
        mantinedev/ui.mantine.dev
        tabler/tabler-icons
        unocss/unocss
        clerk/javascript
        medusajs/documentation
        knipjs/knip
        zeromq/zeromq.org
        googleapis/google-cloud-node
        algolia/instantsearch
        apache/airflow-site
        stackblitz/webcontainer-docs
        facebook/relay
        facebook/react-native
        facebook/flipper
        babel/website
        webpack/webpack.js.org
    """.split()
prior = defaultdict(list)
for name in ("mdx-components", "mdx-read", "mdx-sites", "mdx-static", "../markdown/mdx"):
    for row in (page / (name + ".tsv")).read_text().splitlines():
        _, repo, sha, path = row.split("\t")
        prior[repo, sha].append(unquote(path))
used = set()
pinned = set()
for name in (["mdx-pages", "mdx-projects"] if another else ["mdx-pages"]):
    for line in (page / (name + ".tsv")).read_text().splitlines():
        repo, rev, path, blob = line.split("\t")
        pinned.add(repo)
        used.add(blob)
        prior[repo, rev].append(path)


def tree(repo, sha, sizes):
    # The unauthenticated API runs out of tree requests. Use a filtered
    # shallow object database without checking out or reading any text.
    folder = Path("build/selection") / repo
    folder.mkdir(parents=True, exist_ok=True)

    def git(*args, data=None):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=folder,
                                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
                                            "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1"},
                                       input=data, timeout=180)

    if not (folder / "HEAD").exists():
        git("init", "--bare", "-q")
        git("remote", "add", "origin", f"https://github.com/{repo}.git")
    if not (folder / f"complete-{sha}").exists():
        limit = "blob:limit=5001" if sizes else "blob:none"
        git("fetch", "-q", "--depth=1", "--no-tags", "--filter=" + limit, "origin", sha)
        (folder / f"complete-{sha}").touch()
    objects = {}
    for line in git("ls-tree", "-rz", sha).split(b"\0"):
        if not line.endswith(b".mdx"):
            continue
        fields, path = line.split(b"\t", 1)
        mode, kind, blob = fields.decode().split()
        if kind == "blob":
            objects[path.decode()] = {"sha": blob, "mode": mode}
    if sizes and objects:
        request = "".join(f"{obj['sha']}\n" for obj in objects.values())
        result = git("cat-file", "--batch-check=%(objectsize)", data=request.encode()).splitlines()
        assert len(result) == len(objects)
        for obj, size in zip(objects.values(), result):
            obj["size"] = int(size) if size.isdigit() else 5001
    return objects


for (repo, sha), paths in prior.items():
    if repo in pinned:
        continue
    files = tree(repo, sha, False)
    for path in paths:
        used.add(files[path]["sha"])
print(len(used), "distinct previous blobs", file=sys.stderr, flush=True)
rows = []
for repo in repos:
    assert repo.lower() not in {name.lower() for name, _ in prior}
    try:
        sha = subprocess.check_output(["git", "ls-remote", f"https://github.com/{repo}.git", "HEAD"],
                                      env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=25).decode().split()[0]
        files = tree(repo, sha, True)
    except (subprocess.CalledProcessError, IndexError):
        print(repo, "inaccessible", file=sys.stderr)
        continue
    if sha in {row.split("\t")[1] for row in rows} or any(rev==sha for _,rev in prior):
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
