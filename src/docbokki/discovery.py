"""Read-only text and link discovery in one validated register checkout."""

import json
import os
import stat
import subprocess
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .documents import MD, location, require
from .git import git, head
from .project import INDEX, scaffold_contents

CHANGED = "checkout changed during discovery, please retry"


def tracked_files(root, register):
    raw = subprocess.check_output(["git", "-C", root, "ls-files", "--stage", "-z", "--", register])
    return {
        Path(os.fsdecode(name)): meta
        for row in raw.split(b"\0")
        if row
        for meta, name in [row.split(b"\t", 1)]
    }


def safe_file(root, path):
    """Never descend through links, including Windows directory junctions."""
    node = root
    for part in path.parts:
        node /= part
        if node.is_symlink() or node.is_junction():
            return False
    return True


def read_input(root, path):
    if not safe_file(root, path):
        return None
    file = root / path
    info = file.stat()
    if not stat.S_ISREG(info.st_mode):
        return None
    with file.open("rb") as stream:
        require(os.path.samestat(info, os.fstat(stream.fileno())), CHANGED)
        return info.st_dev, info.st_ino, stream.read()


def supporting(root, path):
    try:
        return read_input(root, path)
    except OSError:
        return "unreadable"


class Snapshot:
    def __init__(self, root, register):
        self.root, self.register = root, register
        self.revision = head(root)
        self.tracked = tracked_files(root, register)
        self.inputs = {p: supporting(root, p) for p in scaffold_contents(register, {})}
        for path, meta in self.tracked.items():
            if (
                path.suffix == ".md"
                and path != register / INDEX
                and not any(part.startswith(".") for part in path.parts)
                and meta.startswith((b"100644 ", b"100755 "))
            ):
                self.inputs[path] = supporting(root, path)
        self.warnings = []

    def read_record(self, path):
        name = path.relative_to(self.root)
        if name not in self.inputs:
            self.inputs[name] = read_input(self.root, name)
        data = self.inputs[name]
        require(isinstance(data, tuple), f"invalid record path {name}")
        return data[2]

    def pages(self, records):
        formal = {location(r, self.register): r for r in records.values()}
        pages = {}
        for path in sorted(self.inputs, key=lambda p: p.as_posix()):
            if (
                path.suffix != ".md"
                or path == self.register / INDEX
                or path not in formal
                and path not in self.tracked
            ):
                continue
            name = path.as_posix()
            data = self.inputs[path]
            if data is None:
                continue
            if data == "unreadable":
                self.warnings.append(dict(code="unreadable", path=name))
                continue
            try:
                text = data[2].decode("utf-8-sig")
            except UnicodeDecodeError:
                self.warnings.append(dict(code="invalid_utf8", path=name))
                continue
            pages[name] = Page(name, formal.get(path, {}), text)
        return pages

    def finish(self):
        dirty = any(
            path not in self.tracked for path, data in self.inputs.items() if isinstance(data, tuple)
        )
        dirty |= bool(
            git(
                self.root,
                "--no-optional-locks",
                "status",
                "--porcelain",
                "--untracked-files=no",
                "--",
                self.register,
            )
        )
        require(all(supporting(self.root, path) == data for path, data in self.inputs.items()), CHANGED)
        require(
            self.tracked == tracked_files(self.root, self.register) and head(self.root) == self.revision,
            CHANGED,
        )
        return dict(revision=self.revision, dirty=dirty, warnings=self.warnings)


def folded(text):
    return unicodedata.normalize("NFC", text).casefold()


@dataclass
class Page:
    path: str
    record: dict
    text: str

    def __post_init__(self):
        self.lines = self.text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        self.start = 0
        if self.lines[0] == "---" and "---" in self.lines[1:]:
            self.start = self.lines.index("---", 1) + 1
        self.tokens = MD.parse("\n".join(self.lines[self.start :]))
        self.title = Path(self.path).name
        self.title_line = self.start
        for i, token in enumerate(self.tokens):
            if token.type == "heading_open" and token.tag == "h1":
                self.title = self.tokens[i + 1].content
                self.title_line = self.start + token.map[0]
                break

    def row(self, line, **fields):
        return dict(
            path=self.path,
            line=line + 1,
            title=self.title,
            id=self.record.get("uid"),
            type=self.record.get("type", "page"),
            state=self.record.get("state"),
            excerpt=self.lines[line] if line < len(self.lines) else "",
            **fields,
        )


def search(pages, query):
    require(query.strip(), "expected a nonblank search query")
    needle = folded(query)
    groups = {"id": [], "title": [], "body": []}
    for page in pages.values():
        if folded(page.record.get("uid", "")) == needle:
            groups["id"].append(page.row(page.title_line, match="id"))
        elif needle in folded(page.title):
            groups["title"].append(page.row(page.title_line, match="title"))
        else:
            for i in range(page.start, len(page.lines)):
                if needle in folded(page.lines[i]):
                    groups["body"].append(page.row(i, match="body"))
                    break
    return dict(query=query, results=sum(groups.values(), []))


def clean(value):
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in value)


def display(snapshot, graph, args):
    pages = snapshot.pages(graph.records)
    result = search(pages, args.query)
    result.update(snapshot.finish())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(
        f"Revision {result['revision'] or '(uncommitted)'}"
        + (" (local changes)" if result["dirty"] else "")
    )
    for warning in result["warnings"]:
        print(clean(f"Warning {warning['code']} {warning['path']}"))
    if not result["results"]:
        print("No results.")
    for row in result["results"]:
        source = f"{row['id']} {row['state']}" if row["id"] else "page"
        print(clean(f"{row['path']}:{row['line']} [{source}] {row['title']} ({row['match']})"))
        print(clean("  " + row["excerpt"]))
