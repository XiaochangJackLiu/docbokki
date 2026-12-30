---
schema: 3
uid: F-00015
type: feature
slug: roadmaps
state: accepted
approval:
  commit: 394c6a1996bd85a569aa936aa21f5e4be1fa70f8c9c745fde113f296e6ad9fe4
  blob: 8cde6749d818968c15a3fd4ad4cb5231a62c05c7a21af1001f69a5401a2638c3
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/13
evidence:
- stage: delivery
  commit: 46828982360f4c0c3789678c4cb938ae50ffc76c5bec4b500bf94b5e80761fba
  path: src/docbokki/roadmap.py
- stage: acceptance
  commit: 46828982360f4c0c3789678c4cb938ae50ffc76c5bec4b500bf94b5e80761fba
  path: tests/roadmap.py
  command: sh tests/run.sh && uv run --locked python tests/native_ci.py darwin
---

# Plan work with multiple roadmaps and one primary

## Outcome

A maintainer can publish more than one plan in a project and choose which plan opens by default. A reader and a coding agent starting from the same checkout see the same priorities and can trace each outcome to its source. A plan is useful before the team has defined any Milestones.

The [product vision](../../vision.md), [planning architecture](../../architecture/A-00003-knowledge-and-execution.md "A-00003") and [record and view decision](../../decisions/D-00002-records-and-views.md "D-00002") define the scope. The development CLI adds Roadmaps through an explicit upgrade of an existing version 2 register. The 0.3.3 release supports the original five document types.

## First use in this repository

Start with a Product Roadmap. Put “Plan a release in Git” under Now and “Resume an unfinished task” under Next. Create a second Roadmap for integrations. A new session should open Product by default, inspect Integrations by ID and explain the order from the authored Markdown. Switching the default should leave both plans intact.

## Acceptance criteria

1. Create two independently numbered Roadmaps. Each has a stable ID, a Markdown file and a generated index entry. Retitling a draft preserves its ID and path.
2. With no active Roadmap, show how to start and list any existing plans. Activating the first reviewed draft makes it primary. A second activation preserves that choice. A user can switch to another active plan by ID.
3. Keep exactly one primary while any Roadmap is active. Reject an invalid replacement before changing files. Retiring the last active plan clears the selection. A retired plan remains readable by ID.
4. Present Now, Next and Later in the same order in Markdown and JSON. A reviewed priority change affects only its Roadmap. Reading from a clean clone reproduces the plan without local settings or a network connection.
5. Accept a plan with no Milestone links. Once Milestones exist, allow a Milestone in multiple plans but only once per plan. Moving it changes priority only. Reject unresolved or mistyped references.
6. Validate the worktree and the staged snapshot independently. Five-type projects remain valid without migration. Creating the first Roadmap preserves existing IDs, links, evidence and review receipts.

## Boundaries

This Feature owns Roadmap identity, priorities, default selection and revision history. Milestone scope and explicit human completion belong to the Milestone Feature. Progress calculations, Task management, release publication and external synchronization are separate work.

- [Roadmap records and primary selection](../../design/DS-00001-roadmap-records.md "DS-00001")

## Verification notes

### Delivery 1

The development CLI reads ordered Markdown outcomes, activates reviewed plans and updates the primary selection together with the index. Existing projects can opt in with `init --planning`.

### Acceptance 2

The regression suite and installed wheel checks passed locally on macOS with CPython 3.13.18. A clean clone returned identical plan data. The tests verified read-only failures, staged validation, interrupted upgrade recovery, collision repair and preservation of existing document bytes.
