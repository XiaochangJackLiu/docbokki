---
schema: 3
uid: F-00016
type: feature
slug: milestones
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/15
evidence: []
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
