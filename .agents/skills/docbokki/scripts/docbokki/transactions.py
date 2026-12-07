"""Recoverable replacement of the register for a multi-file ID change."""

import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .identity import git, require


def journal_path(root):
    return Path(git(root, "rev-parse", "--absolute-git-dir")) / "docbokki-id-transaction"


def recover(root):
    journal = journal_path(root)
    if not journal.exists():
        return
    name = journal.read_text()
    require(re.fullmatch(r"\.docbokki-stage-[a-zA-Z0-9_-]+", name), "invalid pending ID transaction")
    stage = root / name
    require(stage.is_dir() and not stage.is_symlink(), "pending transaction data unavailable")
    current, old, new = root / "records", stage / "before", stage / "records"
    if new.exists():
        if not old.exists():
            current.rename(old)
        require(not current.exists(), "register changed during pending ID transaction")
        new.rename(current)
    require(current.is_dir() and old.is_dir(), "incomplete ID transaction")
    journal.unlink()
    shutil.rmtree(stage)


@contextmanager
def staged_register(root):
    stage = Path(tempfile.mkdtemp(dir=root, prefix=".docbokki-stage-"))
    published = False
    try:
        shutil.copytree(root / "records", stage / "records", symlinks=True)
        yield stage
        journal = journal_path(root)
        with tempfile.NamedTemporaryFile(mode="w", dir=journal.parent, delete=False) as marker:
            marker.write(stage.name)
            marker.flush()
            os.fsync(marker.fileno())
        Path(marker.name).replace(journal)
        published = True
        recover(root)
    finally:
        if not published:
            shutil.rmtree(stage)
