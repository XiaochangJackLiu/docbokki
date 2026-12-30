"""Exercise opt-in, review, reading and repair in real Git repositories."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from architecture import commit, new
from hooks import run

from docbokki import transactions

BODY = """Choose a release scope.

```md
## Next
```

## Now

- Plan a release in Git.
- Pick a date.

## Next

- Resume a task.

## Later"""
FIRST, SECOND = "R-00001", "R-00002"


def cli(repo, *args, error=None):
    return run(repo, "docbokki", *args, error=error)


def view(repo, *selection):
    return json.loads(cli(repo, "roadmap", *selection, "--json"))


def snapshot(repo):
    return {p.relative_to(repo): p.read_bytes() for p in (repo / "docs").rglob("*") if p.is_file()}


def upgrade(tmp):
    repo = tmp / "project"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init", "--planning", error="version 2")
    assert not (repo / "docs").exists()
    cli(repo, "init")
    assert view(repo) == dict(
        primary_id=None, selected_id=None, plans=[], sections=[], revision=None, dirty=True
    )
    cli(repo, "new", "roadmap", "--title", "Product", "--text", "Plan", error="init --planning")
    attr = repo / "docs/.gitattributes"
    attr.write_bytes(b"*.png binary\n" + attr.read_bytes())
    feature = new(repo, "feature", "Owner")
    new(repo, "design", "Approach", "--feature", feature)
    arch = new(repo, "architecture", "Runtime")
    new(repo, "decision", "Choice")
    new(repo, "term", "Scope")
    commit(repo, "Five document types")
    cli(repo, "state", arch, "active", "--reviewed", "HEAD")
    commit(repo, "Approve runtime")
    before = snapshot(repo)
    preview = cli(repo, "init", "--planning", "--dry-run")
    assert (
        "Older clients" in preview and "docs/docbokki.toml" in preview and "docs/.gitattributes" in preview
    )
    assert snapshot(repo) == before
    cli(repo, "init", "--planning")
    assert attr.read_bytes() == before[Path("docs/.gitattributes")] + b"roadmaps/R-*-*.md text eol=lf\n"
    for path, data in before.items():
        if path.name not in (".gitattributes", "docbokki.toml"):
            assert (repo / path).read_bytes() == data
    assert "No active Roadmap" in cli(repo, "roadmap")
    commit(repo, "Enable planning")
    assert not view(repo)["dirty"]
    return repo


def drafts(repo, tmp):
    body = tmp / "plan.md"
    body.write_bytes(BODY.encode())
    assert cli(repo, "new", "roadmap", "--title", "Product", "--body-file", body) == FIRST
    assert new(repo, "roadmap", "Integrations") == SECOND
    cli(repo, "edit", FIRST, "--title", "Release")
    draft = view(repo)
    assert draft["dirty"] and draft["selected_id"] is None and draft["sections"] == []
    assert [p["id"] for p in draft["plans"]] == [FIRST, SECOND]
    assert draft["plans"][0] == dict(
        id=FIRST, title="Release", state="draft", path="docs/roadmaps/R-00001-product.md"
    )
    assert all(not s["outcomes"] for s in view(repo, SECOND)["sections"])
    assert SECOND in cli(repo, "roadmap")
    for uid in (FIRST, "R-99999", "F-00001"):
        cli(repo, "roadmap", "primary", uid, error="active Roadmap")
    cli(repo, "roadmap", "F-00001", error="unknown Roadmap")
    cli(repo, "link", SECOND, "M-00001", error="Milestone")
    cli(repo, "link", SECOND, "A-00001")
    assert all(not s["outcomes"] for s in view(repo, SECOND)["sections"])
    assert json.loads(cli(repo, "show", SECOND, "--json"))["links"] == ["A-00001"]
    invalid = [
        ("## Later", "## Next", "headings"),
        ("## Now", "### Now", "headings"),
        ("## Later", "", "headings"),
        ("## Later", "## Later\n\nMore", "flat bullet"),
        ("- Resume a task.", "1. First", "flat bullet"),
        ("- Resume a task.", "- First\n  - Child", "flat bullet"),
        ("- Resume a task.", "- ", "flat bullet"),
        ("- Resume a task.", "- First\n\n* Second", "flat bullet"),
        ("Resume", "M-00001", "link the document"),
        ("Resume", '[Release](../milestones/M-00001-release.md "M-00001")', "unknown or self"),
        ("Resume", '[Missing](x "F-00099")', "unknown or self"),
    ]
    before = snapshot(repo)
    for original, text, error in invalid:
        cli(repo, "edit", FIRST, "--text", BODY.replace(original, text), error=error)
    assert snapshot(repo) == before
    rev = commit(repo, "Draft two plans")
    cli(repo, "edit", FIRST, "--text", BODY + "\n\n- More")
    cli(repo, "state", FIRST, "active", "--reviewed", rev, error="differs from reviewed")
    cli(repo, "edit", FIRST, "--body-file", body)
    cli(repo, "state", FIRST, "active", "--reviewed", rev)
    assert view(repo)["primary_id"] == FIRST
    cli(repo, "state", SECOND, "active", "--reviewed", rev)
    assert view(repo, SECOND)["primary_id"] == FIRST
    run(repo, "git", "add", "docs")
    assert view(repo)["dirty"]
    cli(repo, "check", "--staged")
    commit(repo, "Activate both")


def staged(repo):
    config = repo / "docs/docbokki.toml"
    original = config.read_bytes()
    for invalid in (
        original + b"x = 1\n",
        original + original,
        b"register_version = 3\n",
        b"register_version = 2\n",
        original.replace(b"R-00001", b"R-99999"),
    ):
        config.write_bytes(invalid)
        cli(repo, "roadmap", error="docbokki:")
    for path, invalid, message in [
        (config, original.replace(b"R-00001", b"R-99999"), "primary_roadmap"),
        (repo / "docs/index.md", b"stale\n", "out of date"),
        (repo / "docs/roadmaps/R-00001-product.md", b"broken\n", "front matter"),
    ]:
        data = original if path == config else path.read_bytes()
        path.write_bytes(invalid)
        run(repo, "git", "add", path)
        path.write_bytes(data)
        cli(repo, "check")
        cli(repo, "check", "--staged", error=message)
        run(repo, "git", "add", path)


def lifecycle(repo, tmp):
    clone = tmp / "clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    actual = view(repo)
    assert actual == view(clone) and not actual["dirty"]
    assert actual["revision"] == run(repo, "git", "rev-parse", "HEAD")
    assert actual["primary_id"] == actual["selected_id"] == FIRST
    assert [s["name"] for s in actual["sections"]] == ["Now", "Next", "Later"]
    assert actual["sections"][0]["outcomes"] == [
        {"text": text, "milestone_id": None} for text in ("Plan a release in Git.", "Pick a date.")
    ]
    assert cli(repo, "roadmap") == cli(clone, "roadmap")
    assert cli(repo, "show", FIRST) == cli(clone, "show", FIRST)
    before = snapshot(repo)
    cli(repo, "roadmap", "primary", SECOND)
    after = snapshot(repo)
    assert {p.name for p in after if before[p] != after[p]} == {"index.md", "docbokki.toml"}
    cli(repo, "roadmap", "primary", SECOND)
    cli(repo, "init")
    cli(repo, "init", "--planning")
    assert snapshot(repo) == after
    assert "Integrations (primary)" in cli(repo, "list")
    assert cli(repo, "list", "--markdown") == after[Path("docs/index.md")].decode().strip()
    for uid, options in [
        (SECOND, []),
        (SECOND, ["--replace-primary", SECOND]),
        (SECOND, ["--replace-primary", "F-00001"]),
        (FIRST, ["--replace-primary", SECOND]),
    ]:
        cli(repo, "state", uid, "retired", *options, error="--replace-primary")
        assert snapshot(repo) == after
    cli(repo, "state", SECOND, "draft", "--replace-primary", FIRST)
    cli(repo, "edit", SECOND, "--title", "New", error="commit the reopened")
    commit(repo, "Reopen integrations")
    cli(repo, "edit", SECOND, "--text", BODY.replace("Pick a date.", "Choose a tracker."))
    commit(repo, "Update priorities")
    cli(repo, "state", SECOND, "active", "--reviewed", "HEAD")
    assert view(repo)["sections"] == actual["sections"]
    cli(repo, "roadmap", "primary", SECOND)
    commit(repo, "Select revised plan")
    cli(repo, "state", SECOND, "retired", "--replace-primary", FIRST)
    assert view(repo)["primary_id"] == FIRST
    cli(repo, "roadmap", "primary", SECOND, error="active Roadmap")
    cli(repo, "state", FIRST, "retired", "--replace-primary", SECOND, error="--replace-primary")
    cli(repo, "state", FIRST, "retired")
    commit(repo, "Retire plans")
    assert view(repo)["primary_id"] is None and view(repo, SECOND)["selected_id"] == SECOND
    assert "retired" in cli(repo, "roadmap")
    cli(repo, "state", FIRST, "active", error="invalid transition")
    cli(repo, "edit", FIRST, "--title", "New", error="content is closed")
    return clone


def collision(tmp, left):
    right = tmp / "other"
    run(tmp, "git", "clone", "-q", "--no-local", left, right)
    for repo in (left, right):
        assert new(repo, "roadmap", repo.name) == "R-00003"
        cli(repo, "link", "F-00001", "R-00003")
        commit(repo, repo.name)
    run(right, "git", "fetch", "-q", left, "main:refs/heads/left")
    cli(right, "check-merge", "left", error="independent allocations: R-00003")
    cli(right, "renumber-draft", "R-00003", "--against", "left")
    assert "R-00004" in cli(right, "show", "F-00001")
    commit(right, "Repair collision")
    cli(right, "check-merge", "left")
    assert view(right)["primary_id"] == FIRST


def recovery(tmp):
    repo = tmp / "recovery"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init")
    before = snapshot(repo)
    cli(repo, "init", "--planning")
    after = snapshot(repo)
    changes = {p: (before[p], data) for p, data in after.items() if data != before[p]}
    for path, (data, _) in changes.items():
        (repo / path).write_bytes(data)
    with patch.object(transactions, "recover"):
        transactions.apply_changes(repo, changes)
    config = Path("docs/docbokki.toml")
    (repo / config).write_bytes(after[config])
    cli(repo, "check", "--staged", error="pending record transaction")
    cli(repo, "check")
    assert snapshot(repo) == after and not transactions.journal_path(repo).exists()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        repo = upgrade(tmp)
        drafts(repo, tmp)
        staged(repo)
        collision(tmp, lifecycle(repo, tmp))
        recovery(tmp)
        legacy = tmp / "legacy"
        run(tmp, "git", "init", "-qb", "main", legacy)
        new(legacy, "feature", "Legacy")
        cli(legacy, "edit", "F-00001", "--text", "Existing order R-00001.")
        cli(legacy, "check")
        cli(legacy, "init", "--planning", error="version 2")
        assert not (legacy / "docs").exists()
    print("PASS Roadmap opt-in, Markdown, selection, review, staging, recovery and clone repair")
