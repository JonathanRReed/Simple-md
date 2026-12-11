import { describe, expect, test } from "bun:test";
import { extractSectionMarkdown } from "../src/shared/section-slice";
import { renderBlocks } from "../src/main/markdown";

describe("extractSectionMarkdown", () => {
  test("extracts ATX H1 through H6 sections and stops at equal or higher headings", () => {
    const doc = [
      "# Heading 1",
      "Intro paragraph.",
      "",
      "## Heading 2",
      "Level 2 body.",
      "",
      "### Heading 3",
      "Level 3 body.",
      "",
      "#### Heading 4",
      "Level 4 body.",
      "",
      "##### Heading 5",
      "Level 5 body.",
      "",
      "###### Heading 6",
      "Level 6 body.",
      "",
      "## Sibling 2",
      "Sibling body.",
      "",
      "# Next Top",
      "Final body.",
    ].join("\n");

    expect(extractSectionMarkdown(doc, 0)).toBe(doc.split("\n").slice(0, 20).join("\n"));
    expect(extractSectionMarkdown(doc, 3)).toBe(doc.split("\n").slice(3, 17).join("\n"));
    expect(extractSectionMarkdown(doc, 6)).toBe(doc.split("\n").slice(6, 17).join("\n"));
    expect(extractSectionMarkdown(doc, 9)).toBe(doc.split("\n").slice(9, 17).join("\n"));
    expect(extractSectionMarkdown(doc, 12)).toBe(doc.split("\n").slice(12, 17).join("\n"));
    expect(extractSectionMarkdown(doc, 15)).toBe("###### Heading 6\nLevel 6 body.");
    expect(extractSectionMarkdown(doc, 18)).toBe("## Sibling 2\nSibling body.");
    expect(extractSectionMarkdown(doc, 21)).toBe("# Next Top\nFinal body.");
  });

  test("ignores heading-like lines inside backtick and tilde fenced code blocks of matching length", () => {
    const doc = [
      "## Code Section",
      "",
      "```bash",
      "# comment inside backtick fence",
      "## another comment",
      "```",
      "",
      "````markdown",
      "```",
      "# still inside 4-backtick fence",
      "````",
      "",
      "~~~~python",
      "~~~",
      "# still inside 4-tilde fence",
      "~~~~",
      "",
      "After fences.",
      "",
      "## Next Section",
      "Done.",
    ].join("\n");

    expect(extractSectionMarkdown(doc, 0)).toBe(doc.split("\n").slice(0, 18).join("\n"));
  });

  test("handles Setext H1 and H2 headings as both start and stop boundaries", () => {
    const doc = [
      "Top Title",
      "=========",
      "",
      "Paragraph under top.",
      "",
      "---",
      "",
      "Sub Section",
      "-----------",
      "",
      "Sub body.",
      "",
      "Another Sub",
      "---",
      "",
      "Another sub body.",
      "",
      "Second Top",
      "===",
      "",
      "End.",
    ].join("\n");

    expect(extractSectionMarkdown(doc, 0)).toBe(doc.split("\n").slice(0, 16).join("\n"));
    expect(extractSectionMarkdown(doc, 7)).toBe("Sub Section\n-----------\n\nSub body.");
    expect(extractSectionMarkdown(doc, 12)).toBe("Another Sub\n---\n\nAnother sub body.");
    expect(extractSectionMarkdown(doc, 17)).toBe("Second Top\n===\n\nEnd.");
  });

  test("does not mistake a thematic break after a blank line for a Setext heading", () => {
    const doc = [
      "## Section",
      "",
      "Before rule.",
      "",
      "---",
      "",
      "After rule.",
      "",
      "## Next",
    ].join("\n");

    expect(extractSectionMarkdown(doc, 0)).toBe([
      "## Section",
      "",
      "Before rule.",
      "",
      "---",
      "",
      "After rule.",
    ].join("\n"));
  });

  test("preserves CRLF and CR line endings and respects UTF-8 BOM", () => {
    const crlf = "\uFEFF# First\r\n\r\nLine 1\r\nLine 2\r\n\r\n\r\n# Second\r\nEnd\r\n\r\n";
    expect(extractSectionMarkdown(crlf, 0)).toBe("# First\r\n\r\nLine 1\r\nLine 2");
    expect(extractSectionMarkdown(crlf, 6)).toBe("# Second\r\nEnd");

    const cr = "# Alpha\r\rBody\r\r# Beta\rTail\r";
    expect(extractSectionMarkdown(cr, 0)).toBe("# Alpha\r\rBody");
    expect(extractSectionMarkdown(cr, 4)).toBe("# Beta\rTail");
  });

  test("handles EOF, trailing blank lines, and empty sections", () => {
    expect(extractSectionMarkdown("# Only Heading\n\n\n   \n", 0)).toBe("# Only Heading");
    expect(extractSectionMarkdown("# Empty\n\n# Next\nBody", 0)).toBe("# Empty");
    expect(extractSectionMarkdown("Setext Empty\n=====\n\n# Next", 0)).toBe("Setext Empty\n=====");
  });

  test("returns null for out-of-range or non-heading lines", () => {
    const doc = "# Real Heading\n\nPlain paragraph\n\n- list item\n\n    # indented code\n\n---\n";
    expect(extractSectionMarkdown(doc, -1)).toBeNull();
    expect(extractSectionMarkdown(doc, 1.5)).toBeNull();
    expect(extractSectionMarkdown(doc, 99)).toBeNull();
    expect(extractSectionMarkdown(doc, 1)).toBeNull();
    expect(extractSectionMarkdown(doc, 2)).toBeNull();
    expect(extractSectionMarkdown(doc, 4)).toBeNull();
    expect(extractSectionMarkdown(doc, 6)).toBeNull();
    expect(extractSectionMarkdown(doc, 8)).toBeNull();
  });

  test("matches rendered block sourceRange[0] offsets in documents with frontmatter", async () => {
    const doc = [
      "---",
      "title: Spec",
      "---",
      "",
      "# Overview",
      "",
      "Summary text.",
      "",
      "## Details",
      "",
      "Detail text.",
      "",
      "# Appendix",
      "",
      "Notes.",
    ].join("\n");
    const rendered = await renderBlocks(doc, "/tmp/spec.md");
    const overviewBlock = rendered.blocks.find(b => b.html.includes("Overview"))!;
    const detailsBlock = rendered.blocks.find(b => b.html.includes("Details"))!;
    expect(extractSectionMarkdown(doc, overviewBlock.sourceRange[0])).toBe(
      "# Overview\n\nSummary text.\n\n## Details\n\nDetail text.",
    );
    expect(extractSectionMarkdown(doc, detailsBlock.sourceRange[0])).toBe(
      "## Details\n\nDetail text.",
    );
  });
});
