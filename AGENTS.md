# AGENTS.md

## CI history dataset

File: `data/ci_runs.jsonl`

One line is one workflow run. Each line is a JSON object.

### Rules

1. Only append lines. Never edit a line. Never delete a line. Never re-order lines.
2. Only GitHub Actions can append to the file. Do not append from a local machine.
3. Do not run any command that writes to `data/ci_runs.jsonl` on a local machine. You can run `just dashboard-publish` by hand. It starts the `PR dashboard` workflow on GitHub, and the workflow appends the lines.
4. Do not rewrite the history of this file. Do not squash, rebase or force-push commits that change it.
5. Do not add a line that has a `run_id` that is already in the file.
6. If a line is wrong, do not change it. Append a new line with the same `run_id` and `"supersedes": true`. Then ask a maintainer to review.
7. Do not change the line format without a maintainer decision. Old lines keep the old format.
8. Make sure the workflow that appends lines has a `concurrency` group. Two jobs must not write at the same time.

### Line format

```json
{"pr": 123, "run_id": 456, "head_sha": "abc123", "conclusion": "failure", "completed_at": "2026-12-20T00:00:00Z"}
```

### Check

Before you merge a change, make sure that `git diff` for `data/ci_runs.jsonl` shows only added lines.
