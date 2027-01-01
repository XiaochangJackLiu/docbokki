"""Maintain the docbokki register in the current Git worktree."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path, PurePosixPath

from . import context, discovery, execution, guide, milestone, roadmap, work
from .documents import (
    DOCS,
    SLUG,
    UID,
    add_reference,
    decode,
    derived_ids,
    document_ids,
    encoded,
    filename,
    formal_name,
    href_for,
    kind_of,
    location,
    make_slug,
    path_uid,
    references,
    require,
    validate_references,
)
from .git import git, parent_revisions
from .graph import Graph
from .identity import (
    allocate,
    blob_record,
    checked_parents,
    collisions,
    compatible,
    history,
    preserve_approval,
    revision,
    validate_branch_links,
)
from .locking import locked
from .ontology import DRAFT, REVIEW_FROM, REVIEWED_STATES, REVISIONED, STATES
from .project import (
    ATTRIBUTES,
    CONFIG,
    INDEX,
    MILESTONE_RULE,
    discover,
    folders,
    has_lf_rules,
    initialize,
    lf_guidance,
    planning_config,
    planning_selection,
    read_scaffold,
    register_version,
    relocated_descendant,
    render_index,
    validate_scaffold,
    verify_relocation_merge,
)
from .staged import read_staged
from .transactions import apply_changes, journal_path, recover

PR = re.compile(r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/pull/[1-9][0-9]*")
COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
FEATURE_FIELDS = {"pull_requests", "evidence"}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def read_all(root, register, read_file=Path.read_bytes):
    index = {}
    base = root / register
    require(not base.is_symlink(), f"{register} cannot be a symlink")
    version = register_version(read_scaffold(root, register), register)
    for folder_name in folders(version):
        folder = base / folder_name
        require(not folder.is_symlink(), f"unexpected symlink at {folder.name}")
        require(not folder.exists() or folder.is_dir(), f"expected directory {folder}")
        if not folder.exists():
            continue
        for entry in sorted(folder.iterdir()):
            if entry.name.startswith(".docbokki-tmp-") or (
                register == DOCS and not formal_name(entry.name, version)
            ):
                continue
            require(not entry.is_symlink(), f"unexpected symlink at {entry.name}")
            if folder_name == "features":
                require(
                    UID.fullmatch(entry.name) and entry.name.startswith("F-") and entry.is_dir(),
                    f"invalid feature directory {entry.name}",
                )
                candidates = [p for p in entry.iterdir() if p.name == "record.json" or formal_name(p.name)]
                require(
                    any(path_uid(str(p.relative_to(root))) == entry.name for p in candidates),
                    f"{entry.name}: missing formal Feature",
                )
            else:
                candidates = [entry]
            for path in candidates:
                require(
                    path.suffix != ".json",
                    "unsupported legacy JSON register; see the pre-release Git history",
                )
                uid = path_uid(str(path.relative_to(root)))
                require(
                    uid and uid not in index,
                    f"invalid or duplicate record {path.name}",
                )
                require(not path.is_symlink() and path.is_file(), f"invalid file for {uid}")
                data = read_file(path)
                if data.startswith(b"---\r\n"):
                    raise ValueError(
                        f"CRLF in {path.relative_to(root).as_posix()}; {lf_guidance(register)}"
                    )
                record = decode(data)
                require(
                    record.get("uid") == uid
                    and record.get("type") == kind_of(uid)
                    and isinstance(record.get("slug"), str)
                    and root / location(record, register) == path,
                    f"{uid}: filename and front matter disagree",
                )
                if record.get("approval") is not None or (
                    record.get("type") == "task" and record.get("state") in ("done", "canceled")
                ):
                    require(
                        data == encoded(record),
                        f"{uid}: approved file bytes changed"
                        if record.get("approval")
                        else f"{uid}: closed Task bytes changed",
                    )
                index[uid] = record
    for record in index.values():
        validate(root, record, index, register, version)
    return index


def validate_evidence(root, evidence):
    require(isinstance(evidence, dict), "invalid evidence")
    stage = evidence.get("stage")
    require(stage in ("delivery", "acceptance"), "unknown evidence stage")
    fields = {"stage", "commit", "path", "note"}
    if stage == "acceptance":
        fields.add("command")
        require(nonempty(evidence.get("command")), "acceptance requires the command that was run")
    require(evidence.keys() == fields and nonempty(evidence["note"]), "invalid evidence fields")
    sha, path = evidence["commit"], evidence["path"]
    require(isinstance(sha, str) and COMMIT.fullmatch(sha), "expected a full commit ID")
    require(
        nonempty(path)
        and not PurePosixPath(path).is_absolute()
        and ".." not in path.split("/")
        and str(PurePosixPath(path)) == path
        and path != ".",
        "expected a repository-relative file path",
    )
    require(git(root, "cat-file", "-t", sha) == "commit", "evidence must reference a commit")
    require(git(root, "cat-file", "-t", f"{sha}:{path}") == "blob", f"no file {path} in {sha}")


def unique_strings(values):
    return isinstance(values, list) and all(nonempty(v) for v in values) and len(set(values)) == len(values)


def validate_legacy_source(root, record, source):
    require(record["type"] in ("feature", "decision", "term"), "unexpected historical migration source")
    require(
        isinstance(source, dict)
        and source.keys() == {"commit", "blob"}
        and all(isinstance(v, str) and COMMIT.fullmatch(v) for v in source.values()),
        "invalid migration source",
    )
    commit, blob = source["commit"], source["blob"]
    original = blob_record(root, blob)
    require(
        original.get("schema") == 2
        and original.get("type") == record["type"]
        and original.get("uid") == record["uid"],
        "migration source identity mismatch",
    )
    path = filename(record["uid"]).as_posix()
    # Historical registers store schema-2 documents at their canonical path.
    entry = git(root, "--literal-pathspecs", "ls-tree", commit, "--", path)
    if not entry:
        # A SHA-256 import keeps the old JSON out of the live register. Require
        # a regular blob at the exact archived path in a native ancestor commit.
        require(
            len(commit) == len(blob) == 64 and git(root, "merge-base", commit, "HEAD") == commit,
            "archived migration source must be a native ancestor",
        )
        path = f"history/schema-2/{path}.snapshot"
        entry = git(root, "--literal-pathspecs", "ls-tree", commit, "--", path)
    require(
        entry in (f"100644 blob {blob}\t{path}", f"100755 blob {blob}\t{path}"),
        "migration source does not match historical JSON",
    )


def validate(root, record, index, register, version, *, staged_file=None):
    kind = record["type"]
    fields = {"schema", "type", "uid", "slug", "title", "text", "links", "state", "approval"}
    if kind == "feature":
        fields |= FEATURE_FIELDS
    if kind == "task":
        fields.add("evidence")
        if "invalidated_attempts" in record:
            fields.add("invalidated_attempts")
    if "migrated_from" in record:
        fields.add("migrated_from")
        validate_legacy_source(root, record, record["migrated_from"])
    require(
        record.keys() == fields and type(record["schema"]) is int and record["schema"] == 3,
        "invalid schema",
    )
    require(
        nonempty(record["title"])
        and "\n" not in record["title"]
        and "\r" not in record["title"]
        and nonempty(record["text"]),
        "expected a one-line title and nonempty Markdown body",
    )
    require(
        isinstance(record["slug"], str) and len(record["slug"]) <= 40 and SLUG.fullmatch(record["slug"]),
        "slug must be 1–40 lowercase ASCII letters, digits and single hyphens",
    )

    def local_file(relative):
        path = (root / relative).resolve()
        return path.is_relative_to(root) and path.is_file()

    if kind == "task":
        execution.validate_task(root, record)
    if kind == "roadmap":
        require(
            not any(target.startswith("M-") for target in derived_ids(record["title"])),
            "place Milestone links in Roadmap outcomes",
        )
        roadmap.sections(record["text"])
    if kind == "milestone":
        milestone.parse(record)
    validate_references(record, index, staged_file or local_file, register, version)
    state = record["state"]
    require(isinstance(state, str) and state in STATES[kind], "invalid state")
    validate_approval(root, record, register)
    if kind == "milestone" and state == "completed":
        reviewed = history(root, record["approval"]["commit"])
        milestone.verify_completion(
            record, index, reviewed, lambda feature: git_blob(root, encoded(feature))
        )
    if kind != "feature":
        return
    prs = record["pull_requests"]
    require(
        unique_strings(prs) and all(PR.fullmatch(url) for url in prs), "expected a GitHub pull request URL"
    )
    require(isinstance(record["evidence"], list), "expected a list of evidence")
    for item in record["evidence"]:
        validate_evidence(root, item)
    stages = {item["stage"] for item in record["evidence"]}
    if state in ("delivered", "accepted"):
        require("delivery" in stages, "delivery requires committed delivery evidence")
    if state == "accepted":
        require(
            "acceptance" in stages, "acceptance requires a verification command and its observed result"
        )


def validate_approval(root, record, register):
    kind = record["type"]
    receipt = record["approval"]
    if record["state"] not in REVIEWED_STATES[kind]:
        require(receipt is None, "unexpected approval on an unreviewed version")
        return
    require(
        isinstance(receipt, dict)
        and receipt.keys() == {"commit", "blob"}
        and all(isinstance(v, str) and COMMIT.fullmatch(v) for v in receipt.values()),
        "missing version approval",
    )
    commit = receipt["commit"]
    tips = parent_revisions(root)
    ancestors = [
        tip
        for tip in tips
        if subprocess.run(
            ["git", "-C", root, "merge-base", "--is-ancestor", commit, tip], capture_output=True
        ).returncode
        == 0
    ]
    require(ancestors, "approval revision must be an ancestor")
    reviewed = history(root, commit).get(record["uid"])
    lineage = [
        entry
        for tip in ancestors
        if (entry := history(root, tip).get(record["uid"])) and reviewed and entry.birth == reviewed.birth
    ]
    require(lineage, "missing reviewed allocation in this lineage")
    if kind in ("plan", "guide"):
        # Even a byte-identical draft needs a new receipt after a committed reopening.
        require(
            all(entry.prior_reviews <= reviewed.prior_reviews for entry in lineage),
            f"review the reopened {kind.title()} revision",
        )
    path = location(record, reviewed.register)
    blob = git(root, "rev-parse", "--verify", f"{commit}:{path.as_posix()}")
    require(receipt["blob"] == blob, "approval blob does not match the recorded Git revision")
    candidate = dict(record, state=REVIEW_FROM[kind], approval=None)
    require(
        candidate == blob_record(root, blob) and git_blob(root, encoded(candidate)) == blob,
        f"{record['uid']}: current content differs from the exact reviewed version",
    )


def git_blob(root, data):
    return (
        subprocess.run(
            ["git", "-C", root, "hash-object", "--stdin"], input=data, capture_output=True, check=True
        )
        .stdout.decode()
        .strip()
    )


def write_file(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".docbokki-tmp-", delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write_counter(path, counts):
    write_file(path, (json.dumps(counts) + "\n").encode())


def record_bytes(record):
    data = encoded(record)
    require(decode(data) == record, "document does not round-trip; check reserved headings and metadata")
    return data


def parse_args():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", action="version", version="docbokki " + version("docbokki"))
    cmds = cli.add_subparsers(dest="action", required=True)
    init = cmds.add_parser("init", help="initialize a register in the current Git worktree root")
    init.add_argument("--dry-run", action="store_true", help="preview the scaffold without writing files")
    upgrades = init.add_mutually_exclusive_group()
    upgrades.add_argument(
        "--guides", action="store_true", help="enable Guide records in an existing docs/ register"
    )
    upgrades.add_argument(
        "--execution",
        action="store_true",
        help="enable Plan and Task records in an existing docs/ register",
    )
    upgrades.add_argument(
        "--planning", action="store_true", help="enable Roadmaps in an existing docs/ register"
    )
    plan = cmds.add_parser("roadmap", help="read a plan or select the primary Roadmap")
    plan.add_argument("uid", nargs="?", metavar="ID|primary")
    plan.add_argument("selection", nargs="?", metavar="ID")
    plan.add_argument("--json", action="store_true", help="show ordered outcomes and Git revision")
    goal = cmds.add_parser("milestone", help="inspect scope, accepted Features and readiness")
    goal.add_argument("uid")
    goal.add_argument("--json", action="store_true")
    for name in ("plan", "task"):
        detail = cmds.add_parser(name, help=f"inspect a {name.title()} and its handoff")
        detail.add_argument("uid")
        detail.add_argument("--json", action="store_true")
    upcoming = cmds.add_parser("next", help="recommend available work without claiming it")
    selector = upcoming.add_mutually_exclusive_group()
    selector.add_argument("--feature", metavar="ID")
    selector.add_argument("--plan", metavar="ID")
    upcoming.add_argument("--json", action="store_true")
    sources = cmds.add_parser(
        "context", help="explain a Feature with cited sources and historical evidence"
    )
    sources.add_argument("target", metavar="FEATURE")
    sources.add_argument("--json", action="store_true")
    search = cmds.add_parser("search", help="find text in records and tracked Markdown pages")
    search.add_argument("query")
    search.add_argument("--json", action="store_true")
    backlinks = cmds.add_parser("backlinks", help="show incoming links to a record ID or a Markdown path")
    backlinks.add_argument("target", metavar="ID_OR_PATH")
    backlinks.add_argument("--json", action="store_true")
    new = cmds.add_parser("new", help="register a formal document")
    new.add_argument("type", choices=STATES)
    new.add_argument(
        "--feature",
        metavar="ID",
        action="append",
        default=[],
        help="affected Feature for a Design, Milestone, Guide or Task",
    )
    new.add_argument("--depends-on", action="append", default=[], metavar="TASK")
    new.add_argument(
        "--task", action="append", default=[], metavar="ID", help="ordered Plan step, repeatable"
    )
    new.add_argument("--title", required=True)
    new.add_argument("--slug", help="immutable short name, e.g. offline-install")
    content = new.add_mutually_exclusive_group(required=True)
    content.add_argument("--text")
    content.add_argument("--body-file", type=Path, help="read Markdown from a UTF-8 file")
    edit = cmds.add_parser("edit", help="revise the title or text of an open record")
    edit.add_argument("uid")
    edit.add_argument("--title")
    content = edit.add_mutually_exclusive_group()
    content.add_argument("--text")
    content.add_argument("--body-file", type=Path)
    state = cmds.add_parser("state", help="advance a record along its lifecycle")
    state.add_argument("uid")
    state.add_argument("target")
    state.add_argument("--reason")
    state.add_argument("--next")
    dependency = cmds.add_parser("depend", help="make a Task depend on a prerequisite Task")
    dependency.add_argument("uid")
    dependency.add_argument("target", metavar="PREREQUISITE")
    dependency.add_argument("--remove", action="store_true")
    state.add_argument(
        "--replace-primary",
        metavar="ID",
        help="active successor when reopening or retiring the primary Roadmap",
    )
    state.add_argument(
        "--reviewed", metavar="REV", help="commit containing the exact candidate you reviewed"
    )
    link = cmds.add_parser("link", help="link another formal document, or attach a GitHub PR to a feature")
    link.add_argument("uid")
    link.add_argument("target")
    evidence = cmds.add_parser("evidence", help="record a committed artifact or a verification result")
    evidence.add_argument("uid")
    evidence.add_argument("stage", choices=["delivery", "acceptance", "verification"])
    evidence.add_argument("--commit", required=True)
    evidence.add_argument("--path", required=True)
    evidence.add_argument("--note")
    method = evidence.add_mutually_exclusive_group()
    method.add_argument("--command")
    method.add_argument("--procedure")
    evidence.add_argument("--expected")
    evidence.add_argument("--observed")
    evidence.add_argument("--verdict", choices=["failed", "passed"])
    show = cmds.add_parser("show", help="print the Markdown document or its machine projection")
    show.add_argument("uid")
    show.add_argument("--json", action="store_true")
    listing = cmds.add_parser("list", help="list records and states")
    listing.add_argument("--markdown", action="store_true", help="print the generated Markdown index")
    check = cmds.add_parser("check", help="validate the register, links and committed evidence")
    check.add_argument(
        "--staged", action="store_true", help="validate the proposed Git index without changing files"
    )
    merge = cmds.add_parser("check-merge", help="check incoming Git lineage for conflicting allocations")
    merge.add_argument("incoming")
    repair = cmds.add_parser("renumber-draft", help="repair a collision on this unmerged draft branch")
    repair.add_argument("uid")
    repair.add_argument("--against", required=True, metavar="REV")
    return cli.parse_args()


def add_open_link(source, target):
    if source["type"] == "guide":
        guide.append(source, target)
        return
    if source["type"] == "plan" and target["type"] == "task":
        execution.append_step(source, {target["uid"]: target}, target["uid"])
        return
    if source["type"] == "milestone":
        milestone.add_member(source, target)
        return
    if target["uid"] in source["links"]:
        return
    require(
        source["state"] == DRAFT[source["type"]]
        or (source["type"] == "feature" and source["state"] in ("active", "delivered")),
        f"{source['uid']}: expected an open source document",
    )
    add_reference(source, target)


def change(root, args, record, ours, index, register):
    kind, state = record["type"], record["state"]
    if kind in REVISIONED and state == "draft" and record["uid"] in ours:
        previous = blob_record(root, ours[record["uid"]].blob)
        require(previous["state"] != "active", "commit the reopened revision before editing")
    if args.action == "depend":
        require(kind == "task", "depend requires a Task")
        execution.depend(record, index, args)
        return
    if args.action == "evidence":
        if kind == "task":
            execution.observe(root, record, args)
            return
        require(
            args.stage != "verification"
            and args.note is not None
            and all(v is None for v in (args.procedure, args.expected, args.observed, args.verdict)),
            "Feature evidence requires --note and delivery or acceptance",
        )
    if args.action == "state":
        require(args.target in STATES[kind][state], f"invalid transition {state} -> {args.target}")
        if kind == "task":
            execution.transition(record, args)
        else:
            require(args.reason is None and args.next is None, "--reason and --next apply to Tasks")
        approving = state == REVIEW_FROM[kind] and args.target in REVIEWED_STATES[kind]
        if approving:
            require(args.reviewed, "review the committed candidate and supply --reviewed REV")
            commit = revision(root, args.reviewed)
            require(
                git(root, "merge-base", commit, "HEAD") == commit,
                "reviewed revision must be in local ancestry",
            )
            uid = record["uid"]
            reviewed = history(root, commit)
            require(
                uid in reviewed and uid in ours and reviewed[uid].birth == ours[uid].birth,
                f"{uid}: reviewed version must belong to this allocation",
            )
            if kind in ("plan", "guide"):
                require(
                    reviewed[uid].prior_reviews == ours[uid].prior_reviews,
                    f"review the reopened {kind.title()} revision",
                )
            path = location(record, register)
            reviewed_path = location(record, reviewed[uid].register)
            blob = git(root, "rev-parse", "--verify", f"{commit}:{reviewed_path.as_posix()}")
            require(
                git_blob(root, (root / path).read_bytes()) == blob,
                "working file differs from reviewed bytes",
            )
            record["approval"] = {"commit": commit, "blob": blob}
        else:
            require(args.reviewed is None, "--reviewed applies only to an approval transition")
        if kind in REVISIONED and args.target == "draft":
            require(
                record["uid"] in ours and blob_record(root, ours[record["uid"]].blob) == record,
                "commit the active receipt before opening a revision",
            )
            record["approval"] = None
        record["state"] = args.target
    elif args.action == "edit":
        require(
            state == DRAFT[kind]
            or (kind == "task" and state == "paused")
            or (kind in ("feature", "milestone") and state == "active"),
            f"content is closed in {state}",
        )
        require(args.title is not None or args.text is not None, "supply --title or --text")
        for field in ("title", "text"):
            if getattr(args, field) is not None:
                record[field] = getattr(args, field)
    else:
        if args.action == "link" and not PR.fullmatch(args.target):
            require(
                state == DRAFT[kind]
                or (kind == "milestone" and state == "active")
                or (kind == "feature" and state in ("active", "delivered")),
                "expected an open source document",
            )
            if kind == "roadmap":
                require(
                    not args.target.startswith("M-"),
                    "Place a bound Milestone link at the start of an outcome with edit --body-file",
                )
            require(
                args.target in index and args.target != record["uid"],
                "expected a different registered target",
            )
            add_open_link(record, index[args.target])
            return
        require(kind == "feature" and state != "accepted", "expected an open feature")
        if args.action == "link":
            entries = record["pull_requests"]
            item = args.target
        else:
            sha = git(root, "rev-parse", "--verify", "--end-of-options", args.commit + "^{commit}")
            item = {"stage": args.stage, "commit": sha, "path": args.path, "note": args.note}
            if args.command is not None:
                item["command"] = args.command
            entries = record["evidence"]
        if item not in entries:
            entries.append(item)


def renumber(root, uid, index, ours, incoming, register, primary, version):
    require(uid in collisions(ours, incoming), f"{uid} has no independent allocation on both branches")
    record = index[uid]
    kind = record["type"]
    require(record["state"] == DRAFT[kind], f"{uid}: only an initial-state draft can be renumbered")
    require(not ours[uid].ever_reviewed, f"{uid}: previously approved ID cannot be renumbered")
    require(
        not git(root, "status", "--porcelain", "--untracked-files=all"),
        "repair requires a clean worktree to inspect references on the owning branch",
    )
    if "migrated_from" in record:
        original = blob_record(root, record["migrated_from"]["blob"])
        require(original.get("approval") is None, f"{uid}: previously approved ID cannot be renumbered")
    affected = [r for r in index.values() if uid in r.get("links", [])]
    for ref in affected:
        require(
            ref["state"] == DRAFT[ref["type"]], f"{ref['uid']}: non-draft link requires human resolution"
        )
    # Only structured links have unambiguous machine-rewritable semantics.
    for ref in index.values():
        prose = [ref["title"], json.dumps(ref.get("evidence", []), ensure_ascii=False)]
        require(
            not any(uid in value for value in prose),
            f"{ref['uid']}: free-text reference to {uid} requires human resolution",
        )
    mentions = subprocess.run(
        ["git", "-C", root, "grep", "-Ilz", "-F", "-e", uid, "HEAD", "--", "."], capture_output=True
    )
    require(mentions.returncode in (0, 1), "cannot inspect tracked references")
    canonical = {location(r, register).as_posix() for r in index.values()}
    if (root / register / CONFIG).exists():
        canonical.add((register / INDEX).as_posix())  # Its contents were verified against the register.
    for matched in mentions.stdout.decode(errors="surrogateescape").split("\0"):
        path = matched.removeprefix("HEAD:")
        require(not path or path in canonical, f"{path}: reference to {uid} requires human resolution")
    if kind == "feature":
        directory = (root / location(record, register)).parent
        require(
            list(directory.iterdir()) == [root / location(record, register)],
            f"{uid}: additional files require human resolution",
        )
    new = allocate(root, kind, index.keys() | incoming.keys(), write_counter)
    replacement = dict(record, uid=new)
    changes = {}
    for ref in affected:
        before = f'({href_for(ref, record)} "{uid}")'
        after = f'({href_for(ref, replacement)} "{new}")'
        count = sum(link.target == uid for link in references(ref["text"])[0])
        require(
            count and ref["text"].count(before) == count,
            f"{ref['uid']}: ambiguous link syntax requires human resolution",
        )
        path = location(ref, register)
        original = (root / path).read_bytes()
        ref["text"] = ref["text"].replace(before, after)
        ref["links"] = document_ids(ref)
        changes[path] = (original, record_bytes(ref))
    old = location(record, register)
    changes[old] = ((root / old).read_bytes(), None)
    changes[location(replacement, register)] = (None, record_bytes(replacement))
    del index[uid]
    index[new] = replacement
    Graph(index, version, primary)
    for ref in index.values():
        validate(root, ref, index, register, version)
    if (root / register / CONFIG).exists():
        path = register / INDEX
        changes[path] = ((root / path).read_bytes(), render_index(index, register, primary))
    apply_changes(root, changes)
    print(f"{uid} -> {new}")


def publish(root, register, scaffold, index, changes, primary):
    config, listing = register / CONFIG, register / INDEX
    Graph(index, register_version(scaffold, register), primary)
    if config in scaffold:
        proposed = {listing: render_index(index, register, primary)}
        if register_version(scaffold, register) >= 3:
            proposed[config] = planning_config(primary, register_version(scaffold, register))
            attr = register / ATTRIBUTES
            if any(r["type"] == "milestone" for r in index.values()) and not has_lf_rules(
                scaffold[attr], planning=True, milestones=True
            ):
                proposed[attr] = (
                    scaffold[attr] + (b"" if scaffold[attr].endswith(b"\n") else b"\n") + MILESTONE_RULE
                )
        validate_scaffold(scaffold | proposed, index, register)
        for path, data in proposed.items():
            if data != scaffold[path]:
                changes[path] = (scaffold[path], data)
    if changes:
        apply_changes(root, changes)


def main():
    args = parse_args()
    if getattr(args, "body_file", None):
        args.text = args.body_file.read_text(encoding="utf-8").removesuffix("\n")
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel")).resolve()
    with locked(root):
        if args.action == "init":
            if journal_path(root).exists():
                require(not args.dry_run, "pending transaction; retry without --dry-run to recover")
                recover(root)
            initialize(root, args.dry_run, read_all, args.planning, args.execution, args.guides)
            return
        staged = args.action == "check" and args.staged
        querying = args.action in ("search", "backlinks", "context")
        if staged or querying:
            require(
                not journal_path(root).exists(), "finish the pending record transaction before committing"
            )
        else:
            recover(root)
        tree = git(root, "write-tree") if staged else None
        register = discover(root, tree=tree)
        snapshot = discovery.Snapshot(root, register) if querying else None
        parents = checked_parents(root)
        scaffold = {}
        if staged:
            index, format_version = read_staged(root, tree, register, validate)
        else:
            index = read_all(root, register, snapshot.read_record if querying else Path.read_bytes)
            scaffold = read_scaffold(root, register)
            if args.action == "list" and args.markdown:
                planning, primary = planning_selection(scaffold, index, register)
            else:
                planning, primary = validate_scaffold(scaffold, index, register)
            format_version = register_version(scaffold, register)
            graph = Graph(index, format_version, primary)
        require(
            format_version >= 5 or all(p.version < 5 for p in parents),
            "cannot downgrade a Guide register",
        )
        require(
            format_version >= 4 or all(p.version < 4 for p in parents),
            "cannot downgrade an execution register",
        )
        relocating = any(entry.register != register for parent in parents for entry in parent.values())
        if relocating:
            if len(parents) > 1:
                verify_relocation_merge(root, parent_revisions(root), tree)
            require(
                querying or args.action in ("check", "list", "show"),
                "commit the complete relocation before changing records",
            )
        for parent in parents:
            for uid, entry in parent.items():
                preserve_approval(root, uid, entry, index.get(uid), parents if len(parents) > 1 else ())
        if args.action == "context":
            context.display(snapshot, graph, args)
            return
        if querying:
            discovery.display(snapshot, graph, args)
            return
        ours = parents[0]
        if args.action in ("check-merge", "renumber-draft"):
            require(
                not git(root, "status", "--porcelain", "--untracked-files=all", "--", register),
                "commit register changes on the owning branch before a merge check or repair",
            )
            other = args.incoming if args.action == "check-merge" else args.against
            tip = revision(root, other)
            other_root = discover(root, tree=tip, incoming=True)
            local_root = (
                discover(root, tree=revision(root, "HEAD"), incoming=True) if ours or scaffold else None
            )
            if other_root and local_root and other_root != local_root:
                relocated_descendant(root, [revision(root, "HEAD"), tip])
            incoming = history(root, tip)
            validate_branch_links(root, incoming, tip)
            if args.action == "check-merge":
                compatible(root, ours, incoming)
                print("OK: compatible ID allocations")
            else:
                renumber(root, args.uid, index, ours, incoming, register, primary, format_version)
            return
        if args.action == "check":
            print(f"OK: {len(index)} records")
            return
        if args.action in ("next", "plan", "task"):
            require(format_version >= 4, "enable execution with docbokki init --execution")
            work.display(root, graph, args)
            return
        if args.action == "milestone":
            milestone.display(root, graph, args.uid, args.json)
            return
        if args.action == "roadmap":
            if args.uid == "primary":
                require(args.selection and not args.json, "usage: docbokki roadmap primary ID")
                require(args.selection in roadmap.active_ids(index), "select an active Roadmap ID")
                publish(root, register, scaffold, index, {}, args.selection)
                print(args.selection)
            else:
                require(args.selection is None, "usage: docbokki roadmap [ID] [--json]")
                if not planning and not args.json and args.uid is None:
                    print("Enable planning with docbokki init --planning in a version 2 docs/ register.")
                roadmap.display(root, graph, primary, args.uid, args.json)
            return
        if args.action == "list":
            if args.markdown:
                sys.stdout.buffer.write(render_index(index, register, primary))
                return
            for uid, record in sorted(index.items()):
                print(
                    uid,
                    record["state"],
                    record["title"] + (" (primary)" if uid == primary else ""),
                    sep="\t",
                )
            return
        if args.action == "new":
            require(nonempty(args.title) and nonempty(args.text), "title and text are required")
            require(args.type == "plan" or not args.task, "--task requires a Plan")
            require(args.type == "task" or not args.depends_on, "--depends-on requires a Task")
            if args.type == "roadmap":
                require(planning, "Roadmaps require docbokki init --planning in a docs/ register")
                if not args.body_file:
                    args.text = roadmap.empty_plan(args.text)
                roadmap.sections(args.text)
            if register == DOCS and args.type in ("design", "architecture"):
                require(
                    has_lf_rules(scaffold[register / ATTRIBUTES]),
                    "append the scoped Architecture and Design LF rules to docs/.gitattributes",
                )
            if args.type == "milestone":
                require(planning, "Milestones require docbokki init --planning in a docs/ register")
                require(
                    all(f in index and index[f]["type"] == "feature" for f in args.feature),
                    "Milestone scope requires a registered Feature",
                )
                if not args.body_file:
                    args.text = args.text.rstrip() + "\n\n## Scope"
            elif args.type == "guide":
                require(format_version >= 5, "enable Guides with docbokki init --guides")
                guide.prepare(args, index)
            elif args.type == "design":
                require(
                    args.feature
                    and all(f in index and index[f]["type"] == "feature" for f in args.feature),
                    "supply --feature with each affected Feature ID",
                )
                require(
                    all(index[f]["state"] != "accepted" for f in args.feature),
                    "cannot change an accepted Feature",
                )
            elif args.type != "task":
                require(not args.feature, "--feature applies only to a Design, Milestone, Guide or Task")
            require(args.type in graph.enabled, "this type requires docbokki init --execution")
            uid = allocate(root, args.type, index, write_counter)
            require(uid not in index, "UID collision, retry")
            record = dict(
                schema=3,
                uid=uid,
                type=args.type,
                title=args.title,
                text=args.text,
                slug=args.slug if args.slug is not None else make_slug(args.title, args.type),
                links=[],
                state=DRAFT[args.type],
                approval=None,
            )
            if args.type == "plan":
                execution.create_plan(record, index, args)
            if args.type == "task":
                execution.create_task(record, index, args)
            if args.type == "feature":
                record.update(pull_requests=[], evidence=[])
        else:
            require(args.uid in index, f"unknown UID {args.uid}")
            record = index[args.uid]
            if args.action == "show":
                if args.json:
                    print(
                        json.dumps(
                            dict(record, links=graph.targets("bound_links", args.uid)),
                            indent=2,
                            ensure_ascii=False,
                        )
                    )
                else:
                    sys.stdout.buffer.write((root / location(record, register)).read_bytes())
                return
            original = execution.basis(record) if record["type"] == "task" else None
            change(root, args, record, ours, index, register)
            if original and original != execution.basis(record) and record["evidence"]:
                record["invalidated_attempts"] = len(record["evidence"])
            if args.action == "state":
                if record["type"] == "roadmap":
                    primary = roadmap.after_transition(index, primary, args.replace_primary)
                else:
                    require(args.replace_primary is None, "--replace-primary requires a Roadmap transition")
        creating = args.action == "new"
        record["links"] = document_ids(record)
        index[record["uid"]] = record
        changed = {record["uid"]}
        if creating and record["type"] in ("milestone", "guide"):
            for feature in args.feature:
                add_open_link(record, index[feature])
            partners = []
        elif creating and record["type"] == "design":
            for feature in args.feature:
                add_open_link(record, index[feature])
            partners = [uid for uid in record["links"] if kind_of(uid) == "feature"]
        elif (
            args.action == "link"
            and args.target in index
            and {record["type"], index[args.target]["type"]} == {"feature", "design"}
        ):
            partners = [args.target]
        else:
            partners = []
        for uid in partners:
            require(uid in index, f"unknown affected Feature {uid}")
            if record["uid"] not in index[uid]["links"]:
                add_open_link(index[uid], record)
                changed.add(uid)
        changes = {}
        for uid in changed:
            updated_record = index[uid]
            validate(root, updated_record, index, register, format_version)
            for parent in parents:
                if uid in parent:
                    preserve_approval(
                        root, uid, parent[uid], updated_record, parents if len(parents) > 1 else ()
                    )
            path = location(updated_record, register)
            previous = None if creating and uid == record["uid"] else (root / path).read_bytes()
            changes[path] = (previous, record_bytes(updated_record))
        if creating and record["type"] in ("roadmap", "milestone", "plan", "task", "guide"):
            # A planning namespace can make a previously ordinary reference ambiguous.
            for other in index.values():
                if other is not record:
                    validate(root, other, index, register, format_version)
        publish(root, register, scaffold, index, changes, primary)
        print(record["uid"])


def entry_point():
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"docbokki: {error}")
