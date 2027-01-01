"""Read a reviewed Feature, conflicting procedures and historical evidence in clean clones."""

import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from architecture import commit, new
from guides import BODY, CREATE
from hooks import run
from milestone import accept
from roadmap import cli, snapshot

COMMAND = "echo unexpected > marker.txt"


def read(repo, uid):
    index = repo / ".git/index"
    before = snapshot(repo), index.read_bytes()
    pair = tuple(
        subprocess.check_output(["docbokki", "context", uid, *args], cwd=repo) for args in ([], ["--json"])
    )
    assert before == (snapshot(repo), index.read_bytes())
    assert not (repo / "marker.txt").exists()
    assert all(b"\r" not in data and data.endswith(b"\n") for data in pair)
    return pair


def example(tmp):
    repo = tmp / "project"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli(repo, "init")
    feature = new(repo, "feature", "Resume")
    artifact = repo / "artifact.txt"
    artifact.write_bytes(b"verified\n")
    proof = commit(repo, "Delivery")
    assert len(json.loads(cli(repo, "context", feature, "--json"))["results"]) == 1
    design = new(repo, "design", "Protocol", "--feature", feature)
    decision = new(repo, "decision", "Restart")
    cli(repo, "link", design, decision)
    cli(repo, "link", feature, design)
    accept(repo, feature, COMMAND)
    cli(repo, "init", "--guides")
    scope = new(repo, "milestone", "Release", "--feature", feature)
    active, draft, retired = [
        cli(repo, *CREATE[:-1], BODY.replace(BODY.splitlines()[0], text), "--feature", feature)
        for text in ("Resume explicitly.", "Restart automatically.", "Legacy steps.")
    ]
    reviewed = commit(repo, "Draft instructions")
    for guide in (active, retired):
        cli(repo, "state", guide, "active", "--reviewed", reviewed)
    commit(repo, "Review instructions")
    cli(repo, "state", retired, "retired")
    docs = repo / "docs"
    path = next((docs / "features").glob("*/*.md"))
    link = f"[Resume]({path.relative_to(docs).as_posix()})"
    page = docs / "ordinary.md"
    page.write_text(f'# Instructions\n\n{link}\n\n{link[:-1]} "F-99999")\n')
    commit(repo, "Publish guidance")
    clone = tmp / "clone"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    (docs / "private.md").write_text(link)
    human, machine = read(repo, feature)
    assert (human, machine) == read(clone, feature)
    data = json.loads(machine)
    assert not data["dirty"] and not data["omitted"]
    assert data["warnings"] == [dict(code="mismatched_id", path="docs/ordinary.md", line=5)]
    root, current, spec, choice, goal, delivery, test, proposal, old, citation = data["results"]
    assert root["state"] == "accepted" and root["approval"]["blob"]
    assert (current["category"], current["id"], current["excerpt"]) == (
        "current_guide",
        active,
        "Resume explicitly.",
    )
    assert spec["id"] == design and spec["state"] == "draft"
    assert choice["id"] == decision
    assert [(s["source"], s["direction"], s["target"]) for s in choice["via"]] == [
        (design, "incoming", feature),
        (design, "outgoing", decision),
    ]
    assert goal["id"] == scope
    assert delivery["commit"] == test["commit"] == proof
    assert test["command"] == COMMAND and COMMAND.encode() in human
    assert run(repo, "git", "show", f"{proof}:{test['file']}") == "verified"
    assert proposal["excerpt"] == "Restart automatically."
    assert [(r["category"], r["id"], r["state"]) for r in (proposal, old)] == [
        ("other_guide", draft, "draft"),
        ("other_guide", retired, "retired"),
    ]
    assert citation["category"] == "citation" and citation["line"] == 3
    for row in data["results"]:
        for source in [row, *row["via"]]:
            assert f"{source['path']}:{source['line']}".encode() in human
            assert (repo / source["path"]).read_text().splitlines()[source["line"] - 1]
    artifact.write_bytes(b"changed\n")
    assert read(repo, feature) == (human, machine)
    artifact.unlink()
    assert read(repo, feature) == (human, machine)
    page.write_text(link)
    assert json.loads(read(repo, feature)[1])["dirty"]
    if os.name != "nt":
        outside = tmp / "outside.md"
        outside.write_text(link)
        page.unlink()
        page.symlink_to(outside)
        assert all(r["category"] != "citation" for r in json.loads(read(repo, feature)[1])["results"])
    for bad in ("F-99999", design):
        assert not cli(repo, "context", bad, "--json", error="expected an existing Feature")
    path.write_bytes(b"broken")
    assert not cli(repo, "context", feature, error="front matter")
    print("PASS Feature context, citations, conflicting Guides and original evidence in two clones")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        example(Path(directory))
