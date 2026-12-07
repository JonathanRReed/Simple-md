import { expect, test } from "bun:test";
import { documentThemes } from "../src/shared/themes";
import { configSchema } from "../src/shared/config-schema";
import { renderMarkdown } from "../src/main/markdown";
import { contrast } from "../src/shared/theme-contrast";
for (const theme of documentThemes) test(`${theme.label}: body, links, quotes, code, tables, selection and syntax meet AA`, () => {
  for (const background of [theme.background, theme.codeBackground, theme.tableBackground, theme.selectionTint]) {
    for (const foreground of [theme.foreground, theme.muted, theme.link]) {
      expect(contrast(foreground, background), `${foreground} on ${background}`).toBeGreaterThanOrEqual(4.5);
    }
  }
  // Extremes bound the luminance of the OS accent contribution to selection.
  for (const accent of ["#000000", "#ffffff", "#007aff", "#ffcc00"]) {
    const mixed = "#" + [1, 3, 5].map(start => Math.round(parseInt(accent.slice(start, start + 2), 16) * .12 + parseInt(theme.selectionTint.slice(start, start + 2), 16) * .88).toString(16).padStart(2, "0")).join("");
    expect(contrast(theme.foreground, mixed), `selected text on ${mixed}`).toBeGreaterThanOrEqual(4.5);
  }
  for (const foreground of Object.values(theme.syntax)) {
    for (const background of [theme.background, theme.codeBackground]) expect(contrast(foreground, background), `${foreground} on ${background}`).toBeGreaterThanOrEqual(4.5);
  }
});
test("theme schema choices all name token files with the right appearance", () => {
  for (const appearance of ["light", "dark"] as const) for (const id of configSchema[`theme-${appearance}`].options) {
    expect(documentThemes.find(theme => theme.id === id)?.appearance).toBe(appearance);
  }
});
test("Shiki emits semantic theme tokens, so changing palettes requires no parse or highlight", async () => {
  const rendered = await renderMarkdown('```typescript\nconst answer = "hello"; // comment\n```');
  expect(rendered.html).toContain("var(--smd-token-keyword)");
  expect(rendered.html).toContain("var(--smd-token-comment)");
  expect(rendered.html).toContain("var(--smd-token-string");
});

const readerCss = await Bun.file(new URL("../src/renderer/style.css", import.meta.url)).text();
const staticCss = await Bun.file(new URL("../src/shared/static-theme.css", import.meta.url)).text();
function cssRule(css: string, selector: string): string {
  const start = css.indexOf(selector + " {");
  expect(start, selector).toBeGreaterThanOrEqual(0);
  return css.slice(start + selector.length + 2, css.indexOf("}", start));
}
function opacityFor(selector: string): number {
  return Number(/(?:^|;)\s*opacity:\s*([.\d]+)/.exec(cssRule(readerCss, selector))?.[1] ?? 1);
}
function blend(foreground: string, background: string, opacity: number): string {
  return "#" + [1, 3, 5].map(i => {
    const a = parseInt(foreground.slice(i, i + 2), 16);
    const b = parseInt(background.slice(i, i + 2), 16);
    return Math.round(a * opacity + b * (1 - opacity)).toString(16).padStart(2, "0");
  }).join("");
}

for (const theme of documentThemes) test(`${theme.label}: document controls, outline, change marks and code labels meet AA`, () => {
  for (const selector of [
    ".outline-strip > span",
    ".outline-rail:is(:hover, :focus-within) .outline-strip > span",
    '.outline-strip[data-in-view="true"] > span',
    '.outline-rail:is(:hover, :focus-within) .outline-strip[data-in-view="true"] > span',
    ".outline-viewport",
    ".outline-rail:is(:hover, :focus-within) .outline-viewport",
  ]) {
    expect(contrast(blend(theme.foreground, theme.background, opacityFor(selector)), theme.background), selector).toBeGreaterThanOrEqual(3);
  }
  expect(contrast(blend(theme.muted, theme.codeBackground, opacityFor(".code-block[data-lang]::after")), theme.codeBackground)).toBeGreaterThanOrEqual(4.5);
  expect(cssRule(readerCss.slice(readerCss.indexOf("/* Document theme and typography tokens.")), "#stage")).toContain("--control-border: var(--muted)");
  for (const background of [theme.background, theme.codeBackground, theme.tableBackground]) {
    for (const foreground of [theme.muted, theme.link, theme.syntax.keyword]) {
      expect(contrast(foreground, background), `${foreground} on ${background}`).toBeGreaterThanOrEqual(3);
    }
  }
});

test("static preview text and links meet AA on light and dark page and code surfaces", () => {
  for (const [selector, codeColor, opacity] of [
    [":root", "#14141e", .04],
    [':root:not([data-theme="light"])', "#ffffff", .05],
  ] as const) {
    const rule = cssRule(staticCss, selector);
    const color = (token: string) => new RegExp(`--${token}: (#[0-9a-f]{6})`).exec(rule)![1]!;
    const page = color("bg");
    for (const surface of [page, blend(codeColor, page, opacity)]) {
      for (const token of ["fg", "muted", "accent", "tok-keyword", "tok-string", "tok-number", "tok-comment", "tok-name", "tok-type"]) {
        expect(contrast(color(token), surface), `${selector} ${token} on ${surface}`).toBeGreaterThanOrEqual(4.5);
      }
    }
  }
});
