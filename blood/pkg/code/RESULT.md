# Code color measurements

Apple M4 Pro. Load averages before the build, after Shiki and after Blood were { 11.86 10.67 11.06 }, { 11.47 10.61 11.04 }, { 9.21 10.15 10.86 }.

All 1,000,100 inputs passed the range, line and edit checks. The program also checked the 16-byte state limit and zero allocations on a warmed scan of each sample. See [the reproduction instructions](README.md#reproduce) for the command and run counts.

The priority twenty agreed on 99.00% of nonwhite characters. The lowest of those twenty was 97.16%. The median across all 73 was 98.52%.

Median throughput was 169.3 MB/s. The median edit p95 was 0.291 µs and the largest p95 was 0.542 µs. The targets were 150 MB/s and 20 µs.

Each aggregate divides total bytes by the sum of the per-file median times. The shared set contains the 20 languages with a specialized Blood syntax lexer. The first 20 individual rows are the priority set.

| Sample | Match | Different / counted | Code MB/s | syntax MB/s | Shiki MB/s | Edit p95 µs |
|:--|--:|--:|--:|--:|--:|--:|
| All | 98.07% | 1119 / 57902 | 188.55 |  | 1.42 | |
| Shared | 98.75% | 199 / 15861 | 171.76 | 170.63 | 1.20 | |
| javascript | 99.39% | 6 / 977 | 143.40 | 99.97 | 0.86 | 0.458 |
| typescript | 99.44% | 6 / 1065 | 143.26 | 101.13 | 0.89 | 0.458 |
| jsx | 99.09% | 10 / 1104 | 151.13 | 98.53 | 0.92 | 0.500 |
| tsx | 98.74% | 15 / 1192 | 146.17 | 98.47 | 0.88 | 0.459 |
| python | 99.88% | 1 / 825 | 160.96 | 215.55 | 1.49 | 0.458 |
| shellscript | 97.16% | 17 / 599 | 177.11 | 209.17 | 1.30 | 0.291 |
| json | 100.00% | 0 / 777 | 218.37 | 272.49 | 4.80 | 0.125 |
| yaml | 100.00% | 0 / 582 | 181.39 | 225.58 | 1.98 | 0.125 |
| html | 99.90% | 1 / 972 | 218.00 |  | 1.31 | 0.333 |
| css | 99.56% | 2 / 456 | 174.70 |  | 0.39 | 0.208 |
| sql | 99.59% | 3 / 740 | 149.08 | 159.39 | 0.55 | 0.333 |
| go | 100.00% | 0 / 665 | 147.93 |  | 1.05 | 0.375 |
| rust | 97.57% | 23 / 945 | 148.88 | 170.14 | 1.23 | 0.459 |
| java | 98.23% | 14 / 792 | 151.46 |  | 1.33 | 0.459 |
| c | 97.93% | 15 / 726 | 137.23 | 162.41 | 0.82 | 0.417 |
| cpp | 99.56% | 3 / 686 | 146.86 | 177.16 | 0.36 | 0.416 |
| csharp | 99.87% | 1 / 761 | 169.33 |  | 1.39 | 0.375 |
| php | 98.67% | 10 / 751 | 145.10 |  | 0.72 | 0.375 |
| ruby | 97.99% | 14 / 696 | 148.74 |  | 0.80 | 0.334 |
| swift | 97.72% | 21 / 923 | 157.03 | 183.63 | 1.14 | 0.417 |
| asm | 98.75% | 4 / 319 | 174.25 |  | 0.35 | 0.208 |
| astro | 98.89% | 12 / 1082 | 151.83 |  | 0.49 | 0.458 |
| bat | 99.54% | 4 / 866 | 174.47 |  | 1.44 | 0.209 |
| clojure | 96.99% | 16 / 531 | 156.43 |  | 2.21 | 0.333 |
| cmake | 99.75% | 2 / 812 | 185.68 |  | 1.61 | 0.209 |
| csv | 100.00% | 0 / 1701 | 826.77 |  | 15.17 | 0.084 |
| dart | 97.05% | 18 / 611 | 147.36 |  | 2.28 | 0.416 |
| diff | 100.00% | 0 / 582 | 1216.64 | 1089.48 | 5.71 | 0.042 |
| docker | 98.83% | 11 / 942 | 170.80 |  | 9.27 | 0.375 |
| dotenv | 94.94% | 44 / 869 | 174.95 |  | 4.63 | 0.250 |
| elixir | 98.34% | 10 / 604 | 174.10 |  | 1.84 | 0.208 |
| erlang | 93.80% | 42 / 677 | 163.62 |  | 2.23 | 0.292 |
| fish | 98.99% | 5 / 493 | 188.57 | 228.23 | 3.15 | 0.250 |
| git-commit | 100.00% | 0 / 1438 | 1931.58 |  | 23.13 | 0.042 |
| git-rebase | 100.00% | 0 / 1638 | 1989.44 |  | 24.85 | 0.042 |
| graphql | 96.28% | 19 / 511 | 145.93 |  | 4.13 | 0.333 |
| groovy | 97.97% | 11 / 543 | 161.60 |  | 1.57 | 0.250 |
| haskell | 96.69% | 16 / 483 | 193.26 |  | 2.11 | 0.209 |
| hcl | 97.34% | 15 / 564 | 184.66 |  | 3.15 | 0.125 |
| http | 99.17% | 5 / 604 | 199.24 |  | 4.80 | 0.167 |
| ini | 99.78% | 1 / 448 | 186.29 |  | 8.91 | 0.125 |
| json5 | 97.35% | 20 / 754 | 209.60 | 240.93 | 4.29 | 0.125 |
| jsonc | 99.88% | 1 / 842 | 235.32 | 271.46 | 5.42 | 0.125 |
| julia | 98.52% | 7 / 474 | 168.78 |  | 1.46 | 0.209 |
| kotlin | 95.00% | 27 / 540 | 180.40 | 244.89 | 3.74 | 0.292 |
| latex | 95.76% | 53 / 1250 | 604.55 |  | 1.39 | 0.125 |
| less | 97.32% | 14 / 522 | 168.34 |  | 1.15 | 0.208 |
| log | 99.51% | 10 / 2024 | 226.24 |  | 2.81 | 0.292 |
| lua | 98.83% | 7 / 600 | 171.38 |  | 3.12 | 0.250 |
| make | 93.46% | 51 / 780 | 166.69 |  | 4.46 | 0.209 |
| markdown | 97.55% | 18 / 736 | 297.51 |  | 1.63 | 0.541 |
| mdx | 94.54% | 43 / 788 | 286.06 |  | 1.22 | 0.542 |
| nginx | 96.07% | 44 / 1119 | 203.56 |  | 3.62 | 0.292 |
| nix | 96.93% | 16 / 521 | 168.11 |  | 1.98 | 0.208 |
| objective-c | 97.08% | 25 / 856 | 210.09 | 292.86 | 1.22 | 0.291 |
| ocaml | 92.70% | 51 / 699 | 148.41 |  | 1.27 | 0.250 |
| perl | 98.63% | 8 / 584 | 150.02 |  | 2.01 | 0.292 |
| powershell | 92.99% | 51 / 728 | 192.70 |  | 1.76 | 0.250 |
| prisma | 92.66% | 48 / 654 | 163.54 |  | 7.43 | 0.375 |
| proto | 94.68% | 32 / 601 | 152.67 |  | 8.39 | 0.292 |
| r | 100.00% | 0 / 679 | 163.51 |  | 3.08 | 0.250 |
| regexp | 97.93% | 20 / 966 | 444.29 |  | 3.06 | 0.084 |
| scala | 95.87% | 22 / 533 | 158.33 |  | 1.70 | 0.333 |
| scss | 94.64% | 28 / 522 | 162.14 |  | 0.42 | 0.208 |
| shellsession | 99.35% | 5 / 773 | 258.76 |  | 3.73 | 0.250 |
| solidity | 97.69% | 19 / 821 | 186.39 |  | 1.62 | 0.292 |
| svelte | 99.10% | 10 / 1106 | 156.35 |  | 0.40 | 0.458 |
| toml | 99.85% | 1 / 653 | 162.46 | 202.93 | 4.93 | 0.125 |
| typst | 96.32% | 20 / 544 | 142.09 |  | 0.46 | 0.292 |
| vue | 99.65% | 4 / 1143 | 154.17 |  | 0.74 | 0.541 |
| wasm | 95.69% | 27 / 627 | 173.02 |  | 2.57 | 0.167 |
| xml | 96.62% | 40 / 1184 | 244.33 |  | 6.89 | 0.250 |
| zig | 100.00% | 0 / 727 | 147.73 |  | 2.72 | 0.250 |

## Repeated opening characters

Each cell is the median across languages of three-run per-language medians. The last column gives the slowest language at one million bytes. The program checked the token ranges at each length.

| Byte | 250 kB ms | 500 kB ms | 1 MB ms | Slowest at 1 MB |
|:--|--:|--:|--:|--:|
| Double quote | 1.408 | 2.762 | 5.529 | json, 5.969 ms |
| Left bracket | 3.942 | 7.783 | 15.450 | asm, 17.760 ms |
| Slash | 0.071 | 0.134 | 0.271 | elixir, 16.097 ms |
| Backtick | 3.882 | 7.756 | 15.489 | ocaml, 17.696 ms |

Across all 292 language and character pairs, doubling the input from 500 kB to 1 MB took 2.00 times as long at the median and 2.39 times as long at most.
