"""Check proposed documentation before bumping the package, then verify the committed PR."""

import argparse
import re
from pathlib import Path

import release_flow
import version_gate
import yaml
from check_release import require


def review(version):
    require(
        re.fullmatch(rf"{version_gate.STABLE}(?:\.{version_gate.STABLE}){{2}}", version), "expected X.Y.Z"
    )
    skill = Path(".agents/skills/docbokki/SKILL.md")
    _, frontmatter, _ = skill.read_text().split("---\n", 2)
    header = yaml.safe_load(frontmatter)
    require(header.get("metadata", {}).get("version") == version, "Skill version differs")
    for path in (Path("README.md"), Path("packaging/README.md"), skill):
        text = path.read_text()
        for prefix in ("docbokki==", "docbokki@v"):
            pins = set(re.findall(re.escape(prefix) + r"""([^\s'"`]+)""", text))
            require(pins == {version}, f"{path}: expected {prefix}{version}, found {sorted(pins)}")
    base = re.escape(f"https://github.com/{release_flow.REPO}/blob/")
    refs = re.findall(base + r"([^/]+)/", Path("packaging/README.md").read_text())
    require(set(refs) == {f"v{version}"}, "packaging/README.md: check tagged links")
    return release_flow.notes(version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--base", help="also check the committed version change from this Git revision")
    args = parser.parse_args()
    notes = review(args.version)
    if args.base:
        git = version_gate.git
        require(not git("status", "--porcelain"), "commit changes before checking the version bump")
        base = git("rev-parse", "--verify", "--end-of-options", args.base + "^{commit}")
        actual = version_gate.transition(base, git("rev-parse", "HEAD"))
        require(actual == args.version, "expected the proposed version bump")
        release_flow.versions(args.version)
    print(notes)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from error
