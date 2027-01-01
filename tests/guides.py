"""Verify an opt-in across register versions and a Guide's independent review history."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from architecture import commit, new
from hooks import run
from milestone import accept
from roadmap import cli, snapshot, view

from docbokki import project, transactions
from docbokki.records import read_all

BODY = """Help a maintainer restore an offline cache.

## Prerequisites

A manifest.

## Procedure

Restore the archive.

## Verification

Compare checksums."""
CREATE = ["new", "guide", "--title", "Restore cache", "--text", BODY]


def upgrade(tmp, version):
    repo = tmp / f"v{version}"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init", "--guides", error="existing docs/")
    cli(repo, "init")
    feature = new(repo, "feature", "Cache")
    plan = None
    if version > 2:
        cli(repo, "init", "--planning" if version == 3 else "--execution")
        plan = new(repo, "roadmap", "Priorities")
        commit(repo, "Draft")
        cli(repo, "state", plan, "active", "--reviewed", "HEAD")
    folder = repo / "docs/guides"
    folder.mkdir()
    page = folder / "instructions.md"
    page.write_text("Follow the instructions.")
    collision = folder / "G-00001-notes.md"
    collision.write_text("This is an ordinary page.")
    commit(repo, "Existing instructions")
    before = snapshot(repo)
    assert json.loads(cli(repo, "search", "ordinary", "--json"))["results"][0]["type"] == "page"
    cli(repo, "init", "--guides", "--dry-run", error="reserved Guide path")
    cli(repo, "init", "--guides", error="reserved Guide path")
    assert before == snapshot(repo)
    collision.unlink()
    commit(repo, "Remove conflicting file")
    decisions = repo / "docs/decisions"
    decisions.mkdir(exist_ok=True)
    misplaced = decisions / "G-00001-notes.md"
    misplaced.write_text("A supporting page in an existing directory.")
    before = snapshot(repo)
    for options in (["--dry-run"], []):
        cli(repo, "init", "--guides", *options, error=str(misplaced.relative_to(repo)))
        assert snapshot(repo) == before
    misplaced.unlink()
    cli(repo, "edit", feature, "--text", "See G-00002 here.")
    cli(repo, "init", "--guides", error="ambiguous guide")
    cli(repo, "edit", feature, "--text", '[Instructions](https://example.org "G-00002")')
    commit(repo, "Ordinary link title")
    assert not json.loads(cli(repo, "show", feature, "--json"))["links"]
    cli(repo, "check", "--staged")
    cli(repo, "init", "--guides", "--dry-run", error="ambiguous guide")
    cli(repo, "edit", feature, "--text", "Read the instructions.")
    run(repo, "git", "add", "docs")
    cli(repo, "init", "--guides", error="unstage")
    commit(repo, "Ready for Guides")
    before = snapshot(repo)
    assert "version 5" in cli(repo, "init", "--guides", "--dry-run")
    assert before == snapshot(repo)
    original = Path.replace

    def fail(path, dest):
        if path.name == "1":
            raise OSError("injected failure")
        return original(path, dest)

    files = project.read_scaffold(repo, Path("docs"))
    records = read_all(repo, Path("docs"))
    with patch.object(Path, "replace", fail):
        try:
            project.enable_planning(repo, files, records, False, version=5, primary=plan)
        except OSError as exc:
            assert "injected failure" in str(exc)
        else:
            raise AssertionError("expected rollback")
    assert not transactions.journal_path(repo).exists() and snapshot(repo) == before
    cli(repo, "init", "--guides")
    after = snapshot(repo)
    assert after.keys() == before.keys()
    assert {p.name for p in after if after[p] != before[p]} == {"docbokki.toml", ".gitattributes"}
    assert after[Path("docs/.gitattributes")].count(b"guides/G-*-*.md text eol=lf") == 1
    assert view(repo)["primary_id"] == ("R-00001" if version > 2 else None)
    for option in ("--planning", "--execution", "--guides"):
        cli(repo, "init", option)
    assert after == snapshot(repo)
    commit(repo, "Enable Guides")
    cli(repo, "edit", feature, "--text", "See G-00002 here.", error="link the document")
    if version == 2:
        other = tmp / "parallel"
        run(tmp, "git", "clone", "-q", "--no-local", repo, other)
        assert cli(other, *CREATE) == "G-00001"
        commit(other, "Parallel Guide")
    assert cli(repo, *CREATE) == "G-00001"
    if version == 2:
        commit(repo, "Our Guide")
        run(repo, "git", "fetch", "-q", other, "main")
        cli(repo, "check-merge", "FETCH_HEAD", error="independent allocations")
        cli(repo, "renumber-draft", "G-00001", "--against", "FETCH_HEAD")
        commit(repo, "Move independent Guide")
        cli(repo, "check-merge", "FETCH_HEAD")
    cli(repo, "check")
    cli(repo, "check", "--staged")


def lifecycle(tmp):
    repo = tmp / "lifecycle"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init")
    feature = new(repo, "feature", "Cache")
    (repo / "artifact.txt").write_text("verified")
    commit(repo, "Deliverable")
    accept(repo, feature)
    path = next((repo / "docs/features").glob("*/*.md"))
    approved = path.read_bytes()
    cli(repo, "init", "--guides")
    milestone = new(repo, "milestone", "Install", "--feature", feature)
    commit(repo, "Set scope")
    uid = cli(repo, *CREATE, "--feature", feature)
    second = cli(repo, *CREATE)
    cli(repo, "link", second, feature)
    cli(repo, "link", second, feature, error="duplicate Feature")
    cli(repo, "link", second, milestone, error="requires a Feature")
    cli(repo, *CREATE[:-1], BODY + "\n\n## Documents", "--feature", feature, error="either Documents")
    cli(repo, *CREATE[:-1], BODY.replace("A manifest.", ""), error="empty Prerequisites")
    first = commit(repo, "Draft procedures")
    cli(repo, "state", uid, "active", "--reviewed", first)
    commit(repo, "Review first")
    guide_path = next((repo / "docs/guides").glob(f"{uid}-*.md"))
    index_path = repo / "docs/index.md"
    stale = guide_path.read_bytes(), index_path.read_bytes()
    cli(repo, "state", uid, "draft")
    cli(repo, "edit", uid, "--title", "Revision", error="commit the reopened")
    commit(repo, "Reopen")
    draft = guide_path.read_bytes(), index_path.read_bytes()
    guide_path.write_bytes(stale[0])
    index_path.write_bytes(stale[1])
    cli(repo, "check", error="reopened Guide")
    run(repo, "git", "add", "docs")
    guide_path.write_bytes(draft[0])
    index_path.write_bytes(draft[1])
    cli(repo, "check", "--staged", error="reopened Guide")
    run(repo, "git", "add", "docs")
    cli(repo, "state", uid, "active", "--reviewed", first, error="reopened Guide")
    cli(repo, "edit", uid, "--title", "Restore cache again")
    cli(repo, "state", uid, "active", "--reviewed", "HEAD", error="differs")
    reviewed = commit(repo, "Revise")
    cli(repo, "state", uid, "active", "--reviewed", reviewed)
    commit(repo, "Activate")
    cli(repo, "state", uid, "retired")
    commit(repo, "Retire")
    cli(repo, "state", uid, "draft", error="invalid transition")
    assert json.loads(cli(repo, "show", uid, "--json"))["approval"]["commit"] == reviewed
    assert json.loads(cli(repo, "milestone", milestone, "--json"))["accepted"] == 1
    links = json.loads(cli(repo, "backlinks", feature, "--json"))["results"]
    assert [(r["id"], r["state"]) for r in links if r["relation"] == "documents"] == [
        (uid, "retired"),
        (second, "draft"),
    ]
    assert f"{uid} retired" in cli(repo, "search", "Restore cache")
    assert path.read_bytes() == approved
    guide = next((repo / "docs/guides").glob(f"{second}-*.md"))
    saved = guide.read_bytes()
    guide.write_bytes(saved.replace(b"## Verification", b"## Wrong"))
    run(repo, "git", "add", "docs")
    guide.write_bytes(saved)
    cli(repo, "check", "--staged", error="expected sections")
    cli(repo, "check")


def installed(tmp, cli_path):
    repo = tmp / "guide-case"
    run(tmp, "git", "init", "-qb", "main", repo)

    def call(*args):
        return run(repo, cli_path, *args)

    call("init")
    feature = call("new", "feature", "--title", "Cache", "--text", "Support offline use.")
    page = repo / "docs/restore.md"
    page.write_text("# Restore\n\n[Cache](features/F-00001/F-00001-cache.md)\n")
    commit(repo, "Instructions")
    assert json.loads(call("search", "Restore", "--json"))["results"][0]["path"] == "docs/restore.md"
    before = json.loads(call("context", feature, "--json"))["results"]
    assert [r["category"] for r in before] == ["feature", "citation"]
    assert "docs/restore.md:3" in call("context", feature)
    call("init", "--guides", "--dry-run")
    call("init", "--guides")
    guide = call(*CREATE, "--feature", feature)
    commit(repo, "Guide")
    call("state", guide, "active", "--reviewed", "HEAD")
    commit(repo, "Activate")
    rows = json.loads(call("backlinks", feature, "--json"))["results"]
    assert {r["relation"] for r in rows} == {"documents", "citation"}
    assert any(r["state"] == "active" and r["id"] == guide for r in rows)
    after = json.loads(call("context", feature, "--json"))["results"]
    assert [r["category"] for r in after] == ["feature", "current_guide", "citation"]
    assert after[1]["id"] == guide and after[1]["state"] == "active"
    assert [after[0], after[2]] == before
    call("check", "--staged")
    clone = tmp / "guide-clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    for args in (["search", "Restore"], ["backlinks", feature], ["context", feature]):
        for flags in ([], ["--json"]):
            assert call(*args, *flags) == run(clone, cli_path, *args, *flags)
    print("PASS installed search, citation, Guide review, context and backlinks in a fresh clone")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        for version in (2, 3, 4):
            upgrade(tmp, version)
        lifecycle(tmp)
    print("PASS Guide opt-in, conflicts, rollback, shared Features, review history and staging")
