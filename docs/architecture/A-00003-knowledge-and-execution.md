---
schema: 3
uid: A-00003
type: architecture
slug: knowledge-and-execution
state: draft
approval: null
---

# Project knowledge and execution

The [product vision](../vision.md) asks a person and an agent to continue the same work from a checkout. The [runtime architecture](A-00002-runtime.md "A-00002") already provides Markdown records, stable IDs, Git evidence and exact-version review. Version 0.4 adds Roadmaps and Milestones. This draft describes the Plan and Task behavior agreed for 0.5.0. Guides remain a later candidate.

The installed 0.5.0 CLI will load the [document ontology](A-00004-document-ontology.md "A-00004") and build a validated graph for each snapshot. The [runtime design](../design/DS-00004-ontology-runtime.md "DS-00004") defines which rules the package declares, how Python applies them and how earlier registers keep their behavior.

## Where facts live

The Feature connects the reason for a change to its execution. A project can continue to use a Feature alone. Adding a Milestone does not require Tasks, and a Task can belong to a Feature outside a Milestone.

| Authoritative source | What the author maintains | What readers can derive |
| --- | --- | --- |
| Roadmap | Ordered outcomes and links to Milestones under Now, Next or Later | A Roadmap annotated with current progress |
| Milestone | Goal, links to in-scope Features and an explicit completion decision | Accepted Features, outstanding scope and readiness for review |
| Feature | User outcome, acceptance criteria, evidence and review state | Related plans, designs and work still to verify |
| Plan | Integration rationale and preferred order of Tasks across Features | The next available action in this order and work that needs attention |
| Task | One owning Feature, action, prerequisites, state, handoff note and verification result | Ready or blocked work for that Feature |
| Guide | A procedure, prerequisites, expected result and links to relevant records | Where a procedure applies and which records refer to it |

The existing Architecture, Design, Decision and Term records supply context across these relationships. Preserve the current reciprocal links between standalone Designs and Features. For new relationships, the source in the table stores the link. Compute the reverse lookup so a new Task or Milestone can refer to an accepted Feature without editing its reviewed bytes.

The [handoff design](../design/DS-00003-plan-task-handoff.md "DS-00003") describes how an optional, independently reviewed Plan orders work. Two Plans can prioritize the same Tasks differently. Only a Task can declare a prerequisite. A Task can depend on work in another Feature. Reject missing targets, wrong target types and dependency cycles. Apply cycle detection to Task prerequisites only. Ordinary references may point in both directions.

## Roadmaps and shared scope

A project can maintain several Roadmaps. People and agents see the primary Roadmap by default and can select another Roadmap by ID. Switching the primary preserves all priorities, memberships and review history. Execution Plans have no primary.

Store the primary Roadmap ID once at project level. The first active Roadmap becomes primary. While any Roadmap is active, exactly one active Roadmap must be primary. Retiring the primary requires choosing a successor in the same change if another active Roadmap remains. With no active Roadmaps, show the available drafts and retired Roadmaps without choosing a default. Existing projects need no planning records.

A Milestone may appear once in each of several Roadmaps. Each Roadmap owns its own ordering. A Milestone can include many Features, and a Feature can contribute to several Milestones. Store membership on each Milestone and reject duplicate Feature IDs within it. Count a shared Feature once in each participating Milestone. For a count of distinct Features across a Roadmap, take the union of their IDs.

## What readers see

Read a consistent snapshot of the register, resolve its typed links and build reverse lookups. Use the same results to render a Markdown summary for people and a structured projection for agents. Include record IDs, states and paths so either reader can inspect the sources. Identify the revision or indicate that a view includes local edits. A broken reference should identify the offending record and prevent a misleading completion claim.

The [record and view decision](../decisions/D-00002-records-and-views.md "D-00002") keeps calculated progress out of authored records. An implementation may cache lookups, but deleting a cache must never discard a plan or change which work appears ready.

## Progress and review

- A Roadmap can move from draft to active to retired. Changing priority moves a milestone link within the Roadmap. It leaves delivery status alone.
- A Milestone moves from planned to active to completed. Compute progress from accepted Features divided by total membership. An empty Milestone has no scope and cannot be completed. When every Feature in an active Milestone is accepted, show **ready for review** and keep its state active.
- Only explicit confirmation by a human maintainer completes a Milestone. Recheck membership and acceptance against the reviewed revision before recording the decision. If the scope changed, require a fresh review. Preserve the completed scope and revision for later inspection.
- A Task belongs to one Feature and starts open. Only an open Task with all prerequisites done is available. A canceled prerequisite remains a blocker until someone revises the dependency. Show the reason and next step for paused work until someone explicitly resumes it. Finishing requires a passing command or reproducible manual check tied to a commit and file.
- Completing every Task still leaves the Feature subject to its own [acceptance evidence](../terms/T-00001-acceptance-evidence.md#definition "T-00001") and exact-version review. Closing a Milestone never authorizes a package upload. The [release process](../features/F-00014/F-00014-version-bump-cd.md "F-00014") retains its own checks and approvals.

## Worked handoff

The primary Product Roadmap places Reporting in Now. A second Roadmap for integrations places Accounting in Next. Reporting includes CSV export and Saved filters. Accounting includes the same CSV export Feature and Ledger import. Only Saved filters has been accepted.

An agent verifies that exported rows match the filter. It records the tested revision, test file, command and result. A second session follows the Feature to the streaming Design and checks the column headings. Both tests pass. The Feature still awaits acceptance.

| Event | Reporting | Accounting |
| --- | --- | --- |
| Both tests pass | 1 of 2 accepted, active | 0 of 2 accepted, active |
| A reviewer accepts CSV export | 2 of 2 accepted, ready for review | 1 of 2 accepted, active |
| A maintainer confirms Reporting | 2 of 2 accepted, completed | 1 of 2 accepted, active |

The two Milestones cover three distinct Features. Making the integrations Roadmap primary changes which plan opens first. Neither count changes.

## Coordination across clones

Two agents starting from the same commit may both see a Task as available. An in-progress entry reports intent in one checkout. Before starting work, refresh the shared branch and inspect linked issues or pull requests. If two claims surface, reconcile the owners and evidence before merging. When exclusive assignment matters, use one shared tracker for the claim and link it from Git. Do not maintain a second assignment queue.

## Execution boundary for 0.5.0

Keep a private checklist in its existing location. Share a Task when the action must survive a handoff. Add a Plan when the order needs explanation across Tasks. A Plan may link to a phase brief or qualification report. The linked document keeps its own review process. A checkmark in a private file, PR or Plan cannot change a Task verdict.

Derive availability in a clean clone from committed Tasks alone. A Plan orders the available work. Report paused work and cross-Feature blockers even if their resolution lies outside the Plan. Leave issue synchronization, automatic imports and assignment locks to other tools.
