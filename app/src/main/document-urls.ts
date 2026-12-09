import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { containedFileRoot, type UrlContext } from "../shared/url-resolver.js";

export type DocumentUrlContext = UrlContext & { openedBaseUrl?: string };

const roots = new Map<string, { expires: number; context: UrlContext }>();
const ROOT_TTL_MS = 2000;
export function invalidateUrlContext(baseDir: string): void { roots.delete(path.resolve(baseDir)); }

function* ancestors(folder: string): Generator<string> {
  while (true) {
    yield folder;
    const parent = path.dirname(folder);
    if (parent === folder) return;
    folder = parent;
  }
}

function projectRoot(entries: fs.Dirent[]): boolean {
  return entries.some(entry => entry.name === ".git" || /^astro\.config\./.test(entry.name) && entry.isFile());
}

function publicFolder(folder: string, entries: fs.Dirent[]): string | undefined {
  // A symlink cannot grant access to another directory.
  return entries.some(entry => entry.name === "public" && entry.isDirectory()) ? path.join(folder, "public") : undefined;
}

function folderUrl(dir: string): string {
  const url = pathToFileURL(dir);
  url.pathname = url.pathname.replace(/\/*$/, "/");
  return url.href;
}

export function urlContext(baseDir: string | undefined, _discoverRoot = true, refresh = false): UrlContext {
  if (!baseDir) return { blockUnbasedResources: true };
  baseDir = path.resolve(baseDir);
  const cached = roots.get(baseDir);
  if (!refresh && cached && cached.expires > Date.now()) return cached.context;
  let root: string | undefined;
  let publicDir: string | undefined;
  for (const ancestor of ancestors(baseDir)) {
    try {
      const entries = fs.readdirSync(ancestor, { withFileTypes: true });
      publicDir ??= publicFolder(ancestor, entries);
      if (projectRoot(entries)) { root = ancestor; break; }
    } catch { /* A missing directory may still have a project ancestor. */ }
  }
  const context = { baseUrl: folderUrl(baseDir), ...(root ? { rootUrl: folderUrl(root) } : {}), ...(publicDir ? { publicUrl: folderUrl(publicDir) } : {}) };
  if (roots.size >= 128) roots.delete(roots.keys().next().value!);
  roots.set(baseDir, { expires: Date.now() + ROOT_TTL_MS, context });
  return context;
}

/** Resolve current grants for main-process actions that use local files. */
export function documentAuthorizationContext(file: string | null, logicalPath?: string): DocumentUrlContext {
  const folder = file ? path.dirname(file) : undefined;
  const urls = urlContext(folder, true, true);
  const openedFolder = logicalPath ? path.dirname(logicalPath) : undefined;
  return folder && openedFolder && openedFolder !== folder ? { ...urls, openedBaseUrl: folderUrl(openedFolder) } : urls;
}

/** The same roots used by the resolver, discovered without blocking an Electron request. */
export async function resourceRoots(baseDir: string): Promise<string[]> {
  let root = baseDir;
  let publicDir: string | undefined;
  for (const ancestor of ancestors(baseDir)) {
    try {
      const entries = await fs.promises.readdir(ancestor, { withFileTypes: true });
      publicDir ??= publicFolder(ancestor, entries);
      if (projectRoot(entries)) { root = ancestor; break; }
    } catch { /* A missing directory may still have a project ancestor. */ }
  }
  const [canonicalRoot, canonicalPublic] = await Promise.all([
    fs.promises.realpath(root).catch(() => null),
    publicDir ? canonicalPublicFolder(publicDir) : null,
  ]);
  return [canonicalRoot, canonicalPublic].filter(folder => folder !== null);
}

async function canonicalPublicFolder(folder: string): Promise<string | null> {
  try {
    const [parent, publicDir] = await Promise.all([fs.promises.realpath(path.dirname(folder)), fs.promises.realpath(folder)]);
    // An entry can change between directory discovery and realpath.
    return path.relative(parent, publicDir) === "public" ? publicDir : null;
  } catch { return null; }
}

export function isInsideFolder(folder: string, file: string): boolean {
  const relative = path.relative(folder, file);
  return !!relative && relative !== ".." && !relative.startsWith(".." + path.sep) && !path.isAbsolute(relative);
}

export async function containedLocalFile(url: string, context: DocumentUrlContext): Promise<string> {
  let rootUrl = containedFileRoot(url, context);
  const { baseUrl, openedBaseUrl } = context;
  // An opened folder spelling can address the same directory under the canonical grant.
  if (!rootUrl && baseUrl && openedBaseUrl && containedFileRoot(url, { baseUrl: openedBaseUrl })) {
    const openedFolder = await fs.promises.realpath(fileURLToPath(openedBaseUrl));
    if (openedFolder === path.resolve(fileURLToPath(baseUrl))) rootUrl = containedFileRoot(baseUrl, context);
  }
  if (!rootUrl) throw new Error("Local file is outside the document root.");
  const folder = fileURLToPath(rootUrl);
  const [file, root] = await Promise.all([
    fs.promises.realpath(fileURLToPath(url)),
    rootUrl === context.publicUrl ? canonicalPublicFolder(folder) : fs.promises.realpath(folder),
  ]);
  if (!root || !isInsideFolder(root, file)) throw new Error("Local file is outside the document root.");
  return file;
}

// Route discovery reads filenames only and never evaluates project configuration.
export async function astroProjectRoot(context: UrlContext): Promise<string | null> {
  if (!context.rootUrl) return null;
  try {
    const root = fileURLToPath(context.rootUrl);
    const entries = await fs.promises.readdir(root, { withFileTypes: true });
    if (entries.some(entry => /^astro\.config\./.test(entry.name) && entry.isFile())) return root;
  } catch { /* An unavailable project is not a local route. */ }
  return null;
}

export async function astroRouteFile(url: string, context: UrlContext, knownRoot?: string | null): Promise<string | null> {
  if (!context.rootUrl || !containedFileRoot(url, context)) return null;
  try {
    const target = fileURLToPath(url);
    const base = context.publicUrl ?? context.rootUrl;
    const route = path.relative(fileURLToPath(base), target);
    if (route === ".." || route.startsWith(".." + path.sep) || path.isAbsolute(route) || path.extname(route)) return null;
    const root = knownRoot === undefined ? await astroProjectRoot(context) : knownRoot;
    if (!root) return null;
    const parts = route.split(path.sep).filter(Boolean);
    const locations = [path.join(root, "src/pages", ...parts)];
    if (parts.length >= 2) locations.unshift(path.join(root, "src/content", ...parts));
    for (const location of locations) for (const suffix of [".md", ".mdx", "/index.md", "/index.mdx"]) {
      const candidate = pathToFileURL(location + suffix).href;
      try {
        const canonical = await containedLocalFile(candidate, { rootUrl: context.rootUrl });
        if (/\.(md|mdx)$/i.test(canonical) && (await fs.promises.stat(canonical)).isFile()) return canonical;
      } catch { /* Missing routes and symlinks outside the project grant no access. */ }
    }
  } catch { /* An unavailable project is not a local route. */ }
  return null;
}
