"""Execution is a versioned, explicit upgrade. Exercise old and new trees independently."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from architecture import commit, new
from hooks import run
from roadmap import cli, snapshot, view

from docbokki import transactions


def upgrade(tmp, planning):
    repo = tmp / ("planning" if planning else "standard")
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init", "--execution", error="existing docs/")
    cli(repo, "init")
    old = repo / "docs/plans/phase-2.md"
    old.parent.mkdir()
    old.write_bytes(b"An ordinary phase plan.\n")
    new(repo, "feature", "Owner")
    if planning:
        cli(repo, "init", "--planning")
        rid = new(repo, "roadmap", "Product")
        commit(repo, "Prior plan")
        cli(repo, "state", rid, "active", "--reviewed", "HEAD")
    commit(repo, "Before the upgrade")
    before = snapshot(repo)
    cli(repo, "new", "task", "--title", "No", "--text", "No", error="init --execution")
    collision = old.with_name("P-99999-work.md")
    collision.write_bytes(b"Ordinary Markdown\n")
    cli(repo, "edit", "F-00001", "--text", "See [phase plan](../../plans/P-99999-work.md).")
    commit(repo, "Historical name collision")
    cli(repo, "check")
    with_file = snapshot(repo)
    for opt in ([], ["--dry-run"]):
        cli(repo, "init", "--execution", *opt, error="reserved execution path")
        assert snapshot(repo) == with_file
    cli(repo, "edit", "F-00001", "--text", "Fixture prose.")
    collision.unlink()
    cli(repo, "init", "--execution", error="reserved execution path")
    commit(repo, "Move conflicting file away")
    assert "Older clients" in cli(repo, "init", "--execution", "--dry-run")
    assert snapshot(repo) == before
    changes = {
        key: (before[key], b"changed") for key in [Path("docs/docbokki.toml"), Path("docs/.gitattributes")]
    }
    replace = Path.replace

    def fail_second(path, destination):
        if path.name == "1":
            raise OSError("injected failure")
        return replace(path, destination)

    with patch.object(Path, "replace", fail_second):
        try:
            transactions.apply_changes(repo, changes, rollback=True)
        except OSError as exc:
            assert "injected failure" in str(exc)
        else:
            raise AssertionError("failure injection did not run")
    assert snapshot(repo) == before and not transactions.journal_path(repo).exists()
    cli(repo, "init", "--execution")
    after = snapshot(repo)
    assert {p.name for p in before if before[p] != after[p]} == {".gitattributes", "docbokki.toml"}
    assert after[Path("docs/docbokki.toml")].startswith(b"register_version = 4\n")
    assert view(repo)["primary_id"] == ("R-00001" if planning else None)
    assert b"tasks/TK-*-*.md text eol=lf" in after[Path("docs/.gitattributes")]
    cli(repo, "init", "--execution")
    cli(repo, "init", "--planning")
    assert snapshot(repo) == after
    commit(repo, "Upgrade to execution")
    assert new(repo, "plan", "First real Plan") == "P-00001"
    commit(repo, "Record the Plan")
    cli(repo, "check", "--staged")
    attr = repo / "docs/.gitattributes"
    attr.write_bytes(before[Path("docs/.gitattributes")])
    run(repo, "git", "add", "docs")
    attr.write_bytes(after[Path("docs/.gitattributes")])
    cli(repo, "check", "--staged", error="LF rules")
    cli(repo, "check")
    run(repo, "git", "add", "docs")
    if planning:
        second = new(repo, "roadmap", "Other")
        commit(repo, "Second plan")
        cli(repo, "state", second, "active", "--reviewed", "HEAD")
        cli(repo, "roadmap", "primary", second)
        assert view(repo)["primary_id"] == second
        assert (repo / "docs/docbokki.toml").read_bytes().startswith(b"register_version = 4\n")
    cli(repo, "check")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for planning in (False, True):
            upgrade(Path(tmp), planning)
    print(
        "PASS v2 and v3 upgrades, path conflicts, dry run, receipt preservation, staging and repeatability"
    )
