---
schema: 3
uid: A-00003
type: architecture
slug: knowledge-and-execution
state: draft
approval: null
---

# Project knowledge and execution

The [product vision](../vision.md) asks a person and an agent to continue the same work from a checkout. The [runtime architecture](A-00002-runtime.md "A-00002") already provides Markdown records, stable IDs, Git evidence and exact-version review. This draft describes how planning and execution could use those mechanisms. It introduces no new commands or file formats.

## Where facts live

The Feature connects the reason for a change to its execution. A project can continue to use a Feature alone. Adding a Milestone does not require Tasks, and a Task can belong to a Feature outside a Milestone.

| Authoritative source | What the author maintains | What readers can derive |
| --- | --- | --- |
| Roadmap | Ordered outcomes and links to Milestones under Now, Next or Later | A plan annotated with current progress |
| Milestone | Goal, links to in-scope Features and an explicit completion decision | Accepted Features, outstanding scope and readiness for review |
| Feature | User outcome, acceptance criteria, evidence and review state | Related plans, designs and work still to verify |
| Task | One owning Feature, action, prerequisites, state, handoff note and verification result | Ready or blocked work for that Feature |
| Guide | A procedure, prerequisites, expected result and links to relevant records | Where a procedure applies and which records refer to it |

The existing Architecture, Design, Decision and Term records supply context across these relationships. Preserve the current reciprocal links between standalone Designs and Features. For new relationships, the source in the table stores the link. Compute the reverse lookup so a new Task or Milestone can refer to an accepted Feature without editing its reviewed bytes.

A milestone can include many Features. Count each Feature once per milestone. A milestone can appear in several plans, but only once in a given plan. A Task can depend on work in another Feature. Reject missing targets, wrong target types, duplicate membership and dependency cycles. Apply cycle detection to Task prerequisites only. Ordinary references may point in both directions.

## What readers see

Read a consistent snapshot of the register, resolve its typed links and build reverse lookups. Use the same results to render a Markdown summary for people and a structured projection for agents. Include record IDs, states and paths so either reader can inspect the sources. Identify the revision or indicate that a view includes local edits. A broken reference should identify the offending record and prevent a misleading completion claim.

The [record and view decision](../decisions/D-00002-records-and-views.md "D-00002") keeps calculated progress out of authored records. An implementation may cache lookups, but deleting a cache must never discard a plan or change which work appears ready.

## Progress and review

- A Roadmap can move from draft to active to retired. Changing priority moves a milestone link within the plan. It leaves delivery status alone.
- A Milestone moves from planned to active. Count accepted Features against total scope. An empty milestone has no scope. A nonempty milestone with every Feature accepted is ready for a maintainer to review. Closing it records the decision against the reviewed scope. Later replanning must preserve that history.
- A Task starts open. It is available if all prerequisites are done. A canceled prerequisite remains a blocker until someone revises the dependency. Record the reason and next step when pausing work. A failed check leaves work open or in progress. Finishing requires a verification result tied to a commit and file.
- Completing every Task still leaves the Feature subject to its own [acceptance evidence](../terms/T-00001-acceptance-evidence.md#definition "T-00001") and exact-version review. Closing a Milestone never authorizes a package upload. The [release process](../features/F-00014/F-00014-version-bump-cd.md "F-00014") retains its own checks and approvals.

## Worked handoff

A milestone contains two Features, CSV export and saved filters. Saved filters is accepted. CSV export is delivered and awaits review. The progress view shows **1 of 2 accepted**.

An agent verifies that exported rows match the filter. It records the tested revision, test file, command and result. Its handoff points to the remaining column-heading check. A second session follows the owning Feature to the streaming Design and reads the test result before continuing. Even after both checks pass, the count stays at **1 of 2**. Only acceptance of the CSV Feature changes it to **2 of 2**. The maintainer can now review the milestone goal.

## Coordination across clones

Two agents starting from the same commit may both see a Task as available. An in-progress entry reports intent in one checkout. Before starting work, refresh the shared branch and inspect linked issues or pull requests. If two claims surface, reconcile the owners and evidence before merging. When exclusive assignment matters, use one shared tracker for the claim and link it from Git. Do not maintain a second assignment queue.

## First implementation boundary

Start with Roadmap and Milestone membership, validation and read-only progress. Exercise the example above in two clean clones, then change only a priority and confirm the count stays fixed. Check that an existing five-type register still validates without rewriting records or invalidating receipts. Task coordination, Guide review and external integrations can follow independently.
