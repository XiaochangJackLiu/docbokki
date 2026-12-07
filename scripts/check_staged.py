"""Read-only gates for the exact index supplied to the Git commit hook."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def git(*args):
    return subprocess.check_output(["git", *args])


def staged_python():
    raw = git("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=ACMT", "-z")
    entries = raw.split(b"\0")[:-1]
    for info, filename in zip(entries[::2], entries[1::2], strict=True):
        _, mode, _, obj, _ = info.split()
        path = os.fsdecode(filename)
        if mode in (b"100644", b"100755") and path.endswith((".py", ".pyi")):
            yield path, git("cat-file", "blob", obj)


def main():
    subprocess.run(["git", "diff", "--cached", "--check", "--no-ext-diff", "--no-textconv"], check=True)
    with TemporaryDirectory() as temp:
        cfg = Path(temp) / "ruff.toml"
        cfg.write_bytes(git("show", ":ruff.toml"))
        for path, data in staged_python():
            options = ["--config", str(cfg), "--no-cache", "--stdin-filename", path, "-"]
            for command in (["check", "--no-fix"], ["format", "--check"]):
                result = subprocess.run(["ruff", *command, *options], input=data, capture_output=True)
                if result.returncode:
                    sys.stderr.write(f"Staged {path} failed ruff {command[0]}\n")
                    sys.stderr.buffer.write(result.stdout + result.stderr)
                    return result.returncode

        # Check staged register bytes with the staged validator, even with unstaged code edits.
        package = ".agents/skills/docbokki/scripts/docbokki"
        paths = git("ls-files", "-z", "--", f"{package}/*.py").split(b"\0")
        for name in filter(None, paths):
            relative = Path(os.fsdecode(name)).relative_to(Path(package).parent)
            target = Path(temp) / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git("show", b":" + name))
        if not (Path(temp) / "docbokki/__init__.py").is_file():
            print("Missing staged docbokki package", file=sys.stderr)
            return 1
        env = dict(os.environ, PYTHONPATH=temp, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [
                sys.executable,
                "-P",
                "-c",
                "from docbokki.records import entry_point; entry_point()",
                "check",
                "--staged",
            ],
            env=env,
        ).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
