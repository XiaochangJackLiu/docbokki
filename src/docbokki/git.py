"""Read Git history and resolve the current worktree tip."""

import subprocess
from pathlib import Path

from .documents import require


def git(root, *args):
    result = subprocess.run(["git", "-C", root, *args], encoding="utf-8", capture_output=True)
    require(result.returncode == 0, result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout.strip()


def head(root):
    # An unborn branch is valid for first registration.
    result = subprocess.run(
        ["git", "-C", root, "rev-parse", "--verify", "-q", "HEAD"], capture_output=True, text=True
    )
    if result.returncode == 1:
        return None
    require(result.returncode == 0, "cannot resolve HEAD")
    return result.stdout.strip()


def parent_revisions(root):
    tip = head(root)
    if not tip:
        return []
    merge_head = Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "MERGE_HEAD"))
    return [tip, *(merge_head.read_text().splitlines() if merge_head.exists() else [])]
