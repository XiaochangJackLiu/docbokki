"""Git-backed short ID allocation and branch-lineage checks."""

import json
import subprocess
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .documents import (
    DOCS,
    LEGACY,
    PREFIX,
    add_reference,
    convert,
    decode_historical,
    filename,
    kind_of,
    location,
    path_uid,
    require,
    validate_references,
)
from .execution import preserve_task
from .git import git, parent_revisions
from .graph import Graph
from .ontology import MIN_VERSION, REVIEWED_STATES, REVISIONED, STATES
from .project import CONFIG, register_version, verify_relocation, verify_relocation_merge


def common_directory(root):
    return Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def counter_state(root):
    counter = common_directory(root) / "docbokki-counters.json"
    require(not counter.is_symlink(), "unexpected counter symlink")
    counts = json.loads(counter.read_text()) if counter.exists() else {}
    require(isinstance(counts, dict), "invalid shared ID counters")
    for key, value in counts.items():
        if key == "bootstrap_source":
            require(isinstance(value, str), "invalid bootstrap reservation")
        else:
            require(
                key in PREFIX and type(value) is int and 0 <= value <= 99999, "invalid shared ID counter"
            )
    return counter, counts


def issued_ids(root):
    names = git(
        root,
        "log",
        "--all",
        "--reflog",
        "--full-history",
        "-m",
        "--format=commit:%H",
        "--name-only",
        "--no-renames",
        "--",
        "records",
        "docs",
    )
    result = set()
    for name in names.splitlines():
        if name.startswith("commit:"):
            commit = name.removeprefix("commit:")
        elif uid := path_uid(name):
            # A phase plan could have a canonical-looking name long before opt-in.
            minimum = MIN_VERSION[kind_of(uid)]
            if minimum >= 4 and tree_version(root, commit) < minimum:
                continue
            result.add(uid)
    return result


@cache
def tree_version(root, commit):
    config = git(root, "ls-tree", commit, "--", "docs/docbokki.toml")
    return config_version(root, config.split()[2]) if config else 2


def allocate(root, kind, index, write_file):
    # The caller holds the common-directory lock until the record is installed.
    counter, counts = counter_state(root)
    issued = set(index) | issued_ids(root)
    previous = max((int(uid.partition("-")[2]) for uid in issued if kind_of(uid) == kind), default=0)
    number = max(previous, counts.get(kind, 0)) + 1
    require(number <= 99999, f"{kind} namespace exhausted at 99999")
    counts[kind] = number
    write_file(counter, counts)
    return f"{PREFIX[kind]}-{number:05d}"


def revision(root, ref):
    return git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


@cache
def blob_record(root, blob):
    result = subprocess.run(["git", "-C", root, "cat-file", "blob", blob], capture_output=True)
    require(result.returncode == 0, "missing record blob")
    return decode_historical(result.stdout)


def protected(record):
    return record.get("approval") is not None


def preserve_approval(root, uid, entry, current, parents=()):
    old = blob_record(root, entry.blob)
    if old.get("type") == "task":
        preserve_task(old, current)
    if current and old.get("slug"):
        require(old["slug"] == current.get("slug"), f"{uid}: slug is immutable")
        require(
            old.get("migrated_from") == current.get("migrated_from"), f"{uid}: migration provenance changed"
        )
    if entry.ever_reviewed:
        require(current is not None, f"{uid}: previously approved ID cannot be removed")
    previous = old.get("migrated_from")
    if previous and protected(blob_record(root, previous["blob"])):
        require(current is not None, f"{uid}: previously approved ID cannot be removed")
    if old.get("schema") == 2 and current and current.get("schema") == 3:
        source = current.get("migrated_from")
        require(
            isinstance(source, dict) and source.get("blob") == entry.blob, f"{uid}: wrong migration source"
        )
        commit = source["commit"]
        require(
            git(root, "rev-parse", "--verify", f"{commit}:{filename(uid).as_posix()}") == entry.blob,
            f"{uid}: missing original Git version",
        )
        if protected(old):
            expected = convert(old, source)
            for target in old.get("links", []):
                blob = git(root, "rev-parse", "--verify", f"{commit}:{filename(target).as_posix()}")
                add_reference(expected, convert(blob_record(root, blob)))
            require(current == expected, f"{uid}: commit the migrated candidate before modifying it")
        return
    if current and any(
        (other := parent.get(uid))
        and entry.blob in other.prior_reviews
        and current == blob_record(root, other.blob)
        for parent in parents
    ):
        # An integration may adopt the exact revision already verified on the other parent.
        return
    if not protected(old):
        return
    require(current is not None, f"{uid}: approved ID cannot be removed or renumbered")
    if old["type"] in REVISIONED and old["state"] == "active" and current["state"] == "draft":
        require(
            current == dict(old, state="draft", approval=None),
            f"{uid}: commit the reopened revision before editing",
        )
        return
    # The only subsequent operation is a terminal lifecycle transition.
    allowed = set(STATES[old["type"]][old["state"]]) & REVIEWED_STATES[old["type"]]
    require(
        current["state"] in {old["state"], *allowed} and {**current, "state": old["state"]} == old,
        f"{uid}: cannot replace an approved version or its ID",
    )


@dataclass(frozen=True)
class Entry:
    birth: str
    blob: str
    register: Path = LEGACY
    ever_reviewed: bool = False
    prior_reviews: frozenset[str] = frozenset()


def collisions(left, right):
    return sorted(uid for uid in left.keys() & right.keys() if left[uid].birth != right[uid].birth)


def compatible(root, left, right):
    ids = collisions(left, right)
    if ids:
        details = []
        for uid in ids:
            left_state = blob_record(root, left[uid].blob)["state"]
            right_state = blob_record(root, right[uid].blob)["state"]
            details.append(
                f"{uid} ({left[uid].birth[:12]} {left_state} vs {right[uid].birth[:12]} {right_state})"
            )
        raise ValueError(
            "independent allocations: "
            + ", ".join(details)
            + ". Repair on an owning draft branch. If neither is a draft, stop integration."
        )
    for uid in left.keys() & right.keys():
        if left[uid].blob == right[uid].blob:
            continue
        first, second = blob_record(root, left[uid].blob), blob_record(root, right[uid].blob)
        if (
            first.get("type") == "task"
            and first.get("state") in ("done", "canceled")
            and second.get("state") in ("done", "canceled")
        ):
            require(first == second, f"{uid}: branches closed the Task differently")
        if protected(first) and protected(second):
            require(
                {**first, "state": second["state"]} == second
                or left[uid].blob in right[uid].prior_reviews
                or right[uid].blob in left[uid].prior_reviews,
                f"{uid}: branches approved different versions; review the divergence before integration",
            )


class Snapshot(dict):
    """Carry settings with a historical tree, including an empty register."""

    def __init__(self, version=2):
        super().__init__()
        self.version = version


@cache
def config_version(root, blob):
    data = subprocess.check_output(["git", "-C", root, "cat-file", "blob", blob])
    return register_version({DOCS / CONFIG: data}, DOCS)


@cache
def history(root, tip):
    """Follow the live path through each parent. A prior draft can leave the path on its own branch."""
    snapshots = {}
    # Git rewrites parents to record-changing ancestors. Include all sides of merges,
    # including merges that chose one parent's exact tree.
    lines = git(
        root,
        "rev-list",
        "--reverse",
        "--topo-order",
        "--parents",
        "--full-history",
        tip,
        "--",
        "records",
        "docs",
    ).splitlines()
    view = Snapshot()
    for line in lines:
        commit, *parents = line.split()
        trees = [snapshots[p] for p in parents]
        if len(trees) > 1:
            for tree in trees:
                validate_branch_links(root, tree)
        for i, left in enumerate(trees):
            for right in trees[i + 1 :]:
                compatible(root, left, right)
        rows = git(root, "ls-tree", "-r", commit, "--", "records", "docs").splitlines()
        version = next(
            (config_version(root, row.split()[2]) for row in rows if row.endswith("\tdocs/docbokki.toml")),
            2,
        )
        view = Snapshot(version)
        for row in rows:
            meta, name = row.split("\t", 1)
            uid = path_uid(name)
            if uid and MIN_VERSION[kind_of(uid)] <= version:
                require(uid not in view, f"{uid}: duplicate formal paths in {commit}")
                blob = meta.split()[2]
                record = blob_record(root, blob)
                require(
                    isinstance(record, dict)
                    and record.get("uid") == uid
                    and record.get("type") == kind_of(uid)
                    and meta.split()[0] in ("100644", "100755")
                    and location(record, Path(name.split("/")[0])).as_posix() == name,
                    f"{uid}: committed file does not match its identity",
                )
                old = next((tree[uid] for tree in trees if uid in tree), None)
                register = Path(name.split("/")[0])
                reviewed = protected(record) or any(
                    uid in tree and tree[uid].ever_reviewed for tree in trees
                )
                prior_reviews = set()
                if record["type"] in REVISIONED:
                    for tree in trees:
                        if uid in tree:
                            previous = tree[uid]
                            prior_reviews.update(previous.prior_reviews)
                            if record["state"] == "draft" and protected(blob_record(root, previous.blob)):
                                prior_reviews.add(previous.blob)
                view[uid] = Entry(
                    old.birth if old else commit, blob, register, reviewed, frozenset(prior_reviews)
                )
        old_roots = {entry.register for tree in trees for entry in tree.values()}
        new_roots = {entry.register for entry in view.values()}
        require(len(new_roots) <= 1, f"{commit}: ambiguous register roots")
        if new_roots and old_roots and old_roots != new_roots:
            # Path-limited rev-list rewrites parents. Verify against the actual parent tree.
            ancestry = git(root, "rev-list", "--parents", "-n", "1", commit).split()
            if len(ancestry) == 2:
                verify_relocation(root, ancestry[1], commit)
            else:
                verify_relocation_merge(root, ancestry[1:], commit)
        for tree in trees:
            for uid, entry in tree.items():
                new = view.get(uid)
                if new != entry:
                    preserve_approval(
                        root,
                        uid,
                        entry,
                        blob_record(root, new.blob) if new else None,
                        trees if len(trees) > 1 else (),
                    )
        snapshots[commit] = view
    return view


def checked_parents(root):
    require(
        git(root, "rev-parse", "--is-shallow-repository") == "false",
        "full Git history is required to verify allocations",
    )
    tips = parent_revisions(root)
    parents = []
    for ref in tips:
        view = history(root, ref)
        if len(tips) > 1:
            validate_branch_links(root, view, ref)
            for parent in parents:
                compatible(root, parent, view)
        parents.append(view)
    require(not git(root, "ls-files", "-u", "--", "records", "docs"), "unresolved record conflicts")
    return parents or [Snapshot()]


def validate_branch_links(root, view, tip=None):
    index = {uid: blob_record(root, entry.blob) for uid, entry in view.items()}

    if all(r.get("schema") == 3 for r in index.values()):
        Graph(index, view.version)

    def local_file(relative):
        if tip is None:
            # History traversal has record-changing ancestors, not complete branch tips.
            return True
        row = git(root, "--literal-pathspecs", "ls-tree", tip, "--", relative.as_posix())
        return row.startswith(("100644 blob ", "100755 blob "))

    for uid, record in index.items():
        require(
            record.get("uid") == uid and record.get("type") == kind_of(uid),
            f"{uid}: inconsistent committed identity",
        )
        if record.get("schema") == 3:
            validate_references(record, index, local_file, view[uid].register, view.version)
        else:
            for target in record.get("links", []):
                require(target in view, f"{uid}: unresolved branch-local link to {target}")
