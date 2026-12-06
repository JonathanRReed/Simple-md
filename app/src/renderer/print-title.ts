function metadataScalar(article: HTMLElement, key: string): string | undefined {
  const rows = article.querySelectorAll("details.frontmatter > .frontmatter-body > table > tbody > tr");
  const row = [...rows].find(row => row.querySelector("th, td")?.textContent?.trim() === key);
  const value = row?.querySelector("td");
  return value && !value.firstElementChild ? value.textContent?.trim() : undefined;
}

/** Keep responsive sizes while selecting artwork for the fixed light output. */
export function selectLightPrintPictures(article: HTMLElement): void {
  for (const source of article.querySelectorAll<HTMLSourceElement>("picture > source[media]")) {
    source.media = source.media.replace(/\(\s*prefers-color-scheme\s*:\s*(light|dark)\s*\)/gi, (_term, scheme: string) =>
      scheme.toLowerCase() === "light" ? "(width >= 0px)" : "(width < 0px)");
  }
}

export function printLanguage(article: HTMLElement): string | undefined {
  const value = metadataScalar(article, "lang") || metadataScalar(article, "language");
  if (!value || value.length > 64) return;
  try {
    const locale = new Intl.Locale(value);
    const known = new Intl.DisplayNames(["en"], { type: "language", fallback: "none" });
    if (known.of(locale.language)) return locale.baseName;
  } catch { /* An invalid language leaves the document default in place. */ }
}

/** The metadata title belongs in print, where the metadata disclosure is hidden. */
export function addPrintTitle(article: HTMLElement, doc: { title: string; text: string }): void {
  if (!/^\uFEFF?---(?:\r\n|[\r\n])/.test(doc.text) || article.querySelector("h1")) return;
  // A valid metadata title is already resolved by the shared renderer.
  if (metadataScalar(article, "title") !== doc.title) return;
  const heading = document.createElement("h1");
  heading.textContent = doc.title;
  article.prepend(heading);
}
