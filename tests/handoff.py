"""Reproduce the two-Plan handoff in clean clones with an installed CLI."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from hooks import run


def handoff(tmp, cli):
    repo = tmp / "project"
    run(tmp, "git", "init", "-qb", "main", repo)

    def cmd(*args, error=None, here=repo):
        return run(here, cli, *args, error=error)

    def view(*args, here=repo):
        return json.loads(cmd(*args, "--json", here=here))

    def commit(message):
        run(repo, "git", "add", ".")
        run(repo, "git", "commit", "-qm", message)
        return run(repo, "git", "rev-parse", "HEAD")

    def create(kind, title, *options):
        intro = (
            "Check the output.\n\n## Check\n\nExpect a heading."
            if kind == "task"
            else "Publish accessible exports."
        )
        return cmd("new", kind, "--title", title, "--text", intro, *options)

    def observe(result):
        cmd(
            "evidence",
            heading,
            "verification",
            "--commit",
            "HEAD",
            "--path",
            "test.txt",
            "--command",
            "cat test.txt",
            "--expected",
            "name,total",
            "--observed",
            "data" if result == "failed" else "name,total",
            "--verdict",
            result,
        )

    cmd("init")
    cmd("next", error="init --execution")
    cmd("init", "--execution")
    cmd("new", "guide", "--title", "Guide", "--text", "No", error="init --guides")
    export, docs = create("feature", "Export"), create("feature", "Docs")
    artifact = repo / "test.txt"
    artifact.write_bytes(b"data\n")
    commit("Features")
    heading = create("task", "Check headings", "--feature", export)
    tutorial = create("task", "Tutorial", "--feature", docs, "--depends-on", heading)
    rows = create("task", "Filter", "--feature", export)
    keys = create("task", "Keyboard", "--feature", docs)
    cmd("state", heading, "in-progress")
    observe("failed")
    cmd("state", heading, "paused", "--reason", "Missing header", "--next", "Fix the header")
    first = create("plan", "Export", "--task", tutorial, "--task", rows)
    cmd("link", first, keys)
    cmd("link", first, keys, error="duplicate")
    second = create("plan", "Access", "--task", keys, "--task", rows)
    assert (first, second) == ("P-00001", "P-00002")
    assert view("plan", first)["next_task_id"] is None
    assert view("next", "--plan", second)["reason"] == "Draft preview"
    cmd("state", first, "active", error="review")
    candidate = commit("Order the work")
    for plan in [first, second]:
        cmd("state", plan, "active", "--reviewed", candidate)
    cmd("link", first, heading, error="open source")
    approved = commit("Review Plans")
    plan_path = repo / "docs/plans/P-00001-export.md"
    original = plan_path.read_bytes()
    clone = tmp / "clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    for args, expected in [
        (("next",), rows),
        (("next", "--plan", first), rows),
        (("next", "--feature", docs), keys),
        (("plan", first), rows),
        (("plan", second), keys),
    ]:
        output = view(*args)
        assert output["next_task_id"] == expected and not output["dirty"] and output["revision"] == approved
        assert view(*args, here=clone) == output
        assert cmd(*args) == cmd(*args, here=clone) and f"Next: {expected}" in cmd(*args)
    assert not run(repo, "git", "status", "--porcelain")
    assert view("plan", first)["steps"] == [tutorial, rows, keys]
    assert view("plan", first)["blocked"][0]["blocked_by"] == [heading]
    assert view("next")["paused"] == [heading]
    assert view("task", rows)["plan_ids"] == [first, second]
    assert view("task", heading)["dependent_ids"] == [tutorial]
    for target, relation, sources in [
        (heading, "depends_on", [tutorial]),
        (rows, "orders", [first, second]),
        (export, "contributes_to", [heading, rows]),
    ]:
        hits = view("backlinks", target)["results"]
        assert [(hit["id"], hit["relation"]) for hit in hits] == [(uid, relation) for uid in sources]
        for hit in hits:
            assert target in (repo / hit["path"]).read_text().splitlines()[hit["line"] - 1]
    assert "Fix the header" in cmd("task", heading) and "failed" in cmd("plan", first)
    cmd("state", heading, "canceled", "--reason", "Unavailable", here=clone)
    assert "Unavailable" in view("next", "--plan", first, here=clone)["blocked"][0]["reason"]
    cmd("state", heading, "in-progress")
    artifact.write_bytes(b"name,total\n")
    commit("Correct the heading")
    observe("passed")
    cmd("state", heading, "done")
    assert plan_path.read_bytes() == original
    assert view("next")["dirty"]
    assert view("plan", first)["next_task_id"] == tutorial
    assert view("plan", second)["next_task_id"] == keys
    assert view("show", export)["state"] == "planned"
    commit("Verify heading")
    cmd("state", first, "draft")
    cmd("edit", first, "--title", "A", error="commit the reopened")
    commit("Reopen")
    # Restore the old receipt with its matching index to isolate review lineage.
    files = ["--", "docs/index.md", plan_path.relative_to(repo).as_posix()]
    run(repo, "git", "restore", "--source=HEAD^", "--staged", "--worktree", *files)
    cmd("check", error="reopened Plan")
    run(repo, "git", "restore", "--source=HEAD", "--worktree", *files)
    cmd("check", "--staged", error="reopened Plan")
    run(repo, "git", "restore", "--staged", *files)
    cmd("state", first, "active", "--reviewed", candidate, error="reopened Plan")
    draft = view("show", first)["text"]
    prefix, steps = draft.split("## Steps\n\n")
    reordered = "\n".join(
        f"{i}. {line.split('. ', 1)[1]}" for i, line in enumerate(reversed(steps.splitlines()), 1)
    )
    cmd("edit", first, "--text", prefix + "## Steps\n\n" + reordered)
    cmd("state", first, "active", "--reviewed", "HEAD", error="reviewed bytes")
    revised = commit("Reverse order")
    cmd("state", first, "active", "--reviewed", revised)
    assert view("plan", first)["next_task_id"] == keys
    assert view("task", tutorial)["prerequisites"] == [heading]
    commit("Review new order")
    cmd("state", first, "retired")
    assert view("plan", first)["next_task_id"] is None
    assert view("next", "--plan", second)["next_task_id"] == keys
    cmd("check")
    print("PASS two Plans, independent reviews, cross-Feature blockers, clean clones and next actions")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        handoff(Path(tmp), "docbokki")
