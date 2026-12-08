"""Exercise the installed registrar in disposable clones and linked Git worktrees."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from hooks import run


def new(repo, kind, title, *options):
    return run(repo, "docbokki", "new", kind, "--title", title, "--text", "Fixture prose.", *options)


def commit(repo, message):
    run(repo, "git", "add", ".")
    run(repo, "git", "commit", "-qm", message)
    return run(repo, "git", "rev-parse", "HEAD")


def example(tmp):
    repo = tmp / "main"
    run(tmp, "git", "init", "-qb", "main", repo)
    run(repo, "docbokki", "init")
    f = new(repo, "feature", "Owner")
    g = new(repo, "feature", "Reader")
    a = new(repo, "architecture", "Runtime")
    ds = new(repo, "design", "Protocol", "--feature", f)
    d = new(repo, "decision", "Choice")
    assert (a, ds, d) == ("A-00001", "DS-00001", "D-00001")
    for src, target in [(ds, d), (ds, a), (f, ds), (g, ds)]:
        run(repo, "docbokki", "link", src, target)
    path = Path("docs/design") / f"{ds}-protocol.md"
    arch = Path("docs/architecture") / f"{a}-runtime.md"
    index = (repo / "docs/index.md").read_text()
    assert (repo / path).is_file() and (repo / arch).is_file()
    assert f'({path.relative_to("docs").as_posix()} "{ds}")' in index and "## Architecture" in index
    assert "## Designs" in index and "## Decisions" in index
    assert {f, g} <= set(json.loads(run(repo, "docbokki", "show", ds, "--json"))["links"])
    run(repo, "docbokki", "edit", a, "--text", "See DS-00001.", error="link the document")
    run(repo, "docbokki", "edit", a, "--text", '[design](missing.md "DS-00001")', error="wrong path")
    # The association is readable in both Markdown bodies and checked in the Git index.
    feature_path = repo / "docs/features" / g / f"{g}-reader.md"
    original = feature_path.read_bytes()
    run(repo, "git", "add", "docs")
    feature_path.write_bytes(original.split(b"\n\n- [Protocol]")[0] + b"\n")
    run(repo, "docbokki", "check", error="missing reciprocal link")
    run(repo, "git", "add", feature_path)
    feature_path.write_bytes(original)
    run(repo, "docbokki", "check", "--staged", error="missing reciprocal link")
    run(repo, "git", "add", feature_path)
    bad = repo / "docs/architecture/A-00000-unallocated.md"
    run(repo, "git", "add", "docs")
    bad.write_text("Unregistered placeholder")
    run(repo, "docbokki", "check", error="invalid or duplicate record")
    run(repo, "git", "add", bad)
    run(repo, "docbokki", "check", "--staged", error="invalid or duplicate staged record")
    run(repo, "git", "rm", "-qf", bad)
    head = commit(repo, "Candidate documents")
    run(repo, "docbokki", "state", a, "active", "--reviewed", head)
    run(repo, "docbokki", "state", a, "draft", error="commit the active receipt")
    receipt = commit(repo, "Review architecture")
    run(repo, "docbokki", "state", a, "draft")
    run(repo, "docbokki", "edit", a, "--text", "Changed", error="commit the reopened revision")
    commit(repo, "Open another revision")
    run(repo, "docbokki", "edit", a, "--text", "New boundaries.")
    run(repo, "docbokki", "state", a, "active", "--reviewed", head, error="differs from reviewed bytes")
    new_head = commit(repo, "Revised architecture")
    run(repo, "docbokki", "state", a, "active", "--reviewed", new_head)
    commit(repo, "Review second revision")
    assert head in run(repo, "git", "show", f"{receipt}:{arch.as_posix()}")
    assert new_head in run(repo, "docbokki", "show", a)
    second_review = run(repo, "git", "rev-parse", "HEAD")
    run(repo, "docbokki", "check-merge", receipt)
    run(repo, "git", "checkout", "-qb", "integration", receipt)
    run(repo, "git", "merge", "--no-commit", "--no-ff", second_review)
    run(repo, "docbokki", "check", "--staged")
    run(repo, "git", "commit", "-qm", "Integrate the independently reviewed revision")
    run(repo, "docbokki", "check")
    run(repo, "git", "checkout", "-q", "main")
    other = Path("docs/features") / g / path.name
    run(repo, "git", "mv", path, other)
    run(repo, "docbokki", "check", error="invalid or duplicate record")
    run(repo, "docbokki", "check", "--staged", error="invalid or duplicate staged record")
    run(repo, "git", "mv", other, path)
    run(repo, "docbokki", "check")
    return repo, f


def allocations(tmp, repo, feature):
    topic = tmp / "worktree"
    run(repo, "git", "worktree", "add", "-qb", "topic", topic)

    def allocate(i):
        folder = [repo, topic][i % 2]
        kind = ["architecture", "design"][i // 2 % 2]
        options = ("--feature", feature) if kind == "design" else ()
        return new(folder, kind, f"Concurrent {i}", *options)

    with ThreadPoolExecutor(max_workers=4) as workers:
        assigned = sorted(workers.map(allocate, range(8)))
    assert assigned == [f"{prefix}-{n:05}" for prefix in ("A", "DS") for n in range(2, 6)]
    for folder in [repo, topic]:
        run(folder, "docbokki", "check")
    for label in ("left", "right"):
        clone = tmp / label
        run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
        assert new(clone, "architecture", label) == "A-00002"
        assert new(clone, "design", label, "--feature", feature) == "DS-00002"
        run(clone, "docbokki", "link", "A-00002", "DS-00002")
        commit(clone, label)
    right = tmp / "right"
    run(right, "git", "fetch", "-q", tmp / "left", "main:refs/heads/left")
    run(right, "docbokki", "check-merge", "left", error="independent allocations: A-00002")
    run(right, "docbokki", "renumber-draft", "DS-00002", "--against", "left")
    commit(right, "Repair design allocation")
    run(right, "docbokki", "renumber-draft", "A-00002", "--against", "left")
    commit(right, "Repair architecture allocation")
    run(right, "docbokki", "check-merge", "left")
    assert "DS-00003" in run(right, "docbokki", "show", "A-00003")
    print(
        "PASS Architecture and shared Design links, independent allocation, clone repair, rejected nested files and version review"
    )


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        repo, owner = example(tmp)
        allocations(tmp, repo, owner)
