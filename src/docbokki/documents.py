"""The on-disk document format and the formal links a Markdown reader follows."""

import json
import os
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

PREFIX = {
    "feature": "F",
    "decision": "D",
    "term": "T",
    "architecture": "A",
    "design": "DS",
    "roadmap": "R",
    "milestone": "M",
}
FOLDERS = {
    "feature": "features",
    "decision": "decisions",
    "term": "terms",
    "architecture": "architecture",
    "design": "design",
    "roadmap": "roadmaps",
    "milestone": "milestones",
}
KIND = {prefix: kind for kind, prefix in PREFIX.items()}
UID = re.compile(r"(?:DS|[FDTARM])-(?!00000)[0-9]{5}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MILESTONE_ID = re.compile(r"M-[0-9]{5}")
FRONT_FIELDS = (
    "schema",
    "uid",
    "type",
    "slug",
    "state",
    "approval",
    "migrated_from",
    "pull_requests",
    "evidence",
)
MD = MarkdownIt("commonmark")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make_slug(title, kind):
    ascii_text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")[:40].rstrip("-") or kind


LEGACY = Path("records")
DOCS = Path("docs")


def formal_name(name):
    # Reserve the new namespaces even when the numeric suffix is malformed.
    return UID.match(name) is not None or re.match(r"(?:A|DS|R|M)-[0-9]", name) is not None


def kind_of(uid):
    return KIND[uid.partition("-")[0]]


def filename(uid, slug=None, register=LEGACY):
    kind = kind_of(uid)
    folder = register / FOLDERS[kind]
    if kind == "feature":
        folder /= uid
    return folder / (f"{uid}-{slug}.md" if slug is not None else f"{uid}.json")


def location(record, register=LEGACY):
    return filename(record["uid"], record.get("slug"), register)


def path_uid(name):
    path = Path(name)
    match = UID.match(path.name)
    if not match or not path.parts or Path(path.parts[0]) not in (LEGACY, DOCS):
        return None
    uid = match.group()
    register = Path(path.parts[0])
    if kind_of(uid) in ("feature", "decision", "term") and path == filename(uid, register=register):
        return uid
    slug = path.stem[len(uid) + 1 :]
    if len(slug) <= 40 and SLUG.fullmatch(slug) and path == filename(uid, slug, register):
        return uid
    return None


class FrontLoader(yaml.SafeLoader):
    """Reject duplicate fields instead of silently keeping the last one."""

    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep)
        require(len(mapping) == len(node.value), "duplicate YAML field")
        return mapping


def encoded(record):
    meta = {key: record[key] for key in FRONT_FIELDS if key in record}
    body = record["text"]
    if record.get("evidence"):
        meta["evidence"] = [{k: v for k, v in e.items() if k != "note"} for e in record["evidence"]]
        body += "\n\n## Verification notes"
        for i, item in enumerate(record["evidence"], start=1):
            body += f"\n\n### {item['stage'].capitalize()} {i}\n\n{item['note']}"
    front = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000)
    heading = "## Definition\n\n" if record["type"] == "term" else ""
    return f"---\n{front}---\n\n# {record['title']}\n\n{heading}{body}\n".encode()


@dataclass(frozen=True)
class Link:
    href: str
    target: str
    label: str


@lru_cache(maxsize=1024)
def references(text):
    links, plain = [], []
    for token in MD.parse(text):
        require(token.type != "html_block", "use Markdown links; raw HTML is unsupported")
        if token.type != "inline":
            continue
        opening = None
        label = []
        for child in token.children:
            if child.type == "link_open":
                opening, label = child, []
            elif child.type == "link_close":
                links.append(Link(opening.attrGet("href"), opening.attrGet("title") or "", "".join(label)))
                opening = None
            elif child.type == "text":
                (label if opening else plain).append(child.content)
            elif child.type == "code_inline" and opening:
                label.append(child.content)
            elif child.type == "image":
                links.append(Link(child.attrGet("src"), "", child.content))
            elif child.type == "html_inline":
                raise ValueError("use Markdown links; inline HTML is unsupported")
    return links, plain


def derived_ids(text):
    links, _ = references(text)
    return list(dict.fromkeys(link.target for link in links if UID.fullmatch(link.target)))


def body_fields(record):
    return [record["title"], record["text"], *(item["note"] for item in record.get("evidence", []))]


def document_ids(record):
    return list(dict.fromkeys(uid for text in body_fields(record) for uid in derived_ids(text)))


def headings(text):
    tokens = MD.parse(text)
    return [
        (t.map[0], t.markup, tokens[i + 1].content)
        for i, t in enumerate(tokens)
        if t.type == "heading_open" and t.level == 0
    ]


def read_notes(prose, evidence):
    marks = headings(prose)
    starts = [line for line, level, title in marks if (level, title) == ("##", "Verification notes")]
    require(len(starts) == 1, "expected the managed Verification notes section")
    start = starts[0]
    entries = [
        (line, title)
        for line, level, title in marks
        if line > start and level == "###" and re.fullmatch(r"(?:Delivery|Acceptance) [0-9]+", title)
    ]
    require(len(entries) == len(evidence), "verification note count differs from evidence")
    lines = prose.split("\n")
    for i, (line, title) in enumerate(entries):
        item = evidence[i]
        require(
            isinstance(item, dict)
            and "note" not in item
            and item.get("stage") in ("delivery", "acceptance")
            and title == f"{item['stage'].capitalize()} {i + 1}",
            "invalid verification note heading",
        )
        end = entries[i + 1][0] - 1 if i + 1 < len(entries) else len(lines)
        item["note"] = "\n".join(lines[line + 2 : end])
    return "\n".join(lines[: start - 1])


def decode(data):
    text = data.decode("utf-8")
    require(text.startswith("---\n"), "expected YAML front matter")
    front, end, body = text[4:].partition("\n---\n")
    require(end, "unterminated YAML front matter")
    try:
        meta = yaml.load(front, Loader=FrontLoader)
    except yaml.YAMLError as error:
        raise ValueError(f"invalid YAML: {error}") from error
    require(isinstance(meta, dict) and meta.keys() <= set(FRONT_FIELDS), "invalid YAML metadata")
    heading = re.fullmatch(r"\n# ([^\n]+)\n\n(.*)\n", body, re.DOTALL)
    require(heading, "expected a document title and Markdown body")
    title, prose = heading.groups()
    if meta.get("type") == "term":
        require(prose.startswith("## Definition\n\n"), "term definition heading is required")
        prose = prose.removeprefix("## Definition\n\n")
    require(isinstance(meta.get("evidence", []), list), "invalid evidence list")
    if meta.get("evidence"):
        prose = read_notes(prose, meta["evidence"])
    record = dict(meta, title=title, text=prose)
    record["links"] = document_ids(record)
    if meta.get("evidence"):
        expected_body = encoded(record).decode().partition("\n---\n")[2]
        require(expected_body == body, "unexpected content in managed evidence headings")
    return record


def decode_historical(data):
    return decode(data) if data.startswith(b"---\n") else json.loads(data)


def href_for(source, target):
    return document_href(location(source), target)


def document_href(source_path, target):
    path = Path(
        os.path.relpath(location(target, Path(source_path.parts[0])), source_path.parent)
    ).as_posix()
    return path + ("#definition" if target["type"] == "term" else "")


def link_label(title):
    return re.sub(r"([\\\[\]*_`<>])", r"\\\1", title)


def add_reference(source, target, *, bullet="-"):
    label = link_label(target["title"])
    href = href_for(source, target)
    link = f'[{label}]({href} "{target["uid"]}")'
    if source["type"] == "roadmap":
        # Context belongs in the introduction. Appending it would create a Later outcome.
        lines = source["text"].split("\n")
        lines.insert(headings(source["text"])[0][0], f"See {link}.\n")
        source["text"] = "\n".join(lines)
    else:
        source["text"] += f"\n\n{bullet} {link}"
    source["links"] = document_ids(source)


def validate_references(record, index, check_local_file, register=LEGACY):
    for text in body_fields(record):
        links, plain = references(text)
        validate_links(record, index, links, plain, check_local_file, register)


def validate_design_links(index):
    """The Markdown links in each endpoint are the complete association."""
    for uid, record in index.items():
        if record["type"] not in ("design", "feature"):
            continue
        target_kind = "feature" if record["type"] == "design" else "design"
        related = [target for target in record["links"] if kind_of(target) == target_kind]
        if record["type"] == "design":
            require(related, f"{uid}: a Design must link to at least one affected Feature")
        for target in related:
            require(
                target in index and uid in index[target]["links"],
                f"{uid} and {target}: missing reciprocal link; use docbokki link",
            )


def validate_links(record, index, links, plain, check_local_file, register):
    # Reserve planning IDs only in registers that use their namespaces.
    extra = "R" if any(uid.startswith("R-") for uid in index) else ""
    if record["type"] in ("roadmap", "milestone") or any(uid.startswith("M-") for uid in index):
        extra += "M"
    bare_id = re.compile(rf"(?<![A-Za-z0-9])(?:DS|[FDTA{extra}])-[0-9]{{5}}(?![A-Za-z0-9])")
    for value in plain:
        for match in bare_id.finditer(value):
            require(match.group() == record["uid"], f"link the document mentioned as {match.group()}")
    for link in links:
        dest = urlsplit(link.href)
        require(
            all(match == link.target for match in bare_id.findall(link.label)),
            "link label and stable target ID disagree",
        )
        if UID.fullmatch(link.target):
            require(
                link.target in index and link.target != record["uid"],
                f"unknown or self target {link.target}",
            )
            target = index[link.target]
            require(link.href == href_for(record, target), f"wrong path or fragment for {link.target}")
            require(
                link.label.strip() and not bare_id.fullmatch(link.label.strip()),
                f"use a readable title or term for {link.target}",
            )
            continue
        require(
            not bare_id.search(unquote(dest.path)),
            "formal Markdown link requires its typed ID as link title",
        )
        if dest.scheme:
            require(dest.scheme in ("https", "http", "mailto"), "unsupported link scheme")
            continue
        require(
            not dest.netloc and dest.path and not dest.path.startswith("/") and not dest.fragment,
            "use a repository-relative file or a bound formal link",
        )
        path = Path(os.path.normpath(location(record, register).parent / unquote(dest.path)))
        require(
            not path.is_absolute() and ".." not in path.parts and check_local_file(path),
            f"broken local link {link.href}",
        )
        require(not path_uid(str(path)), "formal link requires a target ID")


def convert(old, source=None):
    record = {
        **old,
        "schema": 3,
        "slug": make_slug(old["title"], old["type"]),
        "links": [],
        "approval": None,
    }
    if source:
        record["migrated_from"] = source
    if old.get("approval"):
        record["state"] = {"feature": "delivered", "decision": "proposed", "term": "draft"}[old["type"]]
    return record
