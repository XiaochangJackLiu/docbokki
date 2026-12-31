"""Execution Markdown, explicit state changes and append-only verification observations."""

import re
from pathlib import PurePosixPath

from markdown_it.tree import SyntaxTreeNode

from .documents import MD, UID, headings, href_for, link_label, require
from .git import git, parent_revisions
from .ontology import RELATIONS


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def split(text, names):
    marks = headings(text)
    require(
        [(level, title) for _, level, title in marks] == [("##", title) for title in names],
        "expected sections in order: " + ", ".join("## " + n for n in names),
    )
    lines = text.split("\n")
    starts = [n for n, _, _ in marks] + [len(lines)]
    intro = "\n".join(lines[: starts[0]]).strip()
    require(
        any(t.type == "paragraph_open" and t.level == 0 for t in MD.parse(intro)), "expected opening prose"
    )
    return intro, {
        name: "\n".join(lines[starts[i] + 1 : starts[i + 1]]).strip() for i, name in enumerate(names)
    }


def target(node, label):
    require(node.type == "paragraph" and len(node.children) == 1, f"{label}: expected a bound link")
    children = node.children[0].children
    require(len(children) == 1 and children[0].type == "link", f"{label}: expected one bound link")
    uid = children[0].attrGet("title") or ""
    require(UID.fullmatch(uid), f"{label}: missing bound ID")
    return uid


def members(text, label, ordered=False):
    if not text:
        return []
    blocks = SyntaxTreeNode(MD.parse(text)).children
    expected = "ordered_list" if ordered else "bullet_list"
    require(len(blocks) == 1 and blocks[0].type == expected, f"{label}: expected one flat {expected}")
    result = []
    for item in blocks[0].children:
        require(len(item.children) == 1, f"{label}: expected one link per item")
        result.append(target(item.children[0], label))
    return result


def bound(record, index, uid, kind):
    require(uid in index and index[uid]["type"] == kind, f"expected a registered {kind}: {uid}")
    other = index[uid]
    return f'[{link_label(other["title"])}]({href_for(record, other)} "{uid}")'


def task(record):
    text = record["text"]
    names = ["Feature", "Prerequisites", "Check"]
    if any(title == "Handoff" for _, _, title in headings(text)):
        names.append("Handoff")
    action, parts = split(text, names)
    blocks = SyntaxTreeNode(MD.parse(parts["Feature"])).children
    require(len(blocks) == 1, "expected exactly one owning Feature")
    owner = target(blocks[0], "Feature")
    dependencies = members(parts["Prerequisites"], "Prerequisites")
    check = parts["Check"]
    require(nonempty(check), "expected a Check with an expected result")
    note = parts.get("Handoff", "")
    state = record["state"]
    reason = next_step = None
    if state in ("paused", "canceled"):
        pattern = r"Reason: ([^\n]+)" + (r"\n\nNext: ([^\n]+)" if state == "paused" else "")
        match = re.fullmatch(pattern, note)
        require(
            match and all(nonempty(v) for v in match.groups()),
            f"{state} requires a reason" + (" and next step" if state == "paused" else ""),
        )
        reason = match[1]
        if state == "paused":
            next_step = match[2]
    else:
        require(not note, "Handoff applies only to paused or canceled Tasks")
    return dict(
        action=action,
        feature=owner,
        prerequisites=dependencies,
        check=check,
        reason=reason,
        next_step=next_step,
    )


def body(text):
    """Exclude the transient handoff from the verification basis."""
    for line, _, heading in headings(text):
        if heading == "Handoff":
            return "\n".join(text.split("\n")[:line]).rstrip()
    return text.rstrip()


def basis(record):
    return record["title"], body(record["text"])


def create_task(record, index, args):
    require(len(args.feature) == 1, "Task requires exactly one --feature")
    owner = bound(record, index, args.feature[0], "feature")
    action, parts = split(record["text"], ["Check"])
    deps = "\n".join("- " + bound(record, index, uid, "task") for uid in args.depends_on)
    record["text"] = f"{action}\n\n## Feature\n\n{owner}\n\n## Prerequisites"
    if deps:
        record["text"] += "\n\n" + deps
    record["text"] += "\n\n## Check\n\n" + parts["Check"]
    record["evidence"] = []


def depend(record, index, args):
    require(record["state"] in ("open", "paused"), "edit prerequisites only while open or paused")
    uid = args.target
    require(uid != record["uid"], "self dependency")
    link = bound(record, index, uid, "task")
    parts = task(record)
    ids = parts["prerequisites"]
    if args.remove:
        require(uid in ids, f"no dependency on {uid}")
    else:
        require(uid not in ids, f"duplicate dependency {uid}")
    lines = record["text"].split("\n")
    marks = headings(record["text"])
    start, end = marks[1][0] + 1, marks[2][0]
    old = "\n".join(lines[start:end])
    blocks = SyntaxTreeNode(MD.parse(old)).children
    items = []
    marker = "-"
    if blocks:
        marker = blocks[0].markup
        for key, item in zip(ids, blocks[0].children, strict=True):
            if key != uid:
                items.append("\n".join(old.split("\n")[slice(*item.map)]).rstrip())
    if not args.remove:
        items.append(f"{marker} {link}")
    lines[start:end] = ["", *items, ""] if items else [""]
    record["text"] = "\n".join(lines)


def transition(record, args):
    paused = args.target == "paused"
    needs_reason = paused or args.target == "canceled"
    for value, needed, flag in [(args.reason, needs_reason, "--reason"), (args.next, paused, "--next")]:
        if needed:
            require(nonempty(value) and len(value.splitlines()) == 1, f"{args.target} requires {flag}")
        else:
            require(value is None, f"unexpected {flag}")
    record["text"] = body(record["text"])
    if needs_reason:
        record["text"] += "\n\n## Handoff\n\nReason: " + args.reason.strip()
        if paused:
            record["text"] += "\n\nNext: " + args.next.strip()


def observe(root, record, args):
    require(record["state"] == "in-progress", "verification requires an in-progress Task")
    require(args.stage == "verification" and args.note is None, "expected Task verification")
    require((args.command is None) != (args.procedure is None), "supply one command or procedure")
    attempt = dict(
        commit=git(root, "rev-parse", "--verify", "--end-of-options", args.commit + "^{commit}"),
        path=args.path,
        method="manual" if args.procedure is not None else "command",
        expected=args.expected,
        observed=args.observed,
        verdict=args.verdict,
    )
    if args.procedure is not None:
        attempt["procedure"] = args.procedure
    else:
        attempt["command"] = args.command
    record["evidence"].append(attempt)


def validate_attempt(root, item, tips):
    require(
        isinstance(item, dict) and item.get("method") in ("manual", "command"),
        "invalid verification method",
    )
    key = "command" if item["method"] == "command" else "procedure"
    require(
        set(item) == {"commit", "path", "method", key, "expected", "observed", "verdict"}
        and all(nonempty(v) for v in item.values())
        and item["verdict"] in ("passed", "failed"),
        "verification requires a command or procedure, expected and observed results and verdict",
    )
    sha, path = item["commit"], item["path"]
    require(
        re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", sha)
        and any(git(root, "merge-base", sha, tip) == sha for tip in tips),
        "expected a reachable verification commit",
    )
    file = PurePosixPath(path)
    require(
        not file.is_absolute()
        and ".." not in file.parts
        and file.as_posix() == path
        and path != "."
        and git(root, "cat-file", "-t", f"{sha}:{path}") == "blob",
        f"expected repository file {path} at {sha}",
    )


def validate_task(root, record):
    attempts = record["evidence"]
    skipped = record.get("invalidated_attempts", 0)
    require(
        isinstance(attempts, list) and type(skipped) is int and 0 <= skipped <= len(attempts),
        "invalid verification history",
    )
    if attempts:
        require(record["state"] != "open", "open Task cannot have verification attempts")
        tips = parent_revisions(root)
        for item in attempts:
            validate_attempt(root, item, tips)
    if record["state"] == "done":
        require(
            len(attempts) > skipped and attempts[-1]["verdict"] == "passed",
            "done requires the latest applicable verification to have passed",
        )


def preserve_task(old, current):
    uid = old["uid"]
    if old["state"] in ("done", "canceled"):
        require(old == current, f"{uid}: closed Task is immutable")
        return
    attempts = old["evidence"]
    if current is None:
        require(not attempts, f"{uid}: cannot remove verification history")
        return
    require(current["evidence"][: len(attempts)] == attempts, f"{uid}: preserve verification history")
    changed = basis(old) != basis(current)
    minimum = len(attempts) if changed else old.get("invalidated_attempts", 0)
    require(
        current.get("invalidated_attempts", 0) >= minimum,
        f"{uid}: prior attempts must be invalidated after edits",
    )


def blockers(graph, uid):
    satisfied = RELATIONS["prerequisites"]["satisfied_by"]
    return [key for key in graph.targets("prerequisites", uid) if graph.records[key]["state"] != satisfied]


def plan(record):
    objective, parts = split(record["text"], ["Steps"])
    return objective, members(parts["Steps"], "Steps", ordered=True)


def append_step(record, index, uid):
    require(record["state"] == "draft", "only a draft Plan can change order")
    _, steps = plan(record)
    require(uid not in steps, f"duplicate Step {uid}")
    link = bound(record, index, uid, "task")
    separator = "\n" if steps else "\n\n"
    record["text"] = record["text"].rstrip() + separator + f"{len(steps) + 1}. {link}"


def create_plan(record, index, args):
    require(not headings(record["text"]), "supply Plan rationale without Steps and use --task")
    record["text"] = record["text"].rstrip() + "\n\n## Steps"
    if args.task:
        record["text"] += "\n\n" + "\n".join(
            f"{i}. {bound(record, index, uid, 'task')}" for i, uid in enumerate(args.task, 1)
        )
