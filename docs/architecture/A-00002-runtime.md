---
schema: 3
uid: A-00002
type: architecture
slug: runtime
state: draft
approval: null
---

# Runtime architecture

Docbokki stores its register alongside the work it describes. A contributor can follow a document link in Git and inspect the same record with the CLI. The [self-hosting Feature](../features/F-00009/F-00009-self-host-docs.md "F-00009") defines the requirements for this layout.

## Runtime and authoring

The [CLI](../../src/docbokki/records.py) implements registration, edits, state transitions and checks. The [Agent Skill](../../.agents/skills/docbokki/SKILL.md) tells an author or agent when to invoke those operations. Both use the installed Python entry point. A full local Git repository supplies identity history, reviewed versions and evidence objects. Reading this Markdown in a browser requires only the file and its relative links.

## Identity and storage

Each namespace has an independent sequence of five-digit numbers. An Architecture describes durable boundaries across the repository. A Feature owns its directory and states the intended outcome. A substantial Design is registered once in the global `design/` directory. Its body links to each affected Feature and each Feature links back to the same Design. The registrar validates both directions and writes all changed files in one transaction. A small design can stay in the Feature body. A Decision explains why a choice was made, as illustrated by the [proposed storage decision](../decisions/D-00001-keep-formal-records-in-git.md "D-00001"). A Term defines a word in context.

A record’s filename combines its typed ID and immutable slug. Its YAML front matter contains managed metadata, while the Markdown body holds the explanation. A bound relative link includes its target ID as the Markdown title. The [index](../index.md) groups registered records by type and links their titles and states. The CLI regenerates it after a change. The JSON shown by the CLI is a projection of the Markdown source.

## A write from command to commit

1. The [allocator](../../src/docbokki/identity.py) reads the live register, Git history and the counter in the shared Git directory. A lock serializes registrations across linked worktrees on one operating system. Independent clones have independent counters. Comparing their creation commits before merging detects competing allocations even when the two files are identical.
2. The CLI checks the intended path, immutable identity, state, links and ownership. A [per-file transaction](../../src/docbokki/transactions.py) records the expected original and replacement bytes before updating the managed files and index. A subsequent command can finish an interrupted transaction and detects an unexpected external edit.
3. The commit hook runs the [staged checker](../../src/docbokki/staged.py) against the proposed tree. Worktree checks read raw local files. The scoped attributes select LF for registered Markdown so an ordinary checkout preserves its reviewable bytes.

## Evidence and revisions

A Feature points to delivery artifacts and [acceptance evidence](../terms/T-00001-acceptance-evidence.md#definition "T-00001") by commit and repository-relative path. A review receipt identifies the commit and exact candidate blob. Validation resolves the record path in the reviewed revision and checks the candidate bytes. An active Architecture or Design can reopen as a draft at the same ID. Commit that transition before editing; the previous receipt remains in Git, and the revised content requires its own review.

## Compatibility

New workspaces initialize under `docs/`. Older workspaces can continue to use `records/`. In this repository the move preserved the bytes of every existing record. Pinned links and evidence still resolve at their original paths in the named commits. The former register landing page links to the current index. For a former branch-relative deep link, use the new index or open its original commit.
