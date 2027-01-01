"""Build and exercise the installed wheel with the native interpreter on a full checkout."""

import json
import platform
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from guides import installed
from handoff import handoff
from hooks import ENV, PROJECT, run, test_init, test_wheel_worktrees


def verify(tmp, expected_platform):
    assert sys.platform == expected_platform, (sys.platform, expected_platform)
    assert platform.python_implementation() == "CPython"
    assert platform.python_version() == (PROJECT / ".python-version").read_text().strip()
    assert run(PROJECT, "git", "rev-parse", "--is-shallow-repository") == "false"
    print(
        platform.platform(),
        sys.executable,
        platform.python_version(),
        run(PROJECT, "uv", "--version"),
        flush=True,
    )
    version = tomllib.loads((PROJECT / "pyproject.toml").read_text())["project"]["version"]
    run(PROJECT, "uv", "build", "--out-dir", tmp / "dist")
    (sdist,) = (tmp / "dist").glob("*.tar.gz")
    # uv also creates a .gitignore. Validate only the pair destined for publication.
    artifacts = tmp / "artifacts"
    artifacts.mkdir()
    for suffix in ("*.whl", "*.tar.gz"):
        (artifact,) = (tmp / "dist").glob(suffix)
        (artifacts / artifact.name).write_bytes(artifact.read_bytes())
    run(PROJECT, sys.executable, "scripts/check_release.py", artifacts)
    assert (PROJECT / "docs/ontology/docbokki.yaml").read_bytes() == (
        PROJECT / "src/docbokki/ontology.yaml"
    ).read_bytes()
    (wheel,) = (tmp / "dist").glob("*.whl")
    ENV.update(UV_TOOL_DIR=str(tmp / "tools"), UV_TOOL_BIN_DIR=str(tmp / "bin"))
    run(tmp, "uv", "tool", "install", "--python", sys.executable, wheel)
    cli = tmp / "bin" / ("docbokki.exe" if sys.platform == "win32" else "docbokki")
    assert cli.is_file() and run(tmp, cli, "--version") == f"docbokki {version}"
    assert json.loads(run(PROJECT, cli, "show", "F-00002", "--json"))["approval"]
    assert run(PROJECT, cli, "check") == run(PROJECT, cli, "check", "--staged")
    wheel_case = tmp / "wheel-case"
    wheel_case.mkdir()
    handoff(wheel_case, cli)
    installed(wheel_case, cli)
    test_init(tmp, [cli])
    test_wheel_worktrees(tmp, [cli])
    archive_case = tmp / "archive-case"
    archive_case.mkdir()
    ENV.update(UV_TOOL_DIR=str(archive_case / "tools"), UV_TOOL_BIN_DIR=str(archive_case / "bin"))
    run(archive_case, "uv", "tool", "install", "--python", sys.executable, sdist)
    handoff(archive_case, archive_case / "bin" / cli.name)
    installed(archive_case, archive_case / "bin" / cli.name)
    print(
        "PASS installed native entry point, real register, staged checks, init and concurrent allocations"
    )


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        verify(Path(directory), sys.argv[1])
