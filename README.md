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


## Commands

| Command | Does |
| --- | --- |
| `just dashboard` | Generate PNG, HTML, Markdown and JSON in `out/`. Read-only. |
| `just dashboard-publish` | Run the `PR dashboard` workflow on GitHub and wait. It deploys the Pages site and updates the discussion. Push first. |
| `just site-setup` | One time. Set the Pages source of `PUBLISH_REPO` to GitHub Actions. |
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

The workflow deploys the site to GitHub Pages as a build artifact. No branch holds it. Run `just site-setup` once. The Pages deploy uses the default `GITHUB_TOKEN`. The discussion update needs the secret `DASHBOARD_TOKEN` (a PAT with discussions write), because `GITHUB_TOKEN` cannot run `updateDiscussion`.

## GitHub Actions setup (optional)

CI (`ci.yml`) needs nothing. For the other workflows add the secret `DASHBOARD_TOKEN` (a PAT with the rights named in each workflow) and the variables listed at the top of each workflow file. The schedules stay off until the variable `SCHEDULE_ENABLED` is `true`.

## Live-target risk

The live dashboard is in mflux. Do not point `.env` at the live discussion or branch while you test.
