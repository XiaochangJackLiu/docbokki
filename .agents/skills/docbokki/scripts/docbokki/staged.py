"""Read formal files and their supporting artifacts from the proposed Git tree."""

import os
import subprocess
from pathlib import Path

from .documents import KIND, UID, decode, encoded, location, path_uid, require
from .identity import git
from .project import FILES, validate_scaffold


def read_staged(root, validate):
    tree = git(root, "write-tree")
    result = subprocess.run(
        ["git", "-C", root, "ls-tree", "-rz", tree, "--", "records"], capture_output=True, check=True
    )
    index, directories = {}, set()
    scaffold = {}
    for row in result.stdout.split(b"\0"):
        if not row:
            continue
        info, name = row.split(b"\t", 1)
        path = Path(os.fsdecode(name))
        parts = path.parts
        require(len(parts) >= 2, "records must be a directory")
        if path in FILES:
            mode, _, obj = info.split()
            require(mode in (b"100644", b"100755"), f"expected regular file {path}")
            scaffold[path] = subprocess.check_output(["git", "-C", root, "cat-file", "blob", obj])
        if parts[1] not in ("features", "decisions", "terms"):
            continue
        require(len(parts) >= 3, f"invalid register directory {path}")
        if parts[1] == "features":
            owner = parts[2]
            require(
                UID.fullmatch(owner) and owner.startswith("F-") and len(parts) >= 4,
                f"invalid feature directory {path}",
            )
            directories.add(owner)
            if not UID.match(parts[3]) and parts[3] != "record.json":
                continue
        uid = path_uid(str(path))
        require(
            uid and uid not in index and path.suffix == ".md", f"invalid or duplicate staged record {path}"
        )
        mode, _, obj = info.split()
        require(mode in (b"100644", b"100755"), f"expected regular file {path}")
        data = subprocess.check_output(["git", "-C", root, "cat-file", "blob", obj])
        record = decode(data)
        require(
            record.get("uid") == uid and record.get("type") == KIND[uid[0]] and location(record) == path,
            f"{path}: staged filename and metadata disagree",
        )
        if record.get("approval") is not None:
            require(data == encoded(record), f"{uid}: approved file bytes changed")
        index[uid] = record
    require(
        directories == {uid for uid in index if uid.startswith("F-")}, "missing staged feature document"
    )

    def local_file(relative):
        row = git(root, "--literal-pathspecs", "ls-tree", tree, "--", relative.as_posix())
        return row.startswith(("100644 blob ", "100755 blob "))

    for record in index.values():
        validate(root, record, index, staged_file=local_file)
    validate_scaffold(scaffold, index)
    return index
