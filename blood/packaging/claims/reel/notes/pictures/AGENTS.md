# Latch Agent Rules

Read this file before changing code in `src/`.

## Rules

- Do not push directly to `main` without a review.
- Keep schema migrations backward-compatible across releases.

## Commands

| Task | Command | When to run |
| :--- | :--- | :--- |
| Typecheck | `npx tsc --noEmit` | After any type change |
| Unit tests | `npm test` | Before every commit |
| Build | `npm run build` | Before tagging a release |

```sh
npm run lint && npx tsc --noEmit && npm test
```
