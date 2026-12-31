---
schema: 3
uid: F-00017
type: feature
slug: execution-handoff
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/19
evidence: []
---

# Resume work from a Plan and its Tasks

A contributor opens a fresh clone after a teammate left a failing check. They can find the next action, explain what it blocks and reproduce the check using only committed records. A coding agent reading the same revision reaches the same conclusion.

This is the next outcome in the [Product roadmap](../../roadmaps/R-00001-product.md "R-00001"). The [execution architecture](../../architecture/A-00003-knowledge-and-execution.md "A-00003") separates the work a team shares from a private checklist.

## What to deliver

A Task describes one verifiable action for one Feature. A Plan gives a team an optional order for tackling Tasks across Features, with the reasons for that order. The same Task can appear in two Plans. Keep its progress, prerequisites and verification in one place.

## Acceptance criteria

1. Start with a single Task outside any Plan or Milestone. Give it one owning Feature, a concrete action and a check with an expected result. Leave the Feature file and any existing approval untouched.
2. Use two Plans with different priorities and a shared Task. Show the first available action in each. Reordering one Plan must leave prerequisites, the other Plan, Feature acceptance and Milestone counts unchanged.
3. Resolve prerequisites across Features, including Tasks outside the selected Plan. Explain blockers by ID and reason. Reject missing, duplicate, mistyped, self and cyclic dependencies. Canceling a prerequisite must never unblock its dependents.
4. Commit a failed check and a handoff with the next step. From a clean clone, reproduce the failure, resume the Task and record a passing check against a committed file. A failed or incomplete result cannot finish the Task.
5. Show a person and an agent the same order, blockers, next actions, verification and source paths. Include the revision and local change indicator. Distinguish an empty Plan, blocked work and finished work. Never claim exclusive ownership across clones.
6. Reject invalid staged records even when the worktree has been repaired. Check independent clone collisions and validate older registers without rewriting existing records. Demonstrate that finishing all Tasks cannot accept a Feature, complete a Milestone or authorize a release.

## Scope limits

Keep private scratch work local. Leave issue assignment, scheduling, branch policy and deployment approvals with their current owners. Defer general document search, standalone review and experiment records, and automated execution of verification commands.

- [Plan order, Task dependencies and verified handoffs](../../design/DS-00003-plan-task-handoff.md "DS-00003")
