"""Verify overlapping scope, derived readiness and review receipts in independent clones."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from architecture import commit, new
from hooks import run
from roadmap import cli, snapshot, view

REPORTING = '[Reporting](../milestones/M-00001-reporting.md "M-00001")'
ACCOUNTING = '[Accounting](../milestones/M-00002-accounting.md "M-00002")'


def goal(repo, uid):
    return json.loads(cli(repo, "milestone", uid, "--json"))


def accept(repo, uid, command="git show HEAD:artifact.txt"):
    cli(repo, "state", uid, "active")
    proof = ["--commit", "HEAD", "--path", "artifact.txt"]
    cli(repo, "evidence", uid, "delivery", *proof, "--note", "Fixture artifact.")
    cli(
        repo,
        "evidence",
        uid,
        "acceptance",
        *proof,
        "--command",
        command,
        "--note",
        "Matched the expected contents.",
    )
    cli(repo, "state", uid, "delivered")
    commit(repo, "Review delivery")
    cli(repo, "state", uid, "accepted", "--reviewed", "HEAD")
    commit(repo, "Accept feature")


def plan(now, upcoming):
    return f"Export reports.\n\n## Now\n\n- {now}. Start here.\n\n## Next\n\n- {upcoming}\n\n## Later"


def example(tmp):
    repo = tmp / "project"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init")
    cli(repo, "new", "milestone", "--title", "Release", "--text", "Goal", error="init --planning")
    (repo / "artifact.txt").write_bytes(b"verified\n")
    shared, filters, ledger = [new(repo, "feature", t) for t in ("Export", "Filters", "Ledger")]
    commit(repo, "Features and artifact")
    accept(repo, filters)
    original = snapshot(repo)
    cli(repo, "init", "--planning")
    one = new(repo, "milestone", "Reporting", "--feature", shared, "--feature", filters)
    two = new(repo, "milestone", "Accounting", "--feature", shared)
    empty = new(repo, "milestone", "Later")
    assert (one, two, empty) == ("M-00001", "M-00002", "M-00003")
    assert all((repo / p).read_bytes() == data for p, data in original.items() if "features" in p.parts)
    assert b"milestones/M-*-*.md text eol=lf" in (repo / "docs/.gitattributes").read_bytes()
    for uid in (one, two, empty):
        cli(repo, "state", uid, "active")
    cli(repo, "link", two, ledger)
    first, second = [new(repo, "roadmap", title) for title in ("Product", "Integrations")]
    cli(repo, "edit", first, "--text", plan(REPORTING, ACCOUNTING))
    cli(repo, "edit", second, "--text", plan("Connect", ACCOUNTING))
    before = commit(repo, "Share the scope across plans")
    inbound = json.loads(cli(repo, "backlinks", two, "--json"))["results"]
    assert [(hit["id"], hit["relation"]) for hit in inbound] == [
        (first, "schedules"),
        (second, "schedules"),
    ]
    for hit in inbound:
        assert ACCOUNTING in (repo / hit["path"]).read_text().splitlines()[hit["line"] - 1]
    assert goal(repo, one)["outstanding_ids"] == [shared]
    assert goal(repo, one)["accepted"] == 1 and goal(repo, two)["accepted"] == 0
    assert not goal(repo, empty)["ready_for_review"]
    assert [p["id"] for p in goal(repo, two)["roadmaps"]] == [first, second]
    result = view(repo, first)
    assert result["progress"] == dict(accepted=1, total=3, outstanding_ids=[shared, ledger])
    outcome = result["sections"][0]["outcomes"][0]
    assert outcome["text"] == "Reporting. Start here." and outcome["milestone_id"] == one
    assert outcome["milestone"]["features"][0]["path"] == "docs/features/F-00001/F-00001-export.md"
    assert "1 of 3 distinct Features accepted" in cli(repo, "roadmap", first)
    unchanged = snapshot(repo)
    cli(repo, "state", empty, "completed", "--reviewed", before, error="empty Milestone")
    cli(repo, "state", one, "completed", "--reviewed", before, error="still needs acceptance")
    cli(repo, "link", one, shared, error="duplicate Feature")
    cli(repo, "link", one, two, error="requires a Feature")
    cli(repo, "edit", one, "--text", "Goal\n\n## Scope\n\n- " + ACCOUNTING, error="bound Feature")
    cli(repo, "edit", one, "--text", 'Goal\n\n## Scope\n\n- [Missing](none "F-99999")', error="unknown")
    for text, error in [
        (plan(REPORTING, REPORTING), "duplicate Milestone"),
        (plan("See " + ACCOUNTING, REPORTING), "start"),
        (plan(REPORTING + " and " + ACCOUNTING, "Later"), "start"),
        (plan(REPORTING.replace("reporting.md", "wrong.md"), ACCOUNTING), "wrong path"),
    ]:
        cli(repo, "edit", first, "--text", text, error=error)
    assert snapshot(repo) == unchanged
    cli(repo, "edit", second, "--text", plan(ACCOUNTING, "Connect"))
    assert view(repo, first)["sections"] == result["sections"]
    assert goal(repo, two)["outstanding_ids"] == [shared, ledger]
    commit(repo, "Change one priority")
    accept(repo, shared)
    ready = goal(repo, one)
    assert ready["ready_for_review"] and ready["state"] == "active"
    assert goal(repo, two)["accepted"] == 1
    assert "ready for review" in cli(repo, "milestone", one)
    cli(repo, "state", one, "completed", error="--reviewed")
    cli(repo, "state", one, "completed", "--reviewed", before, error="review the accepted version")
    cli(repo, "link", one, ledger)
    cli(repo, "state", one, "completed", "--reviewed", "HEAD", error="differs from reviewed")
    run(repo, "git", "restore", "docs/milestones/M-00001-reporting.md")
    cli(repo, "state", one, "completed", "--reviewed", "HEAD")
    run(repo, "git", "add", "docs")
    cli(repo, "check", "--staged")
    commit(repo, "Confirm the reviewed goal")
    assert goal(repo, one)["approval"]["commit"] == ready["revision"]
    assert goal(repo, one)["state"] == "completed" and not goal(repo, one)["ready_for_review"]
    cli(repo, "edit", one, "--title", "Revised", error="closed")
    path = repo / "docs/milestones/M-00002-accounting.md"
    data = path.read_bytes()
    path.write_bytes(data + b'\n- [Export](../features/F-00001/F-00001-export.md "F-00001")\n')
    run(repo, "git", "add", path)
    path.write_bytes(data)
    cli(repo, "check")
    cli(repo, "check", "--staged", error="duplicate Feature")
    run(repo, "git", "add", path)
    clone = tmp / "clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    assert goal(clone, one) == goal(repo, one)
    assert view(clone, first) == view(repo, first)
    return repo, clone


def repair(repo, clone):
    for location in (repo, clone):
        assert new(location, "milestone", location.name) == "M-00004"
        commit(location, location.name)
    run(clone, "git", "fetch", "-q", repo, "main:refs/heads/other")
    cli(clone, "check-merge", "other", error="independent allocations: M-00004")
    cli(clone, "renumber-draft", "M-00004", "--against", "other")
    commit(clone, "Repair an independent Milestone allocation")
    cli(clone, "check-merge", "other")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        repair(*example(Path(directory)))
    print("PASS shared Milestones, explicit completion, staged scope, clean clone and collision repair")
