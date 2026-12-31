"""Roll forward interrupted changes to the exact managed files in a register."""

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from .documents import DOCS, LEGACY, path_uid, require
from .git import git


def journal_path(root):
    return Path(git(root, "rev-parse", "--absolute-git-dir")) / "docbokki-id-transaction"


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def current_bytes(root, relative):
    require(
        relative.parts
        and Path(relative.parts[0]) in (DOCS, LEGACY)
        and (
            path_uid(str(relative))
            or len(relative.parts) == 2
            and relative.name in ("index.md", "docbokki.toml", ".gitattributes")
        ),
        f"unexpected transaction path {relative}",
    )
    target = root / relative
    require(
        not any(p.is_symlink() for p in [target, *(root / p for p in relative.parents)]),
        f"symlink at {relative}",
    )
    require(not target.exists() or target.is_file(), f"expected a file at {relative}")
    return target.read_bytes() if target.exists() else None


def recover(root):
    journal = journal_path(root)
    if not journal.exists():
        return
    marker = journal.read_text()
    per_file = marker.startswith("files-v1 ")
    name = marker.removeprefix("files-v1 ")
    require(re.fullmatch(r"\.docbokki-stage-[a-zA-Z0-9_-]+", name), "invalid pending transaction")
    stage = root / name
    require(stage.is_dir() and not stage.is_symlink(), "pending transaction data unavailable")
    manifest = stage / "changes.json"
    if not per_file:
        # A previous CLI may have stopped in its legacy whole-register rename.
        current, old, new = root / LEGACY, stage / "before", stage / LEGACY
        if new.exists():
            if not old.exists():
                current.rename(old)
            require(not current.exists(), "register changed during pending transaction")
            new.rename(current)
        require(current.is_dir() and old.is_dir(), "incomplete legacy transaction")
    else:
        require(manifest.is_file() and not manifest.is_symlink(), "missing transaction manifest")
        operations = json.loads(manifest.read_text())
        for i, (name, before, after) in enumerate(operations):
            path = Path(name)
            actual = digest(current_bytes(root, path))
            require(actual in (before, after), f"{path}: changed during pending transaction")
            if after is not None and actual != after:
                require(digest((stage / str(i)).read_bytes()) == after, "damaged pending transaction")
        for i, (name, before, after) in enumerate(operations):
            path = Path(name)
            target = root / path
            actual = digest(current_bytes(root, path))
            if actual == after:
                continue
            require(actual == before, f"{path}: changed during pending transaction")
            if after is None:
                target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                if before is None:
                    if os.name == "nt":
                        # Windows rename fails if another file has appeared at the destination.
                        (stage / str(i)).rename(target)
                    else:
                        os.link(stage / str(i), target)
                else:
                    (stage / str(i)).replace(target)
        for name, _, after in operations:
            path = Path(name)
            if after is None and len(path.parts) == 4 and path.parts[1] == "features":
                directory = (root / path).parent
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
    journal.unlink()
    shutil.rmtree(stage)


def apply_changes(root, changes, *, rollback=False):
    """Publish a recoverable manifest only after validating every expected input."""
    for path, (before, _) in changes.items():
        require(current_bytes(root, path) == before, f"{path}: changed before transaction")
    stage = Path(tempfile.mkdtemp(dir=root, prefix=".docbokki-stage-"))
    journal = journal_path(root)
    published = False
    try:
        if rollback:
            for i, (before, _) in enumerate(changes.values()):
                require(before is not None, "upgrade rollback needs existing files")
                (stage / f"original-{i}").write_bytes(before)
        manifest = []
        for i, (path, (before, after)) in enumerate(changes.items()):
            manifest.append((path.as_posix(), digest(before), digest(after)))
            if after is not None:
                (stage / str(i)).write_bytes(after)
        (stage / "changes.json").write_text(json.dumps(manifest))
        with tempfile.NamedTemporaryFile(mode="w", dir=journal.parent, delete=False) as marker:
            marker.write("files-v1 " + stage.name)
            marker.flush()
            os.fsync(marker.fileno())
        Path(marker.name).replace(journal)
        published = True
        try:
            recover(root)
        except OSError:
            # Only revert bytes we installed. Leave the journal for crash recovery
            # if a concurrent edit or a second I/O failure prevents safe rollback.
            if rollback and journal.exists():
                for i, (path, (before, after)) in enumerate(changes.items()):
                    actual = current_bytes(root, path)
                    require(actual in (before, after), f"{path}: changed during rollback")
                    if actual != before:
                        (stage / f"original-{i}").replace(root / path)
                journal.unlink()
                published = False
            raise
    finally:
        if not published:
            shutil.rmtree(stage)
