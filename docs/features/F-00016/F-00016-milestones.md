---
schema: 3
uid: F-00016
type: feature
slug: milestones
state: accepted
approval:
  commit: a89f1671ba1fcef4bee960c1f9d0f6ba585e8c1e729b507d316202f1c3ede33d
  blob: fd3ed16a3677385a74aa9dcfb17cf10f24488546807b0b8991a79f181d4f1c45
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/15
evidence:
- stage: delivery
  commit: b8712a77a35bc236f99d591157d2dcb183dc4eb36f0c56393468386043693db0
  path: src/docbokki/milestone.py
- stage: acceptance
  commit: b8712a77a35bc236f99d591157d2dcb183dc4eb36f0c56393468386043693db0
  path: tests/milestone.py
  command: sh tests/run.sh && uv run --locked python tests/native_ci.py darwin
---

# Track shared Milestone scope and confirm completion

## Outcome

A maintainer planning a release can name a goal, choose Features from the register and see what remains to be accepted. A new contributor or agent can reproduce the same answer offline, trace every count to the underlying records and see who still needs to make a completion decision.

Start with the [Roadmap capability](../F-00015/F-00015-roadmaps.md "F-00015") and this Feature as the scope of the 0.4 planning goal. The [planning architecture](../../architecture/A-00003-knowledge-and-execution.md "A-00003") describes how two plans can share the same work.

## Acceptance criteria

1. Create an independently numbered Milestone in a planning register. Edit its goal and scope while planned or active. Preserve existing Feature files and approval receipts byte for byte.
2. Reject missing, mistyped and repeated members. Let two Milestones share a Feature. Count it once in each and once across the distinct scope of a Roadmap.
3. Bind an outcome to a Milestone once per Roadmap. Reordering a plan changes neither membership nor completion. Keep standalone outcomes valid.
4. Show accepted and outstanding Features, source paths, revision and checkout state in the CLI and JSON. Reproduce the same results in a fresh clone. Empty scope cannot be ready.
5. When all members are accepted, show an active Milestone as ready for review. Require a maintainer to confirm the exact committed goal, scope and accepted Feature versions. Reject stale reviews, protect completed records and leave publication independent.
6. Check committed evidence, staged changes and branch collisions. Preserve existing five-type and Roadmap-only registers without an automatic migration.

## Boundaries

The Milestone owns scope. Roadmaps own priority. Features own acceptance. Task scheduling, assignments, release automation and new publishing permissions remain separate.

- [Milestone membership, progress and completion](../../design/DS-00002-milestone-scope.md "DS-00002")

## Verification notes

### Delivery 1

The CLI reads scope from Markdown, reports outstanding Features and verifies the reviewed goal and accepted Feature versions before recording completion.

### Acceptance 2

The full regression suite and native wheel checks passed locally on macOS with Python 3.13.18. Two plans shared a Milestone, shared scope counted once per plan and stale reviews failed. A clean clone reproduced the completed goal. In a separate temporary integration checkout the 0.4 example showed one of two Features accepted.
