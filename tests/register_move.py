"""Exercise the one-time self-hosted move and its failure boundaries against real history."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from hooks import PROJECT, run

from docbokki.documents import DOCS, decode
from docbokki.project import REDIRECT, scaffold_contents

PLAN = "50104c0ff657342d48cbfc836140619ffdd2954b6585c2cbd677b92cc996c581"


def move(repo):
    records = {}
    for src in sorted((repo / "records").rglob("*.md")):
        record = decode(src.read_bytes())
        records[record["uid"]] = record
        dest = repo / "docs" / src.relative_to(repo / "records")
        dest.parent.mkdir(parents=True, exist_ok=True)
        run(repo, "git", "mv", src, dest)
    # Git leaves empty Feature directories in some worktree layouts.
    for folder in sorted((repo / "records").rglob("*"), reverse=True):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    (repo / "records/README.md").write_bytes(REDIRECT)
    for path, data in scaffold_contents(DOCS, records).items():
        (repo / path).write_bytes(data)
    return records


def test(tmp):
    repo = tmp / "candidate"
    run(tmp, "git", "clone", "-q", "--no-local", PROJECT, repo)
    run(repo, "git", "checkout", "-q", "--detach", PLAN)
    other = repo / "docs/ordinary.md"
    other.parent.mkdir()
    other.write_bytes(b"Independent user documentation.\n")
    # The fixture compares the raw bytes of this unmanaged file across native Git checkouts.
    with (repo / ".gitattributes").open("ab") as attributes:
        attributes.write(b"docs/ordinary.md -text\n")
    run(repo, "git", "add", "docs", ".gitattributes")
    run(repo, "git", "commit", "-qm", "Keep an ordinary guide")
    saved = other.read_bytes()
    result = json.loads(run(repo, "docbokki", "search", "F-00001", "--json"))
    assert result["results"][0]["path"].startswith("records/features/F-00001/")
    assert not json.loads(run(repo, "docbokki", "search", "Independent user", "--json"))["results"]
    run(repo, "docbokki", "init", "--guides", error="existing docs/")
    # Move just managed files into existing docs without touching the unrelated guide.
    records = move(repo)
    assert len(records) == 11
    run(repo, "git", "add", "docs", "records")
    assert run(repo, "docbokki", "check") == run(repo, "docbokki", "check", "--staged") == "OK: 11 records"
    run(
        repo,
        "docbokki",
        "new",
        "term",
        "--title",
        "Extra",
        "--text",
        "Mixed.",
        error="commit the complete relocation",
    )
    first = next((repo / "docs/features/F-00001").glob("*.md"))
    data = first.read_bytes()
    first.write_bytes(data + b"\n")
    run(repo, "docbokki", "check", error="relocation changed bytes")
    run(repo, "git", "add", first)
    first.write_bytes(data)
    run(repo, "docbokki", "check", "--staged", error="relocation changed bytes")
    run(repo, "git", "add", first)
    run(repo, "git", "rm", "--cached", "-q", first)
    run(repo, "docbokki", "check", "--staged", error="relocation must move every formal file")
    run(repo, "git", "add", first)
    oldpath = repo / "records" / first.relative_to(repo / "docs")
    oldpath.parent.mkdir(parents=True)
    oldpath.write_bytes(data)
    run(repo, "docbokki", "check", error="ambiguous register")
    oldpath.unlink()
    oldpath.parent.rmdir()
    oldpath.parent.parent.rmdir()
    other.write_bytes(saved + b"Mixed edit.\n")
    run(repo, "docbokki", "check", error="relocation must move every formal file")
    other.write_bytes(saved)
    run(repo, "git", "commit", "-qm", "Move only the register")
    clone = tmp / "restored"
    run(tmp, "git", "clone", "-q", "--no-local", repo, clone)
    assert (clone / "docs/ordinary.md").read_bytes() == saved
    assert run(clone, "docbokki", "check") == "OK: 11 records"
    proofs = approvals = sources = 0
    for file in (clone / "docs").rglob("*.md"):
        if not file.name.startswith(("D-", "T-", "F-")):
            continue
        r = decode(file.read_bytes())
        old = "records/" + file.relative_to(clone / "docs").as_posix()
        assert run(clone, "git", "rev-parse", f"{PLAN}:{old}") == run(clone, "git", "hash-object", file)
        if receipt := r.get("approval"):
            assert run(clone, "git", "rev-parse", f"{receipt['commit']}:{old}") == receipt["blob"]
            approvals += 1
        for e in r.get("evidence", []):
            assert run(clone, "git", "cat-file", "-t", f"{e['commit']}:{e['path']}") == "blob"
            proofs += 1
        sources += int("migrated_from" in r)
    assert (approvals, proofs, sources) == (4, 20, 3)
    moved = run(clone, "git", "rev-parse", "HEAD")
    run(clone, "git", "checkout", "-q", "-b", "integration", PLAN)
    run(clone, "docbokki", "check-merge", moved)
    run(clone, "git", "merge", "--no-ff", "--no-commit", moved)
    run(clone, "docbokki", "check", "--staged")
    guide = clone / "docs/ordinary.md"
    guide.write_bytes(b"Unexpected merge edit.\n")
    run(clone, "git", "add", guide)
    run(clone, "docbokki", "check", "--staged", error="preserve the relocated register")
    guide.write_bytes(saved)
    run(clone, "git", "add", guide)
    run(clone, "git", "commit", "-qm", "Adopt the verified descendant")
    run(clone, "docbokki", "check")
    integrated = run(clone, "git", "rev-parse", "HEAD")
    run(clone, "git", "checkout", "-q", "-b", "independent", PLAN)
    (clone / "independent.txt").write_text("A different branch tip.\n")
    run(clone, "git", "add", "independent.txt")
    run(clone, "git", "commit", "-qm", "Independent legacy branch")
    run(clone, "docbokki", "check-merge", moved, error="legacy branch has independent changes")
    run(clone, "git", "checkout", "-q", "--detach", integrated)
    proof = next((clone / "docs/features/F-00002").glob("*.md"))
    data = proof.read_bytes()
    receipt = decode(data)["approval"]
    proof.write_bytes(data.replace(receipt["blob"].encode(), b"f" * 64, 1))
    run(clone, "docbokki", "check", error="approval blob does not match")
    print(
        "PASS isolated register relocation, negative staged/worktree cases, original 4 receipts, 20 proofs and 3 sources"
    )


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        test(Path(directory))
