set dotenv-load := true
set shell := ["bash", "-euo", "pipefail", "-c"]

source_repo := env_var_or_default("SOURCE_REPO", "mflux-community/mflux")
publish_repo := env_var_or_default("PUBLISH_REPO", "mflux-community/mflux")
site_repo := env_var_or_default("SITE_REPO", "mflux-dev/mflux-pr-dashboard")
mflux_dir := env_var_or_default("MFLUX_DIR", "../mflux-upstream")

# Shared files. The master copy is in mflux. Do not edit these here without a plan to port the change back.
shared := "scripts/pr_dashboard/generate.py scripts/pr_dashboard/publish.py scripts/label_hygiene.py tests/ci/__init__.py tests/ci/test_pr_dashboard.py tests/ci/test_label_hygiene.py"

default:
    @just --list

# Install dependencies.
setup:
    uv sync

# Lint and format check.
lint:
    uv run ruff check .
    uv run ruff format --check .

# Apply format and safe lint fixes.
fmt:
    uv run ruff check --fix .
    uv run ruff format .

# Run the fast tests.
test:
    uv run pytest -m fast

# Lint plus tests (what CI runs).
check: lint test

# Generate the dashboard locally (read-only). Output: out/pr-dashboard.{png,html,md,json}
dashboard:
    uv run python scripts/pr_dashboard/generate.py --repo "{{source_repo}}" --out out
    @echo "Open out/pr-dashboard.png"

# Generate, then publish to the TEST discussion and branch, and refresh the GitHub Pages site, from .env.
dashboard-publish:
    #!/usr/bin/env bash
    set -euo pipefail
    branch="${DASHBOARD_BRANCH:-pr-dashboard-test}"
    site_branch="${SITE_BRANCH:-pr-dashboard-site-test}"
    title="${DASHBOARD_TITLE:-PR Dashboard (test)}"
    if [ "${ALLOW_PROD:-0}" != "1" ]; then
      [ "$branch" != "pr-dashboard" ] || { echo "Refusing live branch 'pr-dashboard'. Set DASHBOARD_BRANCH or ALLOW_PROD=1."; exit 1; }
      [ "$site_branch" != "pr-dashboard-site" ] || { echo "Refusing live site branch 'pr-dashboard-site'. Set SITE_BRANCH or ALLOW_PROD=1."; exit 1; }
      [ "$title" != "PR Dashboard" ] || { echo "Refusing live title 'PR Dashboard'. Set DASHBOARD_TITLE or ALLOW_PROD=1."; exit 1; }
    fi
    out="$(mktemp -d)"
    trap 'rm -rf "$out"' EXIT
    uv run python scripts/pr_dashboard/generate.py --repo "{{source_repo}}" --out "$out"
    args=(--repo "{{publish_repo}}" --out "$out" --title "$title" --branch "$branch")
    [ -z "${DASHBOARD_DISCUSSION_ID:-}" ] || args+=(--discussion-id "$DASHBOARD_DISCUSSION_ID")
    echo "Publishing to {{publish_repo}}: branch=$branch title=$title discussion=${DASHBOARD_DISCUSSION_ID:-<find-or-create>}"
    uv run python scripts/pr_dashboard/publish.py "${args[@]}"
    echo "Publishing site to {{site_repo}}: branch=$site_branch"
    uv run python scripts/pr_dashboard/publish_site.py --repo "{{site_repo}}" --out "$out" --branch "$site_branch"

# One-time: turn on GitHub Pages for SITE_REPO from SITE_BRANCH. Run `just dashboard-publish` first, so the branch exists.
site-setup:
    #!/usr/bin/env bash
    set -euo pipefail
    branch="${SITE_BRANCH:-pr-dashboard-site-test}"
    repo="{{site_repo}}"
    if gh api "repos/$repo/pages" >/dev/null 2>&1; then
      gh api "repos/$repo/pages" -X PUT -f "source[branch]=$branch" -f "source[path]=/" >/dev/null
      echo "Updated Pages source to $branch"
    else
      gh api "repos/$repo/pages" -X POST -f "source[branch]=$branch" -f "source[path]=/" >/dev/null
      echo "Enabled Pages from $branch"
    fi
    gh api "repos/$repo/pages" --jq '"Site: " + .html_url'

# Show what label hygiene would change (dry run). Optional: pr=1054
labels pr="":
    uv run python scripts/label_hygiene.py --repo "{{source_repo}}" {{ if pr != "" { "--pr " + pr } else { "" } }}

# Write the labels. This changes real PRs in SOURCE_REPO.
labels-apply pr="":
    uv run python scripts/label_hygiene.py --repo "{{source_repo}}" --apply {{ if pr != "" { "--pr " + pr } else { "" } }}

# Post a new-contributor alert for one PR to the TEST discussion from .env. Add --dry-run to print only.
alert pr *flags:
    uv run python scripts/new_contributor_alert.py --repo "{{source_repo}}" --pr "{{pr}}" {{flags}}

# Approve pending CI runs for new-contributor fork PRs in SOURCE_REPO. This writes to GitHub.
approve-new-contributors:
    #!/usr/bin/env bash
    set -euo pipefail
    repo="{{source_repo}}"
    open_shas=$(gh pr list -R "$repo" --state open --limit 1000 --json headRefOid --jq '.[].headRefOid')
    runs=$(gh run list -R "$repo" --status action_required --limit 1000 --json databaseId,headSha --jq '.[] | "\(.databaseId) \(.headSha)"')
    approved=0
    skipped=0
    while read -r id sha; do
      [ -z "$id" ] && continue
      if [ -n "$open_shas" ] && echo "$open_shas" | grep -qFx "$sha"; then
        if gh api "repos/$repo/actions/runs/$id/approve" -X POST >/dev/null 2>&1; then
          echo "approved run $id (sha ${sha:0:8})"
          approved=$((approved + 1))
        else
          echo "run $id not approved (already approved or not eligible)"
          skipped=$((skipped + 1))
        fi
      else
        skipped=$((skipped + 1))
      fi
    done <<< "$runs"
    echo "Done: $approved approved, $skipped skipped (stale or ineligible)."

# Show how the shared files differ from the mflux master copy.
diff-mflux:
    #!/usr/bin/env bash
    set -uo pipefail
    for f in {{shared}}; do
      if [ -f "{{mflux_dir}}/$f" ]; then diff -u "{{mflux_dir}}/$f" "$f" && echo "same: $f"; else echo "not in mflux: $f"; fi
    done

# Overwrite the shared files with the mflux master copy (from the checked-out branch of MFLUX_DIR).
sync-from-mflux:
    #!/usr/bin/env bash
    set -euo pipefail
    for f in {{shared}}; do
      if [ -f "{{mflux_dir}}/$f" ]; then cp "{{mflux_dir}}/$f" "$f"; echo "synced $f"; else echo "skip (not in mflux checkout): $f"; fi
    done
