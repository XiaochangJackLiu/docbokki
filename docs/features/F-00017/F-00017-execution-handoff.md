---
schema: 3
uid: F-00017
type: feature
slug: execution-handoff
state: accepted
approval:
  commit: 33aef040577391a816573e8292f118cd97478c2cd9e6c3d965349ccfb77b5a3e
  blob: ec52e3aaeaf198ac2b1326a8cdf4da090a21d4241e53ee6d0a5fe59f31a9f0b6
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/19
evidence:
- stage: delivery
  commit: ed18b7697fe5c00fce232660101db4ddfad6a8195b6c14147c019b62c110ae5a
  path: src/docbokki/graph.py
- stage: acceptance
  commit: ed18b7697fe5c00fce232660101db4ddfad6a8195b6c14147c019b62c110ae5a
  path: tests/handoff.py
  command: uv run --locked python tests/ontology_rules.py && uv run --locked python tests/handoff.py
---

# Resume work from a Plan and its Tasks

A contributor opens a fresh clone after a teammate left a failing check. They can find the next action, explain what it blocks and reproduce the check using only committed records. A coding agent reading the same revision reaches the same conclusion.

This is the next outcome in the [Product roadmap](../../roadmaps/R-00001-product.md "R-00001"). The [execution architecture](../../architecture/A-00003-knowledge-and-execution.md "A-00003") separates the work a team shares from a private checklist.

## What to deliver

A Task describes one verifiable action for one Feature. An optional Plan records the preferred order for tackling Tasks across Features and explains the reasons for that order. The same Task can appear in two Plans. Keep its progress, prerequisites and verification in one place.

The installed CLI must use one bundled ontology for the existing records and the new Plan and Task types. A clean clone needs only the matching CLI and the project records. The same graph drives validation, blocker explanations and recommendations.

## Acceptance criteria

1. Start with a single Task outside any Plan or Milestone. Give it one owning Feature, a concrete action and a check with an expected result. Leave the Feature file and any existing approval untouched.
2. Activate two independently reviewed Plans with different priorities and a shared Task. Reject a duplicate Task in one Plan and an approval for an outdated order. Show the first available action in each. Reordering one Plan must leave prerequisites, the other Plan, Feature acceptance and Milestone counts unchanged.
3. Use `depend` to add and remove a prerequisite independently of Plan order. Resolve prerequisites across Features, including Tasks outside the selected Plan. Explain blockers by ID and reason. Reject missing, duplicate, mistyped, self and cyclic dependencies. Canceling a prerequisite must never unblock its dependents.
4. Pause a Task after a failed check. In a clean clone, show its handoff separately and skip it in recommendations even when its prerequisites are done. Use the handoff to reproduce the failure, resume the Task explicitly and record a passing result against the fix. Verify that both a command and a reproducible manual procedure can count as evidence. Require the file and revision tested, expected and observed results and a passing verdict. Reject incomplete evidence and a failed latest check.
5. Use `next` globally and by Feature in Task ID order, and by active Plan in authored order. Show a person and an agent the same order, blockers, next actions, verification and source paths. Include the revision and local change indicator. Distinguish an empty Plan, blocked work and finished work. Never claim exclusive ownership across clones.
6. Reject invalid staged records even when the worktree has been repaired. Check independent clone collisions. Show that reads and migration previews leave older registers unchanged. Upgrade v2 and v3 directly to register v4 with `init --execution` only after explicit opt-in. Preserve schema 3, existing record bytes, approvals, the primary Roadmap if present and unrelated Markdown. A second run changes nothing. Demonstrate that finishing all Tasks cannot accept a Feature, complete a Milestone or authorize a release.
7. Prove that the installed CLI consumes the ontology. In isolated package fixtures, change one transition and one relationship bound without editing Python. Check that command behavior and staged validation follow the changed rules. Reject a broken or missing resource before any write. Ignore project overrides and keep candidate types unavailable.
8. Compare legacy, v2 and v3 fixtures against 0.4.0 before enabling v4. Verify that the staged hook uses staged rules even when the working copy differs. Exercise both the installed wheel and an installation built from the source archive outside the source tree.

## Scope limits

Keep private scratch work local. Leave issue assignment, scheduling, branch policy and deployment approvals with their current owners. Defer user-defined ontology extensions, general document search, standalone review and experiment records, and automated execution of verification commands.

## Designs

- [Plan order, Task dependencies and verified handoffs](../../design/DS-00003-plan-task-handoff.md "DS-00003")
- [Run document validation from the bundled ontology](../../design/DS-00004-ontology-runtime.md "DS-00004")

## Verification notes

### Delivery 1

The CLI loads the versioned package ontology and builds a typed graph from the selected Git tree. Register v4 enables Task handoffs, dependency checks, reproducible verification, independently reviewed Plans and read-only next-action queries. Existing projects opt in explicitly.

### Acceptance 2

Both suites passed on macOS with CPython 3.13.18. The isolated package followed edited transition and Step limits and rejected invalid resources. Two clean clones agreed on order, outside blockers and next actions for two Plans. Reordering required a new review and completing a Task left Feature acceptance unchanged.
