"""Exercise the actual package loader with isolated, edited resources."""

import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from guides import CREATE
from hooks import PROJECT, run

from docbokki.ontology import DRAFT, PREFIX, REVIEW_FROM, REVIEWED_STATES, REVISIONED, STATES, kinds


def compatibility():
    # Pinned from 0.4.0, independent of loader output and YAML mapping order.
    reviewable = "draft:active active:draft,retired retired:"
    fixtures = {
        "feature": (
            "F",
            "planned",
            "delivered",
            "accepted",
            "planned:active active:delivered delivered:accepted accepted:",
        ),
        "term": ("T", "draft", "draft", "active retired", "draft:active active:retired retired:"),
        "design": ("DS", "draft", "draft", "active retired", reviewable),
        "architecture": ("A", "draft", "draft", "active retired", reviewable),
        "roadmap": ("R", "draft", "draft", "active retired", reviewable),
        "decision": (
            "D",
            "proposed",
            "proposed",
            "accepted superseded",
            "proposed:accepted,rejected accepted:superseded rejected: superseded:",
        ),
        "milestone": ("M", "planned", "active", "completed", "planned:active active:completed completed:"),
    }
    assert kinds(3) == fixtures.keys() and kinds(2) == kinds(3) - {"milestone", "roadmap"}
    assert kinds(4) == kinds(3) | {"plan", "task"}
    assert kinds(5) == kinds(4) | {"guide"}
    assert REVISIONED == {"architecture", "design", "roadmap", "plan", "guide"}
    for kind, (prefix, initial, source, reviewed, edges) in fixtures.items():
        assert (PREFIX[kind], DRAFT[kind], REVIEW_FROM[kind]) == (prefix, initial, source)
        assert set(reviewed.split()) == REVIEWED_STATES[kind]
        assert STATES[kind] == {
            s: tuple(filter(None, t.split(","))) for s, t in (part.split(":") for part in edges.split())
        }


def isolated(tmp):
    package = tmp / "pkg" / "docbokki"
    shutil.copytree(PROJECT / "src/docbokki", package, ignore=shutil.ignore_patterns("__pycache__"))
    resource = package / "ontology.yaml"
    assert resource.read_bytes() == (PROJECT / "docs/ontology/docbokki.yaml").read_bytes()
    original = resource.read_text()
    repo = tmp / "repo"
    run(tmp, "git", "init", "-qb", "main", repo)
    cmd = [
        sys.executable,
        "-I",
        "-c",
        f"import sys; sys.path.insert(0,{str(package.parent)!r}); from docbokki.records import entry_point; entry_point()",
    ]
    (repo / "ontology.yaml").write_text("malformed: [")
    run(repo, *cmd, "init")
    resource.unlink()
    run(repo, *cmd, "check", error="ontology.yaml")
    for old, new in [
        ("ontology_version: 1", "ontology_version: 10"),
        ("ontology_version: 1", "ontology_version: 1\nontology_version: 1"),
        ("prefix: TK", "prefix: T"),
        ("inverse: in_scope_of", "inverse: references"),
        ("binding: steps", "binding: unknown"),
        ("review_from: delivered", "review_from: planned"),
        ("satisfied_by: done", "satisfied_by: missing"),
        ("4: [plan, task]", "4: [plan, task, guide]"),
    ]:
        assert old in original
        resource.write_text(original.replace(old, new))
        run(repo, *cmd, "new", "feature", "--title", "Bad", "--text", "No", error="ontology.yaml")
        assert not (repo / ".git/docbokki-counters.json").exists()
    resource.write_text(original)
    owner = run(repo, *cmd, "new", "feature", "--title", "One", "--text", "Example")
    second = run(repo, *cmd, "new", "feature", "--title", "Two", "--text", "Example")
    run(
        repo,
        *cmd,
        "new",
        "design",
        "--title",
        "Shared",
        "--text",
        "Example",
        "--feature",
        owner,
        "--feature",
        second,
    )
    run(repo, "git", "add", "docs")
    resource.write_text(
        original.replace(
            'targets: "1..*"\n    sources: "0..*"\n    inverse: designed_by',
            'targets: "1"\n    sources: "0..*"\n    inverse: designed_by',
        )
    )
    for args in [[], ["--staged"]]:
        run(repo, *cmd, "check", *args, error="design_feature_links")
    resource.write_text(original)
    run(repo, *cmd, "check", "--staged")
    run(repo, *cmd, "init", "--execution")
    task = run(
        repo,
        *cmd,
        "new",
        "task",
        "--feature",
        owner,
        "--title",
        "Task",
        "--text",
        "Action.\n\n## Check\n\nExpected.",
    )
    another = run(
        repo,
        *cmd,
        "new",
        "task",
        "--feature",
        owner,
        "--title",
        "Other",
        "--text",
        "Action.\n\n## Check\n\nExpected.",
    )
    run(
        repo,
        *cmd,
        "new",
        "plan",
        "--title",
        "Plan",
        "--text",
        "Rationale.",
        "--task",
        task,
        "--task",
        another,
    )
    run(repo, "git", "add", "docs")
    resource.write_text(original.replace("open: [in-progress, canceled]", "open: [in-progress]"))
    run(repo, *cmd, "state", task, "canceled", "--reason", "Test", error="invalid transition")
    resource.write_text(
        original.replace(
            'targets: "0..*"\n    sources: "0..*"\n    inverse: step_in',
            'targets: "0..1"\n    sources: "0..*"\n    inverse: step_in',
        )
    )
    for args in [[], ["--staged"]]:
        run(repo, *cmd, "check", *args, error="steps expects 0..1")
    resource.write_text(original)
    run(repo, *cmd, "check", "--staged")
    run(repo, *cmd, "state", task, "canceled", "--reason", "Test")
    run(repo, "git", "add", "docs")
    run(repo, "git", "commit", "-qm", "Before Guides")
    run(repo, *cmd, "init", "--guides")
    limited = original.replace(
        'targets: "0..*"\n    sources: "0..*"\n    inverse: documented_by',
        'targets: "0..1"\n    sources: "0..*"\n    inverse: documented_by',
    )
    assert limited != original
    resource.write_text(limited)
    create = [*cmd, *CREATE, "--feature", owner, "--feature", second]
    run(repo, *create, error="documented_features expects 0..1")
    resource.write_text(original)
    run(repo, *create)
    run(repo, "git", "add", "docs")
    resource.write_text(limited)
    for opts in ([], ["--staged"]):
        run(repo, *cmd, "check", *opts, error="documented_features expects 0..1")


if __name__ == "__main__":
    compatibility()
    with TemporaryDirectory() as folder:
        isolated(Path(folder))
    print("PASS 0.4 compatibility, package isolation, malformed declarations and live relationship bounds")
