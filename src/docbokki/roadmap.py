"""Read ordered Roadmap outcomes and maintain the single active default."""

import json
import re
from urllib.parse import unquote

from markdown_it.tree import SyntaxTreeNode

from .documents import DOCS, MD, location, references, require
from .git import git, head

PRIORITIES = ("Now", "Next", "Later")
MILESTONE = re.compile(r"(?<![A-Za-z0-9])M-[0-9]{5}(?![A-Za-z0-9])")


def empty_plan(introduction):
    return introduction.rstrip() + "".join(f"\n\n## {name}" for name in PRIORITIES)


def sections(text):
    links, plain = references(text)
    mentions = [
        *plain,
        *(value for link in links for value in (link.label, link.target, unquote(link.href))),
    ]
    require(not any(MILESTONE.search(s) for s in mentions), "Milestone references are not supported yet")

    blocks = SyntaxTreeNode(MD.parse(text)).children
    headings = [i for i, block in enumerate(blocks) if block.type == "heading"]
    require(
        all(blocks[i].tag == "h2" for i in headings)
        and tuple(blocks[i].children[0].content for i in headings) == PRIORITIES,
        "expected exactly three Roadmap headings in order: ## Now, ## Next, ## Later",
    )
    require(any(b.type == "paragraph" for b in blocks[: headings[0]]), "expected a Roadmap introduction")
    result = []
    for name, start, end in zip(PRIORITIES, headings, [*headings[1:], len(blocks)], strict=True):
        body = blocks[start + 1 : end]
        outcomes = []
        if body:
            message = f"{name}: expected one flat bullet list of nonempty outcomes"
            require(len(body) == 1 and body[0].type == "bullet_list", message)
            for item in body[0].children:
                require(len(item.children) == 1 and item.children[0].type == "paragraph", message)
                content = item.children[0].children[0].content
                require(content.strip(), message)
                outcomes.append({"text": content, "milestone_id": None})
        result.append({"name": name, "outcomes": outcomes})
    return result


def active_ids(records):
    return {uid for uid, r in records.items() if r["type"] == "roadmap" and r["state"] == "active"}


def after_transition(records, primary, replacement):
    """Choose the default against the proposed records, before writing any files."""
    active = active_ids(records)
    if primary and primary not in active and active:
        require(replacement in active, "supply --replace-primary with another active Roadmap ID")
        return replacement
    require(replacement is None, "--replace-primary applies only when another plan must take over")
    return primary if primary in active else next(iter(active), None)


def display(root, records, primary, uid, as_json):
    selected = uid if uid is not None else primary
    plans = [
        dict(id=key, title=r["title"], state=r["state"], path=location(r, DOCS).as_posix())
        for key, r in sorted(records.items())
        if r["type"] == "roadmap"
    ]
    plan = next((p for p in plans if p["id"] == selected), None)
    require(selected is None or plan, f"unknown Roadmap {selected}")
    priorities = sections(records[selected]["text"]) if plan else []
    revision = head(root)
    dirty = bool(git(root, "status", "--porcelain", "--untracked-files=all", "--", "docs"))
    if as_json:
        view = dict(
            primary_id=primary,
            selected_id=selected,
            plans=plans,
            sections=priorities,
            revision=revision,
            dirty=dirty,
        )
        print(json.dumps(view, indent=2, ensure_ascii=False))
        return
    print(f"Revision {revision or '(uncommitted)'}" + (" (local changes)" if dirty else ""))
    if not plan:
        print(
            "No active Roadmap. Use docbokki new roadmap --title TITLE --text INTRO or activate a "
            "reviewed draft with docbokki state ID active --reviewed REV."
        )
    for p in [plan] if plan else plans:
        print(f"{p['id']} {p['title']} ({p['state']})  {p['path']}")
    for section in priorities:
        print(f"\n## {section['name']}")
        for outcome in section["outcomes"]:
            print(f"- {outcome['text']}")
