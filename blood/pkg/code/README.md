# Code colors

One scanner uses tables for language names, keywords, delimiters and colors.
Blood's syntax package stores stacks for individual languages, including 30 shell frames.
Sharing a bounded state keeps a line checkpoint small and lets fences and tags use the same scanner.
