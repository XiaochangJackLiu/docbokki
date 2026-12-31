"""Read ordered Roadmap outcomes and maintain the single active default."""

import json

from markdown_it.tree import SyntaxTreeNode

from . import milestone
from .documents import MD, MILESTONE_ID, references, require

PRIORITIES = ("Now", "Next", "Later")


def empty_plan(introduction):
    return introduction.rstrip() + "".join(f"\n\n## {name}" for name in PRIORITIES)


def sections(text):
    links, _ = references(text)
    targets = [link.target for link in links if MILESTONE_ID.fullmatch(link.target)]
    require(len(set(targets)) == len(targets), "duplicate Milestone in Roadmap")
    bound = []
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
                inline = item.children[0].children[0]
                content = inline.content
                require(content.strip(), message)
                first = inline.children[0]
                target = first.attrGet("title") if first.type == "link" else None
                if target and MILESTONE_ID.fullmatch(target):
                    bound.append(target)
                    content = "".join(
                        " " if t.type in ("softbreak", "hardbreak") else t.content
                        for t in inline.walk()
                        if t.type in ("text", "code_inline", "softbreak", "hardbreak", "image")
                    )
                else:
                    target = None
                outcomes.append({"text": content, "milestone_id": target})
        result.append({"name": name, "outcomes": outcomes})
    require(bound == targets, "place one bound Milestone link at the start of each linked outcome")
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


def display(root, graph, primary, uid, as_json):
    records = graph.records
    selected = uid if uid is not None else primary
    plans = [milestone.summary(r) for _, r in sorted(records.items()) if r["type"] == "roadmap"]
    plan = next((p for p in plans if p["id"] == selected), None)
    require(selected is None or plan, f"unknown Roadmap {selected}")
    priorities = graph.content[selected] if plan else []
    view = dict(
        primary_id=primary,
        selected_id=selected,
        plans=plans,
        sections=priorities,
        **milestone.checkout(root),
    )
    members = {}
    linked = False
    for section in priorities:
        for outcome in section["outcomes"]:
            if target := outcome["milestone_id"]:
                linked = True
                goal = milestone.projection(records[target], graph)
                outcome["milestone"] = goal
                members.update(dict.fromkeys(f["id"] for f in goal["features"]))
    if linked:
        view["progress"] = milestone.progress(members, records)
    if as_json:
        print(json.dumps(view, indent=2, ensure_ascii=False))
        return
    print(f"Revision {view['revision'] or '(uncommitted)'}" + (" (local changes)" if view["dirty"] else ""))
    if not plan:
        print(
            "No active Roadmap. Use docbokki new roadmap --title TITLE --text INTRO or activate a "
            "reviewed draft with docbokki state ID active --reviewed REV."
        )
    for p in [plan] if plan else plans:
        print(f"{p['id']} {p['title']} ({p['state']})  {p['path']}")
    if "progress" in view:
        counts = view["progress"]
        print(f"{counts['accepted']} of {counts['total']} distinct Features accepted")
    for section in priorities:
        print(f"\n## {section['name']}")
        for outcome in section["outcomes"]:
            print(f"- {outcome['text']}")
            if goal := outcome.get("milestone"):
                print(f"  {goal['id']} {milestone.status(goal)}  {goal['path']}")
                if goal["outstanding_ids"]:
                    print("  Awaiting acceptance: " + ", ".join(goal["outstanding_ids"]))
