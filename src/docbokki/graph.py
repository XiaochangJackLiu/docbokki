"""Typed edges extracted from one snapshot. Never synthesize an authored backlink."""

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from urllib.parse import urlsplit

from . import execution, guide, milestone, roadmap
from .documents import body_fields, references, require, typed_title
from .ontology import RELATIONS, kinds, options


def bounds(node, binding, direction, limit, values):
    count = len(values)
    require(
        (not limit.startswith("1") or count > 0) and (limit.endswith("*") or count <= 1),
        f"{node}: {binding} expects {limit} {direction}, found {count}",
    )


class Graph:
    def __init__(self, records, version, primary=None):
        self.records = records
        self.enabled = kinds(version)
        self.nodes = {uid: r["type"] for uid, r in records.items()}
        self.edges = defaultdict(lambda: defaultdict(list))
        self.inverse = defaultdict(lambda: defaultdict(list))
        self.content = {}
        self.nodes["register"] = "register"
        if primary:
            self.add("primary_roadmap", "register", primary)
        for uid, record in records.items():
            require(record["type"] in self.enabled, f"{uid}: type disabled for register v{version}")
            self.extract(uid, record)
        for name, rule in RELATIONS.items():
            if rule["min_register"] <= version:
                self.check(name, rule)
            else:
                require(not self.edges.get(name), f"{name} requires register v{rule['min_register']}")

        for uid, record in records.items():
            if record["type"] == "task" and record["state"] in ("in-progress", "done"):
                blocked = execution.blockers(self, uid)
                require(not blocked, f"{uid}: unmet prerequisites {', '.join(blocked)}")

    def add(self, name, source, target, kind=None):
        if kind:
            self.nodes[target] = kind
        self.edges[name][source].append(target)

    def extract(self, uid, record):
        kind = record["type"]
        for target in record["links"]:
            if not typed_title(target, self.enabled):
                continue
            self.add("bound_links", uid, target)
            if kind == "design" and self.nodes.get(target) == "feature":
                self.add("design_feature_links", uid, target)
        for text in body_fields(record):
            for link in references(text)[0]:
                if not typed_title(link.target, self.enabled) and not urlsplit(link.href).scheme:
                    self.add("local_links", uid, ("file", uid, link.href), "resource")
        if record["approval"]:
            plan = kind == "plan"
            self.add(
                "plan_approval" if plan else "record_approval",
                uid,
                (uid, "approval"),
                "plan_receipt" if plan else "receipt",
            )
        for url in record.get("pull_requests", []):
            self.add("pull_requests", uid, url, "pull_request")
        for i, item in enumerate(record.get("evidence", [])):
            task = kind == "task"
            node = (uid, i)
            self.add(
                "task_evidence" if task else "feature_evidence",
                uid,
                node,
                "attempt" if task else "evidence",
            )
            self.add(
                "attempt_file" if task else "evidence_file",
                node,
                (item["commit"], item["path"]),
                "file_revision",
            )
        if kind == "plan":
            objective, steps = execution.plan(record)
            self.content[uid] = objective
            for step in steps:
                self.add("steps", uid, step)
        if kind == "task":
            parts = execution.task(record)
            self.content[uid] = parts
            self.add("owning_feature", uid, parts["feature"])
            for other in parts["prerequisites"]:
                self.add("prerequisites", uid, other)
        if kind == "roadmap":
            sections = roadmap.sections(record["text"])
            self.content[uid] = sections
            for section in sections:
                for i, outcome in enumerate(section["outcomes"]):
                    node = (uid, section["name"], i)
                    self.add("roadmap_outcomes", uid, node, "outcome")
                    if target := outcome["milestone_id"]:
                        self.add("leading_milestone", node, target)
        if kind == "guide":
            for feature in guide.parse(record):
                self.add("documented_features", uid, feature)
        if kind == "milestone":
            self.content[uid] = milestone.parse(record)
            for member in self.content[uid][1]:
                self.add("scope_members", uid, member)

    def targets(self, binding, uid):
        return self.edges[binding].get(uid, [])

    def sources(self, binding, uid):
        return self.inverse[RELATIONS[binding]["inverse"]].get(uid, [])

    def check(self, name, rule):
        def accepts(side, kind):
            allowed = options(rule[side])
            return kind in allowed or ("record" in allowed and kind in self.enabled)

        edges = self.edges[name]
        inverse = self.inverse[rule["inverse"]]
        for source, targets in edges.items():
            require(accepts("from", self.nodes[source]), f"{source}: wrong source for {name}")
            seen = set()
            for target in targets:
                require(
                    accepts("to", self.nodes.get(target)),
                    f"{source}: wrong or missing {name} target {target}",
                )
                require(not rule.get("forbid_self") or source != target, f"{source}: self {name}")
                require(
                    not rule.get("unique") or target not in seen,
                    f"{source}: duplicate {name} target {target}",
                )
                seen.add(target)
                if rule.get("owner") == "both":
                    require(
                        source in self.records[target]["links"],
                        f"{source} and {target}: missing reciprocal link",
                    )
            for target in seen:
                inverse[target].append(source)
            if not rule.get("ordered"):
                edges[source] = list(dict.fromkeys(targets))
        for uid, kind in self.nodes.items():
            if accepts("from", kind):
                bounds(uid, name, "targets", rule["targets"], set(edges.get(uid, ())))
            if accepts("to", kind):
                sources = inverse.get(uid, ())
                bounds(uid, name, "sources", rule["sources"], sources)
                if rule.get("owner") == "both":
                    require(
                        all(
                            t in sources
                            for t in self.records[uid]["links"]
                            if accepts("from", self.nodes.get(t))
                        ),
                        f"{uid}: missing reciprocal link",
                    )
        if rule.get("acyclic"):
            try:
                TopologicalSorter(edges).prepare()
            except CycleError as exc:
                raise ValueError(f"{name} cycle: {' -> '.join(exc.args[1])}") from exc
