---
schema: 3
uid: F-00020
type: feature
slug: agent-context
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/22
evidence: []
---

# Explain a Feature change with cited context

An agent about to change how a paused Task resumes needs to know which requirements apply, which revisions received approval and what was tested. Today it can follow several links and piece the answer together. Give it a read-only starting point with sources a maintainer can check.

Start with the [handoff Feature](../F-00017/F-00017-execution-handoff.md "F-00017") in this repository. Follow the handoff Design to the decision about execution. Keep the proposal status of that decision visible. Find the verification command for the handoff without running it. The [product vision](../../vision.md) puts this question before impact analysis and visualization.

## Acceptance criteria

1. In a clean checkout, run `docbokki context F-00017` and its `--json` form. Both identify the same Feature, Designs, cited decision, Milestone scope and verification evidence. A reader can follow each reason for inclusion to a file and line.
2. Preserve the recorded review state of each source. In a fixture with three Guides, only the active Guide documenting the Feature appears as current instructions. A draft, a retired Guide and an ordinary citation are distinguishable.
3. Historical evidence refers to the original commit and path even if that file changes or disappears in the current checkout. The response displays the command as data. No file, command or link in the response is executed or fetched.
4. Bound the result even for shared Designs and cyclic references. Report omitted items. Never follow a shared Design into another Feature’s unrelated work. An isolated Feature produces a valid, useful answer.
5. Reproduce the same answer from two clones. Show local changes and warnings. Reject an unknown ID, an invalid register or a changed snapshot before emitting any result. Preserve the index and every input byte.
6. Verify installed artifacts on a pre-Guide register and a Guide-enabled register. Document one example in the README and skill. Keep existing projects readable without migration.

## Scope

Start with one Feature. Defer Task and path targets, generated summaries, change comparison and graph rendering. No new record type, service, model call or register upgrade is required.

- [Build a bounded Feature context with citations](../../design/DS-00007-feature-context.md "DS-00007")
