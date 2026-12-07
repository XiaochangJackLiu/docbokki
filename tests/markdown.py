"""End-to-end tests. Run with the skill's locked Python environment (tests/run.sh)."""

import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from html.parser import HTMLParser
from pathlib import Path

import yaml
from markdown_it import MarkdownIt

PROJECT = Path(__file__).resolve().parents[1]
PACKAGE = Path(".agents/skills/docbokki")
BASE = "d9d649a"
ENV = dict(
    os.environ,
    GIT_AUTHOR_NAME="Fixture",
    GIT_COMMITTER_NAME="Fixture",
    GIT_AUTHOR_EMAIL="test@example.invalid",
    GIT_COMMITTER_EMAIL="test@example.invalid",
)


def run(cwd, *args, fails=None):
    result = subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True)
    if fails is None:
        assert result.returncode == 0, (args, result.stderr)
    else:
        assert result.returncode != 0 and fails in result.stderr, (args, result.stdout, result.stderr)
    return result.stdout.rstrip("\n")


def commit(repo, message):
    run(repo, "git", "add", "records")
    run(repo, "git", "commit", "-qm", message)
    return run(repo, "git", "rev-parse", "HEAD")


def install(repo):
    names = run(PROJECT, "git", "ls-files", "--", PACKAGE).splitlines()
    for name in names:
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PROJECT / name, target)
    skill = repo / PACKAGE
    header, body = (skill / "SKILL.md").read_text().split("---\n", 2)[1:]
    meta = yaml.safe_load(header)
    assert meta["name"] == skill.name == "docbokki" and 1 <= len(meta["description"]) <= 1024
    assert (
        meta["metadata"]["version"]
        == tomllib.loads((skill / "pyproject.toml").read_text())["project"]["version"]
    )
    assert body.strip() and (skill / "references/records.md").is_file()
    assert not (repo / "docbokki").exists() and not (skill / ".venv").exists()
    assert not (skill / "scripts/run").exists()
    tool_home = repo.parent / "skill-tools"
    ENV.update(UV_TOOL_DIR=str(tool_home / "envs"), UV_TOOL_BIN_DIR=str(tool_home / "bin"))
    run(repo, "uv", "tool", "install", "--python", "3.13.18", skill)
    return tool_home / "bin" / "docbokki"


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))


def test_package(tmp):
    repo = tmp / "consumer"
    run(tmp, "git", "init", "-qb", "main", repo)
    cli = install(repo)
    for kind, title in [("feature", "Offline install"), ("term", "Local cache"), ("term", "Remote cache")]:
        run(repo, cli, "new", kind, "--title", title, "--text", "Readable content.")
    article = repo / "records/features/F-00001/F-00001-offline-install.md"
    ref = "../../terms/T-00001-local-cache.md#definition"
    markup = f'[local cache]({ref} "T-00001")'
    body = (
        f"Install from the {markup}. The word cache also occurs in ordinary text.\n\n"
        "Use `docbokki show T-98888` in this example.\n\n~~~sh\n"
        "docbokki show D-99999\n[example](missing.md)\n~~~\n\n    docbokki show T-98765"
    )
    path = tmp / "body.md"
    path.write_text(body + "\n")
    run(repo, cli, "edit", "F-00001", "--body-file", path)
    run(repo, cli, "edit", "F-00001", "--title", "Install without a network")
    assert article.exists() and run(repo, cli, "show", "F-00001") + "\n" == article.read_text()
    record = json.loads(run(repo, cli, "show", "F-00001", "--json"))
    assert record["text"] == body and record["links"] == ["T-00001"] and record["slug"] == "offline-install"
    html = MarkdownIt().render(record["text"])
    reader = Anchors()
    reader.feed(html)
    assert reader.links == [{"href": ref, "title": "T-00001"}] and ">local cache</a>" in html
    target = (article.parent / ref.split("#")[0]).resolve()
    assert target.is_file() and "\n## Definition\n" in target.read_text()
    assert not list((repo / "records").rglob("*.json"))
    run(repo, cli, "check")
    print(
        "PASS standalone skill installation, new/check/show, Markdown reading and rendered definition link"
    )

    for bad, error in [
        (body.replace("T-00001-local-cache", "T-00002-remote-cache"), "wrong path"),
        (body.replace("#definition", "#missing"), "wrong path"),
        (body.replace(' "T-00001"', ""), "requires its typed ID"),
        (body.replace(' "T-00001"', ' "T-55555"'), "unknown or self"),
        ("See T-00002 in the text.", "link the document"),
        ("Read [this file](missing.md).", "broken local link"),
        (body.replace("[local cache]", "[T-00001]"), "readable title"),
    ]:
        run(repo, cli, "edit", "F-00001", "--text", bad, fails=error)
    assert json.loads(run(repo, cli, "show", "F-00001", "--json"))["text"] == body
    commit(repo, "Review standalone fixture")
    edited = article.with_name("F-00001-other-name.md")
    edited.write_text(article.read_text().replace("slug: offline-install", "slug: other-name"))
    article.unlink()
    run(repo, cli, "check", fails="slug is immutable")
    print(
        "PASS wrong target, missing target, missing fragment, bare ID, code exclusions and immutable slug"
    )
    return cli


def test_existing_register(tmp, cli):
    repo = tmp / "existing"
    run(tmp, "git", "clone", "-q", "--no-local", PROJECT, repo)
    run(repo, "git", "checkout", "-q", "--detach", BASE)
    paths = run(repo, "git", "ls-files", "records").splitlines()
    before = {path: (repo / path).read_bytes() for path in paths}
    assert len(before) == 6 and run(repo, cli, "check") == "OK: 6 records"
    for path in paths:
        uid = Path(path).name[:7]
        record = json.loads(run(repo, cli, "show", uid, "--json"))
        assert record["uid"] == uid
        if receipt := record["approval"]:
            assert run(repo, "git", "rev-parse", f"{receipt['commit']}:{path}") == receipt["blob"]
        assert (repo / path).read_bytes() == before[path]
    print("PASS existing documents and exact approval blobs validate without changes")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        launcher = test_package(tmp)
        test_existing_register(tmp, launcher)
