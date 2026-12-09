# Change highlights and drag export

M6b implements the workflow decisions in `docs/PLAN.md`.

Each document session owns one optional in-memory baseline. A clean external reload captures the previous text on its first accepted rewrite. Later rewrites keep that baseline. Dirty-file conflict choices keep their existing behavior. Mark Seen clears the baseline. Returning to a tab clears watch marks only after that version was visible for at least one second before leaving. Updates received while away remain unread.

The Git HEAD toggle reads the repository root and committed file with bounded, timed argument-array git calls. It never writes git state. Unavailable git, untracked files, missing HEAD and files outside a repository disable the toggle with a reason. Turning it off returns to watch mode with the current version seen.

The render worker matches unchanged blocks using source fingerprints and an ordered subsequence. It compares words in paired blocks within a fixed work budget. Read underlines a change only when it can map the rendered words to the source. The editor uses source offsets directly. Large or ambiguous changes keep the gutter mark. Deletion marks expose removed text on hover and keyboard focus, with the text in the button's accessible name. Long previous-text excerpts are capped. Next Change and Previous Change scroll only when invoked.

A footer export button prepares HTML or PDF through the existing export pipeline. The drag handle becomes available only after the complete temporary file exists. A document revision or format change invalidates the handle. Temporary files remain available for ten minutes after use and are removed on exit. `export-job.ts` owns the shared HTML/PDF pipeline. Both CLI export and drag-out export call its `createExportJobs` entry point with an immutable document snapshot.

Verification covers block diffs, session baseline lifetimes, bounded git reads, temporary export retention, native watch and conflict behavior, Git HEAD, and prepared export content. Required app checks and performance receipts are kept under `.audit/m6b/`.
