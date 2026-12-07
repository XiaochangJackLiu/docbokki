"""Verify this immutable import; optionally cross-check a restored source bundle."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from docbokki.documents import decode, encoded, filename

BASE = "500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150"
SOURCE = "f159d69b09a948e83e6e10281ebd2ff4d97cb2f8"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def verify(root, source):
    manifest = json.loads(git(root, "show", f"{BASE}:history/objects.json"))
    assert manifest["source_tip"] == SOURCE
    archive = manifest["archive_commit"]
    git(root, "merge-base", "--is-ancestor", archive, BASE)
    artifacts = {}
    for item in manifest["artifacts"]:
        original = item["old_commit"], item["old_path"]
        assert original not in artifacts
        dest = f"{archive}:{item['new_path']}"
        assert git(root, "rev-parse", dest).decode().strip() == item["new_blob"]
        raw = git(root, "cat-file", "blob", dest)
        header = f"blob {len(raw)}\0".encode()
        assert hashlib.sha1(header + raw).hexdigest() == item["old_blob"]
        assert hashlib.sha256(header + raw).hexdigest() == item["new_blob"]
        assert hashlib.sha256(raw).hexdigest() == item["raw_sha256"]
        if source:
            git(source, "merge-base", "--is-ancestor", original[0], SOURCE)
            assert git(source, "show", ":".join(original)) == raw
        artifacts[original] = item

    formerly_approved = set()
    paths = git(root, "ls-tree", "-r", "--name-only", BASE, "--", "records").decode().splitlines()
    assert len(paths) == 7
    for path in paths:
        item = artifacts[SOURCE, path]
        old = decode(git(root, "cat-file", "blob", item["new_blob"]))
        uid = old["uid"]
        if receipt := old.get("approval"):
            reviewed = artifacts[receipt["commit"], path]
            assert reviewed["old_blob"] == receipt["blob"]
            old.update(state="delivered", approval=None)
            assert git(root, "cat-file", "blob", reviewed["new_blob"]) == encoded(old)
            formerly_approved.add(uid)
        if legacy := old.get("migrated_from"):
            src = artifacts[legacy["commit"], filename(uid).as_posix()]
            assert src["old_blob"] == legacy["blob"]
            old["migrated_from"] = {"commit": archive, "blob": src["new_blob"]}
        for evidence in old.get("evidence", []):
            src = artifacts[evidence["commit"], evidence["path"]]
            evidence.update(commit=archive, path=src["new_path"])
        # Reject any additional change to the record, including notes, links, command or status.
        assert git(root, "show", f"{BASE}:{path}") == encoded(old), uid
    assert formerly_approved == {"F-00002", "F-00003", "F-00004", "F-00005"}
    print("PASS archived bytes and all seven reconstructed candidates match the fixed import")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="also verify source ancestry and every original path")
    args = parser.parse_args()
    verify(Path(__file__).resolve().parents[1], args.source)
