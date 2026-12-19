"""Post the new-contributor alert for one PR to a discussion. Local test twin of
.github/workflows/new-contributor-alert.yml in mflux (the master copy of that logic).

Usage:
    python scripts/new_contributor_alert.py --repo mflux-community/mflux --pr 1054 --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def build_body(pr: dict, maintainers: list[str]) -> str:
    """Build the comment from a REST pull request payload (GET /repos/{repo}/pulls/{n})."""
    mentions = " ".join(f"@{m}" for m in maintainers)
    head_repo = ((pr.get("head") or {}).get("repo") or {}).get("full_name", "?")
    return (
        f"### New contributor: @{pr['user']['login']}\n\n"
        f"- **PR:** #{pr['number']} — {pr['title']}\n"
        f"- **Link:** {pr['html_url']}\n"
        f"- **Fork:** `{head_repo}`\n"
        f"- **Association:** `{pr.get('author_association', '?')}`\n\n"
        f"{mentions} — a new contributor opened a fork PR. If their CI runs are "
        f"pending approval, approve them so the required checks can run:\n\n"
        f"```sh\njust approve-new-contributors\n```\n"
    )


def gh(args: list[str]) -> str:
    result = subprocess.run(["gh", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def post(discussion_id: str, body: str) -> str:
    query = """
    mutation($discussionId: ID!, $body: String!) {
      addDiscussionComment(input: {discussionId: $discussionId, body: $body}) { comment { url } }
    }
    """
    payload = {"query": query, "variables": {"discussionId": discussion_id, "body": body}}
    with tempfile.TemporaryDirectory() as tmp:
        request = Path(tmp) / "request.json"
        request.write_text(json.dumps(payload), encoding="utf-8")
        data = json.loads(gh(["api", "graphql", "--input", str(request)]))
    if data.get("errors"):
        raise RuntimeError(f"graphql errors: {data['errors']}")
    return data["data"]["addDiscussionComment"]["comment"]["url"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="mflux-community/mflux")
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--discussion-id", default=os.environ.get("NEW_CONTRIBUTORS_DISCUSSION_ID", ""))
    parser.add_argument("--maintainers", default=os.environ.get("MAINTAINER_LOGINS", ""))
    parser.add_argument("--dry-run", action="store_true", help="print the comment, do not post")
    args = parser.parse_args()

    pr = json.loads(gh(["api", f"repos/{args.repo}/pulls/{args.pr}"]))
    body = build_body(pr, args.maintainers.split())
    if args.dry_run:
        print(body)
        return 0
    if not args.discussion_id:
        print("Set NEW_CONTRIBUTORS_DISCUSSION_ID in .env (a scratch discussion node ID).", file=sys.stderr)
        return 1
    print(post(args.discussion_id, body))
    return 0


if __name__ == "__main__":
    sys.exit(main())
