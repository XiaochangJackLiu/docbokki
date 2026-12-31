"""Exercise cross-Feature prerequisites and reproducible, append-only Task evidence."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from architecture import commit, new
from hooks import run
from roadmap import cli, snapshot

ACTION = "Inspect output.\n\n## Check\n\nRun the test. Expect a header."


def create(repo, title, owner, *options):
    return cli(repo, "new", "task", "--title", title, "--feature", owner, "--text", ACTION, *options)


def observe(repo, uid, verdict="passed", manual=False, error=None, path="test.txt"):
    method = (
        ["--procedure", "Open the page and press Tab"]
        if manual
        else ["--command", "never-run-this-command"]
    )
    cli(
        repo,
        "evidence",
        uid,
        "verification",
        "--commit",
        "HEAD",
        "--path",
        path,
        *method,
        "--expected",
        "header",
        "--observed",
        "header" if verdict == "passed" else "empty",
        "--verdict",
        verdict,
        error=error,
    )


def exercise(tmp):
    repo = tmp / "tasks"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init")
    cli(repo, "init", "--execution")
    (repo / "test.txt").write_bytes(b"header\n")
    first, second = new(repo, "feature", "Export"), new(repo, "feature", "Documentation")
    commit(repo, "Fixture")
    owners = snapshot(repo)
    one = create(repo, "Heading", first)
    two = create(repo, "Tutorial", second, "--depends-on", one)
    three = create(repo, "Filter", first)
    assert (one, two, three) == ("TK-00001", "TK-00002", "TK-00003")
    path = repo / "docs/tasks/TK-00001-heading.md"
    commit(repo, "Standalone Tasks")
    # The working copy is repaired, but the index still contains a cycle.
    good = path.read_bytes()
    bad = good.replace(
        b"## Prerequisites", b'## Prerequisites\n\n- [Tutorial](TK-00002-tutorial.md "TK-00002")'
    )
    path.write_bytes(bad)
    run(repo, "git", "add", path)
    path.write_bytes(good)
    cli(repo, "check", "--staged", error="cycle")
    cli(repo, "check")
    run(repo, "git", "add", path)
    cli(repo, "link", one, two)
    cli(repo, "link", two, one)
    cli(repo, "check")
    for target, error in [
        (first, "registered task"),
        (one, "self"),
        ("TK-90001", "registered task"),
        (two, "cycle"),
    ]:
        cli(repo, "depend", one, target, error=error)
    cli(repo, "depend", two, one, error="duplicate")
    cli(repo, "depend", two, three)
    cli(repo, "depend", three, two, error="cycle")
    cli(repo, "depend", two, three, "--remove")
    cli(repo, "depend", two, three, "--remove", error="no dependency")
    cli(repo, "state", two, "in-progress", error="unmet prerequisites")
    cli(repo, "state", one, "in-progress")
    cli(repo, "edit", one, "--title", "Changed", error="content is closed")
    cli(repo, "state", one, "paused", error="--reason")
    cli(repo, "state", one, "paused", "--reason", "Investigate", error="--next")
    observe(repo, one, path="absent.txt", error="absent.txt")
    observe(repo, one)
    observe(repo, one, "failed")
    cli(repo, "state", one, "done", error="latest applicable")
    cli(repo, "state", one, "paused", "--reason", "Missing header", "--next", "Investigate")
    commit(repo, "Failure and handoff")
    clone = tmp / "clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    assert "Missing header" in cli(clone, "show", one)
    cli(repo, "state", one, "in-progress")
    observe(repo, one, manual=True)
    cli(repo, "state", one, "paused", "--reason", "Improve check", "--next", "Repeat")
    cli(repo, "edit", one, "--title", "Changed")
    cli(repo, "edit", one, "--title", "Heading")
    cli(repo, "state", one, "in-progress")
    cli(repo, "state", one, "done", error="latest applicable")
    observe(repo, one)
    cli(repo, "state", one, "done")
    data = json.loads(cli(repo, "show", one, "--json"))
    assert data["invalidated_attempts"] == 3 and len(data["evidence"]) == 4
    assert data["evidence"][2]["method"] == "manual"
    commit(repo, "Verified")
    cli(repo, "state", two, "in-progress")
    observe(repo, two, manual=True)
    cli(repo, "state", two, "done")
    cli(repo, "state", three, "canceled", "--reason", "Out of scope")
    four = create(repo, "Keyboard", second, "--depends-on", three)
    cli(repo, "state", four, "in-progress", error="unmet")
    assert all((repo / p).read_bytes() == v for p, v in owners.items() if "features" in p.parts)
    cli(repo, "check")
    correct = path.read_bytes()
    path.write_bytes(correct.replace(b"Inspect output", b"Other work"))
    run(repo, "git", "add", "docs")
    path.write_bytes(correct)
    cli(repo, "check", "--staged", error="immutable")
    cli(repo, "check")
    print(
        "PASS standalone Tasks, cross-Feature prerequisites, handoffs, evidence, stale checks and closed history"
    )


def collisions(tmp):
    left, right = tmp / "left", tmp / "right"
    run(tmp, "git", "init", "-qb", "main", left)
    cli(left, "init")
    cli(left, "init", "--execution")
    feature = new(left, "feature", "Owner")
    commit(left, "Shared feature")
    run(tmp, "git", "clone", "-q", "--no-local", left, right)
    for repo in [left, right]:
        assert create(repo, repo.name, feature) == "TK-00001"
        assert new(repo, "plan", repo.name, "--task", "TK-00001") == "P-00001"
        commit(repo, repo.name)
    run(right, "git", "fetch", "-q", left, "main:refs/heads/left")
    cli(right, "check-merge", "left", error="independent allocations")
    cli(right, "renumber-draft", "TK-00001", "--against", "left")
    commit(right, "Move Task and its Step")
    cli(right, "renumber-draft", "P-00001", "--against", "left")
    commit(right, "Move Plan")
    assert json.loads(cli(right, "plan", "P-00002", "--json"))["steps"] == ["TK-00002"]
    cli(right, "check-merge", "left")
    print("PASS independent Task and Plan collisions, Step repair and merge compatibility")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        exercise(Path(tmp))
        collisions(Path(tmp))
