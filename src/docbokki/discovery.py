"""Read-only text and link discovery in one validated register checkout."""

import json
import os
import stat
import subprocess
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .documents import MD, body_fields, location, references, require, typed_title
from .git import git, head
from .ontology import RULES
from .project import INDEX, scaffold_contents

CHANGED = "checkout changed during discovery, please retry"


RELATION_NAMES = {rule["binding"]: name for name, rule in RULES["relations"].items() if "binding" in rule}
SECTIONS = {
    ("guide", "Documents"): "documented_features",
    ("milestone", "Scope"): "scope_members",
    ("plan", "Steps"): "steps",
    ("task", "Feature"): "owning_feature",
    ("task", "Prerequisites"): "prerequisites",
}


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
        # A filename match still needs a real line when the page has only front matter.
        self.title_line = self.start if any(self.lines[self.start :]) else 0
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
            continue
        for offset, line in enumerate(page.title.split("\n")):
            if needle in folded(line):
                groups["title"].append(page.row(page.title_line + offset, match="title"))
                break
        else:
            for i in range(page.start, len(page.lines)):
                if needle in folded(page.lines[i]):
                    groups["body"].append(page.row(i, match="body"))
                    break
    return dict(query=query, results=sum(groups.values(), []))


def field_lines(page):
    """Pair each validated Markdown field with its zero-based starting line."""
    line = page.title_line
    for i, text in enumerate(body_fields(page.record)):
        if i == 1:
            line += 4 if page.record["type"] == "term" else 2
        elif i >= 2:
            # The first note also follows the Verification notes heading.
            line += 6 if i == 2 else 4
        yield line, text
        line += text.count("\n")


def links(page):
    if page.record:
        # Match the field boundaries used by validation. A reference definition in a
        # note cannot resolve a label in the title, body or another note.
        for line, text in field_lines(page):
            for link in references(text)[0]:
                if link.line is not None:
                    yield link.href, link.target, line + link.line, link.section, link.first
        return
    for token in page.tokens:
        if token.type != "inline":
            continue
        for child in token.children:
            if child.type == "link_open" and "line" in child.meta:
                line = page.start + token.map[0] + child.meta["line"]
                yield child.attrGet("href"), child.attrGet("title") or "", line, None, False


def destination(source, href):
    try:
        url = urlsplit(href)
        path = unquote(url.path, errors="strict")
    except ValueError:
        return None
    if url.scheme or url.netloc or not path or path.startswith("/") or "\\" in path:
        return None
    parts = source.split("/")[:-1]
    for part in path.split("/"):
        if part == "..":
            if len(parts) == 1:
                return None
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    return "/".join(parts)


def relation(graph, page, target, section, first):
    if not page.record:
        return "citation"
    uid, kind = page.record["uid"], page.record["type"]
    if target not in graph.records:
        return RELATION_NAMES["local_links"]
    if target not in graph.targets("bound_links", uid):
        return None
    binding = SECTIONS.get((kind, section))
    if kind == "design":
        binding = "design_feature_links"
    if binding and target in graph.targets(binding, uid):
        return RELATION_NAMES[binding]
    if kind == "roadmap" and first:
        for outcome in graph.targets("roadmap_outcomes", uid):
            if outcome[1] == section and target in graph.targets("leading_milestone", outcome):
                return RELATION_NAMES["leading_milestone"]
    return RELATION_NAMES["bound_links"]


def backlinks(pages, graph, target, warnings):
    if target in pages:
        target = pages[target].record.get("uid", target)
    require(target in graph.records or target in pages, f"unknown backlink target {clean(target)}")
    rows = {}
    for name, page in pages.items():
        for href, title, line, section, first in links(page):
            path = destination(name, href)
            if path not in pages:
                continue
            actual = pages[path].record.get("uid", path)
            if typed_title(title, graph.enabled) and title != actual:
                warnings.append(dict(code="mismatched_id", path=name, line=line + 1))
                continue
            if actual != target:
                continue
            if page.record and actual not in graph.records:
                uid = page.record["uid"]
                if ("file", uid, href) not in graph.targets("local_links", uid):
                    continue
            kind = relation(graph, page, target, section, first)
            if not kind:
                continue
            key = name, kind
            if key not in rows:
                rows[key] = page.row(line, relation=kind, occurrences=0)
            rows[key]["occurrences"] += 1
    results = sorted(rows.values(), key=lambda r: (r["path"], r["line"], r["relation"]))
    return dict(target=target, results=results)


def clean(value):
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in value)


def display(snapshot, graph, args):
    pages = snapshot.pages(graph.records)
    if args.action == "search":
        result = search(pages, args.query)
    else:
        result = backlinks(pages, graph, args.target, snapshot.warnings)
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
        detail = row["match"] if "match" in row else f"{row['relation']} x{row['occurrences']}"
        print(clean(f"{row['path']}:{row['line']} [{source}] {row['title']} ({detail})"))
        print(clean("  " + row["excerpt"]))
