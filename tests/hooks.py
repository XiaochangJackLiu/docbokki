"""Exercise real commits in a local clone and the independently installed CLI."""

import json
import os
import subprocess
import tempfile
import tomllib
import zipfile
from concurrent.futures import ThreadPoolExecutor
from email.parser import BytesParser
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ENV = dict(
    os.environ,
    GIT_AUTHOR_NAME="Fixture",
    GIT_COMMITTER_NAME="Fixture",
    GIT_AUTHOR_EMAIL="test@example.invalid",
    GIT_COMMITTER_EMAIL="test@example.invalid",
)


def run(repo, *args, error=None):
    result = subprocess.run(args, cwd=repo, env=ENV, capture_output=True, text=True)
    output = result.stdout + result.stderr
    if error is None:
        assert result.returncode == 0, (args, output)
    else:
        assert result.returncode != 0 and error in output, (args, output)
    return result.stdout.strip()


def test_commits(repo):
    register = "docs" if (repo / "docs/docbokki.toml").is_file() else "records"
    run(repo, "scripts/install-hooks")
    assert run(repo, "git", "config", "--local", "core.hooksPath") == ".githooks"
    fixture = run(
        repo,
        "uv",
        "run",
        "--locked",
        "docbokki",
        "new",
        "term",
        "--title",
        "Hook fixture",
        "--text",
        "An isolated fixture definition.",
    )
    run(repo, "git", "add", register)
    run(repo, "git", "commit", "-qm", "Prepare disposable approval fixture")
    run(repo, "uv", "run", "--locked", "docbokki", "state", fixture, "active", "--reviewed", "HEAD")
    run(repo, "git", "add", register)
    run(repo, "git", "commit", "-qm", "Review disposable fixture")
    before = run(repo, "git", "rev-parse", "HEAD")
    rules = repo / "src/docbokki/ontology.yaml"
    contents = rules.read_bytes()
    rules.write_bytes(b"ontology_version: invalid\n")
    run(repo, "git", "add", rules)
    rules.write_bytes(contents)
    run(repo, "git", "commit", "-qm", "Invalid staged resource", error="ontology.yaml")
    run(repo, "git", "add", rules)

    probe = repo / "probe.py"
    probe.write_text("value=1\n")
    run(repo, "git", "add", "probe.py")
    staged = run(repo, "git", "rev-parse", ":probe.py")
    probe.write_text("value = 1\n")
    run(repo, "git", "commit", "-qm", "Bad staged format", error="failed ruff format")
    assert run(repo, "git", "rev-parse", ":probe.py") == staged and probe.read_text() == "value = 1\n"

    probe.write_text("print(undefined_name)\n")
    run(repo, "git", "add", "probe.py")
    run(repo, "git", "commit", "-qm", "Bad staged lint", error="F821")
    probe.write_text("value = 1\n")
    run(repo, "git", "add", "probe.py")

    feature = next((repo / register / "features/F-00001").glob("*.md"))
    good = feature.read_bytes()
    bad = good.replace(b"acceptance-evidence.md#definition", b"missing.md#definition")
    assert bad != good
    feature.write_bytes(bad)
    run(repo, "git", "add", feature)
    feature.write_bytes(good)
    run(repo, "git", "commit", "-qm", "Dangling staged link", error="wrong path or fragment")
    assert feature.read_bytes() == good and run(repo, "git", "rev-parse", "HEAD") == before
    run(repo, "git", "add", feature)

    marker = repo / "merge.txt"
    marker.write_text("<<<<<<< unresolved\n")
    run(repo, "git", "add", marker)
    run(repo, "git", "commit", "-qm", "Conflict marker", error="conflict marker")
    run(repo, "git", "rm", "-q", "-f", marker)
    approved = next((repo / register / "terms").glob(f"{fixture}-*.md"))
    original = approved.read_bytes()
    tampered = original.replace(b"An isolated fixture", b"A changed fixture")
    assert tampered != original
    approved.write_bytes(tampered)
    run(repo, "git", "add", approved)
    run(repo, "git", "commit", "-qm", "Tampered receipt", error="docbokki:")
    approved.write_bytes(original)
    run(repo, "git", "add", approved)

    feature.write_bytes(bad)
    (repo / "unrelated.py").write_text("invalid python syntax!\n")
    probe.write_text("value=broken\n")
    rules.write_bytes(b"ontology_version: invalid\n")
    run(repo, "git", "commit", "-qm", "Valid staged content")
    rules.write_bytes(contents)
    assert run(repo, "git", "show", "HEAD:probe.py") == "value = 1"
    assert feature.read_bytes() == bad and probe.read_text() == "value=broken\n"
    print("PASS real Git hook rejects staged format, lint, broken links, markers and approval tampering")
    print("PASS valid commit succeeds with unrelated and unstaged errors; index and worktree preserved")


def snapshot(repo):
    """Include Git internals and mtimes so a rewrite of identical bytes is visible."""
    return {
        path.relative_to(repo).as_posix(): (
            path.lstat().st_mtime_ns,
            path.readlink() if path.is_symlink() else path.read_bytes() if path.is_file() else None,
        )
        for path in repo.rglob("*")
    }


def test_init(tmp, tool):
    empty = tmp / "wheel-consumer"
    run(tmp, "git", "init", "-qb", "main", empty)
    assert {entry.name for entry in empty.iterdir()} == {".git"}
    before = snapshot(empty)
    paths = ["docs/docbokki.toml", "docs/index.md", "docs/.gitattributes"]
    assert run(empty, *tool, "init", "--dry-run").splitlines() == [f"Would create {p}" for p in paths]
    assert snapshot(empty) == before
    assert run(empty, *tool, "init").splitlines() == [f"Created {p}" for p in paths]
    run(empty / "docs", *tool, "init", "--dry-run", error="worktree root")
    after = snapshot(empty)
    assert set(after) - set(before) == {"docs", *paths}
    assert all(after[p] == value for p, value in before.items())
    assert not (empty / "docs/README.md").exists()
    idx = empty / paths[1]
    assert "No documents registered." in idx.read_text()
    assert run(empty, *tool, "init") == "Already initialized." and snapshot(empty) == after
    assert run(empty, *tool, "check") == "OK: 0 records"
    assert (
        run(empty, *tool, "new", "feature", "--title", "Wheel install", "--text", "Install offline.")
        == "F-00001"
    )
    assert run(empty, *tool, "check") == "OK: 1 records"
    feature = "features/F-00001/F-00001-wheel-install.md"
    assert f']({feature} "F-00001")' in idx.read_text()
    assert (empty / "docs" / feature).read_text().strip() == run(empty, *tool, "show", "F-00001")
    assert sorted(x.name for x in idx.parent.iterdir()) == [
        ".gitattributes",
        "docbokki.toml",
        "features",
        "index.md",
    ]
    after = snapshot(empty)
    assert run(empty, *tool, "init") == "Already initialized." and snapshot(empty) == after
    run(empty, *tool, "edit", "F-00001", "--title", "Offline wheel")
    assert f'[F-00001 Offline wheel]({feature} "F-00001")' in idx.read_text()
    run(empty, *tool, "new", "term", "--title", "Wheel", "--text", "A Python distribution.")
    assert '](terms/T-00001-wheel.md#definition "T-00001")' in idx.read_text()
    correct = idx.read_bytes()
    idx.write_text("stale index")
    run(empty, "git", "add", "docs")
    idx.write_bytes(correct)
    run(empty, *tool, "check", "--staged", error=f"conflict at {idx.relative_to(empty)}")
    run(empty, "git", "add", idx)
    assert run(empty, *tool, "check", "--staged") == "OK: 2 records"
    print(
        "PASS installed wheel initializes exactly three files, previews without writes and repeats unchanged"
    )
    print("PASS first Feature, retitle and Term links resolve; staged validator detects stale index")


def test_init_conflicts(tmp, tool):
    repo = tmp / "existing"
    run(tmp, "git", "init", "-qb", "main", repo)
    before = snapshot(repo)
    run(tmp, *tool, "init", error="not a git repository")
    directory = repo / "docs"
    directory.mkdir()
    run(directory, *tool, "init", error="worktree root")
    directory.rmdir()
    assert before == snapshot(repo)
    unrelated = repo / "README.md"
    unrelated.write_text("Keep this project entry.")
    directory.symlink_to(tmp, target_is_directory=True)
    for extra in ([], ["--dry-run"]):
        run(repo, *tool, "init", *extra, error="symlink")
        assert directory.readlink() == tmp
    directory.unlink()
    directory.mkdir()
    manual = directory / "README.md"
    manual.write_text("Existing human documentation")
    (directory / "index.md").write_text("Human-owned index")
    saved = snapshot(repo)
    for extra in ([], ["--dry-run"]):
        run(repo, *tool, "init", *extra, error="conflict at docs/index.md")
        assert snapshot(repo) == saved
    run(repo, "git", "add", "docs")
    (directory / "index.md").unlink()
    saved = snapshot(repo)
    run(repo, *tool, "init", error="tracked")
    assert snapshot(repo) == saved
    run(repo, "git", "rm", "--cached", "-q", "docs/index.md")
    run(repo, *tool, "init")
    assert manual.read_text() == "Existing human documentation"
    assert unrelated.read_text() == "Keep this project entry."
    (directory / "index.md").unlink()
    saved = snapshot(repo)
    run(repo, *tool, "init", error="docs/index.md")
    assert saved == snapshot(repo)
    print(
        "PASS conflicts, partial scaffolds, staged-only files, symlinks and invalid roots leave data intact"
    )


def test_wheel_worktrees(tmp, tool):
    main, topic = tmp / "worktree-main", tmp / "worktree-topic"
    run(tmp, "git", "init", "-qb", "main", main)
    run(main, "git", "config", "--local", "core.autocrlf", "true")
    run(main, *tool, "init")
    run(main, "git", "add", "docs")
    run(main, "git", "commit", "-qm", "Initialize register")
    run(main, "git", "worktree", "add", "-qb", "topic", topic)

    def register(n):
        repo = main if n % 2 == 0 else topic
        return run(repo, *tool, "new", "term", "--title", f"Term {n}", "--text", "Definition.")

    with ThreadPoolExecutor(max_workers=4) as workers:
        assigned = list(workers.map(register, range(8)))
    assert sorted(assigned) == [f"T-{n:05}" for n in range(1, 9)]
    for repo in (main, topic):
        assert run(repo, *tool, "check") == "OK: 4 records"
        assert len(list((repo / "docs/terms").glob("*.md"))) == 4
    print("PASS concurrent installed-wheel processes in linked worktrees allocate eight distinct IDs")


def test_lf_checkout(tmp, tool):
    main, fresh = tmp / "lf-main", tmp / "lf-fresh"
    run(tmp, "git", "init", "-qb", "main", main)
    run(main, "git", "config", "--local", "core.autocrlf", "true")
    run(main, *tool, "init")
    # Exercise the original v1 layout as well as the new docs layout in test_wheel_worktrees.
    (main / "docs").rename(main / "records")
    folder = main / "records"
    (folder / "docbokki.toml").write_text("register_version = 1\n")
    (folder / "README.md").write_text("# Project documents\n\nBrowse the [document index](index.md).\n")
    attrs_file = folder / ".gitattributes"
    attrs_file.write_bytes(attrs_file.read_bytes() + b"/README.md text eol=lf\n")
    for kind in ("feature", "decision", "term"):
        run(main, *tool, "new", kind, "--title", "Checkout", "--text", "Exact bytes.")
    run(main, *tool, "link", "F-00001", "T-00001")
    aux = "records/features/F-00001/notes.md"
    (main / aux).write_bytes(b"User notes.\n")
    run(main, "git", "add", "records")
    run(main, "git", "commit", "-qm", "Candidate")
    candidate = run(main, "git", "rev-parse", "HEAD")
    run(main, *tool, "state", "T-00001", "active", "--reviewed", candidate)
    run(main, "git", "add", "records")
    run(main, "git", "commit", "-qm", "Receipt")
    run(main, "git", "worktree", "add", "-qb", "verify", fresh)
    paths = run(fresh, "git", "ls-files", "--", "records").splitlines()
    for path in paths:
        eol = run(fresh, "git", "ls-files", "--eol", "--", path).split()
        if path == aux:
            assert eol[:2] == ["i/lf", "w/crlf"], eol
        else:
            assert eol[:2] == ["i/lf", "w/lf"], eol
            assert (fresh / path).read_bytes() == (main / path).read_bytes()
    assert run(fresh, *tool, "check") == "OK: 3 records"
    assert run(fresh, *tool, "init") == "Already initialized."
    term = "records/terms/T-00001-checkout.md"
    receipt = json.loads(run(fresh, *tool, "show", "T-00001", "--json"))["approval"]
    assert receipt == {"commit": candidate, "blob": run(fresh, "git", "rev-parse", f"{candidate}:{term}")}
    approved = (fresh / term).read_bytes()
    (fresh / term).write_bytes(approved.replace(b"\n", b"\r\n"))
    run(fresh, *tool, "check", error="CRLF")
    assert (fresh / term).read_bytes() == approved.replace(b"\n", b"\r\n")
    assert run(fresh, *tool, "check", "--staged") == "OK: 3 records"

    attrs = "records/.gitattributes"
    run(main, "git", "rm", "-q", attrs)
    run(main, "git", "commit", "-qm", "Simulate an older register")
    older = tmp / "older-register"
    run(main, "git", "worktree", "add", "-q", "--detach", older)
    old_snapshot = snapshot(older)
    run(older, *tool, "check", error="records/.gitattributes")
    run(older, *tool, "init", "--dry-run", error="records/.gitattributes")
    assert snapshot(older) == old_snapshot
    (main / attrs).write_bytes((fresh / attrs).read_bytes())
    run(main, "git", "add", attrs)
    run(main, "git", "commit", "-qm", "Adopt scoped checkout attributes")
    upgraded = tmp / "upgraded-register"
    run(main, "git", "worktree", "add", "-q", "--detach", upgraded)
    assert run(upgraded, *tool, "check") == "OK: 3 records"
    assert (upgraded / term).read_bytes() == approved
    print("PASS autocrlf checkout preserves formal LF, auxiliary CRLF and the exact receipt")
    print(
        "PASS old CRLF checkout reports a read-only recovery path; attributes alone repair a fresh checkout"
    )


def test_mixed_docs(tmp, tool):
    repo = tmp / "mixed"
    run(tmp, "git", "init", "-qb", "main", repo)
    docs = repo / "docs"
    (docs / "terms").mkdir(parents=True)
    manual = docs / "README.md"
    manual.write_bytes(b"Hand-written README.\r\n")
    guide = docs / "terms" / "guide.bin"
    guide.write_bytes(bytes(range(256)))
    docs.joinpath("pointer").symlink_to("README.md")

    def unmanaged():
        return [
            (p.lstat().st_ino, p.lstat().st_mtime_ns, p.read_bytes())
            for p in (manual, guide, docs / "pointer")
        ]

    before = unmanaged()
    from docbokki.project import LF_RULES

    attrs = docs / ".gitattributes"
    custom_rules = b"*.bin -text\n"
    attrs.write_bytes(custom_rules)
    run(repo, *tool, "init", error="conflict at docs/.gitattributes")
    assert not (docs / "docbokki.toml").exists() and attrs.read_bytes() == custom_rules
    attrs.write_bytes(custom_rules + LF_RULES)
    attr_stat = attrs.stat()
    run(repo, *tool, "init")
    assert attrs.read_bytes() == custom_rules + LF_RULES and attrs.stat().st_ino == attr_stat.st_ino
    run(repo, *tool, "new", "decision", "--title", "Use Git", "--text", "Keep provenance.")
    run(
        repo,
        *tool,
        "new",
        "feature",
        "--title",
        "Example",
        "--text",
        "Check the [guide](../../terms/guide.bin).",
    )
    assert run(repo, *tool, "init") == "Already initialized."
    assert unmanaged() == before
    run(repo, "git", "add", "docs")
    run(repo, "git", "commit", "-qm", "Start a mixed documentation tree")
    other = tmp / "other-docs"
    run(tmp, "git", "clone", "-q", "--no-local", repo, other)
    for work, title in ((repo, "First"), (other, "Second")):
        assert run(work, *tool, "new", "term", "--title", title, "--text", title) == "T-00001"
        run(work, *tool, "link", "F-00001", "T-00001")
        run(work, "git", "add", "docs")
        run(work, "git", "commit", "-qm", "Register a local definition")
    run(repo, "git", "fetch", "-q", other, "main:refs/heads/other")
    run(repo, *tool, "check-merge", "other", error="independent allocations")
    assert run(repo, *tool, "renumber-draft", "T-00001", "--against", "other") == "T-00001 -> T-00002"
    run(repo, *tool, "state", "F-00001", "active")
    index = (docs / "index.md").read_text()
    assert index.index("## Features") < index.index("## Decisions") < index.index("## Terms")
    for entry in ("F-00001", "D-00001", "T-00002", "— active", "— proposed", "— draft"):
        assert entry in index
    assert "T-00001" not in index
    assert "T-00002-first.md#definition" in run(repo, *tool, "show", "F-00001")
    assert unmanaged() == before
    run(repo, "git", "add", "docs")
    run(repo, *tool, "check", "--staged")
    run(repo, "git", "commit", "-qm", "Repair the draft allocation")
    run(repo, *tool, "check-merge", "other")
    marker = repo / "records/docbokki.toml"
    marker.parent.mkdir()
    marker.write_text("register_version = 1\n")
    run(repo, *tool, "check", error="ambiguous register")
    run(repo, *tool, "init", "--dry-run", error="ambiguous register")
    run(repo, "git", "add", marker)
    marker.unlink()
    assert run(repo, *tool, "check") == "OK: 3 records"
    run(repo, *tool, "check", "--staged", error="ambiguous register")
    run(repo, "git", "rm", "--cached", "-q", marker)
    (docs / ".gitattributes").unlink()
    run(repo, *tool, "check", error="docs/.gitattributes")
    assert unmanaged() == before
    print(
        "PASS mixed docs, grouped status index, legacy marker ambiguity, staged selection and safe draft renumber"
    )


def test_init_recovery(tmp, tool):
    from unittest.mock import patch

    from docbokki.documents import DOCS
    from docbokki.project import scaffold_contents
    from docbokki.transactions import apply_changes, journal_path

    repo = tmp / "interrupted"
    run(tmp, "git", "init", "-qb", "main", repo)
    folder = repo / "docs"
    folder.mkdir()
    guide = folder / "README.md"
    guide.write_text("Manual content")
    files = scaffold_contents(DOCS, {})
    with patch("docbokki.transactions.recover", side_effect=InterruptedError):
        try:
            apply_changes(repo, {p: (None, data) for p, data in files.items()})
        except InterruptedError:
            pass
    # Simulate a process exit after the first destination was installed.
    (folder / "docbokki.toml").write_bytes(files[DOCS / "docbokki.toml"])
    (folder / "index.md").write_text("A concurrent, unrelated edit")
    guide.write_text("Updated during interruption")
    run(repo, *tool, "init", "--dry-run", error="pending transaction")
    run(repo, *tool, "init", error="changed during pending transaction")
    assert (folder / "index.md").read_text() == "A concurrent, unrelated edit"
    (folder / "index.md").unlink()
    assert run(repo, *tool, "init") == "Already initialized."
    assert not journal_path(repo).exists() and guide.read_text() == "Updated during interruption"
    assert run(repo, *tool, "check") == "OK: 0 records"
    print("PASS interrupted per-file publication recovers and refuses a conflicting external write")


def test_docs_commit_hook(tmp, tool):
    repo = tmp / "docs-hook"
    run(tmp, "git", "clone", "--quiet", "--no-local", PROJECT, repo)
    source = run(repo, "git", "rev-parse", "HEAD")
    run(repo, "git", "switch", "--orphan", "docs-hook")
    run(
        repo,
        "git",
        "checkout",
        source,
        "--",
        ".githooks",
        "scripts",
        "src",
        ".gitignore",
        "ruff.toml",
        "uv.lock",
        "pyproject.toml",
        "packaging/README.md",
        ".python-version",
        "LICENSE",
    )
    run(repo, "scripts/install-hooks")
    run(repo, *tool, "init")
    run(repo, *tool, "new", "feature", "--title", "Docs hook", "--text", "Check the staged index.")
    run(repo, "git", "add", "docs")
    run(repo, "git", "commit", "-qm", "Initialize docs register")
    index = repo / "docs/index.md"
    good = index.read_bytes()
    index.write_text("Stale index")
    run(repo, "git", "add", index)
    index.write_bytes(good)
    run(repo, "git", "commit", "-qm", "Reject stale staged docs", error="docs/index.md")
    run(repo, "git", "add", index)
    assert run(repo, *tool, "check", "--staged") == "OK: 1 records"
    print("PASS tracked commit hook accepts a docs register and rejects a stale staged index")


def test_distribution(tmp, repo):
    version = run(repo, "uv", "run", "--locked", "docbokki", "--version")
    expected = tomllib.loads((repo / "pyproject.toml").read_text())["project"]["version"]
    assert version == f"docbokki {expected}"
    run(repo, "uv", "build", "--out-dir", tmp / "dist")
    (wheel,) = (tmp / "dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        assert "docbokki/records.py" in archive.namelist()
        assert "docbokki/ontology.yaml" in archive.namelist()
        (metadata,) = (name for name in archive.namelist() if name.endswith(".dist-info/METADATA"))
        requires_python = BytesParser().parsebytes(archive.read(metadata))["Requires-Python"]
        assert {clause.strip() for clause in requires_python.split(",")} == {">=3.13.5", "<3.14"}
        assert b"License-Expression: MIT" in archive.read(metadata).splitlines()
        assert b"License-File: LICENSE" in archive.read(metadata).splitlines()
        notice = (repo / "LICENSE").read_bytes()
        assert archive.read(metadata.removesuffix("METADATA") + "licenses/LICENSE") == notice
        assert not any(name.startswith((".agents/", "tests/", "records/")) for name in archive.namelist())
    tool = ["uvx", "--python", "3.13.18", "--from", wheel, "docbokki"]
    assert run(tmp, *tool, "--version") == version
    commands = run(tmp, *tool, "--help")
    for removed in ("migrate-bootstrap", "migrate-markdown"):
        assert removed not in commands
        run(tmp, *tool, removed, error="invalid choice")
    test_init(tmp, tool)
    test_init_conflicts(tmp, tool)
    test_init_recovery(tmp, tool)
    test_docs_commit_hook(tmp, tool)
    test_mixed_docs(tmp, tool)
    test_wheel_worktrees(tmp, tool)
    test_lf_checkout(tmp, tool)
    print("PASS root checkout and uvx-installed wheel use the same CLI version")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        ENV.update(UV_TOOL_DIR=str(tmp / "uv-tools"), UV_TOOL_BIN_DIR=str(tmp / "uv-bin"))
        repo = tmp / "clean"
        run(tmp, "git", "clone", "-q", "--no-local", PROJECT, repo)
        test_distribution(tmp, repo)
        test_commits(repo)
