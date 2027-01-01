---
schema: 3
uid: F-00020
type: feature
slug: agent-context
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/22
evidence:
- stage: delivery
  commit: c90e3079dd314341e64310c3f1ea2c56ffb9a25c6fe24192f940546de37537ba
  path: src/docbokki/context.py
- stage: acceptance
  commit: c90e3079dd314341e64310c3f1ea2c56ffb9a25c6fe24192f940546de37537ba
  path: tests/unit/test_context.py
  command: uv run --locked python -m unittest discover -s tests/unit
- stage: acceptance
  commit: 0d62b83b7dc90a975bd09d79e64608136d535e6c05838069cc0877549f8b043c
  path: tests/native_ci.py
  command: uv run --locked python tests/native_ci.py darwin
- stage: acceptance
  commit: 0d62b83b7dc90a975bd09d79e64608136d535e6c05838069cc0877549f8b043c
  path: tests/handoff.py
  command: uv run --locked docbokki context F-00017 && uv run --locked docbokki context F-00017 --json
- stage: acceptance
  commit: c90e3079dd314341e64310c3f1ea2c56ffb9a25c6fe24192f940546de37537ba
  path: tests/feature_context.py
  command: uv run --locked python tests/feature_context.py
- stage: acceptance
  commit: b96df10143e7fb6bf9111ed466c3bfbd9f258c0d6244b9b666377dc36fdbab28
  path: tests/run.sh
  command: sh tests/run.sh origin/main
- stage: acceptance
  commit: d3d21ccbd4ca570c67f717e5725d010578eece7987e22862b26b92c078e2cf10
  path: tests/unit/test_context.py
  command: uv run --locked coverage run -m unittest discover -s tests/unit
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

## Verification notes

### Delivery 1

The read-only context query uses one validated discovery snapshot and the ontology graph. Both renderers show the same sources, review states, historical evidence, paths and omissions. The independent review verified the two citation fixes against the active Design.

### Acceptance 2

All 38 unit tests passed. The context cases cover isolated Features, competing paths, cycles, shared Designs, scope membership, snapshot failure, terminal control characters and the item, command and response limits. Regression cases now resolve merged YAML keys and distinguish evidence lines from multiline notes.

### Acceptance 3

Installed wheel and source distribution checks passed on macOS with CPython 3.13.18. Both found the same citation on a v2 register and added the reviewed Guide on v5. Terminal and JSON results matched each fresh clone.

### Acceptance 4

Two clean clones returned the same ten rows byte for byte in each format. Verified each source and relationship line, the explicit resume passages in the draft Design and proposed Decision, the accepted Feature receipt and the historical test blob at `ed18b7697fe5`. Editing then deleting the local test left both answers unchanged. All 49 register and Git index inputs stayed byte-identical per clone.

### Acceptance 5

Two repositories agreed on the accepted Feature, draft Design, proposed Decision, scoped Milestone and conflicting Guides. Only the active procedure counted as current. The recorded marker command never ran. Private and symlinked pages stayed out, a mismatched title produced a warning and invalid queries left stdout empty.

### Acceptance 6

The full macOS suite passed against merged main. It exercised 163 of 164 changed executable lines (99.39%). The remaining line skipped links outside the formal graph. Subsequent changes touched only tests and documentation.

### Acceptance 7

All 38 tests passed with ordinary and external links on an isolated Feature. Only that Feature appeared. Combining the rerun with the full regression data covered all 164 changed executable lines.
