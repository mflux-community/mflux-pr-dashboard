"""Publish the generated PR dashboard as a GitHub Pages site.

Writes index.html, pr-dashboard.png and pr-dashboard.json to a single-commit orphan branch.
GitHub Pages serves that branch. This script does not configure Pages. Run `just site-setup`
once for that.

Local to this repo. It is not a shared file.

Usage:
    python scripts/pr_dashboard/publish_site.py --repo OWNER/NAME --out DIR --branch pr-dashboard-site-test
"""

from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import gh_api  # noqa: E402

# Site file name -> generated file name in the out directory.
SITE_FILES = {
    "index.html": "pr-dashboard.html",
    "pr-dashboard.png": "pr-dashboard.png",
    "pr-dashboard.json": "pr-dashboard.json",
}
# The site tree holds these names and no others. .nojekyll turns Jekyll processing off.
ALLOWED = {*SITE_FILES, ".nojekyll"}


def validated_branch_sha(repo: str, branch: str) -> str | None:
    """Return the branch head SHA, or None if the branch is absent.

    Refuse to touch a branch whose tree holds any other file, so a wrong --branch value
    never overwrites a work branch.
    """
    try:
        ref = gh_api("GET", f"repos/{repo}/git/ref/heads/{branch}")
    except RuntimeError as exc:
        if "Not Found" in str(exc) or "404" in str(exc):
            return None
        raise
    sha = ref["object"]["sha"]
    commit = gh_api("GET", f"repos/{repo}/git/commits/{sha}")
    tree = gh_api("GET", f"repos/{repo}/git/trees/{commit['tree']['sha']}")
    entries = tree.get("tree", [])
    bad = [e.get("path") for e in entries if e.get("path") not in ALLOWED or e.get("type") != "blob"]
    if tree.get("truncated") or bad:
        raise RuntimeError(
            f"branch '{branch}' holds files that are not site files ({bad}). Use a dedicated branch name."
        )
    return sha


def publish_site(repo: str, out: Path, branch: str) -> str:
    validated = validated_branch_sha(repo, branch)
    files = {site: (out / src).read_bytes() for site, src in SITE_FILES.items()}
    files[".nojekyll"] = b""
    tree_entries = []
    for name, data in sorted(files.items()):
        blob = gh_api(
            "POST",
            f"repos/{repo}/git/blobs",
            {"content": base64.b64encode(data).decode(), "encoding": "base64"},
        )
        tree_entries.append({"path": name, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    tree = gh_api("POST", f"repos/{repo}/git/trees", {"tree": tree_entries})
    commit = gh_api(
        "POST",
        f"repos/{repo}/git/commits",
        {"message": "pr dashboard site snapshot", "tree": tree["sha"], "parents": []},
    )
    sha = commit["sha"]
    if validated is None:
        gh_api("POST", f"repos/{repo}/git/refs", {"ref": f"refs/heads/{branch}", "sha": sha})
        return sha
    if validated_branch_sha(repo, branch) != validated:
        raise RuntimeError(f"branch '{branch}' changed during publish; refusing the forced update")
    gh_api("PATCH", f"repos/{repo}/git/refs/heads/{branch}", {"sha": sha, "force": True})
    return sha


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--branch", default="pr-dashboard-site")
    args = parser.parse_args()

    out = Path(args.out)
    missing = [src for src in SITE_FILES.values() if not (out / src).exists()]
    if missing:
        print(f"::error::missing {missing} in {out}; run generate.py first", file=sys.stderr)
        return 1
    sha = publish_site(args.repo, out, args.branch)
    print(f"published site {sha[:12]} to {args.repo}@{args.branch}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
