"""Load and validate the rules shipped with this validator, independently of the checkout."""

import re
from importlib.resources import files
from types import MappingProxyType

import yaml


class Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        value = super().construct_mapping(node, deep)
        ensure(len(value) == len(node.value), f"duplicate key near {node.start_mark}")
        return value


def ensure(ok, key):
    if not ok:
        raise ValueError(f"invalid {key}")


def freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(map(freeze, value))
    return value


def options(value):
    return (value,) if isinstance(value, str) else tuple(value)


# The parser implements these adapters. Resource data cannot import or call code.
ADAPTERS = frozenset(
    """
bound_links local_links design_feature_links primary_roadmap roadmap_outcomes
leading_milestone scope_members record_approval pull_requests feature_evidence evidence_file
plan_approval steps owning_feature prerequisites task_evidence attempt_file documented_features
""".split()
)
FLAGS = {"ordered", "unique", "acyclic", "forbid_self"}
BASE = {"stage", "purpose"}
DETAIL = {"prefix", "folder", "layout", "initial", "review_from", "transitions", "reviewed"}
EDGE = {"stage", "from", "to", "targets", "sources", "inverse", "rule"}


def validate_types(data):
    additions = data["register_additions"]
    ensure(set(additions) == {2, 3, 4, 5}, "register_additions")
    enabled = {}
    for version in sorted(additions):
        for kind in additions[version]:
            ensure(kind in data["records"] and kind not in enabled, f"register_additions.{kind}")
            enabled[kind] = version
    prefixes, folders = set(), set()
    for kind, item in data["records"].items():
        ensure(re.fullmatch("[a-z_]+", kind) and item["stage"] in data["stages"], kind)
        if kind not in enabled:
            ensure(item["stage"] == "candidate" and set(item) == BASE, kind)
            continue
        ensure(set(item) == BASE | DETAIL and item["stage"] in ("implemented", "agreed"), kind)
        for field, pattern, seen in [("prefix", "[A-Z]+", prefixes), ("folder", "[a-z]+", folders)]:
            value = item[field]
            ensure(re.fullmatch(pattern, value) and value not in seen, f"{kind}.{field}")
            seen.add(value)
        ensure(item["layout"] in ("feature_directory", "flat"), f"{kind}.layout")
        edges = item["transitions"]
        for state, targets in edges.items():
            ensure(
                re.fullmatch("[a-z-]+", state)
                and isinstance(targets, list)
                and len(set(targets)) == len(targets)
                and set(targets) <= edges.keys(),
                f"{kind}.transitions.{state}",
            )
        reached = {item["initial"]}
        ensure(reached <= edges.keys(), f"{kind}.initial")
        for _ in edges:
            reached.update({t for s in reached for t in edges[s]})
        ensure(reached == edges.keys(), f"{kind}.transitions reachability")
        reviewed = set(item["reviewed"])
        source = item["review_from"]
        ensure(
            reviewed <= reached
            and (
                source in reached and source not in reviewed and set(edges[source]) & reviewed
                if reviewed
                else source is None
            ),
            f"{kind}.review_from",
        )
        for state, targets in edges.items():
            if state not in reviewed and reviewed.intersection(targets):
                ensure(state == source, f"{kind}.review_from")
    return enabled


def compile_resource(data):
    ensure(
        set(data)
        == {"ontology_version", "records", "entities", "register_additions", "stages", "relations"}
        and type(data["ontology_version"]) is int
        and data["ontology_version"] == 1,
        "ontology_version or fields",
    )
    enabled = validate_types(data)
    entities = set(data["entities"]) | {"record"}
    names = entities | data["records"].keys()
    bindings, inverses = set(), set()
    for key, r in data["relations"].items():
        inverse = r["inverse"]
        ensure(
            isinstance(inverse, str)
            and inverse
            and inverse not in data["relations"]
            and inverse not in inverses,
            f"{key}.inverse",
        )
        inverses.add(inverse)
        for side in ("from", "to"):
            endpoints = options(r[side])
            ensure(endpoints and set(endpoints) <= names, f"{key}.{side}")
        for bound in ("targets", "sources"):
            ensure(r[bound] in ("1", "0..1", "0..*", "1..*"), f"{key}.{bound}")
        if r["stage"] in ("candidate", "contextual"):
            ensure(set(r) == EDGE, key)
            continue
        ensure(
            r["stage"] in ("implemented", "agreed")
            and EDGE <= r.keys() <= EDGE | FLAGS | {"min_register", "binding", "owner", "satisfied_by"},
            key,
        )
        b = r["binding"]
        ensure(b in ADAPTERS and b not in bindings, f"{key}.binding")
        bindings.add(b)
        ensure(
            all(type(r.get(f, False)) is bool for f in FLAGS)
            and r.get("owner", "source") in ("both", "source"),
            key,
        )
        minimum = r["min_register"]
        ensure(minimum in data["register_additions"], f"{key}.min_register")
        for side in ("from", "to"):
            kinds = set(options(r[side]))
            ensure(
                kinds <= entities | enabled.keys()
                and any(k in entities or enabled[k] <= minimum for k in kinds),
                f"{key}.{side}",
            )
        if b == "prerequisites" or "satisfied_by" in r:
            ensure(
                b == "prerequisites" and r["satisfied_by"] in data["records"][r["to"]]["transitions"],
                f"{key}.satisfied_by",
            )
    ensure(bindings == ADAPTERS, f"missing bindings {sorted(ADAPTERS - bindings)}")
    return freeze(data), freeze(enabled)


def load():
    try:
        resource = files(__package__).joinpath("ontology.yaml").read_bytes()
        return compile_resource(yaml.load(resource, Loader=Loader))
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        yaml.YAMLError,
    ) as exc:
        raise SystemExit(f"docbokki: ontology.yaml: {exc}") from exc


RULES, MIN_VERSION = load()
RECORDS = RULES["records"]
RELATIONS = {r["binding"]: r for r in RULES["relations"].values() if "binding" in r}
PREFIX = {k: RECORDS[k]["prefix"] for k in MIN_VERSION}
FOLDERS = {k: RECORDS[k]["folder"] for k in MIN_VERSION}
DRAFT = {k: RECORDS[k]["initial"] for k in MIN_VERSION}
STATES = {k: RECORDS[k]["transitions"] for k in MIN_VERSION}
REVIEW_FROM = {k: RECORDS[k]["review_from"] for k in MIN_VERSION}
REVIEWED_STATES = {k: frozenset(RECORDS[k]["reviewed"]) for k in MIN_VERSION}
REVISIONED = {k for k in MIN_VERSION if any(DRAFT[k] in STATES[k][s] for s in REVIEWED_STATES[k])}


def kinds(version):
    return {kind for kind, minimum in MIN_VERSION.items() if minimum <= version}
