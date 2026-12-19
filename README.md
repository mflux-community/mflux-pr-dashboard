# mflux-pr-dashboard

Standalone copy of the mflux PR dashboard, label hygiene and new-contributor alert. Use it to change and tune these tools fast, without the mflux CI and review process.

**The master copy is in mflux.** The shared files here are plain copies. Port a good change back to mflux in a PR.

## Quick start

```sh
cp .env.example .env     # edit: set a TEST discussion ID and branch
just setup
just check               # lint + fast tests
just dashboard           # local preview: out/pr-dashboard.png
just dashboard-publish   # push to the TEST discussion and branch from .env
```

`dashboard-publish` refuses the live branch `pr-dashboard` and the live title `PR Dashboard` unless `ALLOW_PROD=1`.

## Commands

| Command | Does |
| --- | --- |
| `just dashboard` | Generate PNG, HTML, Markdown and JSON in `out/`. Read-only. |
| `just dashboard-publish` | Generate and publish to the test target in `.env`: PNG branch, discussion and the Pages site. |
| `just site-setup` | One time. Turn on GitHub Pages for `SITE_REPO` from `SITE_BRANCH`. |
| `just labels [pr]` | Dry run of label hygiene. |
| `just labels-apply [pr]` | Write labels on real PRs in `SOURCE_REPO`. |
| `just alert <pr> [--dry-run]` | Post a new-contributor alert to the test discussion. |
| `just approve-new-contributors` | Approve pending CI runs of open fork PRs. Writes to GitHub. |
| `just check` / `lint` / `fmt` / `test` | Dev checks. |
| `just diff-mflux` / `sync-from-mflux` | Compare with, or copy from, the mflux checkout in `MFLUX_DIR`. |

## Layout

| Path | Master in mflux | Notes |
| --- | --- | --- |
| `scripts/pr_dashboard/{generate,publish}.py` | same path | Identical copy. Set the target with flags (the justfile passes them from `.env`). |
| `scripts/label_hygiene.py` | same path | Identical copy. |
| `tests/ci/test_pr_dashboard.py`, `test_label_hygiene.py` | same path | Identical copy. |
| `scripts/new_contributor_alert.py` | inline script in `new-contributor-alert.yml` | Local twin for testing. |
| `.github/workflows/*.yml` | `.github/workflows/` | Adapted: these read `vars.*` and need a PAT. |
| `.claude/skills/mflux-approve-new-contributors` | `.cursor/skills/` | Copy. |

## Site

`dashboard-publish` also writes `index.html`, the PNG and the JSON to the branch `SITE_BRANCH` of `SITE_REPO`. GitHub Pages serves that branch. Run `just dashboard-publish`, then `just site-setup` once.

## GitHub Actions setup (optional)

CI (`ci.yml`) needs nothing. For the other workflows add the secret `DASHBOARD_TOKEN` (a PAT with the rights named in each workflow) and the variables listed at the top of each workflow file. The schedules stay off until the variable `SCHEDULE_ENABLED` is `true`.

## Live-target risk

The live dashboard is in mflux. Do not point `.env` at the live discussion or branch while you test.
