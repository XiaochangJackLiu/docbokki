"""Derive delivery scope and readiness from bound Feature links in Markdown."""

import json

from markdown_it.tree import SyntaxTreeNode

from .documents import DOCS, MD, UID, add_reference, location, require
from .git import git, head


def parse(record):
    """Only the final Scope list defines membership. Keep duplicates visible until checked."""
    uid = record["uid"]
    blocks = SyntaxTreeNode(MD.parse(record["text"])).children
    headings = [i for i, block in enumerate(blocks) if block.type == "heading"]
    require(
        len(headings) == 1
        and blocks[headings[0]].tag == "h2"
        and blocks[headings[0]].children[0].content == "Scope",
        f"{uid}: expected a goal and one ## Scope heading",
    )
    start = headings[0]
    require(any(b.type == "paragraph" for b in blocks[:start]), f"{uid}: missing Milestone goal")
    body = blocks[start + 1 :]
    goal = "\n".join(record["text"].split("\n")[: blocks[start].map[0]]).rstrip()
    if not body:
        return goal, [], "-"
    message = f"{uid}: Scope requires a flat list of bound Feature links, one per bullet"
    require(len(body) == 1 and body[0].type == "bullet_list", message)
    members = []
    for item in body[0].children:
        require(len(item.children) == 1 and item.children[0].type == "paragraph", message)
        content = item.children[0].children[0]
        require(len(content.children) == 1 and content.children[0].type == "link", message)
        target = content.children[0].attrGet("title") or ""
        require(UID.fullmatch(target) and target.startswith("F-"), message)
        require(target not in members, f"{uid}: duplicate Feature {target}")
        members.append(target)
    return goal, members, body[0].markup


def add_member(record, feature):
    require(record["state"] in ("planned", "active"), "completed Milestone scope is closed")
    require(feature["type"] == "feature", "Milestone scope requires a Feature")
    _, members, bullet = parse(record)
    require(feature["uid"] not in members, f"duplicate Feature {feature['uid']}")
    add_reference(record, feature, bullet=bullet)


def verify_completion(record, records, reviewed, blob_hash):
    """Bind the decision to the same accepted versions at review and in the proposed tree."""
    _, members, _ = parse(record)
    require(members, f"{record['uid']}: cannot complete an empty Milestone")
    for uid in members:
        feature = records[uid]
        require(feature["state"] == "accepted", f"{record['uid']}: {uid} still needs acceptance")
        require(
            uid in reviewed and reviewed[uid].blob == blob_hash(feature),
            f"{record['uid']}: review the accepted version of {uid} before completion",
        )


def progress(members, records):
    outstanding = [uid for uid in members if records[uid]["state"] != "accepted"]
    return dict(total=len(members), accepted=len(members) - len(outstanding), outstanding_ids=outstanding)


def summary(record):
    return dict(
        id=record["uid"],
        title=record["title"],
        state=record["state"],
        path=location(record, DOCS).as_posix(),
    )


def projection(record, graph):
    records = graph.records
    goal = graph.content[record["uid"]][0]
    ids = graph.targets("scope_members", record["uid"])
    counts = progress(ids, records)
    ready = record["state"] == "active" and bool(ids) and not counts["outstanding_ids"]
    return dict(
        **summary(record),
        goal=goal,
        **counts,
        ready_for_review=ready,
        features=[summary(records[uid]) for uid in ids],
    )


def checkout(root):
    return dict(
        revision=head(root),
        dirty=bool(git(root, "status", "--porcelain", "--untracked-files=all", "--", "docs")),
    )


def status(view):
    suffix = "ready for review" if view["ready_for_review"] else view["state"]
    return f"{view['accepted']} of {view['total']} accepted, {suffix}"


def display(root, graph, uid, as_json):
    records = graph.records
    require(uid in records and records[uid]["type"] == "milestone", f"unknown Milestone {uid}")
    record = records[uid]
    plans = [summary(records[node[0]]) for node in sorted(graph.sources("leading_milestone", uid))]
    view = dict(**projection(record, graph), **checkout(root), roadmaps=plans, approval=record["approval"])
    if as_json:
        print(json.dumps(view, indent=2, ensure_ascii=False))
        return
    print(f"Revision {view['revision'] or '(uncommitted)'}" + (" (local changes)" if view["dirty"] else ""))
    print(f"{uid} {view['title']} ({view['state']})  {view['path']}")
    print(view["goal"])
    print(status(view))
    for member in view["features"]:
        print(f"- {member['id']} {member['title']} ({member['state']})  {member['path']}")
    for plan in plans:
        print(f"Roadmap {plan['id']} {plan['title']}  {plan['path']}")
    if view["approval"]:
        print(f"Reviewed at {view['approval']['commit']}")
