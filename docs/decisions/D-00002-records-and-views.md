---
schema: 3
uid: D-00002
type: decision
slug: records-and-views
state: proposed
approval: null
---

# Choose between records and generated views

A plan contains judgments a maintainer must make and facts the CLI can compute. For example, “CSV export comes first” is a choice. “One of three features has been accepted” follows from membership and feature states. Storing both as editable text lets them drift apart.

The [product vision](../vision.md) calls for people and agents to work from the same checkout. This proposal builds on the [decision to keep formal records in Git](D-00001-keep-formal-records-in-git.md "D-00001").

## Proposed rule

Give a concept its own record when it needs a stable link, contains an independent human or agent judgment, and has a lifecycle or validation rule of its own. Generate a view when the answer can be reconstructed from other records at a given revision. Use ordinary Markdown when a page needs neither an ID nor a managed lifecycle.

## Apply the rule

Version 0.4 supports the original five types plus Roadmap and Milestone. Plan and Task are candidates for 0.5.0. Guide remains a later candidate. The proposed [architecture](../architecture/A-00003-knowledge-and-execution.md "A-00003") defines which record owns each relationship. The prefixes for Plan, Task and Guide are provisional.

| Record | What an author records | What warrants a separate identity |
| --- | --- | --- |
| Roadmap (`R`) | Outcomes, their priority and the reasons for ordering milestones | A team can revise direction or retire a plan while preserving its history. |
| Milestone (`M`) | A delivery goal, its scope and an explicit completion decision | Scope can change independently of a release tag. Completion requires evidence that the goal was met. |
| Plan (`P`) | An integration strategy and preferred Task order | Two teams can order the same work differently without changing its dependencies. |
| Task (`TK`) | A bounded action, its owning Feature, prerequisites, handoff notes and verification | The action can be blocked, resumed, verified or canceled independently. |
| Guide (`G`) | A procedure, prerequisites and a way to check the result | A shared procedure can need review or retirement independently of the Feature that introduced it. |

A short checklist can stay in a Feature. A project vision can stay in an ordinary Markdown page. Introduce a Guide only when the procedure needs its own review history. Existing runbooks keep their paths until their authors choose to migrate them.

Derive milestone counts, task availability, backlinks, search results and diagrams. A rendered roadmap combines authored priorities with those derived results. Regenerating it must leave the authored priorities intact. Keep release publication in the existing [release workflow](../features/F-00013/F-00013-release-automation.md "F-00013"). A milestone can span releases.

## Why propose a Plan?

A Task dependency tells us that a test must pass before a tutorial can be recorded. It cannot tell us whether to check keyboard navigation or filtering first when both are available. A Roadmap prioritizes outcomes, and a Milestone defines scope. Putting Task order in either would tie execution to release planning.

Use a Plan when contributors need to share and review an order independently. For one action, a Task alone suffices. For a private sequence, keep a checklist. The [handoff design](../design/DS-00003-plan-task-handoff.md "DS-00003") tests this choice against two teams sharing work. If a plain checklist and a generated list of available Tasks answer the same questions, defer a separate Plan record.

## Agreed planning rules

1. **Support multiple Roadmaps with one primary.** A maintainer may need a product plan and an integration plan. A shared default lets a person and an agent start from the same priorities while each plan keeps its own ordering.
2. **Allow many-to-many membership between Milestones and Features.** A shared capability can serve more than one outcome. Link the same Feature from each Milestone so its evidence and acceptance have a single source.
3. **Calculate progress automatically and require human confirmation to complete a Milestone.** Feature acceptance answers whether the listed scope passed review. A maintainer must also judge whether that scope achieved the delivery goal. A full progress count alone cannot close the Milestone.

## Alternatives and costs

- **Put all work in Feature checklists.** This is easy to start, but a checklist item lacks a stable target for dependencies and evidence when work changes hands.
- **Import every issue and status into Git.** This makes offline reporting convenient but creates two places to update the same state. Link to an external issue when that system owns execution.
- **Generate the entire roadmap from versions and labels.** This exposes shipped scope but loses prioritization, deferred work and the reasons for a change in direction.

Each new type adds parser, migration, validation and review costs. Review the Plan and Task proposals against an actual handoff before committing to their formats.

## Review before implementation

Use the CSV example to check that a priority change edits one source, a failed task cannot imply Feature acceptance, and a new clone can reproduce progress from committed records. Revisit this choice if a team must maintain parallel status fields to answer those questions.
