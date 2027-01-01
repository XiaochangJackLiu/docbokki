"""Search and navigate a real register without writing to the checkout."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from hooks import run

from docbokki.discovery import Snapshot


def discovery(tmp, cli):
    repo = tmp / "source"
    repo.mkdir()

    def cmd(*args, error=None):
        return run(repo, cli, *args, error=error)

    def view(*args):
        return json.loads(cmd(*args, "--json"))

    run(repo, "git", "init", "-qb", "main")
    cmd("init")
    feature = cmd("new", "feature", "--title", "Publish wheel", "--text", "Check TestPyPI")
    docs = repo / "docs"
    doc = next(docs.glob("features/*/F-*.md"))
    page = docs / "publish.md"
    page.write_text("---\nprivate: frontonly\n---\n# TestPyPI\n\nCafe\u0301\n", encoding="utf-8")
    (docs / "a.md").write_text("# Example\n\n~~~sh\nTestPyPI\n~~~\n")
    link = f'[Wheel]({doc.relative_to(docs).as_posix()} "F-00001")'
    page.write_bytes(
        page.read_bytes() + ("See also\n" + link + " and " + link + "\n\n[Example](a.md#note)\n").encode()
    )
    (docs / "links.md").write_text(
        f"~~~md\n{link}\n~~~\n\n"
        + "`"
        + link
        + "`\n\n!"
        + link
        + "\n\n"
        + link.replace('F-00001"', 'F-99999"')
        + "\n\n"
        "[escape](%2e%2e/docs/publish.md)\n[web](https://example.com/publish.md)\n"
    )
    (docs / ".hidden.md").write_text("TestPyPI\n")
    (docs / "bad.md").write_bytes(b"\xff")
    (docs / "gone.md").write_text("TestPyPI")
    if os.name != "nt":
        (docs / "external.md").symlink_to(page)
        (docs / "nested").mkdir()
        (docs / "nested/note.md").write_text("Original")
    run(repo, "git", "add", "docs")
    run(repo, "git", "commit", "-qm", "Initial register")
    (docs / "personal.md").write_text("TestPyPI")
    index = repo / ".git/index"
    before = index.read_bytes()
    result = view("search", "testpypi")
    assert not result["dirty"] and result["revision"] == run(repo, "git", "rev-parse", "HEAD")
    assert [i["path"] for i in result["results"]] == [
        "docs/publish.md",
        "docs/a.md",
        doc.relative_to(repo).as_posix(),
        "docs/gone.md",
    ]
    assert result["results"][0]["line"] == 4 and result["results"][1]["line"] == 4
    assert result["warnings"] == [dict(code="invalid_utf8", path="docs/bad.md")]
    assert view("search", feature.lower())["results"][0]["match"] == "id"
    assert view("search", "CAFÉ")["results"][0]["line"] == 6
    assert not view("search", "frontonly")["results"]
    assert "No results." in cmd("search", ".*")
    cmd("search", " ", error="nonblank")
    clone = tmp / "clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    assert json.loads(run(clone, cli, "search", "testpypi", "--json")) == result
    assert run(clone, cli, "search", "testpypi") == cmd("search", "testpypi")
    inbound = view("backlinks", feature)
    assert inbound == view("backlinks", doc.relative_to(repo).as_posix())
    assert inbound == json.loads(run(clone, cli, "backlinks", feature, "--json"))
    assert len(inbound["results"]) == 1, inbound
    row = inbound["results"][0]
    assert (row["relation"], row["line"], row["occurrences"]) == ("citation", 8, 2), row
    assert inbound["warnings"][-1]["code"] == "mismatched_id"
    assert not view("backlinks", "docs/publish.md")["results"]
    assert view("backlinks", "docs/a.md")["results"][0]["path"] == "docs/publish.md"
    cmd("backlinks", "../docs/a.md", error="unknown backlink")
    assert index.read_bytes() == before
    snapshot = Snapshot(repo, Path("docs"))
    (docs / "gone.md").unlink()
    try:
        snapshot.finish()
    except ValueError as exc:
        assert "retry" in str(exc)
    else:
        raise AssertionError("mixed snapshots")
    if os.name != "nt":
        outside = tmp / "outside"
        (docs / "nested").rename(outside)
        (outside / "note.md").write_text("Hidden outside")
        (docs / "nested").symlink_to(outside, target_is_directory=True)
        assert not view("search", "Hidden outside")["results"]
    page.write_bytes(b"# Amended\n\nchanged\x1b[31m\n")
    changed = view("search", "changed")
    assert changed["dirty"] and changed["results"][0]["line"] == 3
    assert changed["warnings"][-1] == dict(code="unreadable", path="docs/gone.md")
    assert "\x1b" not in cmd("search", "changed")
    previous = doc.read_bytes()
    doc.write_bytes(b"broken")
    assert not cmd("search", "changed", "--json", error="front matter")
    run(repo, "git", "add", doc)
    doc.write_bytes(previous)
    cmd("check", "--staged", error="front matter")
    assert view("search", feature)["results"][0]["id"] == feature
    run(repo, "git", "add", doc)
    cmd("init", "--planning")
    intro = f'For [releases](../{doc.relative_to(docs).as_posix()} "{feature}").'
    milestone = cmd("new", "milestone", "--title", "One", "--text", intro, "--feature", feature)
    hits = view("backlinks", feature)["results"]
    assert [r["relation"] for r in hits if r["id"] == milestone] == ["references", "includes"]
    print("PASS citations, direct typed relationships, paths, examples and duplicate links")
    print("PASS literal Unicode search, clean clones, scope, warnings, source lines and read-only index")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        discovery(
            Path(directory),
            Path(sys.executable).parent / ("docbokki.exe" if os.name == "nt" else "docbokki"),
        )
