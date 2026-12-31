---
schema: 3
uid: DS-00003
type: design
slug: plan-task-handoff
state: draft
approval: null
---

# Plan order, Task dependencies and verified handoffs

**Draft for the [0.5.0 handoff](../milestones/M-00003-0-5-execution.md "M-00003").** The [six execution decisions](../decisions/D-00002-records-and-views.md "D-00002") establish the behavior. The command names, paths, prefixes and storage format below remain proposals. The 0.4.0 CLI cannot create Plans or Tasks.

A maintainer wants to finish the export tutorial first. It depends on a test that still fails. A new contributor needs to know which check failed, how to resume it and what else is available. A sorted list of Features cannot answer those questions.

## Two workflows to support

- **Private worktree checklist.** A developer keeps exploratory notes locally. A contributor should be able to share just the next reproducible action and its evidence. The CLI must never discover, import or publish private checklists automatically.
- **Shared phase plan.** A team separates phase order, design review and qualification evidence. Keep the rationale and review questions in ordinary Markdown. A Plan should let the team order work across Features and link to those documents. An installed baseline can pass while a new behavior still needs verification.

In both cases the project keeps its existing paths, PR conventions and review procedures.

## Who owns each fact?

| Record | Authored facts | Derived from other records |
| --- | --- | --- |
| Task (`TK`) | One Feature, action, expected check, prerequisite Tasks, state, handoff and observations | Unmet prerequisites, dependent Tasks and Plans that use it |
| Plan (`P`) | Objective, integration rationale, ordered Task links and links to existing procedures | Feature grouping, blockers and next available action |

Every Task has exactly one owning Feature. It can belong to zero or more Plans. A Plan can span Features. Reject duplicate Task links in its Steps list. Do not store a second Feature list, status column or progress percentage in the Plan. A Milestone continues to count accepted Features. A Roadmap continues to prioritize outcomes.

Propose `docs/tasks/` and `docs/plans/` with independent five-digit sequences and immutable slugs. Use one bound Feature link under `## Feature`, a flat list of bound Task links under `## Prerequisites` and a human-readable `## Check` on a Task. An empty prerequisite list is valid. A Plan ends with `## Steps`, an ordered list with one bound Task per item. Links in prose provide context only. Preserve unrelated files such as `docs/plans/phase-2.md`.

## Availability and handoff

A prerequisite is satisfied only when it is done. Validate the whole graph, including links outside the selected Plan. Reject missing targets, wrong types, repeated edges, self-dependencies and cycles. Report the offending IDs and the cycle path. Ignore ordinary references when checking cycles.

| State | What the next contributor can do |
| --- | --- |
| `open` | Start once all prerequisites are done. Show any blockers alongside the action. |
| `in-progress` | Continue, record an observation, pause, finish or cancel. A failed check leaves the work unfinished. |
| `paused` | Read the reason and next step. Resume explicitly once prerequisites are satisfied. |
| `done` | Inspect the successful check and its source revision. |
| `canceled` | Inspect the reason. Any dependent stays blocked until its prerequisites are revised. |

Allow cancellation from any unfinished state with a reason. Edit the action, check and prerequisites only while open or paused. Changing the action, check or prerequisites invalidates prior observations for completion. Keep done and canceled records closed. Use a follow-up Task for changed work. In-progress work describes a checkout and confers no exclusive claim across clones.

Each observation records a reachable commit, repository file at that commit, command or manual procedure, expected outcome, observed result and verdict. Keep unsuccessful observations. Finishing requires the latest observation to pass for the current action and check, with every prerequisite still done. Validate the evidence before changing state. Never execute commands from a record. The existing [Feature evidence rules](../terms/T-00001-acceptance-evidence.md#definition "T-00001") still apply separately.

## Plan review

A Plan has its own ID and starts in draft. A maintainer activates a committed draft with exact-revision review of its rationale and ordered links. The receipt covers the Plan itself. The linked Tasks keep their own history. Reopen the Plan as a draft before changing the order and review the new revision before reactivation. Reject approval of a superseded order. Task progress leaves the reviewed Plan bytes intact. Show a preview for a draft and history for a retired Plan. Recommend actions only for active Plans.

## Worked handoff

These IDs belong to an illustrative project. The export and documentation Features have separate owners.

| Task | Owning Feature | Prerequisite | Recorded state |
| --- | --- | --- | --- |
| `TK-00001` Check CSV headings | Export | None | Paused after a failed check |
| `TK-00002` Record the tutorial | Documentation | `TK-00001` | Open |
| `TK-00003` Check filtered rows | Export | None | Open |
| `TK-00004` Check keyboard navigation | Documentation | None | Open |

| Active Plan | Preferred order | First available action |
| --- | --- | --- |
| Export (`P-00001`) | Tutorial, filtered rows, keyboard navigation | Check filtered rows |
| Accessibility (`P-00002`) | Keyboard navigation, filtered rows | Check keyboard navigation |

The heading check is outside both Plans. It still blocks the tutorial.

1. Open the export Plan and follow the tutorial blocker to the paused heading check. Compare the two Plans. They agree on the state of the shared Tasks even though their recommendations differ.
2. A new contributor opens Task 1 and reads the previous check, `pytest tests/test_csv.py -k headings`. The expected first row is `name,total`. The actual first row was data. The handoff says to inspect the empty-header branch and repeat the check.
3. Resume Task 1, commit the fix, run the check and record the passing result against the committed test file. After marking the heading check done, the export Plan recommends recording the tutorial. The accessibility Plan still recommends checking keyboard navigation. Neither Feature has been accepted by this action.
4. In a separate test, cancel the heading check instead. The tutorial remains blocked with the cancellation reason. Closing the prerequisite through cancellation cannot unblock the tutorial.

### Two checks a reviewer can reproduce

| Task | Verification at the tested commit | Expected and observed results | Verdict |
| --- | --- | --- | --- |
| Heading check | Run `pytest tests/test_csv.py -k headings` against `tests/test_csv.py`. | Expected `name,total` in the first row. Observed a data row. | Fail and pause with a next step. |
| Keyboard navigation | Open the committed `examples/export.html`, focus the filter input and press Tab once. | Expected focus on Export. Observed focus on Export. | Pass. |

These are illustrative observations. A real entry must also identify the tested commit. Reject a bare “looks good” or a procedure with no observed outcome. A passing manual check satisfies the Task only.

### A pause without a blocker

Pause the keyboard check while waiting for a reviewer. The accessibility Plan must show its handoff and recommend the filtered rows check instead. If the filtered rows check is already done, return no next action and explain that the keyboard check awaits resumption. Only explicit resumption moves it back to work in progress.

## Proposed CLI contract

Read a Plan by ID with `docbokki plan P-00001` and an individual Task with `docbokki task TK-00001`. Both accept `--json`. Use one validated snapshot for text and JSON. Include revision, dirty flag, IDs, titles, states and paths. A Task view includes its owning Feature, blockers with reasons, next step and verification history.

For an active Plan, scan the authored order and select the first open Task whose prerequisites are done. List paused and in-progress work separately so a handoff remains visible. A missing next action must explain whether the Plan is empty, blocked, awaiting resumption, in progress or closed out. Report canceled work separately from success. A broken graph returns an error instead of a recommendation.

The first export snapshot would include these JSON fields.

```json
{
  "id": "P-00001",
  "next_task_id": "TK-00003",
  "blocked": [
    {"id": "TK-00002", "blocked_by": ["TK-00001"]}
  ]
}
```

## Compatibility and verification

Require explicit opt-in and provide a dry run that writes nothing. Version 4 is the proposed format for the upgrade. Allow a version 2 project to enable execution without creating a Roadmap or Milestone. Preserve planning settings for version 3 projects. Keep legacy registers readable. Never auto-upgrade on a read. Warn that older clients cannot validate the new format. Check for path collisions before writing settings, scoped LF rules or the generated index.

Verify the example in independent clones. Compare human and JSON output at the same commit. Change only the worktree and check the dirty flag. Stage a cycle, repair it only in the worktree and confirm staged validation still fails. Exercise independent ID collisions, stale Plan approval, a missing evidence file, a failed check after a pass and a canceled prerequisite. Confirm existing Feature and Milestone receipts remain byte-identical.

## Suggested delivery order after review

1. Prove the opt-in upgrade, allocation, staged validation and rollback on a conflicting path. Keep existing register versions in the test matrix.
2. Implement Task creation, dependencies, handoff and verification. Demonstrate a cross-Feature blocker without a Plan.
3. Add ordered Plans and both views. Reproduce the example in clean clones, then document the installed CLI and agent workflow before delivery review.

## Remaining format choices

Settle the record prefixes, file layout, register version and CLI spelling against the worked handoff before implementation. Keep the same behavior regardless of the chosen syntax.

## Related Feature

- [Resume work from a Plan and its Tasks](../features/F-00017/F-00017-execution-handoff.md "F-00017")
