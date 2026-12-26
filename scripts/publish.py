#!/usr/bin/env python3
"""Publish what build.py changed: a signed commit on a branch, a pull request, a squash merge.

main takes only signed commits through pull requests, and this repo's Actions policy allows only
GitHub's own actions, so this uses the gh CLI. The commit goes through createCommitOnBranch, which
GitHub signs. Needs GH_TOKEN (or a logged-in gh), and in a workflow the repo setting "Allow GitHub
Actions to create and approve pull requests".
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.getenv("GITHUB_REPOSITORY", "ry-ops/ry-ops")
BRANCH = "automation/profile-refresh"
PATHS = ["assets", "data", "README.md"]
TITLE = "chore: refresh profile stats and inventory"
BODY = "The daily profile refresh. Merged by the workflow that opened it."
MUTATION = "mutation($input: CreateCommitOnBranchInput!) { createCommitOnBranch(input: $input) { commit { oid } } }"


def run(*cmd: str, stdin: str | None = None) -> str:
    done = subprocess.run(cmd, cwd=ROOT, input=stdin, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(cmd[:4])} failed: {done.stderr.strip()} {done.stdout.strip()}")
    return done.stdout


def changes() -> dict:
    """The changed files under PATHS, in the shape createCommitOnBranch wants."""
    def names(*args: str) -> list[str]:
        return [p for p in run("git", *args, "-z", "--", *PATHS).split("\0") if p]

    deleted = names("ls-files", "--deleted")
    changed = set(names("ls-files", "--modified", "--others", "--exclude-standard")) - set(deleted)
    return {
        "additions": [{"path": p, "contents": base64.b64encode((ROOT / p).read_bytes()).decode()}
                      for p in sorted(changed)],
        "deletions": [{"path": p} for p in deleted],
    }


def main() -> None:
    files = changes()
    if not files["additions"] and not files["deletions"]:
        print("nothing changed")
        return
    base = run("git", "rev-parse", "HEAD").strip()

    # start clean: a run that died halfway may have left the branch behind
    if json.loads(run("gh", "api", f"repos/{REPO}/git/matching-refs/heads/{BRANCH}")):
        run("gh", "api", "-X", "DELETE", f"repos/{REPO}/git/refs/heads/{BRANCH}")
    run("gh", "api", f"repos/{REPO}/git/refs", "-f", f"ref=refs/heads/{BRANCH}", "-f", f"sha={base}")

    answer = json.loads(run("gh", "api", "graphql", "--input", "-", stdin=json.dumps({
        "query": MUTATION,
        "variables": {"input": {
            "branch": {"repositoryNameWithOwner": REPO, "branchName": BRANCH},
            "expectedHeadOid": base, "message": {"headline": TITLE}, "fileChanges": files}}})))
    head = answer["data"]["createCommitOnBranch"]["commit"]["oid"]

    url = run("gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", BRANCH,
              "--title", TITLE, "--body", BODY).strip()
    print(f"{url}: {len(files['additions'])} files changed, {len(files['deletions'])} removed")

    merge = ["gh", "pr", "merge", url, "--squash", "--delete-branch", "--match-head-commit", head]
    for wait in (5, 10, 20, 30, 0):  # GitHub takes a moment to work out that a new PR can merge
        done = subprocess.run(merge, cwd=os.getenv("RUNNER_TEMP", "/"), capture_output=True, text=True)
        if done.returncode == 0:
            print("merged")
            return
        print(f"not merged yet: {done.stderr.strip()}", file=sys.stderr)
        time.sleep(wait)
    raise SystemExit(f"could not merge {url}")


if __name__ == "__main__":
    main()
