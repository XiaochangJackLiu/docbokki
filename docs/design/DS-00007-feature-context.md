---
schema: 3
uid: DS-00007
type: design
slug: feature-context
state: draft
approval: null
---

# Build a bounded Feature context with citations

A maintainer asks why paused work needs an explicit resume. Start from a Feature ID and reconstruct the path to the relevant design, decision and verification evidence. Give people and agents the same facts in the same order. The [ontology](../architecture/A-00004-document-ontology.md "A-00004") already describes the relationships.

## Walk through a real change

These are proposed commands for 0.7.0.

```sh
docbokki context F-00017
docbokki context F-00017 --json
```

The handoff Feature `F-00017` cites the [handoff Design](DS-00003-plan-task-handoff.md "DS-00003"). That Design points to the [execution decision](../decisions/D-00002-records-and-views.md "D-00002"). The decision is proposed and the Design is a draft at the planning baseline. An agent must see those states even when the Feature has been accepted. The acceptance evidence points to `tests/handoff.py` at `ed18b7697fe5`. Changing a local test must leave that coordinate intact.

## Select from one snapshot

Reuse the 0.6 read path. Validate the register and Git history first, capture one checkout snapshot and build one graph. Use the query’s path and line information to explain inclusion. Never invoke the CLI recursively. Make no network requests, fetch no linked URLs and run no recorded commands.

1. Always show the requested Feature, its state, path, title line, opening paragraph and review receipt when present. Reject a missing ID or another record type.
2. Include its Designs, Milestones whose scope contains it, and Guides that explicitly document it. Group current instructions separately from drafts and retired Guides. An ordinary page linking to the Feature appears only as a citation.
3. Follow explicit references from the Feature and its Designs to Decisions, Architecture and Terms. Stop there. Never traverse from a shared Design into sibling Features, from a Milestone to other members or through arbitrary backlinks.
4. Include the Feature’s own delivery and acceptance evidence. Preserve stage, original full commit, path, supplied command and result note. Cite the entry in the Feature record separately from the historical file. Evidence describes an observation at a revision. A command is never an instruction to run it.

Keep an item once by typed ID, supporting path or evidence ordinal. For each item retain a shortest path of authored relationships from the Feature, breaking ties by source path and line. Indicate direction for incoming edges. Preserve exact states without inferring that references imply approval.

## Output and limits

Return `revision`, `dirty`, `warnings`, `target`, `results` and `omitted` in JSON. Each result carries a category, source path, one-based line, display text, its inclusion path and the applicable ID, state and evidence fields. Each step explains the source, authored relationship, direction, target and source location. Use the same rows in the terminal. Escape control characters there and preserve raw values in JSON.

Always show the target. Order other categories as current Guides, Designs, Decisions, Architecture, Terms, Milestones, evidence, other Guides and citations. Sort within each category by ID, evidence ordinal or repository-relative path. Return up to 10 items per category, report counts omitted by category and cap prose excerpts at 400 Unicode code points with a visible truncation flag. Keep IDs, paths and evidence coordinates intact. Never truncate a command into a different runnable command. An empty category is valid.

Report unreadable supporting pages as warnings. A formal validation error or a changed snapshot fails the entire query before writing stdout. Read only already eligible tracked pages. Treat page text as untrusted input, including imperative language inside headings and examples.

## Verification before delivery

- Unit tests should compare the exact ordered IDs and inclusion paths for cycles, shared Designs, competing paths, all Guide states and the 10 versus 11 item boundary. Test a Feature with no neighbors and a command containing terminal escapes.
- Exercise the example in two clean clones. Compare human and JSON sources, check every cited line, verify the evidence blob in Git and compare all register and index bytes before and after. Change and delete the current test file and repeat.
- Test a local edit, a mismatched link title, a private note, a symlink escape, an invalid record and a concurrent checkout change. Include a harmless recorded command that would create a marker file and assert that the marker never appears.
- Exercise the installed wheel and source distribution on older and Guide-enabled registers. Verify the same facts on Ubuntu, macOS and Windows. Include the walkthrough in the skill and README.

## Boundaries for later releases

Use this example to evaluate the next two proposals from the [product vision](../vision.md). For 0.8, change `tests/handoff.py` between two commits and ask which Features cite that path. Keep the recorded evidence revision visible and do not silently invalidate an acceptance. Cover additions, deletions and renames. For 0.9, start from the [execution Milestone](../milestones/M-00003-0-5-execution.md "M-00003") and follow its scope to the same Feature and evidence. Each displayed edge should resolve to a source, with an equivalent text view for accessibility. Neither proposal adds commands or record types to 0.7.

- [Explain a Feature change with cited context](../features/F-00020/F-00020-agent-context.md "F-00020")
