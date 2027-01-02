# Latch Release Runbook

Verify the local build and test suite before tagging a release.

## Checks

| Step | Command | Target |
| :--- | :--- | ---: |
| Typecheck | `npx tsc --noEmit` | 0 errors |
| Tests | `npm test` | 100% pass |
| Build | `npm run build` | `dist/` |

> [!NOTE]
> Confirm `git status` shows no untracked files before tagging.

- [x] Run `npm run lint`
- [x] Run `npm test`
- [ ] Update `CHANGELOG.md` and tag release
