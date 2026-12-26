# SimpleMD 0.5.0 parity checklist

Check the Apple Silicon Mac app first. Keep each ID when the implementation changes. Record works, partly, Blood can't yet or not started. Rows marked later: other platform belong to Windows or Linux.

Paths start at the repository root. Each evidence cell gives implementation files first, then old tests. Some rows isolate a regression within a broader action. The counts measure checks, not independent menu items. Use generated files and disposable profiles. Use --headless-render for pictures.

The baseline includes `README.md`, `app/README.md`, `ROADMAP.md`, `docs/PLAN.md`, `docs/cli.md`, `docs/config.example`, `docs/config.md`, `docs/release.md`, `docs/reports/gpu-memory.md`, `docs/reports/m1-security-benchmarks.json`, `docs/reports/m1-security.md`, `docs/reports/m3-memory-tray.json`, `docs/reports/m3-memory-tray.md`, `docs/reports/m5-window-chrome.md`, `docs/reports/m6-cold-launch-verification.md`, `docs/reports/m6-workflow-verification.md`, `docs/specs/change-highlights.md`, `docs/specs/cli-ipc.md`, `docs/specs/perf-harness.md`, `docs/specs/quick-look.md`, `docs/specs/sanitizer.md`, `docs/specs/tab-design.md`, `docs/specs/windows-preview.md`. Release requirements and benchmark targets are not pass results.

## Reading and rendering

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| READ-01 | Open Markdown in Read by default. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-02 | Highlight supported code fences with Shiki. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-03 | Copy a fence without its delimiters. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-04 | Render inline math with KaTeX. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-05 | Render display math with KaTeX. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-06 | Render supported Mermaid diagrams with Pele. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-07 | Offer Copy Source when math fails. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-08 | Offer Copy Source when diagrams fail. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-09 | Show alt text for missing images. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-10 | Distinguish blocked images from missing ones. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture | not started |
| READ-11 | Scroll wide tables within their own bounds. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-12 | Keep headers visible in tall tables. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-13 | Cycle sortable headers through ascending, descending and original order without editing source. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-14 | Ignore link clicks inside sortable headings. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-15 | Leave single-row tables unsorted. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-16 | Sort numbers with thousands separators numerically. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-17 | Sort percentages numerically. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-18 | Normalize durations from ns through days before sorting. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-19 | Compare decimal and binary byte sizes by value. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-20 | Use natural case-insensitive order for text. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-21 | Keep empty cells last in both directions. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-22 | Copy TSV in the displayed order. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-23 | Replace embedded tabs and newlines with spaces in TSV. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-24 | Emit empty fields beneath or beside spanning cells. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-25 | Open a loaded image at Enter in Read or the split preview. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-26 | Follow a linked image at Enter and view it at Option+Enter. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-27 | Cycle images with Left and Right. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-28 | Offer actual pixel size. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-29 | Zoom through 25, 50, 75, 100, 125, 150, 200, 300 and 400 percent. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-30 | Reset to fit with 0. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-31 | Restore focus and scroll on Escape. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-32 | Open a diagram in a zoomable viewer. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture | not started |
| READ-33 | Preserve the SVG viewBox while assigning unique IDs. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture | not started |
| READ-34 | Show diagram dimensions. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture | not started |
| READ-35 | Show the diagram caption. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture | not started |
| READ-36 | Show a note after 100 ms of hover intent. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-37 | Show a note on reference focus. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-38 | Allow 180 ms to cross into the popup. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-39 | Dismiss the note with Escape. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-40 | Activate a reference to jump to the note. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Headless picture | not started |
| READ-41 | Show prose word count in the footer. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-42 | Show prose character count. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-43 | Recompute reading statistics after 350 ms of idle time. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-44 | Count the selection separately. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-45 | Exclude frontmatter, fenced and indented code, import lines, markup and link destinations. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-46 | Stop full prose counts above 2,000,000 characters. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-47 | Copy a diagram as SVG with its namespace and viewBox. | `app/src/renderer/diagrams.ts` `app/src/renderer/read-image-view.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture | not started |
| READ-48 | Omit diagram controls from printed output. | `app/src/renderer/diagrams.ts` `app/src/renderer/read-image-view.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture | not started |
| READ-49 | Count inline code as prose. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-50 | Round reading time up at 230 words per minute with a minimum of one minute. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-51 | Collapse frontmatter initially. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture | not started |
| READ-52 | Expand metadata on summary click. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture | not started |
| READ-53 | Contain wide nested values within the article. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture | not started |
| READ-54 | Preserve image aspect ratio during layout. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture | not started |
| READ-55 | Invoke Read / Edit with Command+E. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-56 | Invoke Read with Command+Option+0. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-57 | Invoke Zoom In with Command+=. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-58 | Invoke Zoom Out with Command+-. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-59 | Invoke Actual Size with Command+0. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-60 | Invoke Live Preview with Command+Option+1. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-61 | Invoke Side by side with Command+Option+2. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-62 | Invoke Source with Command+Option+3. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| READ-63 | Document titles use metadata, then the first visible H1, then the filename. | `app/src/shared/document-title.ts` `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/document-title.test.ts` | Headless picture | not started |
| READ-64 | Export names preserve title punctuation and cannot create path components. | `app/src/shared/document-title.ts` `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/document-title.test.ts` | Headless picture | not started |
| READ-65 | A leading byte order mark does not break frontmatter. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-66 | Emit disabled task checkboxes until the interactive reader binds their controls. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-67 | Render an alert as a labeled block instead of an ordinary quote. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-68 | Unknown languages fall back to plain code. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-69 | Curated language aliases highlight cleanly via lazy Shiki grammars. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-70 | Mermaid fences are left for the diagram renderer. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-71 | Raw HTML is carried as author content for DOM sanitization. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-72 | Javascript: links are not linked. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-73 | KaTeX cannot emit active links. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-74 | Code fence info strings are escaped in the label. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-75 | Relative images resolve against the document folder. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-76 | Encoded reserved filename characters are not encoded twice. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-77 | Preserve remote image URLs when remote images are enabled. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-78 | Unsaved documents emit no relative image path. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-79 | Duplicate headings retain their resolved suffixes across cache hits. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-80 | Inserting a duplicate updates a heading whose source did not change. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-81 | Reference destination edits invalidate resolved links and images. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-82 | Footnote numbering and definitions follow the full document. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-83 | Footnote sections stay balanced inside a single patchable block. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-84 | Editing one ordinary block preserves unrelated block keys. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-85 | A stalled clock cannot leave truncated highlighting in the caches. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture | not started |
| READ-86 | Every editor surface puts the end of the metadata block in the same place, at any length. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture | not started |
| READ-87 | Documents without a closed block have no metadata. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture | not started |
| READ-88 | The cached boundary equals a fresh scan after every edit, and ordinary typing reads no lines. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture | not started |
| READ-89 | An edited dash fence starts and ends the editor metadata fold. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture | not started |
| READ-90 | A single-word footnote definition has the same Live styling as its reference. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture | not started |
| READ-91 | Read, Live, block commands and task ordinals agree about leading YAML. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture | not started |
| READ-92 | Selection uses original parser ranges, including selections inside code and YAML. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-93 | Rendered selection counts literal prose without reparsing it as Markdown. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-94 | Reference-link labels are destinations rather than prose. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-95 | Footnote labels use the same approximate Markdown count as other prose. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-96 | Emoji and other astral characters count once each. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-97 | Incremental prose count cache matches fresh full count across edits and selections. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture | not started |
| READ-98 | Keep a space between component labels and subsequent text in static output. | `app/src/renderer/author-html.ts` `app/src/shared/static-assets.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture | not started |
| READ-99 | Renderer retains code DOM and protects lazy diagram generations. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/renderer-behavior.test.ts` | Headless picture | not started |

## GitHub fidelity

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| GH-01 | Render the five GitHub alert types NOTE, TIP, IMPORTANT, WARNING and CAUTION. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-02 | Give duplicate heading slugs numeric suffixes starting at -1. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-03 | Render task list controls. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-04 | Preserve nested Markdown inside details disclosures. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-05 | Resolve light-only and dark-only image fragments against appearance. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-06 | Select picture sources for the active color scheme. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-07 | Preserve encoded equals signs in bare query strings. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture | not started |
| GH-08 | Compare normalized rendering with the pinned README corpus. | `app/src/shared/render-core.ts`<br>`app/test/corpus.test.ts` | Data-driven test | not started |
| GH-09 | Render the GitHub fixture set through the browser harness for comparison. | `app/src/shared/render-core.ts`<br>`app/test/dom-runner.ts` `app/test/github-fidelity-dom.test.ts` | Headless picture | not started |
| GH-10 | GitHub corpus reports semantic gaps without refreshing references. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/corpus.test.ts` | Headless picture | not started |
| GH-11 | File-page extraction accepts article and embedded richText, rejects missing or truncated content. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/corpus.test.ts` | Headless picture | not started |
| GH-12 | Preserve picture media queries during sanitization. | `app/src/shared/render-core.ts`<br>`app/test/github-fidelity-dom.test.ts` | Headless picture | not started |
| GH-13 | GFM keeps punctuation and recognizes www and extended email without fuzzy domains. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-14 | Single and double tilde delimiters pair by length and leave longer runs literal. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-15 | GFM table cells preserve Unicode space, escaped pipes and padding. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-16 | Parsed heading text uses github-slugger Unicode and collision rules. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-17 | Unicode emoji expand from GitHub aliases while code and custom images stay text. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-18 | All GitHub math forms render with source annotations and isolated macros. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-19 | Double-dollar math followed by text at the start of a paragraph stays text, as on GitHub. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-20 | References share URL resolution and footnotes preserve first-use order and repeated backrefs. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-21 | Frontmatter becomes inert GitHub tables with bounded YAML aliases and escaped values. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-22 | Plain-delimited TeX preserves escaped currency symbols. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-23 | Escaped-dollar math keeps paired emphasis delimiters as TeX. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-24 | Escaped-dollar math cannot consume a Markdown link or code span. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-25 | Bare URLs retain query entities and leave closing quotes outside the anchor. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-26 | An encoded equals sign stays in a bare URL query. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-27 | An unsupported XMPP address stays literal. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-28 | GFM table cells retain Unicode spaces inside parsed containers. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-29 | A heading with the footnote label text keeps a distinct fragment. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-30 | Warm footnote blocks use the current document's label ID. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-31 | A math fence with extra info retains its ordinary code controls. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-32 | GitHub file previews recognize space-padded frontmatter fences. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Headless picture | not started |
| GH-33 | Inline math preserves candidate order as mixed plain and code spans scale. | `app/src/shared/github-math.ts` `app/src/shared/render-core.ts`<br>`app/test/github-math-scaling.test.ts` | Headless picture | not started |
| GH-34 | Static fixtures match direct imports across repeated and reversed render orders. | `app/src/shared/render-browser.ts` `app/src/shared/render-core.ts`<br>`app/test/render-highlighting.test.ts` | Headless picture | not started |

## MDX

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| MDX-01 | Keep JSX components inert. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-02 | Never evaluate expressions. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-03 | Never execute imports or exports. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-04 | Show escaped source with "Nested MDX shown as source" beyond 128 nested JSX elements. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-05 | Keep the fallback source editable. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-06 | Parse MDX ranges without building a preview for Source edits. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-07 | Parse ranges without a full preview for Live edits. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-08 | Render MDX in Side by side. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-09 | Use JSX comments for Command+/ in MDX. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-10 | Open uppercase .MDX for editing and return to Read. | `app/src/renderer/editor.ts`<br>`app/test/editor-regressions.js` `app/test/editor-smoke.ts` | Data-driven test | not started |
| MDX-11 | Match development MDX ranges in production builds. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/bundle-production.test.ts` | Data-driven test | not started |
| MDX-12 | Frontmatter and MDX reuse parser source ranges. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/block-changes.test.ts` | Data-driven test | not started |
| MDX-13 | In each theme, MDX and alert titles meet 4.5:1 in both reading styles. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/daily-driver-logic.test.ts` | Data-driven test | not started |
| MDX-14 | The comment command writes valid MDX in an MDX document and HTML comments elsewhere. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| MDX-15 | Opening the editor does not load markdown-it or the MDX parser. | `app/src/shared/mdx-preview.ts`<br>`app/test/editor-closure.test.ts` | Data-driven test | not started |
| MDX-16 | Tab snapshots retain folds and MDX ranges mapped to the current text. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/editor-history.test.ts` | Data-driven test | not started |
| MDX-17 | A tab that comes back keeps its folds and has MDX ranges for its current text. | `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| MDX-18 | An inline MDX expression or element does not stop formatting its line. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/inline-commands.test.ts` | Data-driven test | not started |
| MDX-19 | Bold skips MDX imports and JSX lines while formatting Markdown children. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/inline-commands.test.ts` | Data-driven test | not started |
| MDX-20 | Real Live math widgets use Read extraction and reject code, metadata, destinations and MDX. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/live-widget-state.test.ts` | Data-driven test | not started |
| MDX-21 | MDX heading fragments use visible text inside static JSX. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/local-links.test.ts` | Data-driven test | not started |
| MDX-22 | Only .mdx files are preprocessed. | `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/markdown.test.ts` | Data-driven test | not started |
| MDX-23 | Hides multiline ESM and comments, preserving ordinary Markdown and code fences. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-24 | Renders nested and inline components with Markdown children and escaped expression tokens. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-25 | Component blocks retain the complete original source range. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-26 | Multiline inline JSX and expressions keep their surrounding paragraph. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-27 | Lowercase HTML uses author nodes with static attributes only and no className mapping. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-28 | Style and script bodies disappear, and attributes cannot spoof app markup. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-29 | Incomplete MDX exposes an escaped failing range and recovers after closing. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-30 | Frontmatter stays visible as metadata with BOM and bare CR line endings. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-31 | Maps BOM, CRLF, bare CR and astral source offsets to CodeMirror positions. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-32 | Render math in MDX exactly as in Markdown. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-33 | Math inside components preserves expressions outside math and source positions. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test | not started |
| MDX-34 | Parses a synthetic Astro post without executing or removing its source. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-35 | ESM includes multiline imports and exports at their exact positions. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-36 | Tag and attribute names and attribute expressions come from tokens. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-37 | Nested components, lowercase HTML, and fragments have complete element ranges. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-38 | Frontmatter, inline code, and backtick and tilde fences are not MDX. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-39 | Math keeps exact offsets without consuming JSX attributes, ESM, escapes or code. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-40 | Comments preserve content and do not confuse strings, code, or JSX attributes. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-41 | BOM, CRLF, bare CR, astral characters, and no final newline keep UTF-16 offsets. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-42 | Invalid and incomplete input returns completed ranges and an escaped-source error span. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-43 | Truncated input never throws. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test | not started |
| MDX-44 | Maps source ranges, lines, and highlights through insertions before and inside MDX. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test | not started |
| MDX-45 | Typing plain prose immediately adjacent to a JSX tag is not swallowed into the MDX span. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test | not started |
| MDX-46 | Deletion removes empty ranges and a reparse replaces stale ranges. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test | not started |
| MDX-47 | Nested range membership covers the outer children and works without an extension. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test | not started |
| MDX-48 | Simultaneous changes and replacement ranges use the new document coordinates. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test | not started |
| MDX-49 | Plain Markdown is counted without loading the MDX parser. | `app/src/shared/prose-count.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/prose-count.test.ts` | Data-driven test | not started |
| MDX-50 | MDX syntax is skipped and the Markdown inside an element is still checked. | `app/src/renderer/mdx-syntax.ts` `app/src/renderer/spelling.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/spelling-scope.test.ts` | Data-driven test | not started |
| MDX-51 | Static output supports MDX, file URLs, escaped paths and granted project roots. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/static-html.test.ts` | Data-driven test | not started |
| MDX-52 | MDX tasks skip inert ESM and expressions and include component children. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/tasks.test.ts` | Data-driven test | not started |
| MDX-53 | Task toggling leaves an incomplete MDX expression alone. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Data-driven test | not started |

## Find

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| FIND-01 | Search literal text case-insensitively by default. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-02 | Toggle Match case independently. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-03 | Toggle regular expressions. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-04 | Reject patterns longer than 512 characters. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-05 | Spend at most 2,000,000 units preparing regex search, charging text length plus 16 per visited node. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-06 | Apply one 750 ms deadline across collection, matching and highlights. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-07 | Report more than 5,000 regex matches. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-08 | Retire the regex worker after 10 seconds idle. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-09 | Restore the current match when reopening the same query. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-10 | Reuse the closed query with Command+G. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-11 | Reveal matches inside closed disclosures. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-12 | Display the current result and total. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-13 | Use Command+Option+E to put selected text on the Mac Find pasteboard. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-14 | Find the previous match with Command+Shift+G. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-15 | Open Find and Replace with Command+Option+F while editing. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-16 | Replace the current match. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-17 | Replace all matches. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-18 | Route undo to the focused Find field. | `app/src/renderer/pane.ts` `app/src/renderer/read-search.ts`<br>`app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-19 | Prevent formatting the retained document selection while Find has focus. | `app/src/renderer/pane.ts` `app/src/renderer/read-search.ts`<br>`app/test/daily-driver-dom.test.ts` | Data-driven test | not started |
| FIND-20 | Match literal text across inline formatting boundaries. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-21 | Normalize whitespace in prose searches. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-22 | Keep whitespace literal in code searches. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-23 | Restore Read focus on Escape. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-24 | Keep the Find field focused while typing. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-25 | Retain the regex toggle across sessions. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-26 | Keep highlights clear of the floating Find bar. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-27 | Native Find menu commands reach the renderer. | `app/src/renderer/read-search.ts`<br>`app/test/daily-driver-menu.test.ts` | Data-driven test | not started |
| FIND-28 | Fold All Sections preserves text and Find reveals its selected match. | `app/src/renderer/folding.ts` `app/src/renderer/read-search.ts`<br>`app/test/folding.test.ts` | Data-driven test | not started |
| FIND-29 | Remember Match case when reopening Find. | `app/src/renderer/app.ts` `app/src/renderer/motion.ts` `app/src/renderer/settings.ts` `app/src/renderer/read-search.ts`<br>`app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| FIND-30 | Reveal Read Find results without changing the original Markdown. | `app/src/renderer/pane.ts` `app/src/main/markdown.ts` `app/src/renderer/read-search.ts`<br>`app/test/r2-reading.test.ts` | Data-driven test | not started |
| FIND-31 | Read history, Find and code copy survive interaction with a mounted document. | `app/src/main/markdown.ts` `app/src/renderer/read-search.ts`<br>`app/test/read-interaction-dom.test.ts` | Data-driven test | not started |
| FIND-32 | Highlight every matching range inside the active Read pane. | `app/src/main/markdown.ts` `app/src/renderer/read-search.ts`<br>`app/test/ux-app.test.ts` | Data-driven test | not started |

## Outline and navigation

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| NAV-01 | Open Outline from the pane footer. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-02 | Mark the current heading. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-03 | Sample at most 120 heading markers on the rail. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-04 | Display levels 1 through 3 on the rail by default. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-05 | Show viewport position on the rail. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-06 | Jump to a heading with Enter or Space. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-07 | Move rail focus with Up, Down, Home and End. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-08 | Copy a heading link from an outline result with Command+Shift+C. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-09 | Open local Markdown links inside the app. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-10 | Reveal enclosing disclosures when jumping to a heading. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-11 | Show destinations in the footer on hover or focus. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-12 | Show local destinations relative to the document. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-13 | Copy a heading link from its button. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-14 | Offer repository-relative heading links inside Git. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-15 | Restore the prior location on Back. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-16 | Revisit it on Forward. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| NAV-17 | Sample up to 24 blocks without headings. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-18 | Use the shallowest headings if all exceed the configured depth. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-19 | Open Tasks from footer progress. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test | not started |
| NAV-20 | Label Read tasks Open or Done with up to 120 characters from the first line. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test | not started |
| NAV-21 | Jump to a selected task. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test | not started |
| NAV-22 | Skip fenced examples in the editor task picker. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test | not started |
| NAV-23 | Copy the link destination. | `app/src/main/context-menu.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/native-context.test.ts` | Data-driven test | not started |
| NAV-24 | Open a local Markdown link in a new tab from its context menu. | `app/src/main/context-menu.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/native-context.test.ts` | Data-driven test | not started |
| NAV-25 | Editor outline labels omit formatting and container marks. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| NAV-26 | Preserve the outline rail in light, dark and forced colors. | `app/src/renderer/outline-rail.ts` `app/src/main/markdown.ts`<br>`app/test/outline-dom.test.ts` | Data-driven test | not started |
| NAV-27 | Outline filters levels, preserves duplicate identities and samples the complete document. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-28 | Outline falls back to the shallowest heading level present when all headings exceed maxLevel. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-29 | Heading-free documents sample block identities, while empty documents have no rail. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-30 | Pointer mapping and viewport geometry clamp endpoints and handle short documents. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test | not started |
| NAV-31 | A reload holds the passage being read, and Next Change shows the changed list item. | `app/src/main/markdown.ts` `app/src/main/incremental-blocks.ts` `app/src/main/block-changes.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/reading-anchor-dom.test.ts` | Data-driven test | not started |
| NAV-32 | Treats boundary matches as stronger than generic contains matches. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-33 | Scores tighter subsequences ahead of looser ones. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-34 | Normalizes queries and returns substring and subsequence highlight indices. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-35 | Caps top-K at zero and sorts equal scores deterministically. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-36 | Supports multi-token space-separated matching and highlights all matched tokens. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-37 | Rewards camelCase boundaries over generic substring matches. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-38 | Falls back to 1-edit transposition/typo matching when subsequence matching fails. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test | not started |
| NAV-39 | Extracts ATX H1 through H6 sections and stops at equal or higher headings. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-40 | Ignores heading-like lines inside backtick and tilde fenced code blocks of matching length. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-41 | Handles Setext H1 and H2 headings as both start and stop boundaries. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-42 | Does not mistake a thematic break after a blank line for a Setext heading. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-43 | Preserves CRLF and CR line endings and respects UTF-8 BOM. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-44 | Handles EOF, trailing blank lines, and empty sections. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-45 | Returns null for out-of-range or non-heading lines. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-46 | Matches rendered block sourceRange[0] offsets in documents with frontmatter. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test | not started |
| NAV-47 | In each theme, document controls, outline, change marks and code labels meet AA. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/themes.test.ts` | Data-driven test | not started |

## Tabs, windows and split panes

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| TAB-01 | Put tabs across the top by default. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-02 | Show full paths in tab tooltips. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-03 | Keep the last seven characters visible in shortened labels. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-04 | Cap ordinary horizontal tabs at 225 px. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-05 | Share an 18 px slot between dirty dot and close control. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-06 | Reserve 27 px of trailing drag space. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-07 | Use a 34 px title bar with 28 px rows. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-08 | Collapse modes to a menu at 600 px or less. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-09 | Hide Aa at 480 px or less. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-10 | Resize the sidebar by dragging. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-11 | Reset it to 180 px on double-click. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-12 | Clamp sidebar width to 140 through 420 px. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-13 | Reveal Zen controls after 80 ms at the 6 px edge. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-14 | Reorder tabs by dragging. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-15 | Cancel a drag with Escape. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand | not started |
| TAB-16 | Focus an existing tab for the same file through a different path. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-17 | Retain the opened alias on the tab. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-18 | Reopen pinned paths lazily after the requested launch file. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-19 | Protect pins from ordinary bulk close. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-20 | Close other unpinned tabs. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-21 | Close unpinned tabs to the right or below. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-22 | Restore the last closed saved path with Command+Shift+T for this session. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-23 | Restore remembered reading position unless given a line or heading. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-24 | Move a tab to a new window. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-25 | Split two document panes left and right. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-26 | Stack two document panes vertically. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-27 | Focus the other pane with Command+Option+Right. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-28 | Return to the last active tab with Command+Shift+F6. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand | not started |
| TAB-29 | Move the pane divider by 4 percentage points per arrow press. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| TAB-30 | Reset pane proportions to 50 percent with Home. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| TAB-31 | List applicable menu commands and shortcuts in the palette. | `app/src/main/menu.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` `app/test/menu-state.test.ts` | By hand | not started |
| TAB-32 | Hide unavailable writing actions in Read. | `app/src/main/menu.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` `app/test/menu-state.test.ts` | By hand | not started |
| TAB-33 | Route commands to the active pane. | `app/src/main/menu.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` `app/test/menu-state.test.ts` | By hand | not started |
| TAB-34 | Scroll overflowing tabs horizontally with a vertical wheel. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-35 | Keep pinned labels stationary while ordinary tabs scroll. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-36 | Separate pinned and scrolling labels by at least 12 px. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-37 | Keep horizontal pins 62 px wide. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` `app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-38 | Reset Zen on relaunch. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` `app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-39 | Show Edited next to the active file in split headers. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` `app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-40 | Invoke New with Command+N. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-41 | Invoke Close Tab with Command+W. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-42 | Invoke Zen Mode with Command+Shift+J. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-43 | Invoke Close Pinned Tab from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-44 | Invoke Next Tab with Command+Shift+]. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-45 | Invoke Previous Tab with Command+Shift+[. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-46 | Invoke Pin Tab from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-47 | Invoke Open with Command+O. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-48 | Invoke New Tab with Command+T. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-49 | Invoke Quit with Command+Q. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-50 | Invoke Cut with Command+X. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-51 | Invoke Copy with Command+C. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-52 | Invoke Paste with Command+V. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-53 | Invoke Select All with Command+A. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-54 | Invoke About SimpleMD from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-55 | Invoke Hide SimpleMD with Command+H. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-56 | Invoke Hide Others with Command+Option+H. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-57 | Invoke Show All from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-58 | Invoke Full Screen with Control+Command+F. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-59 | Invoke Developer Tools with Option+Command+I in development builds only. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-60 | Invoke Minimize with Command+M. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-61 | Invoke Zoom Window from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-62 | Invoke Bring All to Front from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-63 | Active titles, duplicate tab names, middle truncation and split file names stay visible. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/app-chrome.test.ts` | By hand | not started |
| TAB-64 | A typed key rewrites nothing in the window title or the tab bar. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/app-chrome.test.ts` | By hand | not started |
| TAB-65 | Group close protects pins, respects strip order and stops on cancellation. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-66 | Argv opens mixed paths and local URLs in order, decoding file URLs once. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-67 | Native file requests preserve pre-ready events and events arriving during drain. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-68 | Failed native open does not prevent subsequent files from opening. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-69 | CLI batch protocol validates each location, creation flag and request size. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-70 | CLI missing-file drafts write nothing, save to their bound path and reject an intervening file. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-71 | A CLI batch completes once after the final distinct tab closes, including duplicate targets. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-72 | A batch closed during acceptance still sends exactly one final close. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-73 | A bound draft can replace its destination only after an explicit Save As confirmation. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand | not started |
| TAB-74 | Keep editor state attached to the tab when a file moves. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/files-tabs-dom.test.ts` | By hand | not started |
| TAB-75 | The renderer has the saved settings before a prepared document can reach it. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-76 | The launch document is read and sent to the worker before the app waits to become ready. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-77 | Pinned files load beside the launch and never open ahead of the requested document. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-78 | The editor module is preloaded after the first readable paint, never at boot. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-79 | A launch that names a document does not ask the system whether it is a login launch. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-80 | The test driver is not part of the bundle an installed app starts with. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-81 | Main owns the flush while wake is pending or its payload has not mounted. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-82 | Closing a dormant pin uses its main-process buffer. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-83 | Close and quit can settle a clean invalid UTF-8 buffer above the IPC edit limit. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-84 | A watched rewrite above the edit limit is adopted in main and can settle. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-85 | Closing a pin while Wake waits for stat never queues a render after release. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand | not started |
| TAB-86 | Bounds, zoom and document typography do not rebuild native menus. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-87 | Git action follows the document path and stays available after a failed read. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-88 | Recents rebuild app and OS menus while pane mode only rebuilds the app menu. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-89 | Update the View menu when tab placement or collapse changes. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| TAB-90 | Finder opens a real file separately from its CLI draft. | `app/src/main/open-path.ts` `app/src/renderer/app.ts`<br>`app/test/open-path.test.ts` | By hand | not started |
| TAB-91 | Use Source for editor jobs and line targets. | `app/src/shared/open-policy.ts` `app/src/renderer/app.ts`<br>`app/test/open-policy.test.ts` | By hand | not started |
| TAB-92 | A file that is not text is refused by its extension. | `app/src/shared/open-policy.ts` `app/src/renderer/app.ts`<br>`app/test/open-policy.test.ts` | By hand | not started |
| TAB-93 | A slow pin holds up neither the launch document nor the other pins, and order follows the pin list. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand | not started |
| TAB-94 | A missing or unreadable pin is skipped and never rejects the launch. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand | not started |
| TAB-95 | A launch with no document shows the last pin itself and leaves the others for the tab strip. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand | not started |
| TAB-96 | A restored tab joins the strip without taking the pane from the document on screen. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand | not started |
| TAB-97 | Pins persist as app state and restore only existing files in order. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand | not started |
| TAB-98 | Pins stay first, reorder within sections, unpin, and retain active panes. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand | not started |
| TAB-99 | Normal close leaves a pin, switches away and never removes the last pin. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand | not started |
| TAB-100 | Pinned rows and commands use file identity and pin-first keyboard order. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand | not started |
| TAB-101 | Keep the selected ordinary tab visible when the strip overflows. | `app/src/renderer/tab-bar.ts` `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-102 | Edited stays visible in top tabs, sidebar and revealed zen at narrow widths. | `app/src/renderer/tab-bar.ts` `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand | not started |
| TAB-103 | A prepared launch document opens with the saved settings, a restored pin renders only when shown, and panes share one KaTeX stylesheet. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/startup-dom.test.ts` | By hand | not started |
| TAB-104 | Keep compact tabs legible when Zen controls appear. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` | By hand | not started |
| TAB-105 | Duplicate names include enough parent folders to identify the file. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand | not started |
| TAB-106 | Narrow tabs keep the file ending and ellipsize the start. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand | not started |
| TAB-107 | Pinned fragments distinguish shared initials, prefixes, case and duplicate names. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand | not started |
| TAB-108 | Recent files with one name show the folder that differs. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand | not started |
| TAB-109 | Opening and activating tabs retains order and focuses an existing view. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand | not started |
| TAB-110 | Two panes never show one document twice and tab selection focuses its pane. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand | not started |
| TAB-111 | Closing uses a dormant tab, then collapses the pane, then empties the window. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand | not started |
| TAB-112 | In-place navigation preserves the pane identity and tab position. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand | not started |
| TAB-113 | Last active tab toggles across panes and drops closed or replaced tabs. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand | not started |
| TAB-114 | Rows retain order, duplicate folders, dirty state and split pane position. | `app/src/shared/tab-presentation.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-presentation.test.ts` | By hand | not started |
| TAB-115 | Tab navigation follows orientation, wraps, and handles boundaries. | `app/src/shared/tab-presentation.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-presentation.test.ts` | By hand | not started |
| TAB-116 | View toggle shows a sidebar from top tabs and persists collapse separately. | `app/src/shared/tab-presentation.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-presentation.test.ts` | By hand | not started |
| TAB-117 | Sidebar navigation, resize, collapse and live placement preserve the open document. | `app/src/main/markdown.ts` `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/tab-sidebar.test.ts` | By hand | not started |
| TAB-118 | Clamp document split ratios to 20 through 80 percent. | `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| TAB-119 | Save separate horizontal and vertical ratios. | `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| TAB-120 | Reset the document divider to 50 percent on double-click. | `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| TAB-121 | Avoid rebuilding the View menu on sidebar width changes. | `app/src/main/menu-state.ts`<br>`app/test/menu-state.test.ts` | Data-driven test | not started |

## Themes, fonts, settings and config file

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| CFG-01 | Use $XDG_CONFIG_HOME/simplemd/config or ~/.config/simplemd/config on Mac. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-02 | later: other platform. Use %APPDATA%\\SimpleMD\\config on Windows. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-03 | Use $SMD_USER_DATA/config for an isolated profile. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-04 | Parse one key = value per line. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-05 | Treat # outside double quotes as a comment. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-06 | Decode JSON escapes in quoted strings. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-07 | Accept yes, no, on and off as boolean aliases. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-08 | Ignore case in choices. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-09 | Use the last valid duplicate. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-10 | Show invalid lines with line numbers. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-11 | Update every occurrence of a changed key. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-12 | Retain unknown lines, order, comments and line endings. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-13 | Apply defaults on deletion and report the missing file. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-14 | Poll during watch failure and retry the watch every 2 seconds. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-15 | Apply changes to open windows immediately. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-16 | Use 16 px system type with line height 1.5 and maximum width 980 px in GitHub style. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-17 | Disable reading typography controls in GitHub style without losing their values. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-18 | Use the code family at 85 percent of writing size in Source and Side by side. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-19 | Limit page zoom to 70 through 180 percent. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-20 | Use the system accent for focus and selection. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-21 | Open Settings in a separate window. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts`<br>`app/test/editor-preferences.js` `app/test/editor-smoke.ts` | Headless picture | not started |
| CFG-22 | Apply the selected palette to the document stage. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts`<br>`app/test/editor-preferences.js` `app/test/editor-smoke.ts` | Headless picture | not started |
| CFG-23 | Remember the last Settings section. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts` `app/src/shared/config-schema.ts`<br>`app/test/product-feel-dom.test.ts` | Headless picture | not started |
| CFG-24 | Normalize the image folder before saving. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts` `app/src/shared/config-schema.ts`<br>`app/test/product-feel-dom.test.ts` | Headless picture | not started |
| CFG-25 | Apply `theme-light` with default `editorial-light`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-26 | Apply `theme-dark` with default `editorial-dark`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-27 | Apply `appearance` with default `system`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-28 | Apply `reading-style` with default `editorial`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-29 | Apply `reading-font-family` with default `Charter`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-30 | Apply `reading-font-size` with default `19`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-31 | Apply `reading-line-height` with default `1.68`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-32 | Apply `content-width` with default `58`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-33 | Apply `outline-rail` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-34 | Apply `outline-rail-levels` with default `3`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-35 | Apply `image-folder` with default `assets`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-36 | Apply `writing-font-family` with default `Charter`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-37 | Apply `writing-font-size` with default `19`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-38 | Apply `writing-line-height` with default `1.68`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-39 | Apply `writing-content-width` with default `58`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-40 | Apply `source-wrap` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-41 | Apply `source-line-numbers` with default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-42 | Apply `code-font-family` with default `ui-monospace`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-43 | Apply `code-font-size` with default `14`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-44 | Apply `code-line-height` with default `1.55`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-45 | Apply `code-content-width` with default `100`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-46 | Apply `paper-size` with default `auto`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-47 | Apply `mode` with default `live`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-48 | Apply `open-quickly-scope` with default `repo`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-49 | Apply `open-in` with default `tab`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-50 | Apply `tab-style` with default `top`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-51 | Apply `sidebar-width` with default `180`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-52 | Apply `sidebar-collapsed` with default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-53 | Apply `folder-files` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-54 | Apply `folder-files-collapsed` with default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-55 | Apply `ui-motion` with default `subtle`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-56 | Apply `autosave` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-57 | Apply `vim` with default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-58 | Apply `spellcheck` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-59 | Apply `remote-images` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-60 | Apply `auto-update` with default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-61 | Apply `launch-at-login` with default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Headless picture | not started |
| CFG-62 | Tab settings round trip and sidebar width clamps at every config boundary. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-63 | Config preserves comments, unknown lines, order, quotes and CRLF. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-64 | Invalid config values report their lines and use defaults. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-65 | The config takes the words people type and says what a bad line needs. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-66 | later: other platform. Use the Windows roaming application data folder outside isolated profiles. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-67 | Merge the latest disk config before applying a Settings change. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-68 | Avoid polling while the config watch is healthy. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-69 | An edit made between the first read and the start of the watch is not lost. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-70 | A symlinked config is followed to its target. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-71 | Under Node the watch survives its folder being removed and made again, and polls only while the config is missing. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-72 | Retain unrelated invalid config lines when changing a setting. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-73 | Legacy font and width migrate only when explicitly stored. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-74 | Config writes preserve symlinks and update their real targets. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-75 | Old typography values migrate once without changing other bytes or replacing a symlink. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-76 | A fresh config uses its initial settings and never migrates later edits. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-77 | A config kept without its profile is never migrated. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-78 | An interrupted config replacement retries only while the original is untouched. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-79 | Typography migration leaves the config intact after a migration failure. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-80 | Config rejects oversized files without parsing them. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-81 | Config rejects FIFO reads without blocking startup. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-82 | Zen is session-only and old config cannot restore it. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-83 | Config changes apply and the directory watch recovers after a runtime or startup failure. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Headless picture | not started |
| CFG-84 | Read and Live share extraction of inline and display math. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-85 | Math rejects escaped dollars, word interiors, blank display lines and trailing prose. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-86 | Paper size follows region with explicit overrides and one schema key. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-87 | Font choices exclude symbol, emoji and braille families without excluding text fonts. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-88 | Picker paths are repo relative or home abbreviated with correct highlight positions. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-89 | Link locations retain decoded heading fragments for new tabs. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-90 | GitHub dollar-backtick math preserves TeX escaped dollars. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Headless picture | not started |
| CFG-91 | Failed login changes still apply this and later config edits without throwing. | `app/src/main/settings-apply.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings-apply.test.ts` | Headless picture | not started |
| CFG-92 | Settings reports write failures to UI callers without throwing. | `app/src/main/settings-apply.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings-apply.test.ts` | Headless picture | not started |
| CFG-93 | Login is opt-in for missing, corrupt and non-boolean settings. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-94 | Untrusted settings cannot inject invalid bounds. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-95 | Pending settings survive immediate quit when flushed. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-96 | A fresh install does not create migrated settings. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-97 | Migration copies settings and recents, leaves caches and the old profile untouched, and is idempotent. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-98 | Existing new settings and recents win over the old profile. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-99 | An existing new cache does not prevent settings migration. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-100 | An unreadable old settings path does not prevent startup or leave new settings. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-101 | Permission-denied old settings leave the old file intact. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-102 | SMD_USER_DATA isolation skips migration even with an old profile. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-103 | Remote images default on and persist an explicit boolean preference. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-104 | Obsolete preview settings load, patch and save without retaining their keys. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-105 | Settings offers the built-in fonts at once and the installed ones when the system has listed them. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-106 | No Settings reply waits for the font listing. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-107 | Oversized settings are ignored and are never copied from a legacy profile. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Headless picture | not started |
| CFG-108 | In each theme, body, links, quotes, code, tables, selection and syntax meet AA. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Headless picture | not started |
| CFG-109 | Theme schema choices all name token files with the right appearance. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Headless picture | not started |
| CFG-110 | Shiki emits semantic theme tokens, so changing palettes requires no parse or highlight. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Headless picture | not started |
| CFG-111 | In each theme, tabs, toolbar and other chrome on the sheet meet AA. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Headless picture | not started |
| CFG-112 | Quick Look shows the default themes, with text and links at AA on page and code surfaces. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Headless picture | not started |
| CFG-113 | Closed windows release their theme listeners while other windows still update. | `app/src/main/window-theme.ts` `app/src/shared/config-schema.ts`<br>`app/test/window-theme.test.ts` | Headless picture | not started |
| CFG-114 | Change zoom in steps of 20 percentage points. | `app/src/main/main.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |
| CFG-115 | Reset zoom to 100 percent. | `app/src/main/main.ts`<br>`app/test/menu-state.test.ts` | By hand | not started |

## Source editing

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| SRC-01 | Insert HTML comments with Command+/ in Markdown. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-02 | Wrap selected prose when typing a backtick, asterisk, underscore, tilde or dollar sign. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-03 | Turn a second wrapping asterisk into bold. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-04 | Continue a nonempty list on Enter. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-05 | Leave an empty item on Enter. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-06 | Indent a whole list item with Tab. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-07 | Outdent it with Shift+Tab. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-08 | Go to a source line with Control+G. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-09 | Fold a heading section. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-10 | Fold a code fence. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-11 | Fold frontmatter. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-12 | Unfold the current region. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-13 | Fold all sections. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-14 | Unfold all regions. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-15 | Reveal folded Find results. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-16 | Restore folds after switching tabs. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-17 | Enter leaves a two-item list and Tab nests an ordered item through the real keymap. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-18 | Typing a delimiter over a selection wraps it, and plain typing is left alone. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-19 | Live shows code in link labels, opens bare URLs and jumps to footnotes without changing the source. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-20 | A click in a rendered code block puts the caret on the clicked line and keeps the line in place. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-21 | An image stays on screen and nothing below it moves while its source is edited in Live. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-22 | The first frame of Live shows no raw Markdown on a returning tab or after switching from Source. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-23 | The first block command waits for its parser and then edits the current document. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-24 | Source wrapping and line numbers are optional, and the defaults are the layout as it was. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-25 | Command-click opens the original URL pasted over a selection in Live. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test | not started |
| SRC-26 | Enter on an empty item leaves the list, including the second item of a two-item list. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-27 | Enter still continues lists, tasks and quotes. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-28 | Tab nests an ordered item by the width its parent needs. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-29 | Tab moves an item with its continuation lines and children, and touches no other line. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-30 | Tab on several selected items moves them together. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-31 | Tab excludes the item at the selection's last column zero. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-32 | List Tab consumes safely on first list items and declines outside list items. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-33 | Typing a Markdown delimiter over a selection wraps it in one undo step and touches nothing else. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-34 | The wrap declines with no selection, for other characters, and in code, metadata and JSX. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-35 | With several cursors, each selection is wrapped and each empty cursor types the character. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test | not started |
| SRC-36 | Tab snapshots retain history and byte format without serializing the document. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test | not started |
| SRC-37 | Large histories keep the newest events instead of losing every undo. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test | not started |
| SRC-38 | History containing a multi-megabyte deletion keeps undo and redo. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test | not started |
| SRC-39 | Tab snapshots keep more than 100 small writing actions and their redo. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test | not started |
| SRC-40 | Spreadsheet paste isolates a GFM table between existing CRLF lines and undoes in one step. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test | not started |
| SRC-41 | Source entry preserves scrolling after the first editor measurement. | `app/src/main/markdown.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-restore-dom.test.ts` | Data-driven test | not started |
| SRC-42 | Editor changes reproduce the exact source in main for each source fixture. | `app/src/renderer/editor-text.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/edit-sync.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-text.test.ts` | Data-driven test | not started |
| SRC-43 | Fold from the middle of a heading section and unfold without source edits. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test | not started |
| SRC-44 | Code fences and frontmatter fold at a cursor inside them. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test | not started |
| SRC-45 | Fold commands read the current frontmatter delimiters on demand. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test | not started |
| SRC-46 | Read-only source can still fold and unfold. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test | not started |
| SRC-47 | Heading fold does not cross blockquote boundaries and fold-all skips redundant nested ranges. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test | not started |

## Side by side

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| SIDE-01 | Track source scrolling in the preview. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Headless picture | not started |
| SIDE-02 | Track preview scrolling in source. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Headless picture | not started |
| SIDE-03 | Start Markdown preview delay at 110 ms. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Headless picture | not started |
| SIDE-04 | Start MDX preview delay at 200 ms. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Headless picture | not started |
| SIDE-05 | Use four times the previous render cost rounded up with a 30 ms floor and the initial delay as ceiling. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Headless picture | not started |
| SIDE-06 | Resize the preview divider by 4 percentage points with Left or Right. | `app/src/renderer/pane.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-sync.test.ts` | Headless picture | not started |
| SIDE-07 | Reset the preview divider to 50 percent with Home. | `app/src/renderer/pane.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-sync.test.ts` | Headless picture | not started |
| SIDE-08 | Apply pane styles to every instance without duplicating template IDs. | `app/src/renderer/scroll-sync.ts`<br>`app/test/pane-styles.test.ts` | Headless picture | not started |
| SIDE-09 | The preview wait is never longer than the fixed delay it replaced. | `app/src/renderer/preview-delay.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/preview-delay.test.ts` | Headless picture | not started |
| SIDE-10 | Deep Split scrolling finds the same passage with bounded geometry reads. | `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-geometry.test.ts` | Headless picture | not started |
| SIDE-11 | BlockAnchor skips .change-deleted markers without sourceEnd instead of returning NaN. | `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-geometry.test.ts` | Headless picture | not started |
| SIDE-12 | Source blocks retain position across modes, late layout and Back navigation. | `app/src/renderer/scroll-sync.ts` `app/src/main/markdown.ts`<br>`app/test/scroll-sync.test.ts` | Headless picture | not started |
| SIDE-13 | Clamp the preview divider to 20 through 80 percent. | `app/src/renderer/pane.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| SIDE-14 | Restore the saved preview ratio. | `app/src/renderer/pane.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| SIDE-15 | Reset preview width to 50 percent on double-click. | `app/src/renderer/pane.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |

## Live Preview

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| LIVE-01 | Show source under the caret and render surrounding Markdown. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-02 | Fall back to Source above 250,000 characters. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-03 | Always wrap Live text. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-04 | Always hide line numbers in Live. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-05 | Keep the old image visible until its replacement loads. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-06 | Open links with Command+click. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-07 | Jump between footnotes and references with Command+click. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture | not started |
| LIVE-08 | Open a Live image with Option+click. | `app/src/renderer/live.ts`<br>`app/test/engine-upgrades-dom.test.ts` | Headless picture | not started |
| LIVE-09 | Keep the rendered fence intact when dragging a selection more than 4 px. | `app/src/renderer/live.ts`<br>`app/test/engine-upgrades-dom.test.ts` | Headless picture | not started |
| LIVE-10 | Map a rendered table click back to its source cell. | `app/src/renderer/pane.ts` `app/src/renderer/live.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| LIVE-11 | Return from Source fallback when text drops below the Live threshold. | `app/src/renderer/pane.ts` `app/src/renderer/live.ts`<br>`app/test/daily-driver-dom.test.ts` | Headless picture | not started |
| LIVE-12 | Large Live fragments have a byte budget and an oversized widget cannot evict its neighbors. | `app/src/renderer/live-block-cache.ts` `app/src/renderer/live.ts`<br>`app/test/live-block-cache.test.ts` | Headless picture | not started |
| LIVE-13 | The incremental Live context equals a whole-document scan after every seeded edit. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Headless picture | not started |
| LIVE-14 | Typing letters rescans only the edited block, and stays equal to a whole-document scan. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Headless picture | not started |
| LIVE-15 | Edits that reach back into the block above, or move the front matter edge, stay equal to a whole scan. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Headless picture | not started |
| LIVE-16 | Live tree work per keystroke does not grow with the document. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Headless picture | not started |
| LIVE-17 | Image and table fragments use document reference definitions, including titles. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Headless picture | not started |
| LIVE-18 | Table Tab never changes a read-only buffer. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Headless picture | not started |
| LIVE-19 | Table cell clicks map header and body columns, skipping the delimiter row. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Headless picture | not started |
| LIVE-20 | A Live table renders its rows without container prefixes. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Headless picture | not started |
| LIVE-21 | Reference definitions inside containers keep their destinations and multiline titles. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Headless picture | not started |
| LIVE-22 | Widget context excludes code, explicit destinations and unused alt labels. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Headless picture | not started |
| LIVE-23 | Live invalidation matches full recomputation through edits and selections without a DOM. | `app/src/renderer/live.ts`<br>`app/test/live-state-oracle.test.ts` | Headless picture | not started |
| LIVE-24 | Plain Markdown HTML code excludes Live math, including multiline code elements. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-25 | Moving a document invalidates Live resource URLs without changing source. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-26 | A definition edit invalidates only the widgets that use it. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-27 | An empty link label stays visible source and the caret can leave it. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-28 | Live renders what sits inside a link label, and shows the source again under the caret. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-29 | Live gives indented code the code look and leaves its text alone. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-30 | Live makes bare URLs and autolinks links, with the address they open. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-31 | Live resolves reference links against the document and leaves undefined brackets alone. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-32 | Live marks footnote references and note labels without hiding them. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-33 | Live strikes text between single tildes, as Read does. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-34 | A click in rendered fenced code maps to the same character of the source. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-35 | The first Live decorations cover the region the view is about to show. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |
| LIVE-36 | Live hides multi-space and tab whitespace after ATX #, blockquote >, and task - markers safely. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture | not started |

## Format menu and tables

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| FMT-01 | Apply each Format command as one undoable source change. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-02 | Skip blank lines in multiline block toggles. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-03 | Keep quote or list containers around inserted fences. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-04 | Choose a longer delimiter when inline code contains backticks. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-05 | Escape unmatched closing brackets in link labels. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-06 | Append the next unused footnote definition without renumbering existing notes. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-07 | Move to the next cell with Tab without reformatting. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts`<br>`app/test/table-commands.test.ts` `app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-08 | Move to the previous cell with Shift+Tab. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts`<br>`app/test/table-commands.test.ts` `app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-09 | Keep untouched cells byte-identical during structural edits. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts`<br>`app/test/table-commands.test.ts` `app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-10 | Prevent stale task positions from changing a different task after insertion. | `app/src/renderer/tasks.ts`<br>`app/test/editor-r2.js` `app/test/editor-smoke.ts` | Byte comparison with the old app | not started |
| FMT-11 | Move to the same column of the next row on Enter. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-12 | Insert a literal HTML break with Shift+Enter. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-13 | Append a padded row at the end on Enter. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-14 | Toggle Bold on the selection with Command+B. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-15 | Toggle Italic on the selection with Command+I. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-16 | Toggle Strikethrough on the selection with Command+Shift+X. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-17 | Toggle Code on the selection. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-18 | Toggle Link on the selection with Command+K. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-19 | Apply Heading 1 at the current line or selection with Control+Command+1. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-20 | Apply Heading 2 at the current line or selection with Control+Command+2. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-21 | Apply Heading 3 at the current line or selection with Control+Command+3. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-22 | Apply Heading 4 at the current line or selection with Control+Command+4. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-23 | Apply Heading 5 at the current line or selection with Control+Command+5. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-24 | Apply Heading 6 at the current line or selection with Control+Command+6. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-25 | Apply Body at the current line or selection with Control+Command+0. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-26 | Apply Bulleted List at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-27 | Apply Numbered List at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-28 | Apply Task List at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-29 | Apply Block Quote at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-30 | Apply Code Block at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-31 | Apply Horizontal Rule at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-32 | Apply Insert Footnote at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-33 | Change only the task marker on each selected task with Command+L. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-34 | Apply Add Row Above to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-35 | Apply Add Row Below to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-36 | Apply Add Column Left to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-37 | Apply Add Column Right to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-38 | Apply Delete Row to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-39 | Apply Delete Column to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-40 | Apply Move Row Up to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-41 | Apply Move Row Down to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-42 | Apply Align Left to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-43 | Apply Align Center to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-44 | Apply Align Right to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-45 | Apply No Alignment to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-46 | Apply Format Table to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-47 | Insert a Markdown table at the selection. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-48 | Each tested inline style preserves final newline for each line ending. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-49 | Link insertion keeps selected mixed endings and selects its URL. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-50 | Empty inline insertions and removals retain the final-newline state. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-51 | Inline commands leave read-only state and newline-only selections alone. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-52 | Italic and Bold count the asterisks instead of trading one style for the other. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-53 | Code picks a fence longer than any backtick run inside and toggles back. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-54 | Link escapes a bracket that would end the label and still selects the URL. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-55 | Formatting selected whitespace and multiple paragraphs produces valid markup. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-56 | Format commands unwrap single tildes and underscores. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-57 | Formatting removes only matched emphasis delimiters. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-58 | Formatting unwraps one span across lines before wrapping each line. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-59 | Bold across multiple blocks keeps the heading, quote and list markers. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-60 | Each tested inline style changes only the prose in a selection across Markdown blocks. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-61 | Each tested inline style applies to all prose in a mixed selection and removes from all on the next toggle. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-62 | Table edits preserve untouched cells for each line ending. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-63 | Table lexer splits unescaped pipes, including in code spans. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-64 | Insert table selects the first header and separates existing prose. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-65 | Deleting last column and last row keeps final newline state. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-66 | Pipe-less Tab/Shift-Tab navigate, skip delimiter and append. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-67 | Deleting the header promotes the first body row and preserves delimiter padding. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-68 | Header insertion and movement keep the delimiter in its structural position. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-69 | Empty outside columns and new rows retain a valid number of cells in pipe-less tables. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-70 | Removing the final table does not turn preceding separators into a final newline. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-71 | Quoted and list-contained table commands retain their containers. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-72 | A following list with a pipe is outside table editing. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-73 | Quoted table Tab uses parser rows and appends a quoted row. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-74 | Skip the delimiter row on Enter in a table header. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-75 | Tab and Shift-Tab starting on delimiter row skip directly to body or header. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-76 | Delete-row preserves column index and column-left/right keep caret in the added column. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-77 | FormatTable pads columns, preserves alignments, escaped pipes, code spans, prefixes, endings, and caret. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-78 | Escaped pipes stay inside their cell. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-79 | Even backslashes leave a following pipe as a cell boundary. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app | not started |
| FMT-80 | The local task list rule gives the tokens and HTML of the plugin it replaced. | `app/src/shared/task-list.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/block-commands.ts`<br>`app/test/task-list.test.ts` | Byte comparison with the old app | not started |
| FMT-81 | One long task list costs work in proportion to its length. | `app/src/shared/task-list.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/block-commands.ts`<br>`app/test/task-list.test.ts` | Byte comparison with the old app | not started |
| FMT-82 | Checks and unchecks by ordinal across mixed list styles. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-83 | Returns null when the ordinal is out of range and never touches text. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-84 | Task ordinals exclude fenced and indented code, frontmatter, and bare markers. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-85 | Quoted, nested, and parenthesized ordered tasks use rendered order. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-86 | Task toggling changes only the marker with BOM, mixed endings, lone CR and no final newline. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-87 | Every rendered footnote checkbox maps to its exact source marker. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-88 | Rendered task ordinals exclude display math and alert bodies use the same parser. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-89 | The first visible checkbox skips spaced YAML fences. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app | not started |
| FMT-90 | Preserve each line ending while applying heading levels 1 through 6. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-91 | Lists preserve quote, indentation, ending and outside numbering for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-92 | Task changes only marker bytes for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-93 | Footnotes retain labels, endings, final newline for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-94 | Body and quote toggles retain other source. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-95 | Code fence exceeds embedded runs and puts caret at language. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-96 | Empty and EOF footnotes remain separated from their reference. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-97 | Commands are one undo step and retain BOM and mixed endings through redo. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-98 | Read-only rejects every source command. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-99 | Image and HTML insertions preserve dominant endings and final newline state. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-100 | Task toggling ignores code, frontmatter, imports and JSX attributes. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-101 | A footnote after a selected phrase keeps the phrase intact. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-102 | Body on plain prose does not create an undo step. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-103 | Empty last blocks preserve a missing final newline for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-104 | Undo each tested writing command in one step with byte fidelity. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-105 | Plain Markdown import and export prose does not block editing. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-106 | Block commands respect spaced frontmatter fences but allow an opening rule. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-107 | List conversions keep nested items, continuation lines and sibling numbering. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-108 | Numbering keeps a block quote and tab-indented list inside their parent. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-109 | Line navigation stays in CodeMirror coordinates for BOM, CRLF and lone CR. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app | not started |
| FMT-110 | Shared command table has unique IDs and shortcuts on each platform. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-discovery.test.ts` | Byte comparison with the old app | not started |
| FMT-111 | CodeMirror yields collisions to the app and keeps macOS movement and Tab indentation. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-discovery.test.ts` | Byte comparison with the old app | not started |
| FMT-112 | image-folder is the only new setting and validates safe relative folders. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-discovery.test.ts` | Byte comparison with the old app | not started |
| FMT-113 | Blank lines and continuation lines stay intact for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-114 | Fences stay in their container for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-115 | Insert Table keeps the selection and stands apart from its neighbours for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-116 | Heading commands absorb a setext underline for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-117 | Rules only insert separated lines for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-118 | Protected source stays unchanged for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-119 | GFM pipes split even inside code spans for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-120 | Protected endpoints and YAML fences for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app | not started |
| FMT-121 | Native labels come from shared definitions and retain dynamic labels. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app | not started |
| FMT-122 | The View menu offers the two Source layout settings, unchanged by default. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app | not started |
| FMT-123 | Writing menu items use the existing document and pane state. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app | not started |
| FMT-124 | Paste as Markdown returns converted text only for the active writable editor. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app | not started |

## Paste, copy and images

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| CLIP-01 | Turn a pasted web address over selected text into a link. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-02 | Enclose unbalanced URL parentheses in angle brackets. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-03 | Prefer a rectangular HTML table on Paste as Markdown. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-04 | Convert equal-width TSV with at least two rows and two columns. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-05 | Use the first row as headers. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-06 | Undo a pasted table in one step. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-07 | Accept ordinary plain text paste. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-08 | Copy the whole document without a selection. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-09 | Use touched blocks for Markdown copied from a preview. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-10 | Preserve the exact range for formatted preview copies. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-11 | Strip absolute local URLs from clipboard HTML. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-12 | Limit pasted image data to 25 MiB. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-13 | Ask to save before inserting into an untitled file. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-14 | Accept dropped images. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-15 | Leave the caret inside the empty image description after Insert Image. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-16 | Link existing project images in place. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-17 | Copy outside images to assets beside the document by default. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-18 | Use root-relative URLs for Astro public/subfolder imports. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-19 | Copy an image address. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-20 | Reveal a local image in Finder. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-21 | Paste as Plain Text in an editable field. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-22 | Look up selected text on macOS. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-23 | Use Copy as Markdown on a selection or the document. | `app/src/renderer/app.ts` `app/src/renderer/editor.ts`<br>`app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-24 | Use Copy as HTML on a selection or the document. | `app/src/renderer/app.ts` `app/src/renderer/editor.ts`<br>`app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-25 | Use Copy Formatted on a selection or the document. | `app/src/renderer/app.ts` `app/src/renderer/editor.ts`<br>`app/test/writing-dom.test.ts` | Byte comparison with the old app | not started |
| CLIP-26 | Preserve nested list content when converting pasted HTML. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-27 | Preserve literal backslashes before pipes in converted cells. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-28 | Clipboard drops page metadata, executable content and comments. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-29 | Plain paragraph starts stay prose after hard breaks and inline boundaries. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-30 | Clipboard HTML preserves spaces and formatting across styled runs. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-31 | A nested clipboard list stays tight. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-32 | Explicit paste prefers a rectangular HTML table and uses its first row as the header. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-33 | Explicit paste preserves TSV cells and keeps ordinary HTML conversion. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-34 | A mixed HTML selection keeps its prose and all tables. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-35 | Irregular HTML tables fall back to padded Markdown without dropping cells. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-36 | tab-indented code keeps its HTML conversion and is not detected as plain TSV. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Byte comparison with the old app | not started |
| CLIP-37 | Pasted images use document names, relative folders and exclusive writes. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Byte comparison with the old app | not started |
| CLIP-38 | Astro public folder produces root-relative links. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Byte comparison with the old app | not started |
| CLIP-39 | File imports link project images and copy outside images once, including through symlinks. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Byte comparison with the old app | not started |
| CLIP-40 | Unsafe folders and symlink escapes cannot create outside files. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Byte comparison with the old app | not started |
| CLIP-41 | Bare public saves into the project public root. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Byte comparison with the old app | not started |
| CLIP-42 | Only turn a URL paste into a link in eligible prose. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-43 | Read-only paste does not import image files. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-44 | A pasted URL becomes one valid link for awkward destinations and labels. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-45 | Link helpers leave ordinary text alone. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Byte comparison with the old app | not started |
| CLIP-46 | One undo restores the exact bytes after a URL paste, including a BOM and mixed line endings. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Byte comparison with the old app | not started |

## Saving and data safety

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| SAVE-01 | Read only regular files through nonblocking handles. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-02 | Reject reads above 64 MiB. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-03 | Reject editor changes above 64 MiB of UTF-8. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-04 | Open invalid UTF-8 read-only in the GUI. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-05 | Open NUL-containing text read-only. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-06 | Open unwritable files read-only. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-07 | Preserve the UTF-8 BOM. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-08 | Preserve each existing line ending. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-09 | Preserve absence of a final newline. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-10 | Use the dominant ending for new lines and LF on ties. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-11 | Keep trailing whitespace intact. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-12 | Allow the first automatic save of a file opened for reading after 12 cumulative changed characters. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-13 | Also allow it after consecutive edits at least 1,500 ms apart. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-14 | Schedule eligible autosave after 900 ms idle. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-15 | Limit continuous typing delay to 5 seconds before retry constraints. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-16 | Suspend autosave during a disk conflict. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-17 | Require a destination for untitled documents. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-18 | Write replacements to exclusive sibling temporary files. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-19 | Flush file data before publishing. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-20 | Sync the parent directory after publication. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-21 | Compare displaced bytes after atomic exchange where supported. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-22 | Roll back conflicting exchanges. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-23 | Keep a named conflict copy if rollback races. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-24 | Use exclusive publication for new files. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-25 | Use a hard link if exclusive rename is unavailable. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-26 | Fail safely when neither publication method is available. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-27 | Preserve macOS ACLs. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app | not started |
| SAVE-28 | Preserve Finder tags and other extended attributes. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app | not started |
| SAVE-29 | Refuse to follow metadata source or target symlinks. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app | not started |
| SAVE-30 | Report metadata failures to the user. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app | not started |
| SAVE-31 | Duplicate current text into a new file and tab. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-32 | Save pending edits before moving. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-33 | Require exclusive same-volume rename. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-34 | Support capitalization-only renames. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-35 | Keep undo history across moves. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-36 | Retain the pin across moves. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-37 | Retain scroll position across moves. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-38 | Warn about relative links after folder changes without rewriting them. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-39 | Keep at most 64 drafts in recovery. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-40 | Bound the journal at 512 MiB. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-41 | Restore recoverable unsaved work after interruption. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-42 | Compare disk and local text before resolving conflicts. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-43 | Offer Reload for the disk version. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-44 | Offer Keep mine for the edited version. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-45 | Limit three-way merge inputs to 4,000,000 characters. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-46 | Wait for exports before tearing down the renderer. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-47 | Apply a deadline to hung exports at quit. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-48 | Suggest the previous document's folder on first save. | `app/src/main/main.ts` `app/src/main/files.ts`<br>`app/test/files-tabs-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-49 | Delay recovery journal writes by 2 seconds. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-50 | Create private recovery files with mode 0600. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-51 | Ignore recovered records above 384 MiB plus 16 KiB. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-52 | Copy the absolute file path. | `app/src/main/main.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-53 | Copy the Git-root-relative file path. | `app/src/main/main.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-54 | A file that is still being written is not reported missing, and its text arrives once it settles. | `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/busy-file.test.ts` | Byte comparison with the old app | not started |
| SAVE-55 | Saving while the file is still being written is a conflict that keeps both versions. | `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/busy-file.test.ts` | Byte comparison with the old app | not started |
| SAVE-56 | Restore every byte after a one-line edit and undo in each encoding fixture. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-57 | New and pasted line breaks use the dominant original ending, with LF on ties. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-58 | Deleting mixed line breaks and grouped edits restore their original endings. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-59 | Simultaneous edits retain the endings outside each changed range. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-60 | Disk reload can replace only endings or the BOM without showing them. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app | not started |
| SAVE-61 | Read retries a replacement or write during reading. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-62 | Continuous changes during reading are bounded and cannot authorize a save. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-63 | The disk comparison follows symlink checks immediately before replacement. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-64 | A cached baseline still protects bytes written just before the exchange. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-65 | Saving a conflict copy preserves incoming bytes and refuses the original or its symlink. | `app/src/main/conflict-copy.ts` `app/src/main/files.ts`<br>`app/test/conflict-copy.test.ts` | Byte comparison with the old app | not started |
| SAVE-66 | Keep pending edits available while the disk conflict banner is open. | `app/src/renderer/pane.ts` `app/src/main/markdown.ts` `app/src/main/files.ts`<br>`app/test/data-safety-dom.test.ts` | Byte comparison with the old app | not started |
| SAVE-67 | Document and export publication attempt directory sync without failing on sync errors. | `app/src/main/files.ts` `app/src/main/export-write.ts`<br>`app/test/directory-sync.test.ts` | Byte comparison with the old app | not started |
| SAVE-68 | Registry retains independent sessions and never reuses a removed identity. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-69 | A missing edit requests the newest exact snapshot and a late edit cannot overwrite it. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-70 | A slow main is not given a second copy, and a delta built on other text is replaced whole. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-71 | Retired render paths are released after replacement, Save As, and Move. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-72 | An old render reply after a newer edit cannot replace the current preview. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-73 | Removing a session rejects its pending render without affecting another session. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-74 | Two sessions save independent exact bytes and disk revisions at once. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-75 | A queued stale save cannot write after a newer edit. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-76 | A disk conflict or read-only reason in one session does not block another save. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-77 | Clean accepted rewrites retain the first unseen baseline until Mark Seen. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-78 | Dirty and explicit conflict reloads do not start watch highlights. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-79 | Reading the same HEAD text again keeps the baseline and its generation. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-80 | Save As clears the baseline associated with the previous file. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-81 | A read-opened file prompts on immediate close, and explicit save releases the session guard. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-82 | Explicit reading actions keep normal autosave. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-83 | Report a missing parent or a directory in the way when recreating a file. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-84 | A document edited after settlement explains why Rename cannot proceed. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-85 | A large save can finish after the small-save deadline. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-86 | A stalled save keeps other documents usable and cannot publish after its deadline. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-87 | A renderer crash between disk acceptance and reload preserves the original conflict. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-88 | HeadChanges watches Git HEAD live, notifies onHeadChanged when baseline changes, and stops when disabled. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-89 | Finished --follow stream with non-empty text and dirty=true is crash-recoverable. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app | not started |
| SAVE-90 | Dormant saves retain incoming text and resolve old-path changes after Save As. | `app/src/renderer/app.ts` `app/src/main/files.ts`<br>`app/test/dormant-save.test.ts` | Byte comparison with the old app | not started |
| SAVE-91 | Clear a dormant pin's missing notice after Save As or Recreate. | `app/src/renderer/app.ts` `app/src/main/files.ts`<br>`app/test/dormant-save.test.ts` | Byte comparison with the old app | not started |
| SAVE-92 | Relative resources produce one conservative move notice without rewriting text. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-93 | Copy Relative Path uses the Git root and refuses a non-repository. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-94 | Move preserves exact bytes at an unused destination. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-95 | Move rejects a changed source, changed destination and symlink without losing either file. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-96 | Exclusive rename refuses a destination created after dialog validation. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-97 | Cross-volume move refuses to copy and remove the source. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-98 | Session move retains identity, revision and CLI waiters, resets baseline/git status, and reattaches its watcher. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-99 | Duplicate writes the current exact buffer and leaves the original untouched on success and failure. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-100 | Move preserves an occupied destination even when it is replaced at the rename boundary. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-101 | A clean read-only UTF-8 document can move without writing its contents. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-102 | Case-only renames work on a case-insensitive filesystem and restore the original name on failure. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app | not started |
| SAVE-103 | Never overwrite a new arrival during hard-link publication. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-104 | Exclusive rename errors other than unsupported never reserve a destination. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-105 | A hard link publishes draft saves, Save As, Recreate and Duplicate. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-106 | A live move requires exclusive rename even when the volume supports hard links. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-107 | A source replacement just before copy-tier removal is never unlinked. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-108 | A failed sync never exposes a public inode or deletes an outside writer's append. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-109 | A destination that appears first is never replaced, with or without hard links. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-110 | Unlink failure after hard-link publication preserves the destination and staging file. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app | not started |
| SAVE-111 | Concurrent writes use separate temporary files and leave one complete revision. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-112 | later: other platform. Atomic save retries temporary Windows sharing errors. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-113 | later: other platform. An external edit during a Windows rename retry is preserved. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-114 | Saving preserves existing private permissions. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-115 | Saving through a symlink updates its target and preserves the link. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-116 | Saving through an aliased parent directory preserves the file and rejects a retargeted alias. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-117 | A conflicting disk revision is preserved and temporary files are removed. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-118 | A deleted note is not silently recreated over a missing revision. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-119 | Directory watching follows repeated atomic replacement. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-120 | Invalid input opens read-only and cannot be overwritten. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-121 | An invalid external revision cannot be replaced by a save with an old UTF-8 baseline. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-122 | Atomic save keeps xattrs, Finder tags, permissions and ACLs across repeated saves. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-123 | A guarded save cannot split an existing hard link. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-124 | A writable note in a read-only folder opens with a reason. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app | not started |
| SAVE-125 | A tiny first burst stays unsaved even after idle and repeated flushes. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app | not started |
| SAVE-126 | Twelve edited characters or explicit save releases the first-save guard. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app | not started |
| SAVE-127 | Separate single-character edits do not count untouched text between them. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app | not started |
| SAVE-128 | Incoming disk updates and undo to the saved baseline do not release autosave. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app | not started |
| SAVE-129 | A different renderer cannot satisfy or delete another window's flush. | `app/src/main/flush-waiters.ts` `app/src/main/files.ts`<br>`app/test/flush-waiters.test.ts` | Byte comparison with the old app | not started |
| SAVE-130 | Two windows can have the same request sequence without sharing callbacks. | `app/src/main/flush-waiters.ts` `app/src/main/files.ts`<br>`app/test/flush-waiters.test.ts` | Byte comparison with the old app | not started |
| SAVE-131 | Driver assertion exceptions reject instead of continuing. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Byte comparison with the old app | not started |
| SAVE-132 | False assertions fail and input is delivered before clean quit. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Byte comparison with the old app | not started |
| SAVE-133 | HTML steps call the export callback and propagate export failures. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Byte comparison with the old app | not started |
| SAVE-134 | MenuQuit exercises the application quit request instead of direct driver cleanup. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Byte comparison with the old app | not started |
| SAVE-135 | Save steps await the real save callback and propagate refused saves. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Byte comparison with the old app | not started |
| SAVE-136 | Missing or stale flush never authorizes replacing a document. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-137 | Failed autosave blocks closing and opening another note. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-138 | Edits entered while saving block the original transition. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-139 | New edits during a discard dialog are not discarded. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-140 | Document operations run in request order even when one fails. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-141 | A missing post-save acknowledgement blocks the transition. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-142 | A clean document needs no save or discard dialog. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-143 | A clean document with a pending image insertion stays open. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-144 | Acknowledged external B cannot be overwritten by C while the renderer conflict is unresolved. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-145 | A conflict arriving during save or discard blocks a transition. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-146 | Menu quit preserves the document on failed settle and waits for cleanup before exiting. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-147 | A locked recovery draft is reported and quit still finishes. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-148 | The delayed disk acknowledgement conflict preserves real B bytes and local C on close and navigation. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-149 | Normal opens settle before refresh and present the refreshed disk payload. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-150 | Allow save, discard or cancel before closing a missing document. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-151 | Deletion discovered during autosave offers recovery instead of silently refusing quit. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-152 | Edits entered during missing-file recovery block discard. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-153 | Share and Move settle current bytes and stop when saving is cancelled or declined. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-154 | Share and Move name the action and offer only Save and Cancel. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-155 | Close reveals a conflict and accepts an explicit disk choice. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-156 | Using the disk version cannot close a file that vanished during the conflict prompt. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-157 | Close skips the save prompt for an untouched unavailable file. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app | not started |
| SAVE-158 | A name beside a document always fits, keeps short names whole and never splits a character. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app | not started |
| SAVE-159 | Create and resave the longest supported filename with or without exchange. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app | not started |
| SAVE-160 | A version kept for recovery beside a document with the longest name gets a name that fits. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app | not started |
| SAVE-161 | Moving and exporting to the longest available name work. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app | not started |
| SAVE-162 | Metadata failure reaches the save result while content still saves. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/metadata-warning.test.ts` | Byte comparison with the old app | not started |
| SAVE-163 | Settling a locked disk conflict requires a choice and its Save As protects the original. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-164 | Accepting an identical restored file clears the locked buffer's dirty state. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-165 | Watcher reports deletion and retains even a previously clean buffer as dirty. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-166 | Offer explicit recreation or Save As after detecting deletion at save. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-167 | Recreation refuses to replace a file that reappeared. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-168 | Unreadable files notify the renderer without replacing their buffers. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-169 | Disappearance reported while a save finishes cannot mark the buffer clean. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-170 | A read that began while the file was missing cannot undo a successful recreation. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app | not started |
| SAVE-171 | Permission-only changes update an open document in both directions. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/permission-recovery.test.ts` | Byte comparison with the old app | not started |
| SAVE-172 | File errors are one plain sentence, never a system code or path. | `app/src/main/plain-error.ts` `app/src/main/files.ts`<br>`app/test/plain-error.test.ts` | Byte comparison with the old app | not started |
| SAVE-173 | SimpleMD's own save and move messages reach the user. | `app/src/main/plain-error.ts` `app/src/main/files.ts`<br>`app/test/plain-error.test.ts` | Byte comparison with the old app | not started |
| SAVE-174 | Quit freezes every window before settlement and holds them through cleanup. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/quit-safety.test.ts` | Byte comparison with the old app | not started |
| SAVE-175 | Quit releases every window after migration failure. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/quit-safety.test.ts` | Byte comparison with the old app | not started |
| SAVE-176 | Quit waits for opens already underway and admits later opens only after cancellation. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/quit-safety.test.ts` | Byte comparison with the old app | not started |
| SAVE-177 | A large document is read with a constant number of requests and exact bytes. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app | not started |
| SAVE-178 | The read limit still applies before and during a read. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app | not started |
| SAVE-179 | A signature follows every kind of change and is withheld for coarse timestamps. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app | not started |
| SAVE-180 | Use stat for initial refresh and watch checks after the first file read. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app | not started |
| SAVE-181 | An unclean exit offers the latest exact text and clean saves remove it. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-182 | A second crash after editing a recovered note only offers its latest checkpoint. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-183 | Quit rejects stdin during settlement and a retry is recoverable before the first edit. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-184 | Saving a recovered note starts watching its new file. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-185 | A failed recovery cleanup preserves pending text and accepts later edits. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-186 | Recovery drops a checkpoint already saved to disk and preserves a different draft. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-187 | The journal refuses another checkpoint at capacity and saves again after a draft is cleared. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app | not started |
| SAVE-188 | A replacement between comparison and publication conflicts without losing either version. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-189 | A second replacement during rollback stays at the document path and names its sibling. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-190 | Unsupported exchange rechecks the revision before fallback. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-191 | Saving through a symlink preserves the link and updates its target. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-192 | Saving through a symlink refuses to split the target's hard links. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-193 | One helper copies xattrs, tags and ACLs before exchanging the file. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-194 | A read-only directory cannot publish or leave a temporary file. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-195 | Preserve the original on temporary file truncation, write, chmod or close failure. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-196 | Keep the displaced version after a failed rollback or recovery step. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-197 | Leave complete files and at most one recognized temporary file after a crash at any exchange phase. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-198 | Failure creating a temporary file preserves the original. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-199 | Failure removing the verified baseline restores it before reporting conflict. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-200 | A helper failure after displacing a foreign version keeps that version under a visible name when rollback also fails. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-201 | A transient post-swap helper failure over a foreign version rolls back cleanly without orphaning it. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-202 | A helper that cannot run does not fail the save. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-203 | A helper stopped after the exchange is a finished save, not a conflict. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-204 | A failed helper still reports a foreign write as a conflict. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app | not started |
| SAVE-205 | Fast paths handle unchanged, single-sided, and identical edits. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-206 | Merges strictly disjoint edits at top and bottom cleanly. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-207 | Preserves exact BOM, CRLF, CR, and mixed line endings without rewriting. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-208 | Preserves presence or absence of trailing newline faithfully. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-209 | Merges identical overlapping hunks cleanly alongside disjoint edits. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-210 | Rejects overlapping edits with different text and counts distinct conflict regions. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-211 | Rejects different insertions at the exact same base line index instead of guessing. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-212 | Rejects insertion strictly inside a span deleted or replaced by the other side. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-213 | Bails out cleanly on huge inputs without expensive diffing. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app | not started |
| SAVE-214 | Direct multiply linked files to Save As. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Data-driven test | not started |
| SAVE-215 | Refuse in-place saves without write and search permission on the parent directory. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Data-driven test | not started |
| SAVE-216 | Back off retryable save failures exponentially to 30 seconds. | `app/src/renderer/pane.ts`<br>`app/test/data-safety-dom.test.ts` | Data-driven test | not started |
| SAVE-217 | Stop automatic retries after a volume timeout. | `app/src/renderer/pane.ts`<br>`app/test/data-safety-dom.test.ts` | Data-driven test | not started |
| SAVE-218 | Return status 1 and MOVE_FAILED for a failed exclusive move with non-Unicode path bytes. | `app/native/src/main.rs`<br>`app/native/tests/helper_args.rs` | Data-driven test | not started |

## Watching and change marks

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| WATCH-01 | Compare clean external rewrites with the text before the first accepted change. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-02 | Keep the baseline across later changes. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-03 | Clear watch marks with Mark Seen. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-04 | Clear on return only after one continuous second visible in the focused window before leaving. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-05 | Keep updates received while away unread. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-06 | Follow the end on appended content. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-07 | Pause following when the reader scrolls up. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-08 | Resume on returning to the end. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-09 | Disable highlights above 2 MiB. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-10 | Limit word comparison to 65,536 cells. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-11 | Limit word comparison blocks to 20,000 units. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-12 | Limit fine edits to 24. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-13 | Underline mapped changes in Read. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-14 | Show broad or ambiguous changes in the gutter. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-15 | Limit inline deletions to 240 characters. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-16 | Copy removed text from its popup. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-17 | Offer Restore where removal can be reversed. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-18 | Dismiss the popup with Escape. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test | not started |
| WATCH-19 | Compare the file with Git HEAD without writing Git state. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test | not started |
| WATCH-20 | Disable comparison with a reason for missing HEAD or untracked files. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test | not started |
| WATCH-21 | Bound Git reads to 25 MiB. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test | not started |
| WATCH-22 | Debounce HEAD notifications by 150 ms. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test | not started |
| WATCH-23 | Return to watch mode with current changes seen when disabled. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test | not started |
| WATCH-24 | A clean hidden tab whose file changed closes and quits freely, and an edited one stays protected. | `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/background-change-dom.test.ts` | Model/property test | not started |
| WATCH-25 | Insertion leaves following blocks unchanged. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-26 | Deletion marks the following boundary and the end of an empty document. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-27 | Moved blocks get an insertion and a deletion without marking retained blocks. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-28 | An edit inside a long multiline paragraph marks only that paragraph. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-29 | CRLF and BOM preserve equivalent content fingerprints. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-30 | Duplicate block occurrences keep ordered identities. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-31 | Many small blocks do not require a quadratic diff table. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-32 | Changed reference definitions mark the block whose rendered link changed. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-33 | Large documents skip change rendering with a quiet status note. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-34 | Lists report individual changed lines, including nested items. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-35 | Reference changes still mark a list whose source text stayed unchanged. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-36 | The current text is not parsed again when it was just rendered. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-37 | The conflict comparison marks only the lines the other side lacks. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-38 | An agent rewrite marks replacement words and a deletion inside a retained paragraph. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-39 | A deleted sentence includes its own final punctuation. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-40 | A paragraph inserted before a rewrite does not spend the word budget on the same pair twice. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-41 | Small audit-style rewrites mark their exact source words across a document. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-42 | A long dissimilar rewrite keeps the block mark and bounds the previous-text excerpt. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-43 | Widely spaced edits in a long paragraph still mark only the changed words. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-44 | Short headings and bullets keep word-level diffs for genuine 1-word edits. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-45 | CJK text diffs cleanly at character granularity. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-46 | Multi-paragraph insertions before a rewrite do not attach bogus previous text to inserted paragraphs. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-47 | Repeated separators do not fracture Patience anchor alignment. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test | not started |
| WATCH-48 | HEAD uses repository-relative literal paths, including spaces and shell characters. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-49 | Outside a repository and unsaved files are unavailable. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-50 | Git ignores global configuration when reading HEAD. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-51 | Missing git, timed-out reads, and oversized output disable HEAD. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-52 | Partial clone cannot execute core.sshCommand to fetch a missing HEAD blob. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-53 | A bare repository embedded as ordinary tracked files is refused after clone. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-54 | Git receives a minimal environment and mandatory no-fetch hardening. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-55 | Ext transport cannot run its command while reading a missing object. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-56 | Older Git without no-lazy-fetch fails closed. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-57 | Document mount never requests Git status and status inspection never invokes Git. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-58 | Git failures name untracked files, missing HEAD, repository absence and the size limit. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-59 | A tracked file's HEAD version costs one Git process, from any folder of the repository. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-60 | The single read refuses a folder outside the work tree, a file inside the Git folder and a name that is not in HEAD. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-61 | Focus reuses an unchanged HEAD and a slow refresh keeps its last good text. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-62 | WatchGitHead detects real commits, branch switches, worktrees, and cleans up on dispose. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test | not started |
| WATCH-63 | Detect changes across case and Unicode normalization variants of the file name. | `app/src/main/document-registry.ts` `app/src/main/files.ts` `app/src/main/document-session.ts`<br>`app/test/watch-names.test.ts` | Model/property test | not started |
| WATCH-64 | An unavailable note skips sibling scans on recheck but follows a later rename. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-65 | Watch events work before first paint and network polling starts after it. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-66 | Wait 80 ms before accepting a newly empty file after a nonempty version. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-67 | Report a single write once across early and settled probes. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-68 | A file written moments ago is not read until it has been quiet. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-69 | An emptied file and a half-written character are left to the settled look. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-70 | An encoding snapshot cannot replace local edits automatically or accept a newer write. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-71 | Rapid rewrites end on the final text and never report a text that was not written. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-72 | A hidden document waits for a streaming writer and a visible one follows it without torn text. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-73 | A followed document follows the file that takes over its name. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-74 | Looking at 50 open documents again costs one stat each and reads only the one that changed. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-75 | A watcher that cannot start or that fails is replaced, and the file is still looked at meanwhile. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-76 | The folder watcher filters unrelated names before hinting and settles for a matching or unknown filename. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-77 | Real watcher events report each completed write exactly once. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-78 | A hidden tab never opens a valid UTF-8 prefix during a 50 ms truncate-and-write pause. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-79 | Registry revalidation waits for a recreated hidden file to settle. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test | not started |
| WATCH-80 | A change that is put back before it was accepted is reported, and the session recovers. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-81 | Accepting a change the disk no longer has hands the renderer the current text. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-82 | A save whose directory sync outlasts the watcher is never reported as an external change. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-83 | A visible note follows the new inode immediately after saving. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-84 | A same-folder rename follows the file without making it dirty. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-85 | A retargeted symlink follows changes in the new target's folder. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-86 | Concurrent auto-reload coalesces a newer external write arriving before smd:edit. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-87 | Backup and dotfile rename targets do not hijack the open document. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-88 | Hidden dirty tab resets conflict when disk reverts to diskText. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| WATCH-89 | Move resets baseline and gitStatus like Save As. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |

## Review lock

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| LOCK-01 | Require a saved clean tab for Lock for Review. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-02 | Block text edits while locked. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-03 | Block forced saves. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-04 | Block task changes. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-05 | Keep folding available. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-06 | Keep disk updates visible. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-07 | Retain the current mode on CLI jumps. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-08 | Unlock from the banner. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-09 | Unlock from the File menu. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-10 | Clear the lock on close. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test | not started |
| LOCK-11 | Review lock refuses unsaved edits, blocks edits and forced saves, and still accepts disk changes. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/document-session.test.ts` | Model/property test | not started |
| LOCK-12 | Offer Save As or Recreate when closing a missing review-locked file. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/renderer/app.ts`<br>`app/test/missing-files.test.ts` | Model/property test | not started |
| LOCK-13 | Relayed opens keep the mode of a locked tab. | `app/src/shared/open-policy.ts` `app/src/renderer/app.ts`<br>`app/test/open-policy.test.ts` | Model/property test | not started |
| LOCK-14 | A locked tab accepts an external atomic replacement without enabling source edits. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts` `app/src/renderer/app.ts`<br>`app/test/watch-session.test.ts` | Model/property test | not started |
| LOCK-15 | Live review commands stay in the palette without mutating review-locked documents. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` | Model/property test | not started |

## Folder files and Open Quickly

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| OPEN-01 | List only visible Markdown siblings after the document appears. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-02 | Omit the list for untitled, draft and streamed files. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-03 | Show at most 300 files around the current file. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-04 | Stop scanning at 20,000 entries. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-05 | Give up after 2 seconds. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-06 | Allow at most two concurrent folder reads. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-07 | Collapse the folder under sidebar tabs. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-08 | Offer a toolbar folder button without a visible sidebar. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-09 | Open a sibling in place after handling edits. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-10 | Keep a pinned source tab intact. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-11 | Open a new tab on Command+click or middle click. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-12 | Return through Back. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-13 | List siblings in the command palette. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-14 | Search open tabs immediately. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-15 | Include the last 100 opened files with their times. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-16 | Read tracked and nonignored untracked Markdown paths from Git. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-17 | Limit fallback walks to depth 6 and 20,000 entries. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-18 | Limit Git output to 8 MiB within 10 seconds. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-19 | Cap candidates at 20,000. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-20 | Return up to 200 ranked matches. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-21 | Search Spotlight in Everywhere on Mac. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-22 | Keep the chosen scope for this window session. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-23 | Open in a tab on Enter even with open-in = window. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-24 | Open in the other pane on Command+Enter. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-25 | Focus a matching existing tab. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-26 | Ignore stale search results. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-27 | Undo a folder collapse if saving the preference fails. | `app/src/renderer/app.ts` `app/src/renderer/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| OPEN-28 | Offer Open Quickly at the end of a truncated folder list. | `app/src/renderer/app.ts` `app/src/renderer/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/product-feel-dom.test.ts` | Data-driven test | not started |
| OPEN-29 | Rank filename matches above path matches. | `app/src/shared/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-30 | Boost open tabs in search results. | `app/src/shared/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-31 | Boost recently opened files. | `app/src/shared/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-32 | Folder files switch in place without losing unsaved text, and can be turned off. | `app/src/main/markdown.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files-dom.test.ts` | Data-driven test | not started |
| OPEN-33 | A folder lists its own Markdown files in Finder order, without hidden files or subfolders. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-34 | A link to a file is listed under its own name. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-35 | A folder that is gone is empty, and a very large one shows the files around the document. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-36 | Next and previous wrap, and start from where an unlisted file would be. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-37 | No more than two folders are read at once, however quickly they are asked for. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-38 | An unreachable folder gives up, is not read again while it hangs, and cannot take every thread. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-39 | A slow read is shared whole, and a folder too big to read gives no partial list. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-40 | A document's watcher reports files added and removed beside it, but not hidden ones. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-41 | folder-files is on by default and the config turns it off. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-42 | Invalidating a folder mid-scan triggers a fresh read instead of returning stale results. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-43 | ListFolderFilesDetailed distinguishes ok, empty, too-large, timeout, and error results. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test | not started |
| OPEN-44 | History validates, sorts, deduplicates and caps opened paths at 100. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test | not started |
| OPEN-45 | History is lazy, stores times, filters missing files, follows moves and clears disk. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test | not started |
| OPEN-46 | Legacy short recents remain searchable without inventing last-opened times. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test | not started |
| OPEN-47 | Unreachable history paths time out without blocking or removing them. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test | not started |
| OPEN-48 | Highlight matched characters while navigating Open Quickly with the keyboard. | `app/src/main/open-quickly.ts`<br>`app/test/open-quickly-dom.test.ts` | Data-driven test | not started |
| OPEN-49 | later: other platform. Deduplicate Windows paths regardless of case and slash direction. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-50 | Git lists associated extensions, tracked and untracked files, honoring nested ignores. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-51 | Folder fallback bounds depth and entries and never follows symlinks or hidden/dependency directories. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-52 | Spotlight uses fixed argument arrays, escaped literals, minimal env and filters unsafe locations. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-53 | Index streams cap results and bytes, and cancellation kills the process. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-54 | later: other platform. Fall back to locate on Linux only when plocate is unavailable. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-55 | Cancel pending results when the picker closes or the query changes. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-56 | 100k candidate paths are ranked without truncating the input before matching. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-57 | Repo results publish before machine search completes and merged results deduplicate sources. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-58 | Repo queries ignore the absolute parent path for repo files, tabs and recents. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-59 | Indexed candidates support noncontiguous filename queries before ranking. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-60 | Filename matches do not highlight stray letters in parent path, and multi-token queries split highlights cleanly. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-61 | Open Quickly keeps the active file when opening beside it and focuses existing views. | `app/src/shared/tab-layout.ts` `app/src/main/open-quickly.ts`<br>`app/test/tab-layout.test.ts` | Data-driven test | not started |
| OPEN-62 | later: other platform. Skip machine-wide search on Windows. | `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |
| OPEN-63 | Refresh the memory-only candidate list on reopening the picker. | `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test | not started |

## Link check

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| LINK-01 | Check file targets offline. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-02 | Check local image targets offline. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-03 | Check heading fragments. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-04 | Jump to the result's source line. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-05 | Report incomplete checks. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-06 | Limit input to 262,144 characters. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-07 | Limit targets to 200. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-08 | Limit URLs to 8,192 characters. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-09 | Limit fragment checks to 16 files. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-10 | Apply a 1,500 ms work budget. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-11 | Time out the worker request at 2,500 ms. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-12 | Retire the idle worker after 15 seconds. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-13 | Astro routes resolve source collections and pages without executing configuration. | `app/src/main/document-urls.ts` `app/src/shared/url-resolver.ts` `app/src/main/local-links.ts`<br>`app/test/astro-routes.test.ts` | Data-driven test | not started |
| LINK-14 | Link check uses the current buffer, exact source lines, Markdown references, and GitHub anchors. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test | not started |
| LINK-15 | Link check stays within the resolver grant and reports bounded results. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test | not started |
| LINK-16 | Link check recognizes author IDs and duplicate HTML and Markdown headings. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test | not started |
| LINK-17 | Fragment collisions use the same document order as Read view. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test | not started |

## CLI

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| CLI-01 | Print usage to stdout for no arguments, -h or --help. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-02 | Accept export -h and export --help. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-03 | Print the version for -V or --version. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-04 | Return 0 on success. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-05 | Return 1 for operational failures. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-06 | Return 2 for usage errors. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-07 | Write diagnostics to stderr. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-08 | Treat arguments after -- as literal paths including -. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-09 | Resolve relative paths from the caller's directory. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-10 | Open arbitrary UTF-8 text extensions. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-11 | Reject binary files. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-12 | Open extensionless files in Source. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-13 | Open COMMIT_EDITMSG in Source. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-14 | Open batches in argument order. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-15 | Activate the last successful target. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-16 | Continue after a failed target with overall exit 1. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-17 | Bind a missing file to a draft without creating it. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-18 | Reject missing parent folders. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-19 | Prefer existing literal names containing :N or #. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-20 | Open :N in Source using 1-based lines. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-21 | Open #slug in Read. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-22 | Report an unknown heading with exit 1. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-23 | Read - as UTF-8 stdin up to 10 MiB. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-24 | Name stdin stdin.md by default. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-25 | Select inert MDX for a --stdin-name ending in .mdx. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-26 | Prompt for a path on saving stdin. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-27 | Open --wait buffers in Source. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-28 | Wait for every accepted document to close. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-29 | Keep waiters across Save As. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-30 | Keep waiters across window moves. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-31 | Keep waiting on cancelled close. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-32 | Allow several callers to wait on one tab. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-33 | Disconnect only the caller on Ctrl+C with exit 1. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-34 | Allow --follow with a single path. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-35 | Stream --follow - into Read. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-36 | Reject --wait together with --follow. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-37 | Cap stream input at 1 MiB and keep accepted text on overflow. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-38 | Limit each chunk to 32 KiB. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-39 | Space intermediate renders by 125 ms. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-40 | Limit worker follow streams to four. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-41 | End successfully on EOF or tab closure. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-42 | Keep unsaved stream text out of recovery. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-43 | Allow saving the completed stream. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | Data-driven test | not started |
| CLI-44 | Export one input with export FILE --format html -o OUTPUT. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-45 | Accept --format pdf. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-46 | Accept --output as the long form of -o. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-47 | Refuse existing destinations without --force. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-48 | Allow --force only on regular outputs. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-49 | Never replace the input. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-50 | Export without activating a visible tab. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | Data-driven test | not started |
| CLI-51 | Use a per-user Darwin socket under smd-UID independent of TMPDIR. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-52 | Require a 0700 directory. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-53 | Protect state and socket with 0600. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-54 | Authenticate protocol v1 with a random 256-bit secret and request ID. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-55 | Frame JSON with a four-byte big-endian length capped at 1 MiB. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-56 | Transfer stdin separately as declared bytes. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-57 | Accept one command per connection. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-58 | Limit pending authentication to 16 clients. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-59 | Limit authenticated clients to 256. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-60 | Expire unauthenticated clients after 20 seconds. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-61 | Allow 15 seconds for launch and connection on Unix. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-62 | Keep live or timed-out endpoints intact. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-63 | Accept only simplemd://open with an absolute existing regular Markdown path. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-64 | Accept a positive line or a heading separately. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-65 | Reject duplicate or unknown parameters. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-66 | Prevent URL requests from creating or exporting files. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-67 | Prefer /usr/local/bin/simplemd then ~/.local/bin/simplemd without sudo. | `app/src/main/install-cli.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-link.test.ts` | Data-driven test | not started |
| CLI-68 | Refuse to replace unrelated links or files. | `app/src/main/install-cli.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-link.test.ts` | Data-driven test | not started |
| CLI-69 | Pass Alfred's argument as one literal CLI path after --. | `app/integrations/alfred/open-simplemd.sh`<br>No dedicated test | By hand | not started |
| CLI-70 | Pass Raycast's text argument as one literal CLI path after --. | `app/integrations/raycast/open-simplemd.sh`<br>No dedicated test | By hand | not started |
| CLI-71 | later: other platform. Register the Linux desktop opener for Markdown. | `app/integrations/linux/simple-md-open` `app/integrations/linux/desktop-entry.mjs`<br>No dedicated test | By hand | not started |
| CLI-72 | later: other platform. Restrict the Windows named pipe to the current user. | `app/native/src/cli/windows.rs` `app/src/main/cli-protocol.ts`<br>`app/test/windows-cli.test.ts` | Data-driven test | not started |
| CLI-73 | later: other platform. Reject remote Windows pipe clients. | `app/native/src/cli/windows.rs` `app/src/main/cli-protocol.ts`<br>`app/test/windows-cli.test.ts` | Data-driven test | not started |
| CLI-74 | Limit Mac socket paths to 103 bytes. | `app/native/src/cli/mod.rs` `app/native/src/cli/unix.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-75 | later: other platform. Limit Linux socket paths to 107 bytes. | `app/native/src/cli/mod.rs` `app/native/src/cli/unix.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-76 | later: other platform. Use an absolute XDG_RUNTIME_DIR or ~/.cache/simplemd-cli on Linux. | `app/native/src/cli/mod.rs` `app/native/src/cli/unix.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-77 | Limit absolute paths to 32,768 characters. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-78 | Limit line targets to 1 through 4,294,967,295. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-79 | Limit heading slugs to 4,096 characters without NUL or line breaks. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-80 | Require a 1 to 255 character stdin name without path separators, NUL or line breaks. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-81 | Require a 1 to 128 character ASCII word or hyphen request identifier. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-82 | Reject URL credentials, ports and hash fragments. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-83 | Limit scheme opens to .md, .markdown, .mdown, .mkd and .mdx. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-84 | later: other platform. A broken Windows broker pipe rejects quit draining without an unhandled stream error. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-broker-failure.test.ts` | Data-driven test | not started |
| CLI-85 | Follow delivers Markdown before EOF and completes after the final bytes. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test | not started |
| CLI-86 | Closing the followed document completes the command with stdin still open. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test | not started |
| CLI-87 | Follow coalesces input while a render is pending and keeps only the accepted bytes at the limit. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test | not started |
| CLI-88 | Crash recovery preserves finished stream text and edits after EOF. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test | not started |
| CLI-89 | Installing again repairs an older SimpleMD link and leaves anything else alone. | `app/src/main/cli-link.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-link.test.ts` | Data-driven test | not started |
| CLI-90 | CLI errors distinguish missing files, directories, binary and permission failures. | `app/src/main/cli-open.ts` `app/src/main/files.ts` `app/src/main/markdown.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-91 | CLI heading acceptance uses rendered slugs and rejects unknown headings. | `app/src/main/cli-open.ts` `app/src/main/files.ts` `app/src/main/markdown.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-open.test.ts` | Data-driven test | not started |
| CLI-92 | Successful quit drains normal closed frames while cancellation keeps clients waiting. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-93 | Quit cleanup completes waiters and drains transport before closing it. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-94 | Quit completion queued before acceptance drains in protocol order. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-95 | A failed recovery cleanup is reported and quit still shuts everything down. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-96 | A failed CLI drain after recovery cleanup still closes the transport and exits. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test | not started |
| CLI-97 | Validates authentication, version, IDs, paths, commands and stdin lengths. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-98 | URL scheme accepts only decoded absolute open paths and one location. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-99 | Frames survive fragmentation and reject oversize declarations before allocation. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-100 | Wait tokens survive save and Save As, support multiple callers and end at removal. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-101 | Rejects unsafe runtime directories without changing them. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-102 | Rust client waits for close, rejects app failure, and disconnect removes its token. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-103 | later: other platform. Windows URL and CLI paths reject UNC and device names before filesystem access. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-104 | Runtime uses private user storage and ignores stale PID 1. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-105 | Refused socket is stale even when its state names a live PID. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-106 | A squatted runtime disables only the optional CLI server. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-107 | Authenticated waiters have a separate 256-connection cap. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-108 | Runtime cleanup removes its empty directory after listener shutdown. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-109 | A live listener is never reclaimed even if the PID is stale. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-110 | later: other platform. Windows quit drains closed replies before stopping the private-pipe broker. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-111 | CLI runtime ignores an ambient macOS TMPDIR. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-112 | CLI sends a literal dash as a file in singleton and batch opens. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-113 | CLI rejects socket paths longer than the platform limit before bind or connect. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-114 | Native follow sends UTF-8 before EOF and exits when the app closes an idle stream. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-115 | Native follow accepts a disk file and sends follow on open. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-116 | Startup includes a slow launcher and invalid state never launches the app. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-117 | later: other platform. Linux cold launch finds the packaged app or names the required fallback. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-118 | macOS launches once after PID reuse or a busy listener disappears. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-119 | Corrupt state.json recovers when socket is dead and Unix protocol errors send an error frame. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test | not started |
| CLI-120 | Only the window, document and revision that opened a stream can continue it. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-121 | A stream ends for good when its document leaves the revision it was opened for. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-122 | A stream number is never used twice, also after the worker starts counting again. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-123 | Closing or moving a document ends its stream and no other. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-124 | A stream opened without an owner is continued without one. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-125 | A stream opened before its window exists waits for the window that adopts it. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-126 | A prepared stream that no document took is abandoned, and a replaced one cannot be adopted. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-127 | Main names the sending window, the document and its revision for every stream call. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test | not started |
| CLI-128 | later: other platform. Windows acceptance deadline covers connection and first response, then stops for wait. | `app/native/src/cli/windows.rs` `app/src/main/cli-protocol.ts`<br>`app/test/windows-cli.test.ts` | Data-driven test | not started |

## Export and print

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| OUT-01 | Export standalone light HTML with reading typography. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-02 | Use frontmatter lang or language for the page language. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-03 | Embed supported local picture and srcset candidates. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-04 | Limit each image to 25 MiB. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-05 | Limit unique local image bytes to 64 MiB. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-06 | Limit encoded occurrences to 128 MiB. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-07 | Warn and continue on refused images. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-08 | Remove local link paths. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-09 | Block scripts in exported HTML. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-10 | Suppress referrers. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-11 | Print in a light palette at full page width. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Byte comparison with the old app | not started |
| OUT-12 | Write PDF in a light palette at full page width. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Byte comparison with the old app | not started |
| OUT-13 | Abort print or PDF after 2 seconds waiting for images. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Byte comparison with the old app | not started |
| OUT-14 | Choose Letter automatically for BZ, CA, CL, CO, CR, GT, MX, NI, PA, PH, PR, SV, US and VE and A4 otherwise. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Byte comparison with the old app | not started |
| OUT-15 | Enable dragging only after the prepared file is complete. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-16 | Invalidate prepared files after edits. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-17 | Invalidate on format changes. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-18 | Refresh on hover or focus after remote policy changes. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-19 | Retain drag files for 10 minutes. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-20 | Drag only receives a finished file for the right document revision. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-21 | Temporary exports expire after their retention window. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-22 | Failed or closing exports never become draggable. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-23 | A remote image preference change invalidates prepared exports and pending renders. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Byte comparison with the old app | not started |
| OUT-24 | Set the hidden PDF window title to the document title. | `app/src/main/export-job.ts`<br>`app/test/export-job.test.ts` | Byte comparison with the old app | not started |
| OUT-25 | Export preserves target permissions and creates files under umask. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Byte comparison with the old app | not started |
| OUT-26 | Use exclusive creation for no-clobber export on EPERM, ENOTSUP or EXDEV. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Byte comparison with the old app | not started |
| OUT-27 | Existing exports fail before rendering with --force guidance, and force replaces atomically. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Byte comparison with the old app | not started |
| OUT-28 | A writer winning after preflight gets a clear no-clobber error. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Byte comparison with the old app | not started |
| OUT-29 | A save dialog keeps the requested document and revision through the write. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Byte comparison with the old app | not started |
| OUT-30 | Export and print retry the requested text after the editor changes. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Byte comparison with the old app | not started |
| OUT-31 | KaTeX font URL replacements embed every format without nested url(). | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-32 | Local images embed exact bytes and decode encoded filenames. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-33 | Installed KaTeX CSS embeds all fonts with closed URL delimiters. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-34 | HTML export retains theme fragments and responsive candidates without disk paths. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-35 | Export embeds canonical aliases once and accounts for unique image bytes. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-36 | Export starts at most four physical image reads at once. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-37 | Responsive export accepts a public root only at its detected location. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Byte comparison with the old app | not started |
| OUT-38 | Non-math documents omit KaTeX assets and preserve native notices. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Byte comparison with the old app | not started |
| OUT-39 | Native image assembly embeds granted raster data and replaces unreadable images. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Byte comparison with the old app | not started |
| OUT-40 | Standalone HTML preserves generated content and denies active/remote author content. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Byte comparison with the old app | not started |
| OUT-41 | Browser bundle runs with only ECMAScript built-ins and in Apple JavaScriptCore. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Byte comparison with the old app | not started |
| OUT-42 | Static-assets.ts matches generate-static-assets.ts byte-for-byte. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Byte comparison with the old app | not started |

## Quick Look

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| QL-01 | Read only regular files for Finder previews. | `app/native/quicklook/preview/PreviewSource.swift` `app/native/quicklook/RegularFile.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-02 | Truncate at a UTF-8 boundary within 4 MiB and indicate truncation. | `app/native/quicklook/preview/PreviewSource.swift` `app/native/quicklook/RegularFile.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-03 | Detect invalid UTF-8. | `app/native/quicklook/preview/PreviewSource.swift` `app/native/quicklook/RegularFile.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-04 | Render static Markdown without network access. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-05 | Keep MDX inert in Finder. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-06 | Limit output to 8 MiB. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-07 | Use a 1.5 second rendering deadline. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-08 | Fall back to escaped source within 192 KiB. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-09 | Accept local PNG, JPEG, GIF and WebP by detected type. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-10 | Limit individual images to 2 MiB. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-11 | Budget 4 MiB of image data in total. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-12 | Limit decoded images to 16,777,216 pixels in aggregate. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-13 | Read at most 64 KiB for thumbnails. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Headless picture | not started |
| QL-14 | Draw a Core Text title card. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Headless picture | not started |
| QL-15 | Retain up to 24 excerpt lines. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Headless picture | not started |
| QL-16 | Distinguish code lines in the thumbnail. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Headless picture | not started |
| QL-17 | later: other platform. Render the Windows Explorer preview with the shared static pipeline. | `app/native/windows-preview/src/handler.rs` `app/native/windows-preview/src/content.rs` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/windows-preview.test.ts` | Headless picture | not started |
| QL-18 | Preview removes local navigation from Markdown and every author link attribute. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-19 | Duplicate IDs retain suffix collisions and finish within the preview deadline. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-20 | Deep author content is flattened at depth 512 without dropping text. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-21 | Preview CSP and media cannot load local files. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-22 | Theme fragments survive replacement with embedded raster images. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-23 | Preview and thumbnail log interpolation keeps filenames private. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-24 | Static render exceptions return escaped plain-text source. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Headless picture | not started |
| QL-25 | later: other platform. Windows bundle matches Quick Look static HTML on shared fixtures. | `app/native/windows-preview/src/handler.rs` `app/src/shared/render-browser.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/windows-preview.test.ts` | Headless picture | not started |
| QL-26 | Reserve 100 ms at the end of the preview deadline when deciding whether to embed more images. | `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/preview/Tests.swift` | Data-driven test | not started |

## Vim

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| VIM-01 | Leave Vim off by default. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-02 | Enable modal keys in all three editing modes. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-03 | Give normal mode priority over editing keys. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-04 | Preserve Markdown bindings in insert mode. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-05 | Consume Vim Escape before leaving Zen. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-06 | Reflect mode changes in editor state. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-07 | Ignore a late Vim load after disabling it. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand | not started |
| VIM-08 | Vim normal-mode keys never edit the file and insert mode keeps the Markdown keymap. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | By hand | not started |

## Spelling

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| SPELL-01 | Check prose by default. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-02 | Skip code. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-03 | Skip frontmatter. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-04 | Skip link addresses. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-05 | Skip HTML tags. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-06 | Skip JSX syntax. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-07 | Reject stale replacements. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-08 | Reject multiline replacements. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-09 | Isolate each correction in undo history. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-10 | Offer corrections for the misspelled word. | `app/src/main/context-menu.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| SPELL-11 | Show No Spelling Suggestions when there are none. | `app/src/main/context-menu.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| SPELL-12 | Add a word to the dictionary. | `app/src/main/context-menu.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| SPELL-13 | The spelling checker reads prose and skips front matter, code and addresses in Source and Live. | `app/src/renderer/spelling.ts`<br>`app/test/editing-dom.test.ts` | By hand | not started |
| SPELL-14 | Native templates contain link, image, editor and spelling actions. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| SPELL-15 | Spelling replacement and undo preserve BOM and mixed line endings. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| SPELL-16 | One unsafe URL keeps spelling, selection and the other valid URL. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| SPELL-17 | The spelling checker skips code, addresses and HTML tags and nothing else. | `app/src/renderer/mdx-syntax.ts` `app/src/renderer/spelling.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-18 | Only the lines on screen are examined. | `app/src/renderer/mdx-syntax.ts` `app/src/renderer/spelling.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/spelling-scope.test.ts` | By hand | not started |
| SPELL-19 | Static preview removes remote Markdown and picture candidates across URL spellings. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/renderer/spelling.ts`<br>`app/test/static-html.test.ts` | By hand | not started |
| SPELL-20 | Events that carry the stored name reach a watcher opened under another spelling. | `app/src/main/document-registry.ts` `app/src/main/files.ts` `app/src/renderer/spelling.ts`<br>`app/test/watch-names.test.ts` | By hand | not started |

## Updates, default app, login and tray

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| APP-01 | Require a signed packaged app with update metadata. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-02 | Check automatically at most once per 24 hours by default. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-03 | Allow manual checks despite disabled automatic checks. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-04 | Time out checks after 60 seconds. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-05 | Offer Restart Now for a prepared update. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-06 | Default to Later. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-07 | Install deferred updates on quit. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand | not started |
| APP-08 | Request Mac associations for .md, .markdown, .mdown, .mkd and .mdx. | `app/src/main/default-app.ts` `app/native/default-app/DefaultApp.swift` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-09 | later: other platform. Open Windows Default apps for manual selection. | `app/src/main/default-app.ts` `app/native/default-app/DefaultApp.swift` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-10 | Leave launch at login off by default. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand | not started |
| APP-11 | Register login launch on request. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand | not started |
| APP-12 | Keep the app resident after the last window closes. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand | not started |
| APP-13 | Open Settings from the tray. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand | not started |
| APP-14 | Quit explicitly with Command+Q. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand | not started |
| APP-15 | Limit native recent documents to 12. | `app/src/main/recents.ts` `app/src/main/open-history.ts`<br>`app/test/native-recents.test.ts` `app/test/open-history.test.ts` | By hand | not started |
| APP-16 | Clear Open Quickly history with Clear Menu. | `app/src/main/recents.ts` `app/src/main/open-history.ts`<br>`app/test/native-recents.test.ts` `app/test/open-history.test.ts` | By hand | not started |
| APP-17 | Save pending changes before showing the native Share sheet. | `app/src/main/share.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` | By hand | not started |
| APP-18 | Reveal the current file in Finder. | `app/src/main/share.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` | By hand | not started |
| APP-19 | Migrate legacy settings without caches. | `app/src/main/settings-store.ts` `app/src/main/settings.ts` `app/src/main/main.ts`<br>`app/test/settings.test.ts` | By hand | not started |
| APP-20 | Ignore retired preview and shortcut settings on load. | `app/src/main/settings-store.ts` `app/src/main/settings.ts` `app/src/main/main.ts`<br>`app/test/settings.test.ts` | By hand | not started |
| APP-21 | Hide the focused visible window when clicking the tray icon. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-22 | Reveal the document window on a tray click when hidden. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-23 | Create a file from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-24 | Open the file picker from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-25 | Select the default editing mode from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-26 | Select appearance from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-27 | Toggle Launch at Login from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-28 | Quit from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand | not started |
| APP-29 | Create a document from the welcome screen. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand | not started |
| APP-30 | Open the file dialog from the welcome screen. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand | not started |
| APP-31 | Show up to five recent Markdown files with parent folder names. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand | not started |
| APP-32 | Append Open Quickly when more than five qualify. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand | not started |
| APP-33 | Disable the default app button during registration. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand | not started |
| APP-34 | Remember dismissal of the default app offer. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand | not started |
| APP-35 | Default-app results distinguish success, system refusal, unregistered extensions and malformed helper output. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-36 | later: other platform. Windows default-app action opens only the OS settings page. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-37 | later: other platform. Linux default-app action verifies both registered Markdown types and reports partial changes. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-38 | The default-app offer is made only when the system says another app opens Markdown. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-39 | Hiding the offer is permanent. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand | not started |
| APP-40 | Login display uses actual registration and failed changes report an error. | `app/src/main/login-registration.ts` `app/src/main/main.ts`<br>`app/test/login-registration.test.ts` | By hand | not started |
| APP-41 | later: other platform. Linux login query reads the registered entry, including system disables. | `app/src/main/login-registration.ts` `app/src/main/main.ts`<br>`app/test/login-registration.test.ts` | By hand | not started |
| APP-42 | Recents add, deduplicate, respect OS removals and clear. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand | not started |
| APP-43 | later: other platform. Windows clears only its custom Recent category and keeps New Window. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand | not started |
| APP-44 | later: other platform. Clear Menu never invokes Windows global history clearing. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand | not started |
| APP-45 | Removing one missing file keeps the other macOS recents in order. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand | not started |
| APP-46 | Update menu reflects checks, download readiness and errors. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand | not started |
| APP-47 | Update staging happens after settlement without resource teardown and failure restores editing. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand | not started |
| APP-48 | Cancelled document settlement never hands off to the installer. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand | not started |
| APP-49 | macOS hands off after cleanup and exits only on the ten-second fallback. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand | not started |
| APP-50 | A handoff that throws after cleanup still exits on the fallback. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand | not started |
| APP-51 | Asynchronous cleanup failure never arms Squirrel and permits another install. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand | not started |
| APP-52 | Updates skip development and unsigned macOS, including manual requests. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand | not started |
| APP-53 | Automatic checks respect preference and persisted daily limit. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand | not started |
| APP-54 | later: other platform. Require publisher metadata for Windows updates. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand | not started |
| APP-55 | Packages without app-update.yml skip automatic and manual updates. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand | not started |
| APP-56 | Keep update installation retryable after failed quit or restart attempts. | `app/src/main/updater.ts` `app/src/main/main.ts`<br>`app/test/updater-behavior.test.ts` | By hand | not started |
| APP-57 | later: other platform. Leave Linux updates to the package manager. | `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` | Data-driven test | not started |

## Accessibility

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| A11Y-01 | Keep keyboard focus inside open pickers. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand | not started |
| A11Y-02 | Expose the current picker option to assistive technology. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand | not started |
| A11Y-03 | Return focus after cancelling a picker. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand | not started |
| A11Y-04 | Show the reading pane focus ring after leaving editing. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand | not started |
| A11Y-05 | Respect system Reduce Motion. | `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-06 | Disable animation when ui-motion is off. | `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-07 | Announce removed text on focused deletion marks. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-08 | Expose table sort direction to assistive technology. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-09 | Scroll focused table regions with arrows and Page Up or Page Down. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-10 | Activate sortable headers with Enter or Space. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-11 | Ignore picker shortcuts during IME composition. | `app/src/renderer/pane.ts` `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand | not started |
| A11Y-12 | Keep focus on a toggled checkbox. | `app/src/renderer/pane.ts` `app/src/renderer/reader-focus.ts` `app/src/renderer/app.ts`<br>`app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-13 | Name each checkbox with its task text. | `app/src/renderer/pane.ts` `app/src/renderer/reader-focus.ts` `app/src/renderer/app.ts`<br>`app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-14 | Add a table scroll stop only for overflow. | `app/src/renderer/pane.ts` `app/src/renderer/reader-focus.ts` `app/src/renderer/app.ts`<br>`app/test/read-interaction-dom.test.ts` | By hand | not started |
| A11Y-15 | Open keyboard-triggered pickers instantly. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-16 | Animate pointer-opened pickers over 120 ms. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-17 | Dismiss animated panels over 100 ms. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-18 | Animate sidebar and split changes over 200 ms. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-19 | Keep documents intact across changes in system motion preferences. | `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand | not started |
| A11Y-20 | Context validation rejects unsafe protocols, traversal and symlink escapes. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/app.ts`<br>`app/test/native-context.test.ts` | By hand | not started |
| A11Y-21 | Native context accepts a folder alias within the canonical document grant. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/app.ts`<br>`app/test/native-context.test.ts` | By hand | not started |

## Security limits

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| SEC-01 | Allow only authorTags in the policy including figure and figcaption. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-02 | Allow only globalAttrs and the exact perTag additions. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-03 | Remove author event handlers. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-04 | Remove author style and class. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-05 | Reject customized built-ins. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-06 | Remove author data and ARIA attributes. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-07 | Prevent generated-widget impersonation. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-08 | Prefix author fragment identifiers with user-content-. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-09 | Rewrite ID references consistently. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-10 | Resolve collisions with incrementing suffixes. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-11 | Validate schemes before and after URL resolution. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-12 | Allow mailto only for links. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-13 | Reject explicit file URLs from author content. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-14 | Reject data URLs. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-15 | Resolve leading slashes inside the document folder without a project root. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-16 | Require real paths inside the permitted document, Git or Astro roots. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-17 | Require regular local image files. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-18 | Block remote image requests when remote-images is false. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-19 | Block remote video requests under the same setting. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-20 | Keep remote navigation links available. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-21 | Deny arbitrary navigation from document content. | `app/src/main/main.ts` `app/src/main/resource-policy.ts`<br>`app/test/resource-policy-dom.test.ts` `app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-22 | Keep document execution isolated from privileged file operations. | `app/src/main/main.ts` `app/src/main/resource-policy.ts`<br>`app/test/resource-policy-dom.test.ts` `app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-23 | Reject more than 32 spelling suggestions. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test | not started |
| SEC-24 | Reject empty suggestions or suggestions over 256 characters. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test | not started |
| SEC-25 | Reject misspelled words longer than 256 characters. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test | not started |
| SEC-26 | Discard nonfragment context URLs longer than 8,192 characters. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test | not started |
| SEC-27 | Expire cached roots after 2 seconds. | `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-28 | Limit the root cache to 128 entries. | `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-29 | Preserve the fragment and requested tab for Astro and file links. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-30 | A linked alias uses the checked file and keeps its logical name. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-31 | Focus the same tab regardless of whether the alias or real path opened first. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-32 | A sibling link from a symlinked folder opens a tab with the same folder spelling. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-33 | Opening a project link uses current roots even within the render cache lifetime. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-34 | A link to something that is not a note says so, and LICENSE opens. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test | not started |
| SEC-35 | Every HTML parser or insertion in app source has an explicit owned path. | `app/src/shared/sanitizer-policy.ts`<br>`app/test/html-sinks.test.ts` | Data-driven test | not started |
| SEC-36 | The sink audit catches direct, computed and parser insertions. | `app/src/shared/sanitizer-policy.ts`<br>`app/test/html-sinks.test.ts` | Data-driven test | not started |
| SEC-37 | Document text limits count bytes and retain UTF-8 at the boundary. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test | not started |
| SEC-38 | Document path arguments require absolute local filenames. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test | not started |
| SEC-39 | Image uploads have a bounded size and a short extension. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test | not started |
| SEC-40 | Editor settings cannot patch persisted application state. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test | not started |
| SEC-41 | Electron checks document and print image requests against local roots and remote settings. | `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy-dom.test.ts` | Data-driven test | not started |
| SEC-42 | A desktop image request needs a document scope even inside an open document's folder. | `app/src/main/resource-policy.ts` `app/src/shared/document-resource-url.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-43 | Removing the project marker immediately removes the broader resource root. | `app/src/main/resource-policy.ts` `app/src/shared/document-resource-url.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-44 | Untracked webContents fail closed except for canonical renderer assets and file://localhost is intercepted. | `app/src/main/resource-policy.ts` `app/src/shared/document-resource-url.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy.test.ts` | Data-driven test | not started |
| SEC-45 | Static author policy matches every sanitizer fixture and all 41 corpus documents' raw HTML. | `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-46 | Policy attributes, inert document constructs and slot-name spoofing match the renderer. | `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-47 | 4,000 hostile inputs remain inert and match DOMPurify after browser reparse. | `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitize-static.test.ts` | Data-driven test | not started |
| SEC-48 | Author HTML hostile fixtures produce the expected DOM. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test | not started |
| SEC-49 | Reused generated IDs recover after an earlier duplicate is removed. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test | not started |
| SEC-50 | Generated nodes retain their policies inside an author wrapper. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test | not started |
| SEC-51 | MDX lowercase elements share the author policy and expressions remain inert. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test | not started |
| SEC-52 | Relative resources and links cannot climb out of their allowed folder. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-53 | Export skips missing, unsupported and escaped symlink images. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-54 | A nonregular document fails fast without blocking the next read. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-55 | Immutable files open read-only and refuse saves without locked temp files. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-56 | Iterative tree validation accepts deep content and rejects cycles. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-57 | 5000 nested JSX elements retain their deepest content. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-58 | Documents and export images enforce their byte limits. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-59 | Metadata copy never propagates immutable BSD flags. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-60 | A FIFO image is skipped without blocking the remaining export. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-61 | An author-controlled Astro public symlink cannot grant an outside root. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test | not started |
| SEC-62 | Validates schemes before and after resolution. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-63 | Handles Markdown destinations, fragments and reserved filename characters. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-64 | Parses comma URLs and rejects malformed descriptors. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-65 | Use the Astro public root only for root-relative paths. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-66 | Source ranges move without changing content keys, including frontmatter and MDX. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-67 | Astro sibling links and images resolve through the real project containment check. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-68 | Remote resource URLs use their parsed protocol and preserve conventional link text. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |
| SEC-69 | Leading slash cannot inject schemes like /file:/// or /https://. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test | not started |

## Performance limits

| ID | Feature | Old code and old tests | Proof planned for the new app | State |
| --- | --- | --- | --- | --- |
| PERF-01 | Require cold launch p95 below 800 ms over at least 20 samples. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-02 | Require warm opens p95 below 150 ms over at least 20 samples. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-03 | Require a readable first screen through 20 MB at p95 below 200 ms over at least 20 samples. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-04 | Switch to a 100k Read tab at p95 below 50 ms. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-05 | Switch to a 100k Live tab at p95 below 50 ms. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-06 | Limit 100k typing p95 excess over a matched control to one frame plus 8 ms for at least 40 keys per mode, position and pane count. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-07 | Keep settled single-document physical footprint below 200 decimal MB. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-08 | Limit average extra memory across four additional medium tabs to 25 MB each. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | By hand | not started |
| PERF-09 | Share a 16 MiB cache budget across owners. | `app/src/main/cache-budget.ts` `app/src/main/render-cache.ts`<br>`app/test/byte-cache.test.ts` `app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-10 | Cap render cache entries at 24. | `app/src/main/cache-budget.ts` `app/src/main/render-cache.ts`<br>`app/test/byte-cache.test.ts` `app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-11 | Bound syntax highlighting at 100,000 characters. | `app/src/shared/render-core.ts`<br>`app/test/render-highlighting.test.ts` `app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-12 | Batch streamed blocks around 64 KiB. | `app/src/shared/render-core.ts`<br>`app/test/render-highlighting.test.ts` `app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-13 | Limit retained editor history to 2,000,000 estimated bytes. | `app/src/renderer/editor-history.ts` `app/src/shared/render-core.ts`<br>`app/test/editor-history.test.ts` | Model/property test | not started |
| PERF-14 | Bound history depth at 1,000. | `app/src/renderer/editor-history.ts` `app/src/shared/render-core.ts`<br>`app/test/editor-history.test.ts` | Model/property test | not started |
| PERF-15 | Bound initial document mounting work on long generated documents. | `app/src/renderer/pane.ts`<br>`app/test/mount-work-dom.test.ts` `app/test/mount-work-document.ts` | Model/property test | not started |
| PERF-16 | An unchanged list is a delta of a few numbers and keeps every block object. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-17 | An edit names only the blocks between the kept head and the shifted tail. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-18 | List item ranges move with a shifted tail and a changed range is sent again. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-19 | Reordered, removed and emptied lists apply exactly. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-20 | A delta is refused by a receiver that holds other blocks. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-21 | A resync keeps the HTML the receiver already has and sends the rest. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-22 | Malformed deltas are rejected before they are applied. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-23 | An unchanged render and a one-line edit send a small reply for a large document. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-24 | Applying a single-block delta on 24k blocks avoids rebuilding a full-list key set while preserving uniqueness. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test | not started |
| PERF-25 | Readable code arrives before highlighting and keyed patches equal a full render. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-26 | A replaced stream cannot return old patches. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-27 | A huge document sends a prefix and bounded block batches before the final oracle. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-28 | Nested fences and MDX child fences receive their final highlight patches. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-29 | Stream completion seeds IncrementalBlocks for large files over STREAM_PREFIX_THRESHOLD. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test | not started |
| PERF-30 | Cache namespaces share one budget and evict their least recently used values. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Model/property test | not started |
| PERF-31 | Thread owners reserve against the same cap and shutdown releases their reservations. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Model/property test | not started |
| PERF-32 | A reservation that can never fit fails without evicting the owner that asked. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Model/property test | not started |
| PERF-33 | Retained bytes are counted beside the evictable total and released with their owner. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Model/property test | not started |
| PERF-34 | Eviction follows use order through repeated hits, replacements and releases. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Model/property test | not started |
| PERF-35 | Random edit deltas equal a fresh full parse after every edit. | `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/block-delta.ts` `app/src/shared/render-core.ts`<br>`app/test/incremental-blocks.test.ts` | Model/property test | not started |
| PERF-36 | A shifted unchanged block retains its identity and sends no HTML. | `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/block-delta.ts` `app/src/shared/render-core.ts`<br>`app/test/incremental-blocks.test.ts` | Model/property test | not started |
| PERF-37 | Retained list item source ranges shift with a delta without resending HTML. | `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/block-delta.ts` `app/src/shared/render-core.ts`<br>`app/test/incremental-blocks.test.ts` | Model/property test | not started |
| PERF-38 | The launch document is read and its render dispatched before anything waits. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Model/property test | not started |
| PERF-39 | Only the first document of a launch is prepared, and only its own open takes it. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Model/property test | not started |
| PERF-40 | A launch file that cannot be read, or is too large, is left to the ordinary open. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Model/property test | not started |
| PERF-41 | A render that fails or is never taken is not an unhandled rejection, and can be released. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Model/property test | not started |
| PERF-42 | The waiting-free read returns what the ordinary read returns. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Model/property test | not started |
| PERF-43 | Mounting a render touches the blocks that changed, and a stream costs what it adds. | `app/src/shared/render-core.ts`<br>`app/test/mount-work-dom.test.ts` | Model/property test | not started |
| PERF-44 | Rejects page-load-only and different-document launches. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-45 | Rejects driver assertions even if a legacy driver exits successfully. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-46 | Rejects nonzero exits after a usable mark. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-47 | Requires a stable final memory window and keeps high plateaus eligible. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-48 | Rejects old stable memory, growth, and late process changes. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-49 | Uses nearest-rank percentiles and strict targets without mutating samples. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-50 | Requires a matching arrival and readable marker after the external start. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-51 | Cold-launch stages come from the app's markers and put renderer times on main's clock. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-52 | Memory diagnostics take the median footprint of each process type and change no gate. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-53 | Idle diagnostics report wakeups and CPU between the two observations. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-54 | Keeps censored events in the denominator without inventing zero durations. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-55 | Times acknowledgements outside the child and rejects errors after markers. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-56 | Calibrated typing keeps censoring bounds, requires evidence, and catches added frames. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test | not started |
| PERF-57 | Preserves a balanced author wrapper and its source range on disk. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-58 | Rejects a cached image when a nearer public folder appears. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-59 | Reuses the worker's context for a file at the filesystem root. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-60 | Persists valid entries and checks source, mtime and size. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-61 | Ignores legacy, stale, malformed and invalid block entries. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-62 | Caps the directory in bytes and refuses an oversized entry. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-63 | A write touches one entry and leaves the others byte for byte. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-64 | A second process finds the entry the first one wrote. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-65 | Upgrade discards cached lists without item ranges and persists current ranges. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-66 | Deduplicates shared block urls at top level on disk while returning full RenderedBlock shapes. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-67 | Persists and validates MDX metadata on disk while rejecting malformed mdx payloads. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test | not started |
| PERF-68 | Standalone browser core has no Node imports and renders without Node or a DOM. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test | not started |
| PERF-69 | Stdin MDX mode has no file location or cwd-relative image access. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test | not started |
| PERF-70 | A concurrent plain render cannot disable a pending fragment highlighter. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test | not started |
| PERF-71 | A block with more tokens than a call can take as arguments still renders. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test | not started |
| PERF-72 | Sibling MDX components are mapped with work that grows with their number. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts`<br>`app/test/render-scaling.test.ts` | Model/property test | not started |
| PERF-73 | A wide attribute list is scanned once, not once per character of the tag. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts`<br>`app/test/render-scaling.test.ts` | Model/property test | not started |
| PERF-74 | Static slots are named after one search of the strings, however many slots there are. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts`<br>`app/test/render-scaling.test.ts` | Model/property test | not started |
| PERF-75 | Retained blocks are counted while a document is open and released when it closes. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-76 | Blocks shared by two open documents stay retained until both close. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-77 | The highlighted pass renders only the blocks that contain a fence. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-78 | An unchanged render does no block or highlight work and one edit renders one block. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-79 | Rendering the same source again returns the last result without parsing. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-80 | A URL context change during rendering does not memoize old image URLs. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-81 | Streaming patches upgrade retained documents in-place so highlighted fences stay retained. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-82 | Dirty-window fast path handles clean edits, line shifts, duplicate keys, and H1 title updates. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-83 | Dirty-window fast path bails out cleanly on every cross-block hazard and matches a fresh parse. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test | not started |
| PERF-84 | Prose counting stays in the worker and returns selection counts. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-85 | Local link checks return locations through the link worker. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-86 | Keep rendering responsive during slow link checks on stat or directory traversal. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-87 | Stdin MDX mode crosses the worker without a file path. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-88 | A file render does not replace unchanged blocks in an ongoing stdin stream. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-89 | Renders full documents and fragments without blocking the parent event loop. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-90 | Streams a readable prefix before the deferred source and final highlights. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-91 | Stream the first screen even with a heading, frontmatter, paragraph, list, Setext title or reference first. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-92 | Stream completion resynchronizes deltas after an intervening full render. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-93 | Closing a document releases what the worker and main retain for it. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-94 | One huge list or table renders as a single block in every path. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-95 | A stream is continued only by the window, document and revision that opened it. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-96 | The launch render reaches the worker before the caller yields, and only its adopter continues it. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-97 | A stream number from before a worker restart does not reach the new worker's stream. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-98 | A stream reports its final blocks only when it runs to the end. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-99 | Worker errors reject every outstanding request. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-100 | Invalid worker responses reject requests instead of hanging. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-101 | MDX range requests return parser positions without rendering. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-102 | 20000 expression paragraphs finish within the worker deadline with no lost expressions. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-103 | Clean unexpected exit also rejects requests. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-104 | An unresponsive worker times out and disposal rejects future calls. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-105 | Disposal rejects queues immediately and resolves only after the worker exits. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-106 | Keeps one speculative slot and gives queued user requests priority. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test | not started |
| PERF-107 | List transaction scales from 5k to 20k lines for each line ending. | `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/source-transaction.ts` `app/src/shared/render-core.ts`<br>`app/test/source-transaction-cost.test.ts` | Model/property test | not started |
| PERF-108 | The dense typing fixture is real Markdown and stays out of the gate fixture set. | `app/src/shared/render-core.ts`<br>`app/test/typing-cpu.test.ts` | Model/property test | not started |
| PERF-109 | The typing CPU receipt reports microseconds and size-independent Live work for every case. | `app/src/shared/render-core.ts`<br>`app/test/typing-cpu.test.ts` | Model/property test | not started |
| PERF-110 | Prose counts parse a revision once and count only nonempty selections. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Model/property test | not started |
| PERF-111 | Typing and caret updates schedule no table menu IPC. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Model/property test | not started |
| PERF-112 | Folding schedules no syntax indexing after a keystroke. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Model/property test | not started |
| PERF-113 | Live reference and HTML context scans share one whole-tree walk per keystroke. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Model/property test | not started |

The Mac bindings below combine `app/src/shared/commands.ts`, `app/src/main/menu.ts`, `app/src/renderer/window-keymap.ts`, `app/src/renderer/editor-bindings.ts` and contextual controls. App commands win over conflicting editor defaults. Vim supplies its own modal command language.

## Mac shortcuts

| Keys | Action or context |
| --- | --- |
| `Command+,` | Settings |
| `Command+N` | New |
| `Command+Shift+O` | Open Quickly |
| `Command+S` | Save |
| `Command+Shift+S` | Save As |
| `Command+P` | Print |
| `Command+W` | Close Tab |
| `Command+Z` | Undo |
| `Command+Shift+Z` | Redo |
| `Command+F` | Find |
| `Command+G` | Find Next |
| `Command+Shift+G` | Find Previous |
| `Command+Option+E` | Use Selection for Find |
| `Command+B` | Bold |
| `Command+I` | Italic |
| `Command+Shift+X` | Strikethrough |
| `Command+K` | Link |
| `Command+Shift+J` | Zen Mode |
| `Command+Backslash` | Left and Right Panes |
| `Command+Shift+Backslash` | Top and Bottom Panes |
| `Command+Option+Right` | Focus Other Pane |
| `Command+Shift+]` | Next Tab |
| `Command+Shift+[` | Previous Tab |
| `Command+Shift+F6` | Switch to Last Active Tab |
| `Command+Shift+M` | Mark Seen |
| `Command+Option+Down` | Next Change |
| `Command+Option+Up` | Previous Change |
| `Command+E` | Read / Edit |
| `Command+Option+0` | Read |
| `Command+=` | Zoom In |
| `Command+-` | Zoom Out |
| `Command+0` | Actual Size |
| `Command+Option+Shift+O` | Outline |
| `Command+Shift+P` | Command Palette |
| `Control+Command+S` | Show Tab Sidebar |
| `Command+[` | Back |
| `Command+]` | Forward |
| `Command+Option+Shift+Down` | Next File in Folder |
| `Command+Option+Shift+Up` | Previous File in Folder |
| `Command+Option+1` | Live Preview |
| `Command+Option+2` | Side by side |
| `Command+Option+3` | Source |
| `Command+O` | Open |
| `Command+T` | New Tab |
| `Command+Q` | Quit |
| `Command+X` | Cut |
| `Command+C` | Copy |
| `Command+V` | Paste |
| `Command+A` | Select All |
| `Command+H` | Hide SimpleMD |
| `Command+Option+H` | Hide Others |
| `Control+Command+F` | Full Screen |
| `Option+Command+I` | Developer Tools (development only) |
| `Command+M` | Minimize |
| `Command+Shift+T` | Reopen Closed Tab |
| `Command+Option+F` | Find and Replace |
| `Control+G` | Go to Line |
| `Control+Command+1` | Heading 1 |
| `Control+Command+2` | Heading 2 |
| `Control+Command+3` | Heading 3 |
| `Control+Command+4` | Heading 4 |
| `Control+Command+5` | Heading 5 |
| `Control+Command+6` | Heading 6 |
| `Control+Command+0` | Body |
| `Command+L` | Toggle Task |
| Control+Tab / Control+Shift+Tab | Next / previous tab |
| Delete | Close a focused sidebar tab |
| Left / Right, with Shift for 10 px | Resize the sidebar by 1 px normally |
| Home / End | Set the sidebar divider to minimum / maximum |
| Arrows along the split axis / Home | Move a focused divider by 4 percentage points / reset to 50 percent |
| Arrow keys / Home / End | Move among modes / first / last mode |
| Up / Down or Control+P / Control+N | Previous / next picker option |
| Tab / Shift+Tab | Cycle picker controls, including the Open Quickly scope |
| Enter / Space | Change scope on its button |
| Enter / Command+Enter | Open Quickly in a tab / the other pane |
| Command+Shift+C | Copy the selected outline heading link or focused table as TSV |
| Up / Down / Home / End | Move among folder files or rail markers |
| Enter / Space | Activate a rail marker or sort a table header |
| Escape | Dismiss the active picker, preview or popup, cancel drag, return from folder list or leave Zen when unclaimed |
| Enter / Shift+Enter | Next / previous result in the Find field |
| Space | Toggle a focused editable task |
| Enter / Space | View a focused unlinked image |
| Option+Enter | View a linked image instead of following the link |
| Left / Right | Previous / next image in the viewer |
| + or = / - or _ / 0 | Enlarge / shrink / fit an image or diagram |
| Arrows / Page Up / Page Down | Scroll a focused table |
| Tab / Shift+Tab | Next / previous table cell, or indent / outdent a list item or selection |
| Enter / Backspace | Continue or exit a list / delete Markdown markup or a bracket pair |
| Command+/ | Toggle a Markdown or JSX comment |
| Command+Enter | Insert a blank line |
| Option+Up / Down | Move the current lines |
| Shift+Option+Up / Down | Copy the current lines |
| Command+Option+Backslash | Indent the selection |
| Command+Shift+K | Delete the line |
| Control+L | Select the line in the Mac editor keymap when available |
| Option+Shift+M | Toggle Tab focus mode |
| Command+D | Select the next occurrence |
| Command+Shift+L | Select all selection matches |
| F3 / Shift+F3 | Next / previous editor search result |
| Command+U / Command+Shift+U | Undo / redo a selection change |
| Escape | Simplify editor selections or close search when the focused control handles it |
| Arrows / Shift+arrows | Move by character or line / extend selection |
| Control+Left / Right | Move by syntax unit, with Shift to select |
| Option+Left / Right | Move by word, with Shift to select |
| Command+Left / Right or Home / End | Move to a line boundary, with Shift to select |
| Command+Up / Down or Command+Home / End | Move to a document boundary, with Shift to select |
| Control+Up / Down or Page Up / Down | Move by page, with Shift to select |
| Backspace / Delete | Delete backward / forward |
| Option+Backspace / Delete | Delete to the previous / next word boundary |
| Command+Backspace / Delete | Delete to the start / end of the line |
| Control+B / F / P / N | Move left / right / up / down, with Shift to select |
| Control+A / E | Go to line start / end, with Shift to select |
| Control+D / H | Delete forward / backward |
| Control+K | Delete to line end |
| Control+Option+H | Delete the previous word |
| Control+O | Split the line |
| Control+T | Transpose characters |
| Control+V | Page down |
| Enter / Shift+Enter | Next table row in the same column / insert a literal HTML line break |
| Command+click | Follow a Live link or jump between a note and its reference |
| Option+click | View an image in Live |
| Command+click / middle click | Open a folder file in a new tab |
| Control+Shift+A | Toggle block comment in the editor |
| Escape | Return to Vim normal mode before handling Zen |

## Config keys

| Key | Default | Allowed values |
| --- | --- | --- |
| `theme-light` | `editorial-light` | editorial-light, github-light, solarized-light, contrast-light |
| `theme-dark` | `editorial-dark` | editorial-dark, github-dark, solarized-dark, contrast-dark |
| `appearance` | `system` | system, light, dark |
| `reading-style` | `editorial` | editorial, github |
| `reading-font-family` | `Charter` | Nonblank family name up to 160 characters without ASCII controls or DEL |
| `reading-font-size` | `19` | 10 to 40 |
| `reading-line-height` | `1.68` | 1 to 2.5 |
| `content-width` | `58` | 40 to 160 |
| `outline-rail` | `true` | true, false |
| `outline-rail-levels` | `3` | Integers 1 to 6 |
| `image-folder` | `assets` | Relative folder of 1 to 160 characters with no empty, dot or dot-dot components, drive prefix, backslash, ASCII controls or DEL |
| `writing-font-family` | `Charter` | Nonblank family name up to 160 characters without ASCII controls or DEL |
| `writing-font-size` | `19` | 10 to 40 |
| `writing-line-height` | `1.68` | 1 to 2.5 |
| `writing-content-width` | `58` | 40 to 160 |
| `source-wrap` | `true` | true, false |
| `source-line-numbers` | `false` | true, false |
| `code-font-family` | `ui-monospace` | Nonblank family name up to 160 characters without ASCII controls or DEL |
| `code-font-size` | `14` | 10 to 40 |
| `code-line-height` | `1.55` | 1 to 2.5 |
| `code-content-width` | `100` | 40 to 200 |
| `paper-size` | `auto` | auto, a4, letter |
| `mode` | `live` | live, split, source |
| `open-quickly-scope` | `repo` | repo, everywhere |
| `open-in` | `tab` | tab, window |
| `tab-style` | `top` | top, sidebar |
| `sidebar-width` | `180` | Rounded and clamped to 140 to 420 |
| `sidebar-collapsed` | `false` | true, false |
| `folder-files` | `true` | true, false |
| `folder-files-collapsed` | `false` | true, false |
| `ui-motion` | `subtle` | subtle, off |
| `autosave` | `true` | true, false |
| `vim` | `false` | true, false |
| `spellcheck` | `true` | true, false |
| `remote-images` | `true` | true, false |
| `auto-update` | `true` | true, false |
| `launch-at-login` | `false` | true, false |

## Not planned

SimpleMD will not have a vault or file tree, AI features, a WYSIWYG document model, plugins, or publishing integrations. It stays one file at a time and fast.

The roadmap excludes a vault and a file tree. The sibling list reads one folder. The roadmap also says "one file at a time" although 0.5.0 opens multiple tabs and two panes.

## Evidence notes

The native README calls the CLI a later milestone. The Rust parser implements it, including a disk path for --follow as well as stdin. The application README says table commands never realign tables. Format Table is an explicit exception. The 20 MB first-screen target is separate from the 64 MiB read limit.

Coverage includes the harnesses and their supporting inputs. For licenses, manifests and reports the ID identifies the corpus they support. These files make no assertions of their own.

## Test coverage

| Old test file | IDs |
| --- | --- |
| `app/test/app-chrome.test.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-63, TAB-64 |
| `app/test/astro-routes.test.ts` | LINK-01, LINK-02, LINK-03, LINK-04, LINK-05, LINK-06, LINK-07, LINK-08, LINK-09, LINK-10, LINK-11, LINK-12, LINK-13 |
| `app/test/background-change-dom.test.ts` | WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, WATCH-08, WATCH-24 |
| `app/test/block-changes.test.ts` | WATCH-09, WATCH-10, WATCH-11, WATCH-12, WATCH-13, WATCH-14, WATCH-15, WATCH-16, WATCH-17, WATCH-18, WATCH-25, WATCH-26, WATCH-27, WATCH-28, MDX-12, WATCH-29, WATCH-30, WATCH-31, WATCH-32, WATCH-33, WATCH-34, WATCH-35, WATCH-36, WATCH-37, WATCH-38, WATCH-39, WATCH-40, WATCH-41, WATCH-42, WATCH-43, WATCH-44, WATCH-45, WATCH-46, WATCH-47 |
| `app/test/block-delta.test.ts` | PERF-16, PERF-17, PERF-18, PERF-19, PERF-20, PERF-21, PERF-22, PERF-23, PERF-24 |
| `app/test/block-stream.test.ts` | PERF-11, PERF-12, PERF-25, PERF-26, PERF-27, PERF-28, PERF-29 |
| `app/test/bundle-production.test.ts` | MDX-11 |
| `app/test/busy-file.test.ts` | SAVE-54, SAVE-55 |
| `app/test/byte-cache.test.ts` | PERF-09, PERF-10, PERF-30, PERF-31, PERF-32, PERF-33, PERF-34 |
| `app/test/byte-text.test.ts` | SAVE-01, SAVE-02, SAVE-03, SAVE-04, SAVE-05, SAVE-06, SAVE-07, SAVE-08, SAVE-09, SAVE-10, SAVE-11, SAVE-56, SAVE-57, SAVE-58, SAVE-59, SAVE-60 |
| `app/test/cli-broker-failure.test.ts` | CLI-51, CLI-52, CLI-53, CLI-54, CLI-55, CLI-56, CLI-57, CLI-58, CLI-59, CLI-60, CLI-61, CLI-62, CLI-84 |
| `app/test/cli-follow.test.ts` | CLI-34, CLI-35, CLI-36, CLI-37, CLI-38, CLI-39, CLI-40, CLI-41, CLI-42, CLI-43, CLI-85, CLI-86, CLI-87, CLI-88 |
| `app/test/cli-link.test.ts` | CLI-67, CLI-68, CLI-89 |
| `app/test/cli-open.test.ts` | CLI-01, CLI-02, CLI-03, CLI-04, CLI-05, CLI-06, CLI-07, CLI-08, CLI-09, CLI-10, CLI-11, CLI-12, CLI-13, CLI-14, CLI-15, CLI-16, CLI-17, CLI-18, CLI-19, CLI-20, CLI-21, CLI-22, CLI-23, CLI-24, CLI-25, CLI-26, CLI-27, CLI-28, CLI-29, CLI-30, CLI-31, CLI-32, CLI-33, CLI-63, CLI-64, CLI-65, CLI-66, CLI-90, CLI-91 |
| `app/test/cli-quit.test.ts` | CLI-23, CLI-24, CLI-25, CLI-26, CLI-27, CLI-28, CLI-29, CLI-30, CLI-31, CLI-32, CLI-33, CLI-92, CLI-93, CLI-94, CLI-95, CLI-96 |
| `app/test/cli.test.ts` | CLI-01, CLI-02, CLI-03, CLI-04, CLI-05, CLI-06, CLI-07, CLI-08, CLI-09, CLI-10, CLI-11, CLI-12, CLI-13, CLI-14, CLI-15, CLI-16, CLI-17, CLI-18, CLI-19, CLI-20, CLI-21, CLI-22, CLI-23, CLI-24, CLI-25, CLI-26, CLI-27, CLI-28, CLI-29, CLI-30, CLI-31, CLI-32, CLI-33, CLI-34, CLI-35, CLI-36, CLI-37, CLI-38, CLI-39, CLI-40, CLI-41, CLI-42, CLI-43, CLI-44, CLI-45, CLI-46, CLI-47, CLI-48, CLI-49, CLI-50, CLI-51, CLI-52, CLI-53, CLI-54, CLI-55, CLI-56, CLI-57, CLI-58, CLI-59, CLI-60, CLI-61, CLI-62, CLI-74, CLI-75, CLI-76, CLI-77, CLI-78, CLI-79, CLI-80, CLI-81, CLI-82, CLI-83, CLI-97, CLI-98, CLI-99, CLI-100, CLI-101, CLI-102, CLI-103, CLI-104, CLI-105, CLI-106, CLI-107, CLI-108, CLI-109, CLI-110, CLI-111, CLI-112, CLI-113, CLI-114, CLI-115, CLI-116, CLI-117, CLI-118, CLI-119 |
| `app/test/concurrent-files.test.ts` | SAVE-61, SAVE-62, SAVE-63, SAVE-64 |
| `app/test/config.test.ts` | CFG-01, CFG-02, CFG-03, CFG-04, CFG-05, CFG-06, CFG-07, CFG-08, CFG-09, CFG-10, CFG-11, CFG-12, CFG-13, CFG-14, CFG-25, CFG-26, CFG-27, CFG-28, CFG-29, CFG-30, CFG-31, CFG-32, CFG-33, CFG-34, CFG-35, CFG-36, CFG-37, CFG-38, CFG-39, CFG-40, CFG-41, CFG-42, CFG-43, CFG-44, CFG-45, CFG-46, CFG-47, CFG-48, CFG-49, CFG-50, CFG-51, CFG-52, CFG-53, CFG-54, CFG-55, CFG-56, CFG-57, CFG-58, CFG-59, CFG-60, CFG-61, CFG-62, CFG-63, CFG-64, CFG-65, CFG-66, CFG-67, CFG-68, CFG-69, CFG-70, CFG-71, CFG-72, CFG-73, CFG-74, CFG-75, CFG-76, CFG-77, CFG-78, CFG-79, CFG-80, CFG-81, CFG-82, CFG-83 |
| `app/test/conflict-copy.test.ts` | SAVE-65 |
| `app/test/corpus.test.ts` | GH-08, GH-10, GH-11 |
| `app/test/corpus/.gitignore` | GH-08 |
| `app/test/corpus/ATTRIBUTION.md` | GH-08 |
| `app/test/corpus/M2-REPORT.md` | GH-08 |
| `app/test/corpus/README.md` | GH-08 |
| `app/test/corpus/REPORT.md` | GH-08 |
| `app/test/corpus/browser.ts` | GH-08 |
| `app/test/corpus/dom-driver.cjs` | GH-08 |
| `app/test/corpus/licenses/KaTeX-KaTeX-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/appwrite-appwrite-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/axios-axios-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/cli-cli-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/d2l-ai-d2l-en-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/denoland-deno-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/electron-electron-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/eslint-eslint-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/expressjs-express-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/facebook-react-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/fastify-fastify-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/github-docs-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/jqlang-jq-COPYING.txt` | GH-08 |
| `app/test/corpus/licenses/lodash-lodash-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/mdx-js-mdx-license.txt` | GH-08 |
| `app/test/corpus/licenses/mermaid-js-mermaid-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/microsoft-TypeScript-LICENSE.txt.txt` | GH-08 |
| `app/test/corpus/licenses/microsoft-vscode-LICENSE.txt.txt` | GH-08 |
| `app/test/corpus/licenses/nodejs-node-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/oven-sh-bun-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/pnpm-pnpm-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/prettier-prettier-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/prisma-prisma-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/remarkjs-remark-license.txt` | GH-08 |
| `app/test/corpus/licenses/rollup-rollup-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/rust-lang-rust-LICENSE-APACHE.txt` | GH-08 |
| `app/test/corpus/licenses/rust-lang-rust-LICENSE-MIT.txt` | GH-08 |
| `app/test/corpus/licenses/sbarex-QLMarkdown-LICENSE.txt.txt` | GH-08 |
| `app/test/corpus/licenses/shadcn-ui-ui-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/supabase-supabase-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/sveltejs-svelte-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/tailwindlabs-tailwindcss-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/typst-typst-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/vitejs-vite-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/vuejs-core-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/webpack-webpack-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/withastro-astro-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/yarnpkg-berry-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/m2-worker-medium.json` | GH-08 |
| `app/test/corpus/manifest.json` | GH-08 |
| `app/test/corpus/normalize.ts` | GH-08 |
| `app/test/corpus/receipts.json` | GH-08 |
| `app/test/corpus/refresh.ts` | GH-08 |
| `app/test/corpus/snapshots/01-facebook-react-readme.html` | GH-08 |
| `app/test/corpus/snapshots/01-facebook-react-readme.md` | GH-08 |
| `app/test/corpus/snapshots/02-microsoft-vscode-readme.html` | GH-08 |
| `app/test/corpus/snapshots/02-microsoft-vscode-readme.md` | GH-08 |
| `app/test/corpus/snapshots/03-microsoft-TypeScript-readme.html` | GH-08 |
| `app/test/corpus/snapshots/03-microsoft-TypeScript-readme.md` | GH-08 |
| `app/test/corpus/snapshots/04-rust-lang-rust-readme.html` | GH-08 |
| `app/test/corpus/snapshots/04-rust-lang-rust-readme.md` | GH-08 |
| `app/test/corpus/snapshots/05-sbarex-qlmarkdown-test1.html` | GH-08 |
| `app/test/corpus/snapshots/05-sbarex-qlmarkdown-test1.md` | GH-08 |
| `app/test/corpus/snapshots/06-nodejs-node-readme.html` | GH-08 |
| `app/test/corpus/snapshots/06-nodejs-node-readme.md` | GH-08 |
| `app/test/corpus/snapshots/07-denoland-deno-readme.html` | GH-08 |
| `app/test/corpus/snapshots/07-denoland-deno-readme.md` | GH-08 |
| `app/test/corpus/snapshots/08-oven-sh-bun-readme.html` | GH-08 |
| `app/test/corpus/snapshots/08-oven-sh-bun-readme.md` | GH-08 |
| `app/test/corpus/snapshots/09-sveltejs-svelte-readme.html` | GH-08 |
| `app/test/corpus/snapshots/09-sveltejs-svelte-readme.md` | GH-08 |
| `app/test/corpus/snapshots/10-vuejs-core-readme.html` | GH-08 |
| `app/test/corpus/snapshots/10-vuejs-core-readme.md` | GH-08 |
| `app/test/corpus/snapshots/11-vitejs-vite-readme.html` | GH-08 |
| `app/test/corpus/snapshots/11-vitejs-vite-readme.md` | GH-08 |
| `app/test/corpus/snapshots/12-withastro-astro-readme.html` | GH-08 |
| `app/test/corpus/snapshots/12-withastro-astro-readme.md` | GH-08 |
| `app/test/corpus/snapshots/13-d2l-ai-d2l-en-linear-algebra.html` | GH-08 |
| `app/test/corpus/snapshots/13-d2l-ai-d2l-en-linear-algebra.md` | GH-08 |
| `app/test/corpus/snapshots/14-tailwindlabs-tailwindcss-readme.html` | GH-08 |
| `app/test/corpus/snapshots/14-tailwindlabs-tailwindcss-readme.md` | GH-08 |
| `app/test/corpus/snapshots/15-shadcn-ui-ui-readme.html` | GH-08 |
| `app/test/corpus/snapshots/15-shadcn-ui-ui-readme.md` | GH-08 |
| `app/test/corpus/snapshots/16-fastify-fastify-readme.html` | GH-08 |
| `app/test/corpus/snapshots/16-fastify-fastify-readme.md` | GH-08 |
| `app/test/corpus/snapshots/17-expressjs-express-readme.html` | GH-08 |
| `app/test/corpus/snapshots/17-expressjs-express-readme.md` | GH-08 |
| `app/test/corpus/snapshots/18-axios-axios-readme.html` | GH-08 |
| `app/test/corpus/snapshots/18-axios-axios-readme.md` | GH-08 |
| `app/test/corpus/snapshots/19-lodash-lodash-readme.html` | GH-08 |
| `app/test/corpus/snapshots/19-lodash-lodash-readme.md` | GH-08 |
| `app/test/corpus/snapshots/20-webpack-webpack-readme.html` | GH-08 |
| `app/test/corpus/snapshots/20-webpack-webpack-readme.md` | GH-08 |
| `app/test/corpus/snapshots/21-rollup-rollup-readme.html` | GH-08 |
| `app/test/corpus/snapshots/21-rollup-rollup-readme.md` | GH-08 |
| `app/test/corpus/snapshots/22-prettier-prettier-readme.html` | GH-08 |
| `app/test/corpus/snapshots/22-prettier-prettier-readme.md` | GH-08 |
| `app/test/corpus/snapshots/23-eslint-eslint-readme.html` | GH-08 |
| `app/test/corpus/snapshots/23-eslint-eslint-readme.md` | GH-08 |
| `app/test/corpus/snapshots/24-pnpm-pnpm-readme.html` | GH-08 |
| `app/test/corpus/snapshots/24-pnpm-pnpm-readme.md` | GH-08 |
| `app/test/corpus/snapshots/25-yarnpkg-berry-readme.html` | GH-08 |
| `app/test/corpus/snapshots/25-yarnpkg-berry-readme.md` | GH-08 |
| `app/test/corpus/snapshots/26-supabase-supabase-readme.html` | GH-08 |
| `app/test/corpus/snapshots/26-supabase-supabase-readme.md` | GH-08 |
| `app/test/corpus/snapshots/27-appwrite-appwrite-readme.html` | GH-08 |
| `app/test/corpus/snapshots/27-appwrite-appwrite-readme.md` | GH-08 |
| `app/test/corpus/snapshots/28-prisma-prisma-readme.html` | GH-08 |
| `app/test/corpus/snapshots/28-prisma-prisma-readme.md` | GH-08 |
| `app/test/corpus/snapshots/29-mermaid-js-mermaid-readme.html` | GH-08 |
| `app/test/corpus/snapshots/29-mermaid-js-mermaid-readme.md` | GH-08 |
| `app/test/corpus/snapshots/30-KaTeX-KaTeX-readme.html` | GH-08 |
| `app/test/corpus/snapshots/30-KaTeX-KaTeX-readme.md` | GH-08 |
| `app/test/corpus/snapshots/31-remarkjs-remark-readme.html` | GH-08 |
| `app/test/corpus/snapshots/31-remarkjs-remark-readme.md` | GH-08 |
| `app/test/corpus/snapshots/32-mdx-js-mdx-readme.html` | GH-08 |
| `app/test/corpus/snapshots/32-mdx-js-mdx-readme.md` | GH-08 |
| `app/test/corpus/snapshots/33-syntax-tree-mdast-readme.html` | GH-08 |
| `app/test/corpus/snapshots/33-syntax-tree-mdast-readme.md` | GH-08 |
| `app/test/corpus/snapshots/34-electron-electron-readme.html` | GH-08 |
| `app/test/corpus/snapshots/34-electron-electron-readme.md` | GH-08 |
| `app/test/corpus/snapshots/35-typst-typst-readme.html` | GH-08 |
| `app/test/corpus/snapshots/35-typst-typst-readme.md` | GH-08 |
| `app/test/corpus/snapshots/36-jqlang-jq-readme.html` | GH-08 |
| `app/test/corpus/snapshots/36-jqlang-jq-readme.md` | GH-08 |
| `app/test/corpus/snapshots/37-cli-cli-readme.html` | GH-08 |
| `app/test/corpus/snapshots/37-cli-cli-readme.md` | GH-08 |
| `app/test/corpus/snapshots/38-github-docs-writing-mathematical-expressions.html` | GH-08 |
| `app/test/corpus/snapshots/38-github-docs-writing-mathematical-expressions.md` | GH-08 |
| `app/test/corpus/snapshots/39-github-docs-creating-diagrams.html` | GH-08 |
| `app/test/corpus/snapshots/39-github-docs-creating-diagrams.md` | GH-08 |
| `app/test/corpus/snapshots/40-github-docs-organizing-information-with-collapsed-sections.html` | GH-08 |
| `app/test/corpus/snapshots/40-github-docs-organizing-information-with-collapsed-sections.md` | GH-08 |
| `app/test/corpus/snapshots/41-github-docs-basic-writing-and-formatting-syntax.html` | GH-08 |
| `app/test/corpus/snapshots/41-github-docs-basic-writing-and-formatting-syntax.md` | GH-08 |
| `app/test/corpus/tsconfig.json` | GH-08 |
| `app/test/daily-driver-dom.test.ts` | FIND-13, FIND-14, FIND-15, FIND-16, FIND-17, A11Y-01, A11Y-02, A11Y-03, A11Y-04, TAB-29, TAB-30, A11Y-11, FIND-18, FIND-19, LIVE-10, LIVE-11, READ-55, READ-56, READ-57, READ-58, READ-59, READ-60, READ-61, READ-62, TAB-118, TAB-119, TAB-120, SIDE-13, SIDE-14, SIDE-15 |
| `app/test/daily-driver-logic.test.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, OUT-11, OUT-12, OUT-13, OUT-14, CFG-84, CFG-85, MDX-13, CFG-86, CFG-87, CFG-88, CFG-89, CFG-90 |
| `app/test/daily-driver-menu.test.ts` | FIND-13, FIND-14, FIND-15, FIND-16, FIND-17, FIND-27 |
| `app/test/daily-driver-routing.test.ts` | NAV-09, NAV-10, NAV-11, NAV-12, NAV-13, NAV-14, NAV-15, NAV-16, SEC-27, SEC-28, SEC-29, SEC-30, SEC-31, SEC-32, SEC-33, SEC-34 |
| `app/test/data-safety-dom.test.ts` | SAVE-12, SAVE-13, SAVE-14, SAVE-15, SAVE-16, SAVE-17, SAVE-42, SAVE-43, SAVE-44, SAVE-45, SAVE-66, SAVE-216, SAVE-217 |
| `app/test/default-app.test.ts` | APP-08, APP-09, APP-35, APP-36, APP-37, APP-38, APP-39 |
| `app/test/directory-sync.test.ts` | SAVE-18, SAVE-19, SAVE-20, SAVE-21, SAVE-22, SAVE-23, SAVE-24, SAVE-25, SAVE-26, SAVE-67 |
| `app/test/document-session.test.ts` | LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, SAVE-68, SAVE-69, SAVE-70, SAVE-71, SAVE-72, SAVE-73, SAVE-74, SAVE-75, SAVE-76, SAVE-77, SAVE-78, SAVE-79, SAVE-80, SAVE-81, SAVE-82, SAVE-83, SAVE-84, SAVE-85, SAVE-86, SAVE-87, LOCK-11, SAVE-88, SAVE-89 |
| `app/test/document-title.test.ts` | READ-63, READ-64 |
| `app/test/dom-runner.ts` | GH-09 |
| `app/test/dormant-save.test.ts` | SAVE-90, SAVE-91 |
| `app/test/drag-export.test.ts` | OUT-15, OUT-16, OUT-17, OUT-18, OUT-19, OUT-20, OUT-21, OUT-22, OUT-23 |
| `app/test/editing-dom.test.ts` | SRC-01, SRC-02, SRC-03, SRC-04, SRC-05, SRC-06, SRC-07, SRC-08, LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, VIM-08, SRC-17, SRC-18, SRC-19, SPELL-13, SRC-20, SRC-21, SRC-22, SRC-23, SRC-24, SRC-25 |
| `app/test/editor-bindings.test.ts` | SRC-01, SRC-02, SRC-03, SRC-04, SRC-05, SRC-06, SRC-07, SRC-08, SRC-26, SRC-27, SRC-28, SRC-29, SRC-30, SRC-31, SRC-32, SRC-33, SRC-34, SRC-35, MDX-14, NAV-25 |
| `app/test/editor-closure.test.ts` | MDX-15 |
| `app/test/editor-history.test.ts` | PERF-13, PERF-14, SRC-36, SRC-37, SRC-38, MDX-16, SRC-39, SRC-40 |
| `app/test/editor-preferences.js` | CFG-21, CFG-22 |
| `app/test/editor-r2.js` | FMT-10 |
| `app/test/editor-regressions.js` | MDX-10 |
| `app/test/editor-restore-dom.test.ts` | SRC-09, SRC-10, SRC-11, SRC-12, SRC-13, SRC-14, SRC-15, SRC-16, SRC-41, MDX-17 |
| `app/test/editor-smoke.ts` | CFG-21, CFG-22, MDX-10, FMT-10 |
| `app/test/editor-text.test.ts` | SRC-42 |
| `app/test/engine-upgrades-dom.test.ts` | READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, LIVE-08, LIVE-09 |
| `app/test/export-job.test.ts` | OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07, OUT-08, OUT-09, OUT-10, OUT-11, OUT-12, OUT-13, OUT-14, OUT-24 |
| `app/test/export-write.test.ts` | CLI-44, CLI-45, CLI-46, CLI-47, CLI-48, CLI-49, CLI-50, OUT-25, OUT-26, OUT-27, OUT-28, OUT-29, OUT-30 |
| `app/test/file-actions.test.ts` | SAVE-31, SAVE-32, SAVE-33, SAVE-34, SAVE-35, SAVE-36, SAVE-37, SAVE-38, SAVE-52, SAVE-53, SAVE-92, SAVE-93, SAVE-94, SAVE-95, SAVE-96, SAVE-97, SAVE-98, SAVE-99, SAVE-100, SAVE-101, SAVE-102 |
| `app/test/file-metadata.test.ts` | SAVE-27, SAVE-28, SAVE-29, SAVE-30, SAVE-103, SAVE-104, SAVE-105, SAVE-106, SAVE-107, SAVE-108, SAVE-109, SAVE-110 |
| `app/test/file-tabs.test.ts` | TAB-65, TAB-66, TAB-67, TAB-68, TAB-69, TAB-70, TAB-71, TAB-72, TAB-73 |
| `app/test/files-tabs-dom.test.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, SAVE-31, SAVE-32, SAVE-33, SAVE-34, SAVE-35, SAVE-36, SAVE-37, SAVE-38, APP-17, APP-18, SAVE-48, TAB-74 |
| `app/test/files.test.ts` | SAVE-01, SAVE-02, SAVE-03, SAVE-04, SAVE-05, SAVE-06, SAVE-07, SAVE-08, SAVE-09, SAVE-10, SAVE-11, SAVE-111, SAVE-112, SAVE-113, SAVE-114, SAVE-115, SAVE-116, SAVE-117, SAVE-118, SAVE-119, SAVE-120, SAVE-121, SAVE-122, SAVE-123, SAVE-124, SAVE-214, SAVE-215 |
| `app/test/first-autosave.test.ts` | SAVE-12, SAVE-13, SAVE-14, SAVE-15, SAVE-16, SAVE-17, SAVE-125, SAVE-126, SAVE-127, SAVE-128 |
| `app/test/fixtures/bytes/.gitattributes` | SAVE-56 |
| `app/test/fixtures/bytes/astral.md` | SAVE-56 |
| `app/test/fixtures/bytes/binary-looking.md` | SAVE-56 |
| `app/test/fixtures/bytes/bom-crlf.md` | SAVE-56 |
| `app/test/fixtures/bytes/cr.md` | SAVE-56 |
| `app/test/fixtures/bytes/crlf.md` | SAVE-56 |
| `app/test/fixtures/bytes/invalid-utf8.md` | SAVE-120, SAVE-04 |
| `app/test/fixtures/bytes/irregular-table.md` | SAVE-56 |
| `app/test/fixtures/bytes/lf.md` | SAVE-56 |
| `app/test/fixtures/bytes/metadata.md` | SAVE-122 |
| `app/test/fixtures/bytes/mixed.md` | SAVE-56 |
| `app/test/fixtures/bytes/no-final-newline.md` | SAVE-56 |
| `app/test/fixtures/bytes/utf16be-bom.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/bytes/utf16be.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/bytes/utf16le-bom.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/bytes/utf16le.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/export-job-boundary.ts` | OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07, OUT-08, OUT-09, OUT-10, OUT-11, OUT-12, OUT-13, OUT-14, OUT-24 |
| `app/test/fixtures/mdx-editing.mdx` | MDX-01, MDX-02, MDX-03, MDX-04, MDX-05, MDX-06, MDX-07, MDX-08, MDX-09, MDX-34, MDX-35, MDX-36, MDX-37, MDX-38, MDX-39, MDX-40, MDX-41, MDX-42, MDX-43 |
| `app/test/fixtures/menu-boundary.ts` | FMT-14, FMT-15, FMT-16, FMT-17, FMT-18, FMT-19, FMT-20, FMT-21, FMT-22, FMT-23, FMT-24, FMT-25, FMT-26, FMT-27, FMT-28, FMT-29, FMT-30, FMT-31, FMT-32, FMT-33, FMT-34, FMT-35, FMT-36, FMT-37, FMT-38, FMT-39, FMT-40, FMT-41, FMT-42, FMT-43, FMT-44, FMT-45, FMT-46, FMT-47, FMT-121, FMT-122, FMT-123, FMT-124 |
| `app/test/fixtures/perf/.gitattributes` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/astro.mdx` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/bom.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/crlf.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/diagrams.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/fences.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/manifest.json` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/math.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/mixed.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/small.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/unicode.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/resource-window.ts` | SEC-21, SEC-22, SEC-41 |
| `app/test/flush-waiters.test.ts` | SAVE-129, SAVE-130 |
| `app/test/folder-files-dom.test.ts` | OPEN-01, OPEN-02, OPEN-03, OPEN-04, OPEN-05, OPEN-06, OPEN-07, OPEN-08, OPEN-09, OPEN-10, OPEN-11, OPEN-12, OPEN-13, OPEN-32 |
| `app/test/folder-files.test.ts` | OPEN-01, OPEN-02, OPEN-03, OPEN-04, OPEN-05, OPEN-06, OPEN-07, OPEN-08, OPEN-09, OPEN-10, OPEN-11, OPEN-12, OPEN-13, OPEN-33, OPEN-34, OPEN-35, OPEN-36, OPEN-37, OPEN-38, OPEN-39, OPEN-40, OPEN-41, OPEN-42, OPEN-43 |
| `app/test/folding.test.ts` | SRC-09, SRC-10, SRC-11, SRC-12, SRC-13, SRC-14, SRC-15, SRC-16, SRC-43, SRC-44, FIND-28, SRC-45, SRC-46, SRC-47 |
| `app/test/git-baseline.test.ts` | WATCH-19, WATCH-20, WATCH-21, WATCH-22, WATCH-23, WATCH-48, WATCH-49, WATCH-50, WATCH-51, WATCH-52, WATCH-53, WATCH-54, WATCH-55, WATCH-56, WATCH-57, WATCH-58, WATCH-59, WATCH-60, WATCH-61, WATCH-62 |
| `app/test/github-fidelity-dom.test.ts` | GH-09, GH-12 |
| `app/test/github-fidelity.test.ts` | GH-01, GH-02, GH-03, GH-04, GH-05, GH-06, GH-07, GH-13, GH-14, GH-15, GH-16, GH-17, GH-18, GH-19, GH-20, GH-21, GH-22, GH-23, GH-24, GH-25, GH-26, GH-27, GH-28, GH-29, GH-30, GH-31, GH-32 |
| `app/test/github-fidelity/browser.ts` | GH-09, GH-12 |
| `app/test/github-math-scaling.test.ts` | GH-33 |
| `app/test/html-sinks.test.ts` | SEC-35, SEC-36 |
| `app/test/html-to-markdown.test.ts` | CLIP-01, CLIP-02, CLIP-03, CLIP-04, CLIP-05, CLIP-06, CLIP-07, CLIP-26, CLIP-27, CLIP-28, CLIP-29, CLIP-30, CLIP-31, CLIP-32, CLIP-33, CLIP-34, CLIP-35, CLIP-36 |
| `app/test/image-store.test.ts` | CLIP-12, CLIP-13, CLIP-14, CLIP-15, CLIP-16, CLIP-17, CLIP-18, CLIP-37, CLIP-38, CLIP-39, CLIP-40, CLIP-41 |
| `app/test/incremental-blocks.test.ts` | PERF-35, PERF-36, PERF-37 |
| `app/test/inline-commands.test.ts` | FMT-01, FMT-02, FMT-03, FMT-04, FMT-05, FMT-06, FMT-14, FMT-15, FMT-16, FMT-17, FMT-18, FMT-48, FMT-49, FMT-50, FMT-51, FMT-52, FMT-53, FMT-54, FMT-55, FMT-56, FMT-57, FMT-58, FMT-59, FMT-60, FMT-61, MDX-18, MDX-19 |
| `app/test/ipc-input.test.ts` | SEC-37, SEC-38, SEC-39, SEC-40 |
| `app/test/launch-order.test.ts` | TAB-75, TAB-76, TAB-77, TAB-78, TAB-79, TAB-80, TAB-81, TAB-82, TAB-83, TAB-84, TAB-85 |
| `app/test/launch-prefetch.test.ts` | PERF-38, PERF-39, PERF-40, PERF-41, PERF-42 |
| `app/test/lifecycle-driver.test.ts` | SAVE-131, SAVE-132, SAVE-133, SAVE-134, SAVE-135 |
| `app/test/lifecycle-export.test.ts` | OUT-31, OUT-32, OUT-33, OUT-34, OUT-35, OUT-36, OUT-37 |
| `app/test/lifecycle.test.ts` | APP-10, APP-11, APP-12, APP-13, APP-14, SAVE-46, SAVE-47, SAVE-136, SAVE-137, SAVE-138, SAVE-139, SAVE-140, SAVE-141, SAVE-142, SAVE-143, SAVE-144, SAVE-145, SAVE-146, SAVE-147, SAVE-148, SAVE-149, SAVE-150, SAVE-151, SAVE-152, SAVE-153, SAVE-154, SAVE-155, SAVE-156, SAVE-157 |
| `app/test/live-block-cache.test.ts` | LIVE-12 |
| `app/test/live-context-incremental.test.ts` | LIVE-13, LIVE-14, LIVE-15, LIVE-16 |
| `app/test/live-context.test.ts` | LIVE-17, LIVE-18, LIVE-19, LIVE-20, LIVE-21, LIVE-22 |
| `app/test/live-state-oracle.test.ts` | LIVE-23 |
| `app/test/live-widget-state.test.ts` | LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, MDX-20, LIVE-24, LIVE-25, LIVE-26, LIVE-27, LIVE-28, LIVE-29, LIVE-30, LIVE-31, LIVE-32, LIVE-33, LIVE-34, LIVE-35, LIVE-36 |
| `app/test/local-links.test.ts` | LINK-01, LINK-02, LINK-03, LINK-04, LINK-05, LINK-06, LINK-07, LINK-08, LINK-09, LINK-10, LINK-11, LINK-12, LINK-14, LINK-15, LINK-16, MDX-21, LINK-17 |
| `app/test/login-registration.test.ts` | APP-10, APP-11, APP-12, APP-13, APP-14, APP-40, APP-41 |
| `app/test/long-names.test.ts` | SAVE-158, SAVE-159, SAVE-160, SAVE-161 |
| `app/test/markdown.test.ts` | READ-01, READ-02, READ-03, READ-04, READ-05, READ-06, READ-07, READ-08, READ-09, READ-10, GH-01, GH-02, GH-03, GH-04, GH-05, GH-06, GH-07, READ-65, READ-66, READ-67, READ-68, READ-69, READ-70, READ-71, READ-72, READ-73, READ-74, READ-75, READ-76, READ-77, READ-78, MDX-22, READ-79, READ-80, READ-81, READ-82, READ-83, READ-84, READ-85 |
| `app/test/mdx-preview.test.ts` | MDX-01, MDX-02, MDX-03, MDX-04, MDX-05, MDX-23, MDX-24, MDX-25, MDX-26, MDX-27, MDX-28, MDX-29, MDX-30, MDX-31, MDX-32, MDX-33 |
| `app/test/mdx-ranges.test.ts` | MDX-01, MDX-02, MDX-03, MDX-04, MDX-05, MDX-06, MDX-07, MDX-08, MDX-09, MDX-34, MDX-35, MDX-36, MDX-37, MDX-38, MDX-39, MDX-40, MDX-41, MDX-42, MDX-43 |
| `app/test/mdx-syntax.test.ts` | MDX-06, MDX-07, MDX-08, MDX-09, MDX-44, MDX-45, MDX-46, MDX-47, MDX-48 |
| `app/test/menu-state.test.ts` | TAB-31, TAB-32, TAB-33, TAB-40, TAB-41, TAB-42, TAB-43, TAB-44, TAB-45, TAB-46, TAB-47, TAB-48, TAB-49, TAB-50, TAB-51, TAB-52, TAB-53, TAB-54, TAB-55, TAB-56, TAB-57, TAB-58, TAB-59, TAB-60, TAB-61, TAB-62, TAB-86, TAB-87, TAB-88, TAB-89, CFG-114, CFG-115, TAB-121 |
| `app/test/metadata-warning.test.ts` | SAVE-27, SAVE-28, SAVE-29, SAVE-30, SAVE-162 |
| `app/test/metadata.test.ts` | READ-86, READ-87, READ-88, READ-89, READ-90, READ-91 |
| `app/test/missing-files.test.ts` | LOCK-12, SAVE-163, SAVE-164, SAVE-165, SAVE-166, SAVE-167, SAVE-168, SAVE-169, SAVE-170 |
| `app/test/motion-dom.test.ts` | A11Y-05, A11Y-06, A11Y-15, A11Y-16, A11Y-17, A11Y-18, A11Y-19 |
| `app/test/mount-work-document.ts` | PERF-15 |
| `app/test/mount-work-dom.test.ts` | PERF-15, PERF-43 |
| `app/test/native-context.test.ts` | SPELL-10, SPELL-11, SPELL-12, CLIP-19, CLIP-20, CLIP-21, CLIP-22, NAV-23, NAV-24, SEC-23, SEC-24, SEC-25, SEC-26, A11Y-20, A11Y-21, SPELL-14, SPELL-15, SPELL-16 |
| `app/test/native-recents.test.ts` | APP-15, APP-16, APP-42, APP-43, APP-44, APP-45 |
| `app/test/open-history.test.ts` | APP-15, APP-16, OPEN-44, OPEN-45, OPEN-46, OPEN-47 |
| `app/test/open-path.test.ts` | CLI-63, CLI-64, CLI-65, CLI-66, TAB-90 |
| `app/test/open-policy.test.ts` | LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, TAB-91, TAB-92, LOCK-13 |
| `app/test/open-quickly-dom.test.ts` | OPEN-14, OPEN-15, OPEN-16, OPEN-17, OPEN-18, OPEN-19, OPEN-20, OPEN-21, OPEN-22, OPEN-23, OPEN-24, OPEN-25, OPEN-26, A11Y-01, A11Y-02, A11Y-03, A11Y-04, OPEN-48 |
| `app/test/open-quickly.test.ts` | OPEN-14, OPEN-15, OPEN-16, OPEN-17, OPEN-18, OPEN-19, OPEN-20, OPEN-21, OPEN-22, OPEN-23, OPEN-24, OPEN-25, OPEN-26, OPEN-29, OPEN-30, OPEN-31, OPEN-49, OPEN-50, OPEN-51, OPEN-52, OPEN-53, OPEN-54, OPEN-55, OPEN-56, OPEN-57, OPEN-58, OPEN-59, OPEN-60, OPEN-62, OPEN-63 |
| `app/test/open-quickly/browser.ts` | OPEN-14, OPEN-15, OPEN-16, OPEN-17, OPEN-18, OPEN-19, OPEN-20, OPEN-21, OPEN-22, OPEN-23, OPEN-24, OPEN-25, OPEN-26, A11Y-01, A11Y-02, A11Y-03, A11Y-04, OPEN-48 |
| `app/test/outline-dom.test.ts` | NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08, NAV-26 |
| `app/test/outline-rail.test.ts` | NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08, NAV-17, NAV-18, NAV-27, NAV-28, NAV-29, NAV-30 |
| `app/test/pane-styles.test.ts` | SIDE-08 |
| `app/test/paste-context.test.ts` | CLIP-42, CLIP-43, CLIP-44, CLIP-45, CLIP-46 |
| `app/test/performance.test.ts` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/permission-recovery.test.ts` | SAVE-171 |
| `app/test/pin-restore.test.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, TAB-93, TAB-94, TAB-95, TAB-96 |
| `app/test/pinned-tabs.test.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, TAB-97, TAB-98, TAB-99, TAB-100 |
| `app/test/plain-error.test.ts` | SAVE-172, SAVE-173 |
| `app/test/preview-delay.test.ts` | SIDE-01, SIDE-02, SIDE-03, SIDE-04, SIDE-05, SIDE-09 |
| `app/test/product-feel-dom.test.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, CFG-23, CFG-24, OPEN-27, OPEN-28, APP-29, APP-30, APP-31, APP-32, APP-33, APP-34, FIND-29 |
| `app/test/prose-count.test.ts` | READ-41, READ-42, READ-43, READ-44, READ-45, READ-46, READ-49, READ-50, READ-92, READ-93, READ-94, READ-95, MDX-49, READ-96, READ-97 |
| `app/test/quicklook-security.test.ts` | QL-01, QL-02, QL-03, QL-04, QL-05, QL-06, QL-07, QL-08, QL-09, QL-10, QL-11, QL-12, QL-18, QL-19, QL-20, QL-21, QL-22, QL-23, QL-24 |
| `app/test/quit-safety.test.ts` | SAVE-174, SAVE-175, SAVE-176 |
| `app/test/r2-chrome.test.ts` | TAB-34, TAB-35, TAB-36, TAB-37, TAB-38, TAB-39, TAB-101, TAB-102 |
| `app/test/r2-reading.test.ts` | FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, WATCH-19, WATCH-20, WATCH-21, WATCH-22, WATCH-23, FIND-30 |
| `app/test/read-interaction-dom.test.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, READ-36, READ-37, READ-38, READ-39, READ-40, NAV-09, NAV-10, NAV-11, NAV-12, NAV-13, NAV-14, NAV-15, NAV-16, CLIP-08, CLIP-09, CLIP-10, CLIP-11, A11Y-07, A11Y-08, A11Y-09, A11Y-10, NAV-19, NAV-20, NAV-21, NAV-22, A11Y-12, A11Y-13, A11Y-14, FIND-31 |
| `app/test/read-once.test.ts` | SAVE-177, SAVE-178, SAVE-179, SAVE-180 |
| `app/test/reader-superpowers-dom.test.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-32, READ-33, READ-34, READ-35, WATCH-09, WATCH-10, WATCH-11, WATCH-12, WATCH-13, WATCH-14, WATCH-15, WATCH-16, WATCH-17, WATCH-18, A11Y-07, A11Y-08, A11Y-09, A11Y-10, READ-47, READ-48 |
| `app/test/reading-anchor-dom.test.ts` | NAV-31 |
| `app/test/recovery-journal.test.ts` | SAVE-39, SAVE-40, SAVE-41, SAVE-49, SAVE-50, SAVE-51, SAVE-181, SAVE-182, SAVE-183, SAVE-184, SAVE-185, SAVE-186, SAVE-187 |
| `app/test/render-cache.test.ts` | PERF-09, PERF-10, PERF-57, PERF-58, PERF-59, PERF-60, PERF-61, PERF-62, PERF-63, PERF-64, PERF-65, PERF-66, PERF-67 |
| `app/test/render-core.test.ts` | PERF-68, PERF-69, PERF-70, PERF-71 |
| `app/test/render-highlighting.test.ts` | PERF-11, PERF-12, GH-34 |
| `app/test/render-scaling.test.ts` | PERF-72, PERF-73, PERF-74 |
| `app/test/render-ux.test.ts` | READ-01, READ-02, READ-03, READ-04, READ-05, READ-06, READ-07, READ-08, READ-09, READ-10, READ-51, READ-52, READ-53, READ-54, READ-98 |
| `app/test/render-work.test.ts` | PERF-75, PERF-76, PERF-77, PERF-78, PERF-79, PERF-80, PERF-81, PERF-82, PERF-83 |
| `app/test/render-worker.test.ts` | PERF-84, PERF-85, PERF-86, PERF-87, PERF-88, PERF-89, PERF-90, PERF-91, PERF-92, PERF-93, PERF-94, PERF-95, PERF-96, PERF-97, PERF-98, PERF-99, PERF-100, PERF-101, PERF-102, PERF-103, PERF-104, PERF-105, PERF-106 |
| `app/test/renderer-behavior.test.ts` | READ-99 |
| `app/test/renderer/app-chrome.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-63, TAB-64 |
| `app/test/renderer/background-change.ts` | WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, WATCH-08, WATCH-24 |
| `app/test/renderer/behavior.ts` | READ-99 |
| `app/test/renderer/daily-driver.ts` | FIND-13, FIND-14, FIND-15, FIND-16, FIND-17, A11Y-01, A11Y-02, A11Y-03, A11Y-04, TAB-29, TAB-30, A11Y-11, FIND-18, FIND-19, LIVE-10, LIVE-11, READ-55, READ-56, READ-57, READ-58, READ-59, READ-60, READ-61, READ-62 |
| `app/test/renderer/data-safety.ts` | SAVE-12, SAVE-13, SAVE-14, SAVE-15, SAVE-16, SAVE-17, SAVE-42, SAVE-43, SAVE-44, SAVE-45, SAVE-66 |
| `app/test/renderer/editing.ts` | SRC-01, SRC-02, SRC-03, SRC-04, SRC-05, SRC-06, SRC-07, SRC-08, LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, VIM-08, SRC-17, SRC-18, SRC-19, SPELL-13, SRC-20, SRC-21, SRC-22, SRC-23, SRC-24, SRC-25 |
| `app/test/renderer/editor-restore.ts` | SRC-09, SRC-10, SRC-11, SRC-12, SRC-13, SRC-14, SRC-15, SRC-16, SRC-41, MDX-17 |
| `app/test/renderer/engine-upgrades.ts` | READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, LIVE-08, LIVE-09 |
| `app/test/renderer/files-tabs.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, SAVE-31, SAVE-32, SAVE-33, SAVE-34, SAVE-35, SAVE-36, SAVE-37, SAVE-38, APP-17, APP-18, SAVE-48, TAB-74 |
| `app/test/renderer/folder-files.ts` | OPEN-01, OPEN-02, OPEN-03, OPEN-04, OPEN-05, OPEN-06, OPEN-07, OPEN-08, OPEN-09, OPEN-10, OPEN-11, OPEN-12, OPEN-13, OPEN-32 |
| `app/test/renderer/live-oracle.ts` | LIVE-23 |
| `app/test/renderer/motion.ts` | A11Y-05, A11Y-06, A11Y-15, A11Y-16, A11Y-17, A11Y-18, A11Y-19 |
| `app/test/renderer/mount-work.ts` | PERF-15, PERF-43 |
| `app/test/renderer/outline.ts` | NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08, NAV-26 |
| `app/test/renderer/product-feel.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, CFG-23, CFG-24, OPEN-27, OPEN-28, APP-29, APP-30, APP-31, APP-32, APP-33, APP-34, FIND-29 |
| `app/test/renderer/r2-chrome.ts` | TAB-34, TAB-35, TAB-36, TAB-37, TAB-38, TAB-39, TAB-101, TAB-102 |
| `app/test/renderer/r2-reading.ts` | FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, WATCH-19, WATCH-20, WATCH-21, WATCH-22, WATCH-23, FIND-30 |
| `app/test/renderer/read-interaction.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, READ-36, READ-37, READ-38, READ-39, READ-40, NAV-09, NAV-10, NAV-11, NAV-12, NAV-13, NAV-14, NAV-15, NAV-16, CLIP-08, CLIP-09, CLIP-10, CLIP-11, A11Y-07, A11Y-08, A11Y-09, A11Y-10, NAV-19, NAV-20, NAV-21, NAV-22, A11Y-12, A11Y-13, A11Y-14, FIND-31 |
| `app/test/renderer/reader-superpowers.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-32, READ-33, READ-34, READ-35, WATCH-09, WATCH-10, WATCH-11, WATCH-12, WATCH-13, WATCH-14, WATCH-15, WATCH-16, WATCH-17, WATCH-18, A11Y-07, A11Y-08, A11Y-09, A11Y-10, READ-47, READ-48 |
| `app/test/renderer/reading-anchor.ts` | NAV-31 |
| `app/test/renderer/render-ux.ts` | READ-01, READ-02, READ-03, READ-04, READ-05, READ-06, READ-07, READ-08, READ-09, READ-10, READ-51, READ-52, READ-53, READ-54, READ-98 |
| `app/test/renderer/scroll-sync-fixture.ts` | SIDE-01, SIDE-02, SIDE-03, SIDE-04, SIDE-05, SIDE-06, SIDE-07, SIDE-12 |
| `app/test/renderer/startup.ts` | TAB-103 |
| `app/test/renderer/tab-design.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-37, TAB-38, TAB-39, TAB-104 |
| `app/test/renderer/tab-sidebar.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-117 |
| `app/test/renderer/ux-app.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, FIND-32 |
| `app/test/renderer/work.ts` | PERF-75, PERF-76, PERF-77, PERF-78, PERF-79, PERF-80, PERF-81, PERF-82, PERF-83 |
| `app/test/renderer/writing.ts` | CLIP-01, CLIP-02, CLIP-03, CLIP-04, CLIP-05, CLIP-06, CLIP-07, CLIP-08, CLIP-09, CLIP-10, CLIP-11, CLIP-12, CLIP-13, CLIP-14, CLIP-15, CLIP-16, CLIP-17, CLIP-18, CLIP-23, CLIP-24, CLIP-25 |
| `app/test/resource-policy-dom.test.ts` | SEC-21, SEC-22, SEC-41 |
| `app/test/resource-policy.test.ts` | SEC-11, SEC-12, SEC-13, SEC-14, SEC-15, SEC-16, SEC-17, SEC-18, SEC-19, SEC-20, SEC-42, SEC-43, SEC-44 |
| `app/test/sanitize-static.test.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-45, SEC-46, SEC-47 |
| `app/test/sanitizer.test.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/duplicate-browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/fixtures.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/hostile.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/static-browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-45, SEC-46, SEC-47 |
| `app/test/sanitizer/static-document-browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-45, SEC-46, SEC-47 |
| `app/test/sanitizer/theme-browser.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, CFG-108, CFG-109, CFG-110, NAV-47, CFG-111, CFG-112 |
| `app/test/save-exchange.test.ts` | SAVE-18, SAVE-19, SAVE-20, SAVE-21, SAVE-22, SAVE-23, SAVE-24, SAVE-25, SAVE-26, SAVE-188, SAVE-189, SAVE-190, SAVE-191, SAVE-192, SAVE-193, SAVE-194, SAVE-195, SAVE-196, SAVE-197, SAVE-198, SAVE-199, SAVE-200, SAVE-201, SAVE-202, SAVE-203, SAVE-204 |
| `app/test/scroll-geometry.test.ts` | SIDE-10, SIDE-11 |
| `app/test/scroll-sync.test.ts` | SIDE-01, SIDE-02, SIDE-03, SIDE-04, SIDE-05, SIDE-06, SIDE-07, SIDE-12 |
| `app/test/search-ranking.test.ts` | NAV-32, NAV-33, NAV-34, NAV-35, NAV-36, NAV-37, NAV-38 |
| `app/test/section-slice.test.ts` | NAV-39, NAV-40, NAV-41, NAV-42, NAV-43, NAV-44, NAV-45, NAV-46 |
| `app/test/security-regressions.test.ts` | SEC-21, SEC-22, SEC-52, SEC-53, SEC-54, SEC-55, SEC-56, SEC-57, SEC-58, SEC-59, SEC-60, SEC-61 |
| `app/test/settings-apply.test.ts` | CFG-91, CFG-92 |
| `app/test/settings.test.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, APP-19, APP-20, CFG-25, CFG-26, CFG-27, CFG-28, CFG-29, CFG-30, CFG-31, CFG-32, CFG-33, CFG-34, CFG-35, CFG-36, CFG-37, CFG-38, CFG-39, CFG-40, CFG-41, CFG-42, CFG-43, CFG-44, CFG-45, CFG-46, CFG-47, CFG-48, CFG-49, CFG-50, CFG-51, CFG-52, CFG-53, CFG-54, CFG-55, CFG-56, CFG-57, CFG-58, CFG-59, CFG-60, CFG-61, CFG-93, CFG-94, CFG-95, CFG-96, CFG-97, CFG-98, CFG-99, CFG-100, CFG-101, CFG-102, CFG-103, CFG-104, CFG-105, CFG-106, CFG-107 |
| `app/test/source-transaction-cost.test.ts` | PERF-107 |
| `app/test/spelling-scope.test.ts` | SPELL-01, SPELL-02, SPELL-03, SPELL-04, SPELL-05, SPELL-06, SPELL-07, SPELL-08, SPELL-09, SPELL-17, SPELL-18, MDX-50 |
| `app/test/startup-dom.test.ts` | TAB-103 |
| `app/test/static-html.test.ts` | OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07, OUT-08, OUT-09, OUT-10, OUT-38, OUT-39, SPELL-19, OUT-40, MDX-51, OUT-41, OUT-42 |
| `app/test/stream-owners.test.ts` | CLI-120, CLI-121, CLI-122, CLI-123, CLI-124, CLI-125, CLI-126, CLI-127 |
| `app/test/tab-design.test.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-37, TAB-38, TAB-39, TAB-104 |
| `app/test/tab-labels.test.ts` | TAB-105, TAB-106, TAB-107, TAB-108 |
| `app/test/tab-layout.test.ts` | TAB-109, TAB-110, TAB-111, TAB-112, OPEN-61, TAB-113 |
| `app/test/tab-presentation.test.ts` | TAB-114, TAB-115, TAB-116 |
| `app/test/tab-sidebar.test.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-117 |
| `app/test/table-commands.test.ts` | FMT-07, FMT-08, FMT-09, FMT-34, FMT-35, FMT-36, FMT-37, FMT-38, FMT-39, FMT-40, FMT-41, FMT-42, FMT-43, FMT-44, FMT-45, FMT-46, FMT-47, FMT-62, FMT-63, FMT-64, FMT-65, FMT-66, FMT-67, FMT-68, FMT-69, FMT-70, FMT-71, FMT-72, FMT-73, FMT-74, FMT-75, FMT-76, FMT-77 |
| `app/test/tables.test.ts` | FMT-07, FMT-08, FMT-09, FMT-11, FMT-12, FMT-13, FMT-78, FMT-79 |
| `app/test/task-list.test.ts` | FMT-80, FMT-81 |
| `app/test/tasks.test.ts` | NAV-19, NAV-20, NAV-21, NAV-22, FMT-82, FMT-83, FMT-84, FMT-85, FMT-86, FMT-87, FMT-88, MDX-52, FMT-89 |
| `app/test/themes.test.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, CFG-108, CFG-109, CFG-110, NAV-47, CFG-111, CFG-112 |
| `app/test/three-way-merge.test.ts` | SAVE-42, SAVE-43, SAVE-44, SAVE-45, SAVE-205, SAVE-206, SAVE-207, SAVE-208, SAVE-209, SAVE-210, SAVE-211, SAVE-212, SAVE-213 |
| `app/test/typing-cpu.test.ts` | PERF-108, PERF-109 |
| `app/test/typing-work.test.ts` | PERF-110, PERF-111, PERF-112, PERF-113 |
| `app/test/update-install.test.ts` | APP-46, APP-47, APP-48, APP-49, APP-50, APP-51 |
| `app/test/update-policy.test.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-52, APP-53, APP-54, APP-55, APP-57 |
| `app/test/updater-behavior.test.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-56 |
| `app/test/updater/headless.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-56 |
| `app/test/updater/mac-headless.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-56 |
| `app/test/url-resolver.test.ts` | SEC-11, SEC-12, SEC-13, SEC-14, SEC-15, SEC-16, SEC-17, SEC-18, SEC-19, SEC-20, SEC-62, SEC-63, SEC-64, SEC-65, SEC-66, SEC-67, SEC-68, SEC-69 |
| `app/test/ux-app.test.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, FIND-32 |
| `app/test/watch-names.test.ts` | WATCH-63, SPELL-20 |
| `app/test/watch-order.test.ts` | WATCH-64, WATCH-65, WATCH-66, WATCH-67, WATCH-68, WATCH-69, WATCH-70, WATCH-71, WATCH-72, WATCH-73, WATCH-74, WATCH-75, WATCH-76, WATCH-77, WATCH-78, WATCH-79 |
| `app/test/watch-session.test.ts` | WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, WATCH-08, LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, WATCH-80, WATCH-81, WATCH-82, WATCH-83, WATCH-84, WATCH-85, LOCK-14, WATCH-86, WATCH-87, WATCH-88, WATCH-89 |
| `app/test/window-theme.test.ts` | CFG-113 |
| `app/test/windows-cli.test.ts` | CLI-72, CLI-73, CLI-128 |
| `app/test/windows-preview.test.ts` | QL-17, QL-25 |
| `app/test/writing-commands.test.ts` | FMT-01, FMT-02, FMT-03, FMT-04, FMT-05, FMT-06, FMT-19, FMT-20, FMT-21, FMT-22, FMT-23, FMT-24, FMT-25, FMT-26, FMT-27, FMT-28, FMT-29, FMT-30, FMT-31, FMT-32, FMT-33, FMT-90, FMT-91, FMT-92, FMT-93, FMT-94, FMT-95, FMT-96, FMT-97, FMT-98, FMT-99, FMT-100, FMT-101, FMT-102, MDX-53, FMT-103, FMT-104, FMT-105, FMT-106, FMT-107, FMT-108, FMT-109 |
| `app/test/writing-discovery.test.ts` | LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, TAB-31, TAB-32, TAB-33, FMT-110, FMT-111, FMT-112, LOCK-15 |
| `app/test/writing-dom.test.ts` | CLIP-01, CLIP-02, CLIP-03, CLIP-04, CLIP-05, CLIP-06, CLIP-07, CLIP-08, CLIP-09, CLIP-10, CLIP-11, CLIP-12, CLIP-13, CLIP-14, CLIP-15, CLIP-16, CLIP-17, CLIP-18, CLIP-23, CLIP-24, CLIP-25 |
| `app/test/writing-edges.test.ts` | FMT-113, FMT-114, FMT-115, FMT-116, FMT-117, FMT-118, FMT-119, FMT-120 |
| `app/test/writing-menu.test.ts` | FMT-14, FMT-15, FMT-16, FMT-17, FMT-18, FMT-19, FMT-20, FMT-21, FMT-22, FMT-23, FMT-24, FMT-25, FMT-26, FMT-27, FMT-28, FMT-29, FMT-30, FMT-31, FMT-32, FMT-33, FMT-34, FMT-35, FMT-36, FMT-37, FMT-38, FMT-39, FMT-40, FMT-41, FMT-42, FMT-43, FMT-44, FMT-45, FMT-46, FMT-47, FMT-121, FMT-122, FMT-123, FMT-124 |

Count each literal fixture once, before expanding loops over line endings or platforms. An adapter must decode the TypeScript literals. The GitHub pairs compare normalized structure, not identical HTML. Exclude generated or randomized inputs, executable scenarios and cases that compute their expected result using the old implementation.

## Reusable data cases

| Path | Cases | Form |
| --- | --- | --- |
| `app/test/sanitizer/fixtures.ts` | 28 | Author HTML or Markdown and policy flags to sanitized HTML |
| `app/test/byte-text.test.ts` | 4 | Mixed endings to preferred inserted ending |
| `app/test/document-title.test.ts` | 8 | Source and optional path to title |
| `app/test/editor-bindings.test.ts` | 15 | Nine Enter pairs and six list indentation triples with offsets |
| `app/test/html-to-markdown.test.ts` | 27 | 17 HTML to Markdown cases, two cell round trips and eight visible HTML round trips |
| `app/test/inline-commands.test.ts` | 33 | Source, format and selection offsets or substring to edited source |
| `app/test/live-widget-state.test.ts` | 6 | Fenced text to rendered code |
| `app/test/metadata.test.ts` | 6 | YAML header to closed flag |
| `app/test/paste-context.test.ts` | 8 | Selected word in source to link eligibility |
| `app/test/prose-count.test.ts` | 22 | Source and optional MDX flag to word and character counts |
| `app/test/spelling-scope.test.ts` | 11 | Source to ordered exemptions |
| `app/test/url-resolver.test.ts` | 7 | Forbidden URL strings to null in both URL contexts |
| `app/test/corpus/manifest.json` | 41 | Pinned Markdown and GitHub article HTML pairs listed in the manifest |
| Total | 216 | Static examples |
