---
schema: 3
uid: DS-00004
type: design
slug: ontology-runtime
state: draft
approval: null
---

# Run document validation from the bundled ontology

**0.5.0 design.** A contributor runs `docbokki next` in a fresh clone. The installed CLI and a check of the same committed tree must agree on the owning Feature, which links block work and whether the action can finish. The [document ontology](../architecture/A-00004-document-ontology.md "A-00004") supplies the rules for those decisions. The [handoff design](DS-00003-plan-task-handoff.md "DS-00003") defines what users see.

## One source for runtime rules

The [draft resource](../ontology/docbokki.yaml) is reviewable here before implementation. When implementing the loader, move the authored source to `src/docbokki/ontology.yaml` and ship it in the wheel and source distribution. Preserve the current documentation path as a generated copy so reviewed Markdown links remain valid. Require byte equality in CI. The package is the only editable source after that move.

Load the packaged file via `importlib.resources` from the same package as the validator. A consuming project supplies its register version and records. Ignore any same-named project file, environment override or remote URL. Support no user-defined types in 0.5.0.

```mermaid
flowchart TD
    Y[Bundled YAML] --> V[Validate vocabulary]
    V --> R[Immutable rules for selected register]
    R --> A[Allocate IDs and validate transitions]
    R --> G[Validate typed document graph]
    S[One Git snapshot] --> G
    G --> H[Check history and evidence]
    H --> Q[Planning and handoff queries]
    H --> W[Validate proposed write]
```

## Compile the package resource

Parse safe YAML data with duplicate-key rejection. Accept only the supported `ontology_version` and known fields. Validate the full vocabulary once before using it. Freeze the result. Select a register-specific view for each tree, including historical trees examined for receipts. Never reuse one register’s filtered view for another.

| Input | Required behavior |
| --- | --- |
| `ontology_version` | Versions the structure of the bundled rules. Reject an incompatible format. |
| `register_additions` | Cumulative allowlist for `docs/`. Enable five kinds in v2, seven in v3 and nine in v4. The legacy `records/` reader keeps its existing format and history checks. |
| Record `schema` | Remains 3 for new Markdown. Continue decoding historical formats with their original readers. |
| `stage` | Describes delivery status. Only allowlisted kinds and bound relationships with enabled endpoints participate. Reject any attempt to activate candidate or contextual entries. |

Check unique prefixes and folders, valid initial states, reachable transitions, review sources and reviewed states. Require each enabled type to have a known layout. For relationships validate endpoint types, inverse names, bounds, binding names and constraint arguments. Reject a dependency satisfaction state absent from the target lifecycle. Expand `record` only to enabled kinds. For union endpoints retain only enabled alternatives. Select relationships by `min_register` and enabled endpoints. A type or binding missing from its declared minimum version is a package error. Exclude relationships that require a later version.

A missing or malformed resource must make validation, graph queries and writes fail with a diagnostic identifying the resource and offending key. Stop before allocating an ID, changing a file or suggesting work. Do not silently substitute built-in defaults.

## Replace duplicated declarations

| Current source | Derive from the ontology | Keep in Python |
| --- | --- | --- |
| [Document format](../../src/docbokki/documents.py) | Prefixes, kind lookup, folders, layout and enabled ID patterns | Markdown parsing, escaping, canonical link resolution and historical decoding |
| [Identity](../../src/docbokki/identity.py) | Initial state and which reviewed types may reopen | Allocation locks, birth commits, ancestry, collision repair and protected history |
| [Register](../../src/docbokki/project.py) | Enabled kinds and their folders by version | Discover the register, validate settings, preserve historical index order and write scaffolding |
| [Commands](../../src/docbokki/records.py) | Type choices, legal transitions, approval source and receipt requirements | Command dispatch, exact Git blob comparison, evidence checks and atomic writes |
| [Staged reader](../../src/docbokki/staged.py) | The same type and relationship rules as worktree reads | Obtain every record and supporting file from the selected tree |

Derive read-only lookup tables where callers need the existing interfaces. Remove the corresponding handwritten tables. Use explicit `initial` and `review_from` fields. Mapping order has no lifecycle meaning. A reviewed state can retain an earlier receipt, for example when an active Design retires. A legal transition still has to pass its procedural guards.

## Build the graph once per snapshot

1. Read settings and records from one selected tree. Index records by stable ID within their register. Preserve file and source location for each assertion. Give embedded occurrences such as two identical attempts distinct local identities.
2. Resolve each `binding` through a fixed Python adapter. A binding identifies a source field or Markdown construct. It cannot name arbitrary code. Preserve occurrence order and duplicates until validation. A link in a Task’s prose can be a reference. Only a Prerequisites entry emits `depends_on`.
3. Check endpoint types and both cardinalities, including nodes with zero edges. Apply uniqueness before deduplicating, verify reciprocal assertions from the original files and only then construct inverse lookups. Synthesizing a backlink must never repair a missing Design link.
4. Apply declared ordering, self-link and cycle rules. A traversal over `depends_on` covers all Tasks, including those outside the requested selection. Report a cycle path. Allow reciprocal references in other relations. Preserve the original Step positions.
5. Run the specialized checks for primary selection, Roadmap-wide uniqueness, reviewed Milestone scope, receipts, evidence and Task handoff. Validate proposed changes against the resulting graph before committing a transaction. Project human and JSON output from the same validated snapshot.

The `rule` and `purpose` strings explain intent. Never parse them as executable policy. The YAML names the eligible prerequisite state. Python computes which Tasks are blocked, selects an action and verifies the latest applicable observation. This separation also lets later search, backlinks, context and impact views reuse validated edges without storing a second graph.

## Prove the ontology drives behavior

| Test | Expected result |
| --- | --- |
| In a test-only package fixture, remove the transition from open to canceled. Cancellation remains reachable from in-progress. Change no Python. | Canceling an open Task with a reason fails. Restoring the resource permits it. |
| In a second fixture tighten `orders.targets` to `0..1`. Supply two distinct Steps. | Both staged and worktree validation reject the same Plan. Restoring the original bound permits it. |
| Remove the resource, repeat a key, duplicate a prefix, break an inverse, use an unknown binding or give a reviewed kind an invalid source. | Each case fails before writes. A file in the consuming project cannot repair or override the package. |
| Compare pinned 0.4 fixtures for legacy, v2 and v3 readers. Include a retired Design, an accepted Feature and a completed Milestone. | The same valid and invalid examples pass and fail. Index bytes, IDs, approvals and evidence remain unchanged. No v4 namespaces leak into old projects. |
| Enable v4 explicitly, then try to create a candidate Guide. Add a prose citation, a genuine dependency and a cycle outside the selected Plan. | Only the nine allowed kinds are available. The citation cannot block. The dependency can. The cycle prevents a suggestion. |
| Build and install from a wheel and from a source archive outside the checkout. Run the handoff on Ubuntu, Windows and macOS. | Both installations find the same resource and produce equivalent views for an identical clean snapshot. |

The [commit hook checker](../../scripts/check_staged.py) currently copies staged Python files only. Include the staged package resource in its isolated copy. Stage an invalid resource, repair only the worktree and verify the hook still fails. Reverse the experiment and verify a valid staged copy succeeds. In a consuming project `check --staged` uses the installed package and the project’s staged records.

## Delivery sequence

First capture 0.4 regression fixtures. Then replace type and lifecycle declarations and prove package loading. Route existing links and planning checks through the graph before enabling Plan and Task bindings in v4. Finish with the worked handoff, staged isolation and installed-package tests. Keep public extension APIs, external graph databases and new search commands outside this release.

## Related Feature

- [Resume work from a Plan and its Tasks](../features/F-00017/F-00017-execution-handoff.md "F-00017")
