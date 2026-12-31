---
schema: 3
uid: DS-00003
type: design
slug: plan-task-handoff
state: draft
approval: null
---

# Plan order, Task dependencies and verified handoffs

**Draft for the [0.5.0 handoff](../milestones/M-00003-0-5-execution.md "M-00003").** The [six execution decisions](../decisions/D-00002-records-and-views.md "D-00002") establish the behavior. The technical choices below follow the [document ontology](../architecture/A-00004-document-ontology.md "A-00004"). The [ontology runtime](DS-00004-ontology-runtime.md "DS-00004") supplies the type, lifecycle and relationship rules for these commands. The 0.4.0 CLI cannot create Plans or Tasks.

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

## File format for 0.5.0

Allocate `P` for Plan and `TK` for Task. `T` remains Term. Each new type has its own five-digit sequence starting at `00001`. Use `docs/plans/P-00001-export.md` and `docs/tasks/TK-00001-headings.md`, with immutable slugs. Reuse the register’s allocation history, merge collision checks and draft repair rules. Do not overwrite independently allocated IDs or treat ordinary files such as `docs/plans/phase-2.md` as records.

Keep `schema: 3` on each file. The register’s format version controls the enabled types. Both new types use `schema`, `uid`, `type`, `slug`, `state` and `approval` in YAML front matter. Start with `approval: null`. Only a Plan can acquire a review receipt. A Task also starts with `evidence: []`. Keep the title and human-authored content in Markdown.

| Record | Markdown location | Interpretation |
| --- | --- | --- |
| Task | Opening prose | One concrete action |
| Task | `## Feature` | Exactly one bound Feature link |
| Task | `## Prerequisites` | Flat list of bound Task links, one per bullet. Empty is valid. |
| Task | `## Check` | How to verify the action and the expected result |
| Task | `## Handoff` | Reason and next step when paused, reason when canceled |
| Plan | Opening prose | Objective and rationale for integration order |
| Plan | Final `## Steps` | Ordered list of bound Task links, one per item. An empty Plan has no next action. |

Use the existing relative path and ID link title convention. A prose citation adds neither a prerequisite nor a Step. Creation flags supply the structural links. Reject duplicate structural input from flags and the body. A new Task body contains the action and Check. A new Plan body contains its objective and rationale. Use the complete structured Markdown body for subsequent edits. The written Markdown is the single source for subsequent reads.

## Availability and handoff

A prerequisite is satisfied only when it is done. Validate the whole graph, including links outside the selected Plan. Reject missing targets, wrong types, repeated edges, self-dependencies and cycles. Report the offending IDs and the cycle path. Ignore ordinary references when checking cycles.

| State | What the next contributor can do |
| --- | --- |
| `open` | Start once all prerequisites are done. Show any blockers alongside the action. |
| `in-progress` | Continue, record an observation, pause, finish or cancel. A failed check leaves the work unfinished. |
| `paused` | Read the reason and next step. Resume explicitly once prerequisites are satisfied. |
| `done` | Inspect the successful check and its source revision. |
| `canceled` | Inspect the reason. Any dependent stays blocked until its prerequisites are revised. |

Allow cancellation from any unfinished state with a reason. Edit the action, check and prerequisites only while open or paused. Changing the action, check or prerequisites invalidates prior observations for completion. After an edit to the verification basis, record the number of existing observations in the managed `invalidated_attempts` field. Ignore that prefix when checking completion, even if a later edit restores the original wording. A pause or resume alone leaves the count unchanged. Keep done and canceled records closed. Use a follow-up Task for changed work. In-progress work describes a checkout and confers no exclusive claim across clones.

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

## CLI contract for 0.5.0

These examples use the development CLI with a v4 register. IDs assume an illustrative register where the referenced records already exist. The two creation examples illustrate syntax independently of the numbered handoff.

```sh
docbokki new task --title "Record the tutorial" --feature F-00002 --depends-on TK-00001 --body-file action.md
docbokki new plan --title "Export" --task TK-00002 --task TK-00003 --task TK-00004 --body-file rationale.md
```

Repeat `--depends-on` for prerequisites and `--task` for ordered Steps. Omit them for a standalone action with no prerequisites or an empty Plan. Commit the Plan and review that revision. If the reviewed commit is still `HEAD`, activate it with `docbokki state P-00001 active --reviewed HEAD`.

| Intent | Command | Effect |
| --- | --- | --- |
| Add a dependency | `docbokki depend TK-00003 TK-00002` | The first Task now requires the second. Append `--remove` to remove just that edge. |
| Append a Step | `docbokki link P-00001 TK-00004` | Append to a draft Plan. Reject a duplicate. General references cannot establish prerequisites. |
| Start or explicitly resume | `docbokki state TK-00001 in-progress` | Recheck prerequisites first. |
| Pause | `docbokki state TK-00001 paused --reason "Missing header" --next "Inspect the empty-header branch"` | Preserve the attempt and expose the handoff. |
| Cancel | `docbokki state TK-00001 canceled --reason "Export removed"` | Close the Task and explain why dependents remain blocked. |
| Finish | `docbokki state TK-00001 done` | Validate the latest applicable attempt and prerequisites, then freeze the Task. |

Record an observation after running the check against the tested commit. For a manual check replace `--command` with `--procedure`. Supply exactly one. Persist an ordered list of entries with `commit` resolved to the full ID, `path`, `method` (`command` or `manual`), the corresponding `command` or `procedure`, `expected`, `observed` and `verdict` (`failed` or `passed`).

```sh
docbokki evidence TK-00001 verification --commit HEAD --path tests/test_csv.py \
  --command "pytest tests/test_csv.py -k headings" --expected "First row is name,total" \
  --observed "First row is data" --verdict failed
```

### Read work from one snapshot

Use `docbokki plan P-00001` for the authored order and `docbokki task TK-00001` for one action, its owning Feature, prerequisites, blockers, handoff and verification history. Both support `--json`. Include revision, dirty flag, IDs, titles, states and paths. Text and JSON must agree.

| Query | Candidates in priority order |
| --- | --- |
| `docbokki next` | All Tasks by stable Task ID, including those outside Plans |
| `docbokki next --feature F-00001` | Tasks owned by that Feature by stable Task ID |
| `docbokki next --plan P-00001` | Steps in the selected active Plan in authored order |

Allow `--json` on all three queries. Reject combined selectors. Resolve the entire prerequisite graph before filtering. Select the first open Task whose prerequisites are all done. Return its ID or `null`. Reading never claims work. `blocked` is a derived condition, never a stored state. List blockers by ID and reason, including canceled prerequisites. Keep `paused` and `in_progress` groups visible separately.

Explain an empty selection, blocked work, a pending resumption, work underway or a finished selection. Distinguish cancellations from successful completion. A broken graph returns an error instead of a recommendation. A draft or retired Plan supplies no recommendation in Plan scope. Its Tasks can still appear in global and Feature queries.

The initial export Plan view includes this subset of fields. The paused prerequisite lies outside the Plan.

```json
{
  "id": "P-00001",
  "next_task_id": "TK-00003",
  "blocked": [
    {"id": "TK-00002", "blocked_by": ["TK-00001"], "reason": "Heading check paused"}
  ]
}
```

## Compatibility and verification

Preview with `docbokki init --execution --dry-run` without writing anything. Apply explicitly with `docbokki init --execution`. Upgrade register version 2 or 3 directly to `register_version = 4` without requiring planning records. Preserve the primary Roadmap, previous record bytes and approval receipts. Keep legacy `records/` registers readable. Never auto-upgrade on a read. Warn that older clients cannot validate v4.

Preflight reserved paths and conflicts before updating settings, scoped LF rules and the generated index. Apply the change as a unit, restore the prior tree on failure and make a repeated invocation a no-op. Validate the staged tree independently of the worktree.

Verify the example in independent clones. Compare human and JSON output at the same commit. Change only the worktree and check the dirty flag. Stage a cycle, repair it only in the worktree and confirm staged validation still fails. Exercise independent ID collisions, stale Plan approval, a missing evidence file, a failed check after a pass and a canceled prerequisite. Confirm existing Feature and Milestone receipts remain byte-identical.

## Delivery order after review

1. Establish parity for existing registers using the bundled ontology. Verify staged resource isolation and prove that changing a test rule changes behavior.
2. Prove the opt-in upgrade, allocation, staged validation and rollback on a conflicting path. Keep existing register versions in the test matrix.
3. Implement Task creation, dependencies, handoff and verification. Demonstrate a cross-Feature blocker without a Plan.
4. Add ordered Plans and the Plan, Task and next-action views. Reproduce the example in clean clones, then document the installed CLI and agent workflow before delivery review.

## Regression cases

In the initial handoff, global selection yields `TK-00003`. Filtering to Documentation yields `TK-00004`. Moving the tutorial within a Plan cannot unblock it. After the heading check is done, global selection yields `TK-00002`. Verify that an edit to the check after a pass requires fresh evidence even if a contributor later restores the old text.

## Related Feature

- [Resume work from a Plan and its Tasks](../features/F-00017/F-00017-execution-handoff.md "F-00017")
