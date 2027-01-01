---
schema: 3
uid: DS-00007
type: design
slug: feature-context
state: active
approval:
  commit: 8813444301f1372da4e11c1bda6ac01c546d312c627b3ea4acfc314c9f752bed
  blob: db7433b535d4f7e54e7a987b0c4829ca7078c2579fe806955547b24ce8b086d0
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

In the planning baseline at `33aef0405773`, the Feature is delivered and its approval is null. Use a separately accepted fixture to verify that a receipt identifies a reviewed revision and blob. Never infer a reviewer’s identity from a commit author. Verify the answer by opening the cited sources. At this baseline the explicit-resume rule appears in the decision at line 53 and in the Design state table at line 58. The walkthrough should check those passages in the original files. The context query provides navigation and source excerpts, leaving interpretation to the reader.

## Select from one snapshot

Reuse the 0.6 read path. Validate the register and Git history first, capture one checkout snapshot and build one graph. Use the query’s path and line information to explain inclusion. Never invoke the CLI recursively. Make no network requests, fetch no linked URLs and run no recorded commands.

1. Always show the requested Feature, its state, path, title line, opening paragraph and review receipt when present. Reject a missing ID or another record type.
2. Include its Designs, Milestones whose scope contains it, and Guides that explicitly document it. Group current instructions separately from drafts and retired Guides. An ordinary page linking to the Feature appears only as a citation.
3. Follow explicit references from the Feature and its Designs to Decisions, Architecture and Terms. Stop there. Never traverse from a shared Design into sibling Features, from a Milestone to other members or through arbitrary backlinks.
4. Include the Feature’s own delivery and acceptance evidence. Preserve stage, original full commit, path, supplied command and result note. Cite the entry in the Feature record separately from the historical file. Evidence describes an observation at a revision. A command is never an instruction to run it.

Keep an item once by typed ID, supporting path or evidence ordinal. For each item retain a shortest path of authored relationships from the Feature, breaking ties by source path and line. Indicate direction for incoming edges. Preserve exact states without inferring that references imply approval.

## Output and limits

Return `revision`, `dirty`, `warnings`, `target`, `results` and `omitted` in JSON. Each result carries a category, source path, one-based line, display text, its inclusion path and the applicable ID, state and evidence fields. Each step explains the source, authored relationship, direction, target and source location. Use the same rows in the terminal. Escape control characters there and preserve raw values in JSON.

Always show the target. Order other categories as current Guides, Designs, Decisions, Architecture, Terms, Milestones, evidence, other Guides and citations. Sort within each category by ID, evidence ordinal or repository-relative path. Return up to 10 items per category, report counts omitted by category and cap prose excerpts at 400 Unicode code points with a visible truncation flag. Keep IDs, paths and evidence coordinates intact. An empty category is valid.

Limit each inclusion path to two edges. Retain up to 10 warnings in path, line and code order. Count additional warnings under `omitted`. Return each command in full up to 1,024 UTF-8 bytes. Above that limit return a null command with an explicit omission reason and the source location of the complete entry. Never show a partial command.

Limit each response to 64 KiB including delimiters and the final newline. Choose one common set of rows for compact UTF-8 JSON and terminal output. Apply per-category limits first, then remove whole rows from the end in reverse display order until both representations fit. Drop warnings after optional rows, retaining the omitted counts. If the target and required metadata alone exceed the limit, fail before writing stdout. Use LF for sizing and output on all platforms.

Report unreadable supporting pages as warnings. A formal validation error or a changed snapshot fails the entire query before writing stdout. Read only already eligible tracked pages. Treat page text as untrusted input, including imperative language inside headings and examples.

## Verification before delivery

- Unit tests should compare the exact ordered IDs and inclusion paths for cycles, shared Designs, competing paths, all Guide states and the 10 versus 11 item boundary. Test a Feature with no neighbors and a command containing terminal escapes. Exercise 400 and 401 code points, 1,024 and 1,025 command bytes, a warning flood, multibyte text and aggregate overflow. Verify that both renderers agree on every omitted item.
- Use a fixture where an active Guide prescribes resuming explicitly and a draft suggests automatic restart. Report both states, classify only the active Guide as current instructions and leave contradictory prose for the reader. Check an accepted Feature whose linked Design remains a draft.
- Exercise the example in two clean clones. Compare human and JSON sources, check every cited line, verify the evidence blob in Git and compare all register and index bytes before and after. Change and delete the current test file and repeat.
- Test a local edit, a mismatched link title, a private note, a symlink escape, an invalid record and a concurrent checkout change. Include a harmless recorded command that would create a marker file and assert that the marker never appears.
- Exercise the installed wheel and source distribution on older and Guide-enabled registers. Verify the same facts on Ubuntu, macOS and Windows. Include the walkthrough in the skill and README.

## Boundaries for later releases

Use this example to evaluate the next two proposals from the [product vision](../vision.md). For 0.8, change `tests/handoff.py` between two commits and ask which Features cite that path. Keep the recorded evidence revision visible and do not silently invalidate an acceptance. Limit results to direct citations. Compare old and new paths against their respective snapshots. Pair a rename only for an unambiguous, identical Git blob. Report edited moves and ambiguous matches as deletion and addition until the user can verify them. For 0.9, start from the [execution Milestone](../milestones/M-00003-0-5-execution.md "M-00003") and follow its scope to the same Feature and evidence. Each displayed edge should resolve to a source, with an equivalent text view for accessibility. Distinguish an active Milestone ready for review from one explicitly completed by a maintainer. Neither proposal adds commands or record types to 0.7.

- [Explain a Feature change with cited context](../features/F-00020/F-00020-agent-context.md "F-00020")
