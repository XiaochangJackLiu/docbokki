"""One Feature and its cited sources, derived from a validated discovery snapshot."""

import json
import sys
from collections import Counter

from .discovery import RELATION_NAMES, backlinks, clean, field_lines, links
from .documents import MD, FrontLoader, require

ORDER = (
    "feature",
    "current_guide",
    "design",
    "decision",
    "architecture",
    "term",
    "milestone",
    "evidence",
    "other_guide",
    "citation",
)
LIMIT = 10
BYTE_LIMIT = 64 * 1024


def excerpt(text):
    return dict(excerpt=text[:400], truncated=len(text) > 400)


def record_row(page, category, via):
    record = page.record
    paragraph = next((t for t in MD.parse(record["text"]) if t.type == "paragraph_open"), None)
    start, end = paragraph.map if paragraph else (0, 0)
    introduction = "\n".join(record["text"].split("\n")[start:end])
    fields = field_lines(page)
    next(fields)  # Title
    body, _ = next(fields)
    return dict(
        category=category,
        id=record["uid"],
        state=record["state"],
        approval=record["approval"],
        title=record["title"],
        path=page.path,
        line=page.title_line + 1,
        excerpt_line=body + start + 1 if introduction else None,
        via=via,
        **excerpt(introduction),
    )


def edge(source, relation, target, path, line, direction="outgoing"):
    return dict(source=source, relation=relation, target=target, path=path, line=line, direction=direction)


def evidence_rows(page, graph):
    uid = page.record["uid"]
    nodes = graph.targets("feature_evidence", uid)
    if not nodes:
        return
    # Apply the same YAML merges as validation before reading original source marks.
    loader = FrontLoader("\n".join(page.lines[1 : page.start - 1]))
    try:
        front = loader.get_single_node()
        loader.construct_document(front)
        entries = next(value.value for key, value in front.value if key.value == "evidence")
    finally:
        loader.dispose()
    lines = [line + 1 for line, _ in field_lines(page)][2:]
    for node in nodes:
        _, i = node
        item = page.record["evidence"][i]
        entry = entries[i]
        line = entry.start_mark.line + 2
        command_line = next((k.start_mark.line + 2 for k, _ in entry.value if k.value == "command"), None)
        command = item.get("command")
        oversized = command is not None and len(command.encode("utf-8")) > 1024
        ((commit, path),) = graph.targets("evidence_file", node)
        key = f"{uid}#{i + 1}"
        yield dict(
            category="evidence",
            ordinal=i + 1,
            excerpt_line=lines[i],
            stage=item["stage"],
            path=page.path,
            line=line,
            commit=commit,
            file=path,
            command_line=command_line,
            command=None if oversized else command,
            command_omitted="over 1024 bytes" if oversized else None,
            via=[edge(uid, RELATION_NAMES["feature_evidence"], key, page.path, line)],
            **excerpt(item["note"]),
        )


def routes(by_id, graph, uid, incoming):
    """Only the Feature and its Designs can introduce secondary references."""
    paths = {}

    def consider(target, via):
        def rank(route):
            return len(route), [(step["path"], step["line"]) for step in route]

        if target not in paths or rank(via) < rank(paths[target]):
            paths[target] = via

    for row in incoming:
        source = row["id"]
        if row["relation"] in (
            RELATION_NAMES["design_feature_links"],
            RELATION_NAMES["scope_members"],
            RELATION_NAMES["documented_features"],
        ):
            consider(source, [edge(source, row["relation"], uid, row["path"], row["line"], "incoming")])

    designs = graph.sources("design_feature_links", uid)
    for source in [uid, *designs]:
        page = by_id[source]
        allowed = set(graph.targets("bound_links", source))
        for _, target, line, _, _ in links(page):
            if target not in allowed:
                continue
            if graph.records[target]["type"] not in ("decision", "architecture", "term") and not (
                source == uid and target in designs
            ):
                continue
            step = edge(source, RELATION_NAMES["bound_links"], target, page.path, line + 1)
            consider(target, [*paths.get(source, []), step])
    return paths


def collect(pages, graph, uid, warnings):
    require(
        uid in graph.records and graph.records[uid]["type"] == "feature",
        f"expected an existing Feature ID, got {clean(uid)}",
    )
    by_id = {p.record["uid"]: p for p in pages.values() if p.record}
    root = by_id[uid]
    yield record_row(root, "feature", [])
    incoming = backlinks(pages, graph, uid, warnings)["results"]
    for target, via in routes(by_id, graph, uid, incoming).items():
        page = by_id[target]
        kind = page.record["type"]
        if kind == "guide":
            kind = "current_guide" if page.record["state"] == "active" else "other_guide"
        yield record_row(page, kind, via)
    yield from evidence_rows(root, graph)
    for row in incoming:
        if row["relation"] == "citation":
            path, line = row["path"], row["line"]
            yield dict(
                category="citation",
                path=path,
                line=line,
                title=row["title"],
                via=[edge(path, "citation", uid, path, line, "incoming")],
                **excerpt(row["excerpt"]),
            )


def format_row(row):
    where = f"{row['path']}:{row['line']}"
    category = row["category"].replace("_", " ").title()
    if row["category"] == "evidence":
        yield f"{category} {row['ordinal']} ({row['stage']})  {where}"
        yield f"  Recorded file  {row['commit']}:{row['file']}"
        if row["command_line"] is not None:
            command = row["command"] or f"[omitted, {row['command_omitted']}]"
            yield f"  Recorded command  {row['path']}:{row['command_line']}  {command}"
    else:
        identity = f" {row['id']} [{row['state']}]" if "id" in row else ""
        yield f"{category}{identity}  {row['title']}  {where}"
        if receipt := row.get("approval"):
            yield f"  Reviewed  {receipt['commit']}  blob {receipt['blob']}"
    if row["excerpt"]:
        prefix = f"line {row['excerpt_line']}  " if row.get("excerpt_line") else ""
        yield "  " + prefix + row["excerpt"] + (" [truncated]" if row["truncated"] else "")
    for step in row["via"]:
        yield (
            f"  {step['direction']}  {step['source']} {step['relation']} {step['target']}"
            f"  {step['path']}:{step['line']}"
        )


def terminal(data):
    yield f"Revision {data['revision'] or '(uncommitted)'}" + (" (local changes)" if data["dirty"] else "")
    for row in data["results"]:
        yield ""
        yield from format_row(row)
    for warning in data["warnings"]:
        suffix = f":{warning['line']}" if "line" in warning else ""
        yield f"Warning {warning['code']} {warning['path']}{suffix}"
    for key, count in data["omitted"].items():
        yield f"Omitted {key} {count}"


def encode(data):
    machine = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    human = "".join(clean(line) + "\n" for line in terminal(data))
    return human.encode("utf-8"), machine.encode("utf-8")


def render(uid, rows, metadata):
    def order(row):
        return ORDER.index(row["category"]), row.get("ordinal") or row.get("id") or row["path"]

    results, omitted, counts = [], Counter(), Counter()
    for row in sorted(rows, key=order):
        key = row["category"]
        counts[key] += 1
        if counts[key] <= LIMIT:
            results.append(row)
        else:
            omitted[key] += 1
    warnings = sorted(metadata["warnings"], key=lambda w: (w["path"], w.get("line", 0), w["code"]))
    if len(warnings) > LIMIT:
        omitted["warnings"] = len(warnings) - LIMIT
        del warnings[LIMIT:]
    data = dict(metadata, target=uid, warnings=warnings, results=results, omitted=omitted)
    while True:
        pair = encode(data)
        if all(len(output) <= BYTE_LIMIT for output in pair):
            return pair
        if len(results) > 1:
            omitted[results.pop()["category"]] += 1
        elif warnings:
            warnings.pop()
            omitted["warnings"] += 1
        else:
            raise ValueError("Feature and required metadata exceed the 64 KiB context limit")


def display(snapshot, graph, args):
    pages = snapshot.pages(graph.records)
    rows = list(collect(pages, graph, args.target, snapshot.warnings))
    human, machine = render(args.target, rows, snapshot.finish())
    sys.stdout.buffer.write(machine if args.json else human)
