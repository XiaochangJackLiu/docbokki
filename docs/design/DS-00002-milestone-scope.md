---
schema: 3
uid: DS-00002
type: design
slug: milestone-scope
state: active
approval:
  commit: 11d65c0dee57346c15595dc72e88903d3a91fe5094fd7956c9d3d612a7950060
  blob: 382553c845c524ea770539b6400093758e19f2699331868cc59f92ca92505dc2
---

# Milestone membership, progress and completion

A Milestone answers two questions. What work belongs to this goal? Has a maintainer confirmed the result? The [planning architecture](../architecture/A-00003-knowledge-and-execution.md "A-00003") and [Roadmap design](DS-00001-roadmap-records.md "DS-00001") separate these judgments from the order of work.

## One source for scope

Use the existing schema and approval receipt. Store each Milestone under `docs/milestones/` with an independent five-digit M number and immutable slug. A body starts with the goal. A final `## Scope` section is empty or contains a flat list of bound Feature links, one per item. For example, the following is the start of a 0.4 plan.

```markdown
Plan a release from a clean checkout and see what needs review.

## Scope

- [Choose priorities](../features/F-00015/F-00015-roadmaps.md "F-00015")
- [Check release scope](../features/F-00016/F-00016-milestones.md "F-00016")
```

Allow `new milestone --title NAME --text GOAL --feature ID` with repeated Feature options. Use `link` to add one Feature or `edit --body-file` to revise the goal and list together. Context links outside Scope contribute no members. Validate membership before deduplicating references. Never rewrite the Feature.

Require an opted-in version 3 register. Add a scoped LF rule in the same transaction as the first Milestone. Existing projects without Milestones keep their bytes. Extend allocation, staged checks, history, index generation and draft collision repair.

## Views and priority

A Roadmap bullet can start with one bound Milestone link followed by a rationale. Reject additional or misplaced Milestone links and duplicates anywhere in the same plan. Preserve the visible label, rationale and typed identity. A plain outcome contributes no scope.

Use `milestone ID` and `milestone ID --json` to read members in authored order, their states and paths, outstanding IDs and reverse links to plans. Use the same projection for Roadmap progress, taking the union of Feature IDs for a plan total. A Feature counts only in the accepted state. Empty scope reports zero members. A clean clone needs no cached results.

## Human completion

Move from planned to active with `state ID active`. Keep the goal and membership editable until completion. An active Milestone with nonempty, fully accepted scope is ready for review. This indicator is derived.

After a maintainer reviews the active record and its accepted Features, use `state ID completed --reviewed REV`. Reuse the existing exact-byte, allocation and ancestry checks. Require every member to be accepted at that revision and still match the reviewed blob. Validate the same invariant in the proposed Git index. Preserve the immutable receipt and all membership after completion. No command publishes a release.

## Verification

Exercise two overlapping Milestones in two plans. Move a priority in one plan and inspect the other. Compare a clean clone, reject a stale candidate after changing scope and a revision that predates acceptance, then complete one goal explicitly. Verify staged failures despite worktree repairs and test independent draft allocations.

- [Track shared Milestone scope and confirm completion](../features/F-00016/F-00016-milestones.md "F-00016")
