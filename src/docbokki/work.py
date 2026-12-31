"""Render Task, Plan and next-action projections from a single validated graph."""

import json

from .documents import require
from .execution import blockers
from .milestone import checkout, summary


def task_view(graph, uid):
    records = graph.records
    record = records[uid]
    parts = graph.content[uid]
    unmet = blockers(graph, uid)
    reasons = []
    for other in unmet:
        task = records[other]
        handoff = graph.content[other]
        reasons.append(
            dict(
                **summary(task),
                reason=handoff["reason"] or task["state"],
                next_step=handoff["next_step"],
                latest_attempt=task["evidence"][-1]
                if len(task["evidence"]) > task.get("invalidated_attempts", 0)
                else None,
            )
        )
    return dict(
        **summary(record),
        **parts,
        owner=summary(records[parts["feature"]]),
        evidence=record["evidence"],
        invalidated_attempts=record.get("invalidated_attempts", 0),
        blocked=bool(unmet),
        blocked_by=unmet,
        blockers=reasons,
        available=record["state"] == "open" and not unmet,
        dependent_ids=sorted(graph.sources("prerequisites", uid)),
        plan_ids=sorted(graph.sources("steps", uid)),
    )


def select(graph, plan_id, feature_id):
    records = graph.records
    result = {}
    active = True
    if plan_id is not None:
        require(plan_id in records and records[plan_id]["type"] == "plan", f"unknown Plan {plan_id}")
        plan = records[plan_id]
        ids = graph.targets("steps", plan_id)
        result.update(summary(plan), objective=graph.content[plan_id], steps=ids, approval=plan["approval"])
        active = plan["state"] == "active"
    elif feature_id is not None:
        require(
            feature_id in records and records[feature_id]["type"] == "feature",
            f"unknown Feature {feature_id}",
        )
        ids = sorted(graph.sources("owning_feature", feature_id))
        result["feature"] = summary(records[feature_id])
    else:
        ids = sorted(uid for uid, record in records.items() if record["type"] == "task")
    tasks = [task_view(graph, uid) for uid in ids]
    result["tasks"] = tasks
    result["blocked"] = [
        dict(
            id=t["id"],
            blocked_by=t["blocked_by"],
            reason=", ".join(
                f"{b['id']} {b['state']}" + (f" ({b['reason']})" if b["reason"] != b["state"] else "")
                for b in t["blockers"]
            ),
        )
        for t in tasks
        if t["blocked_by"] and t["state"] not in ("done", "canceled")
    ]
    for key in ("paused", "in-progress", "canceled", "done"):
        result[key.replace("-", "_")] = [t["id"] for t in tasks if t["state"] == key]
    result["next_task_id"] = next((t["id"] for t in tasks if active and t["available"]), None)
    if not active:
        reason = "Draft preview" if plan["state"] == "draft" else "Retired Plan history"
    elif not tasks:
        reason = "Empty selection"
    elif result["next_task_id"]:
        reason = "First available Task"
    else:
        reasons = [
            label
            for key, label in (
                ("paused", "Awaiting resumption"),
                ("in_progress", "In progress"),
                ("blocked", "Blocked"),
                ("canceled", "Includes canceled work"),
            )
            if result[key]
        ]
        reason = ", ".join(reasons) or "All Tasks done"
    result["reason"] = reason
    return result


def show_task(t):
    print(f"{t['id']} {t['title']} ({t['state']})  {t['path']}")
    print(f"  Feature: {t['feature']} {t['owner']['title']}  {t['owner']['path']}")
    print(f"  Action: {t['action']}\n  Check: {t['check']}")
    for field, title in (
        ("prerequisites", "Prerequisites"),
        ("dependent_ids", "Dependents"),
        ("plan_ids", "Plans"),
    ):
        if t[field]:
            print(f"  {title}: {', '.join(t[field])}")
    for b in t["blockers"]:
        print(f"  Blocked by {b['id']} ({b['state']}) {b['reason']}  {b['path']}")
        if latest := b["latest_attempt"]:
            print(
                f"    Last check: {latest['verdict']} — {latest['observed']} ({latest['commit']}:{latest['path']})"
            )
        if b["next_step"]:
            print(f"    Next step: {b['next_step']}")
    if t["reason"]:
        print(f"  Reason: {t['reason']}")
    if t["next_step"]:
        print(f"  Next step: {t['next_step']}")
    for i, item in enumerate(t["evidence"]):
        invalid = " (invalidated)" if i < t["invalidated_attempts"] else ""
        print(f"  {item['verdict']}{invalid} {item['commit']}:{item['path']}")
        print(f"  {item['method']}: {item.get('command') or item['procedure']}")
        print(f"  Expected: {item['expected']}\n  Observed: {item['observed']}")


def display(root, graph, args):
    data = checkout(root)
    single = args.action == "task"
    if single:
        require(
            args.uid in graph.records and graph.records[args.uid]["type"] == "task",
            f"unknown Task {args.uid}",
        )
        data.update(task_view(graph, args.uid))
    else:
        data.update(
            select(graph, args.uid if args.action == "plan" else args.plan, getattr(args, "feature", None))
        )
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print(f"Revision {data['revision'] or '(uncommitted)'}" + (" (local changes)" if data["dirty"] else ""))
    if single:
        show_task(data)
        return
    if "steps" in data:
        print(f"{data['id']} {data['title']} ({data['state']})  {data['path']}\n{data['objective']}")
    if "feature" in data:
        feature = data["feature"]
        print(f"{feature['id']} {feature['title']}  {feature['path']}")
    print(f"Next: {data['next_task_id'] or 'none'} — {data['reason']}")
    for group in ("paused", "in_progress", "canceled"):
        if data[group]:
            print(f"{group.replace('_', ' ').capitalize()}: {', '.join(data[group])}")
    for item in data["tasks"]:
        show_task(item)
