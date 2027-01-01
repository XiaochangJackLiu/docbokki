"""Read formal files and their supporting artifacts from the proposed Git tree."""

import os
import subprocess
from pathlib import Path

from .documents import DOCS, UID, decode, encoded, formal_name, kind_of, location, path_uid, require
from .git import git
from .graph import Graph
from .project import folders, register_version, scaffold_contents, validate_scaffold


def read_staged(root, tree, register, validate):
    files = scaffold_contents(register, {})
    result = subprocess.run(
        ["git", "-C", root, "ls-tree", "-rz", tree, "--", register], capture_output=True, check=True
    )
    index, directories = {}, set()
    scaffold = {}
    rows = result.stdout.split(b"\0")[:-1]
    for row in rows:
        info, name = row.split(b"\t", 1)
        path = Path(os.fsdecode(name))
        parts = path.parts
        require(len(parts) >= 2, "records must be a directory")
        if path in files:
            mode, _, obj = info.split()
            require(mode in (b"100644", b"100755"), f"expected regular file {path}")
            scaffold[path] = subprocess.check_output(["git", "-C", root, "cat-file", "blob", obj])
    version = register_version(scaffold, register)
    for row in rows:
        info, name = row.split(b"\t", 1)
        path = Path(os.fsdecode(name))
        parts = path.parts
        if parts[1] not in folders(version):
            continue
        require(len(parts) >= 3, f"invalid register directory {path}")
        if register == DOCS and not formal_name(parts[2], version):
            continue
        if parts[1] == "features":
            owner = parts[2]
            require(
                UID.fullmatch(owner) and owner.startswith("F-") and len(parts) >= 4,
                f"invalid feature directory {path}",
            )
            directories.add(owner)
            if not formal_name(parts[3]) and parts[3] != "record.json":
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
            record.get("uid") == uid
            and record.get("type") == kind_of(uid)
            and location(record, register) == path,
            f"{path}: staged filename and metadata disagree",
        )
        if record.get("approval") is not None or (
            record.get("type") == "task" and record.get("state") in ("done", "canceled")
        ):
            require(
                data == encoded(record),
                f"{uid}: approved file bytes changed"
                if record.get("approval")
                else f"{uid}: closed Task bytes changed",
            )
        index[uid] = record
    require(
        directories == {uid for uid in index if uid.startswith("F-")}, "missing staged feature document"
    )

    def local_file(relative):
        row = git(root, "--literal-pathspecs", "ls-tree", tree, "--", relative.as_posix())
        return row.startswith(("100644 blob ", "100755 blob "))

    for record in index.values():
        validate(root, record, index, register, version, staged_file=local_file)
    _, primary = validate_scaffold(scaffold, index, register)
    Graph(index, register_version(scaffold, register), primary)
    return index, version
